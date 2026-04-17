"""Pydantic schemas for API request/response validation."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from enum import Enum

from pydantic import BaseModel, Field, EmailStr


# =============================================================================
# Enums
# =============================================================================

class RiskBand(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ContactOutcome(str, Enum):
    NO_ANSWER = "no_answer"
    VOICEMAIL = "voicemail"
    ANSWERED = "answered"


class VisitType(str, Enum):
    BASELINE = "baseline"
    FOLLOW_UP = "follow_up"
    TREATMENT = "treatment"
    ASSESSMENT = "assessment"
    FINAL = "final"


class UserRole(str, Enum):
    ADMIN = "admin"
    COORDINATOR = "coordinator"


class AlertSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class AlertStatus(str, Enum):
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


# =============================================================================
# Auth Schemas
# =============================================================================

class LoginRequest(BaseModel):
    """Login request payload."""
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    """Login response with JWT token."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: "UserInfo"


class UserInfo(BaseModel):
    """User information."""
    id: int
    email: EmailStr
    full_name: Optional[str] = None
    role: UserRole


# =============================================================================
# Participant Schemas
# =============================================================================

class ParticipantBase(BaseModel):
    """Base participant fields."""
    id: str
    site_id: str
    # Making enrollment_date optional as synthetic data might not have it or it might be computed
    enrollment_date: Optional[datetime] = None 
    age_band: Optional[str] = None # CSV has 'age', we can compute band or make optional
    sex: str
    language: Optional[str] = None
    distance_km: float

    # New Equity Fields
    access_tier: Optional[str] = None
    barrier_index: Optional[float] = None
    disengagement_risk: Optional[float] = None
    study_arm: Optional[str] = None
    phq9_score: Optional[int] = None
    retention_status: Optional[str] = None
    language_match: Optional[bool] = None


class ParticipantSummary(ParticipantBase):
    """Participant summary for list view."""
    risk_score: Optional[int] = None
    risk_band: Optional[RiskBand] = None
    last_completed_visit: Optional[datetime] = None
    missed_visits_30d: Optional[int] = None
    days_since_last_contact: Optional[int] = None


class VisitSchema(BaseModel):
    """Visit details."""
    id: str
    scheduled_date: datetime
    completed: bool
    completed_date: Optional[datetime] = None
    visit_type: VisitType

    class Config:
        from_attributes = True


class ContactEventSchema(BaseModel):
    """Contact event details."""
    id: str
    timestamp: datetime
    outcome: ContactOutcome
    duration_seconds: int

    class Config:
        from_attributes = True


class FeatureExplanation(BaseModel):
    """Single feature contribution in explanation."""
    feature: str
    value: Any
    contribution: float
    direction: str  # "increases" or "decreases"


class ExplanationSchema(BaseModel):
    """Prediction explanation."""
    top_features: List[FeatureExplanation]
    narrative_text: str


class PredictionSchema(BaseModel):
    """Prediction details."""
    score_0_100: int
    risk_band: RiskBand
    confidence_low: Optional[float] = None
    confidence_high: Optional[float] = None
    predicted_at: datetime
    explanation: Optional[ExplanationSchema] = None


class InterventionRecommendation(BaseModel):
    """Actionable intervention recommendation."""
    action: str
    owner: str
    reason: str
    priority: str


class ParticipantDetail(ParticipantBase):
    """Full participant details."""
    visits: List[VisitSchema]
    contact_events: List[ContactEventSchema]
    latest_prediction: Optional[PredictionSchema] = None
    recommendations: List[InterventionRecommendation] = []
    
    class Config:
        from_attributes = True


class PaginatedParticipants(BaseModel):
    """Paginated list of participants."""
    items: List[ParticipantSummary]
    total: int
    page: int
    page_size: int
    total_pages: int


# =============================================================================
# Alerts and Assistant Schemas
# =============================================================================

class AlertSchema(BaseModel):
    """Participant or site-level alert surfaced to operations teams."""
    id: int
    participant_id: Optional[str] = None
    site_id: Optional[str] = None
    alert_type: str
    severity: AlertSeverity
    status: AlertStatus
    title: str
    summary: str
    signal_source: Optional[str] = None
    province: Optional[str] = None
    recommended_owner: Optional[str] = None
    recommended_channel: Optional[str] = None
    next_step: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    due_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None


class AlertListResponse(BaseModel):
    """Collection of alerts for alert center views."""
    items: List[AlertSchema]
    total: int


class AlertSummaryResponse(BaseModel):
    """High-level alert summary for badges and overview cards."""
    total_active: int
    by_severity: Dict[str, int]
    by_province: Dict[str, int]
    by_channel: Dict[str, int]
    urgent_actions: List[str]
    generated_at: datetime


class AlertUpdateRequest(BaseModel):
    """Update workflow state for an alert."""
    status: Optional[AlertStatus] = None
    recommended_owner: Optional[str] = None
    recommended_channel: Optional[str] = None
    next_step: Optional[str] = None


class ReportingAssistantMessage(BaseModel):
    """Single chat message used to carry conversation history."""
    role: Literal["system", "user", "assistant"]
    content: str


class ReportingAssistantRequest(BaseModel):
    """Request payload for the reporting assistant."""
    question: str = Field(..., min_length=3, max_length=500)
    participant_id: Optional[str] = None
    site_id: Optional[str] = None
    province: Optional[str] = None
    audience: Optional[str] = None
    focus: Optional[str] = None
    conversation_id: Optional[str] = None
    messages: List["ReportingAssistantMessage"] = Field(default_factory=list)


class ReportingAssistantEvidence(BaseModel):
    """Grounding point used by the mock assistant response."""
    label: str
    value: Any
    context: Optional[str] = None


class ReportingAssistantAction(BaseModel):
    """Suggested follow-up action returned by the assistant."""
    title: str
    owner: str
    due_window: str
    rationale: str


class ReportingAssistantResponse(BaseModel):
    """Response from the seeded reporting assistant."""
    question: str
    answer: str
    evidence: List[ReportingAssistantEvidence]
    suggested_actions: List[ReportingAssistantAction]
    follow_up_prompts: List[str]
    generated_at: datetime
    disclaimer: str


class ReportingAssistantBriefSection(BaseModel):
    """Section displayed in the assistant overview panel."""
    heading: str
    body: str
    bullets: List[str] = Field(default_factory=list)
    emphasis: Literal["positive", "neutral", "warning"] = "neutral"


class ReportingAssistantBriefResponse(BaseModel):
    """Overview payload for the assistant landing page."""
    title: str
    generated_at: datetime
    audience: str
    focus: Optional[str] = None
    summary: str
    recommended_actions: List[str]
    suggested_questions: List[str]
    sections: List[ReportingAssistantBriefSection]
    alerts: List[AlertSchema]


class ResourceItemSchema(BaseModel):
    """Resource library item for study operations and biostatistics teams."""
    id: str
    title: str
    category: str
    description: str
    tags: List[str]
    audience: List[str] = []
    format: Optional[str] = None
    updated_at: Optional[datetime] = None
    province: Optional[str] = None
    linked_alert_types: List[str] = []
    href: Optional[str] = None


class ResourceLibraryResponse(BaseModel):
    """Collection of library items and available categories."""
    items: List[ResourceItemSchema]
    total: int
    categories: List[str]


# =============================================================================
# Dashboard Schemas
# =============================================================================

class RetentionDataPoint(BaseModel):
    """Single point on retention curve."""
    week: int
    enrolled: int
    active: int
    retention_rate: float
    forecast: Optional[float] = None


class BarrierEngagementPoint(BaseModel):
    """Data point for Barrier vs Disengagement scatter plot."""
    participant_id: str
    barrier_index: float
    disengagement_risk: float
    access_tier: Optional[str] = None


class SiteRetentionDashboard(BaseModel):
    """Site retention dashboard data."""
    site_id: str
    site_name: str
    total_enrolled: int
    currently_active: int
    high_risk_count: int
    missed_visits_30d: int
    retention_curve: List[RetentionDataPoint]
    risk_scatter: List[BarrierEngagementPoint] = []


class KPITile(BaseModel):
    """KPI dashboard tile."""
    label: str
    value: int
    change: Optional[float] = None  # Percentage change from previous period
    trend: Optional[str] = None  # "up", "down", "stable"


class OpsDashboard(BaseModel):
    """Operations dashboard data."""
    kpis: List[KPITile]
    risk_distribution: Dict[str, int]  # low, medium, high counts


class GroupMetrics(BaseModel):
    """Fairness metrics for a demographic group."""
    group_name: str
    group_value: str
    count: int
    auc: Optional[float] = None
    precision_at_k: Optional[float] = None
    fpr: Optional[float] = None  # False positive rate
    fnr: Optional[float] = None  # False negative rate
    disparity_flag: bool = False


class HeatmapPoint(BaseModel):
    """Data point for Equity Heatmap (Country x Access Tier)."""
    country: str
    access_tier: str
    average_risk: float
    participant_count: int


class DistanceRiskPoint(BaseModel):
    """Average risk by distance range."""
    distance_range: str # "0-5 km", "5-10 km", etc.
    average_risk: float
    participant_count: int


class LanguageRiskPoint(BaseModel):
    """Average risk by language match status."""
    status: str # "Matched", "Mismatched"
    average_risk: float
    participant_count: int


class EquityDashboard(BaseModel):
    """Equity/Fairness dashboard data."""
    by_sex: List[GroupMetrics]
    by_age_band: List[GroupMetrics]
    by_language: List[GroupMetrics]
    by_access_tier: List[GroupMetrics] = []
    risk_heatmap: List[HeatmapPoint] = []
    risk_by_distance: List[DistanceRiskPoint] = []
    risk_by_language_match: List[LanguageRiskPoint] = []
    overall_disparity_flag: bool
    disparity_threshold: float


class RiskDistributionBin(BaseModel):
    """Risk score distribution bin."""
    bin_start: int
    bin_end: int
    count: int
    group: str


class RiskDistributionChart(BaseModel):
    """Risk distribution by demographic group."""
    bins: List[RiskDistributionBin]


# =============================================================================
# Model Version Schemas
# =============================================================================

class ModelMetrics(BaseModel):
    """Model evaluation metrics."""
    auc: Optional[float] = None
    c_index: Optional[float] = None
    precision_at_10: Optional[float] = None
    precision_at_20: Optional[float] = None
    recall_at_10: Optional[float] = None
    recall_at_20: Optional[float] = None
    calibration_error: Optional[float] = None


class ModelVersionSchema(BaseModel):
    """Model version details."""
    id: int
    name: str
    version: str
    model_type: str
    trained_at: datetime
    metrics: Optional[ModelMetrics] = None
    artifact_path: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True


class ModelVersionList(BaseModel):
    """List of model versions."""
    items: List[ModelVersionSchema]
    total: int


# =============================================================================
# Prediction Run Schemas
# =============================================================================

class PredictionRunRequest(BaseModel):
    """Request to run predictions."""
    model_version_id: Optional[int] = None  # Use active model if not specified
    participant_ids: Optional[List[str]] = None  # All if not specified


class PredictionRunResponse(BaseModel):
    """Response from prediction run."""
    status: str
    predictions_generated: int
    model_version_id: int
    started_at: datetime
    completed_at: datetime


# Forward references
LoginResponse.model_rebuild()
