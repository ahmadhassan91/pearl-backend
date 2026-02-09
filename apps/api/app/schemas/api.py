"""Pydantic schemas for API request/response validation."""

from datetime import datetime
from typing import List, Optional, Dict, Any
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
