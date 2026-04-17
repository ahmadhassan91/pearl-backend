// API Types for CITE Drop-Off Prediction

export type RiskBand = 'low' | 'medium' | 'high';
export type ContactOutcome = 'no_answer' | 'voicemail' | 'answered';
export type VisitType = 'baseline' | 'follow_up' | 'treatment' | 'assessment' | 'final';
export type UserRole = 'admin' | 'coordinator';

// Auth
export interface LoginRequest {
    email: string;
    password: string;
}

export interface LoginResponse {
    access_token: string;
    token_type: string;
    expires_in: number;
    user: UserInfo;
}

export interface UserInfo {
    id: number;
    email: string;
    full_name?: string;
    role: UserRole;
}

// Participants
export interface ParticipantBase {
    id: string;
    site_id: string;
    enrollment_date: string;
    age_band: string;
    sex: string;
    language: string;
    distance_km: number;
    // Equity Fields
    access_tier?: string;
    barrier_index?: number;
    disengagement_risk?: number;
    study_arm?: string;
    phq9_score?: number;
    retention_status?: string;
    language_match?: boolean;
}

export interface ParticipantSummary extends ParticipantBase {
    risk_score: number | null;
    risk_band: RiskBand | null;
    last_completed_visit: string | null;
    missed_visits_30d: number | null;
    days_since_last_contact: number | null;
}

export interface Visit {
    id: string;
    scheduled_date: string;
    completed: boolean;
    completed_date?: string;
    visit_type: VisitType;
}

export interface ContactEvent {
    id: string;
    timestamp: string;
    outcome: ContactOutcome;
    duration_seconds: number;
}

export interface FeatureExplanation {
    feature: string;
    value: unknown;
    contribution: number;
    direction: 'increases' | 'decreases';
}

export interface Explanation {
    top_features: FeatureExplanation[];
    narrative_text: string;
}

export interface Prediction {
    score_0_100: number;
    risk_band: RiskBand;
    confidence_low?: number;
    confidence_high?: number;
    predicted_at: string;
    explanation?: Explanation;
}

export interface InterventionRecommendation {
    action: string;
    owner: string;
    reason: string;
    priority: string;
}

export interface ParticipantDetail extends ParticipantBase {
    visits: Visit[];
    contact_events: ContactEvent[];
    latest_prediction?: Prediction;
    recommendations?: InterventionRecommendation[];
}

export interface PaginatedParticipants {
    items: ParticipantSummary[];
    total: number;
    page: number;
    page_size: number;
    total_pages: number;
}

// Alerts / Assistant / Resources
export type AlertSeverity = 'critical' | 'high' | 'medium' | 'low';
export type AlertStatus = 'active' | 'acknowledged' | 'resolved';
export type AssistantAudience = 'study_ops' | 'biostatistics' | 'executive';

export interface AlertItem {
    id: number | string;
    alert_type?: string;
    title: string;
    summary: string;
    severity: AlertSeverity;
    status: AlertStatus;
    created_at: string;
    participant_id?: string;
    site_id?: string;
    site_name?: string;
    province?: string;
    signal_source?: string;
    risk_band?: RiskBand;
    owner?: string;
    channel?: string;
    recommended_action?: string;
    recommended_owner?: string;
    recommended_channel?: string;
    next_step?: string;
    metadata?: Record<string, unknown>;
    due_at?: string;
}

export interface AlertListResponse {
    items: AlertItem[];
    total: number;
}

export interface AlertSummaryResponse {
    total_active: number;
    by_severity: Record<string, number>;
    by_province: Record<string, number>;
    by_channel: Record<string, number>;
    urgent_actions: string[];
    generated_at: string;
}

export interface AlertUpdateRequest {
    status?: AlertStatus;
    recommended_owner?: string;
    recommended_channel?: string;
    next_step?: string;
}

export interface ReportingAssistantSection {
    heading: string;
    body: string;
    bullets?: string[];
    emphasis?: 'positive' | 'neutral' | 'warning';
}

export interface ReportingAssistantEvidence {
    label: string;
    value: string | number | boolean | null;
    context?: string;
}

export interface ReportingAssistantAction {
    title: string;
    owner: string;
    due_window: string;
    rationale: string;
}

export interface ReportingAssistantMessage {
    role: 'system' | 'user' | 'assistant';
    content: string;
}

export interface ReportingAssistantBrief {
    title: string;
    generated_at: string;
    audience: AssistantAudience | string;
    focus?: string;
    summary: string;
    recommended_actions: string[];
    suggested_questions: string[];
    sections: ReportingAssistantSection[];
    alerts: AlertItem[];
}

export interface ReportingAssistantQueryRequest {
    question: string;
    participant_id?: string;
    site_id?: string;
    province?: string;
    audience?: AssistantAudience | string;
    focus?: string;
    conversation_id?: string;
    messages?: ReportingAssistantMessage[];
}

export interface ReportingAssistantQueryResponse {
    question: string;
    answer: string;
    evidence: ReportingAssistantEvidence[];
    suggested_actions: ReportingAssistantAction[];
    follow_up_prompts: string[];
    generated_at: string;
    disclaimer: string;
}

export interface ResourceItem {
    id: string;
    title: string;
    category: string;
    description: string;
    tags: string[];
    audience?: string[];
    format?: string;
    updated_at?: string;
    province?: string;
    linked_alert_types?: string[];
    href?: string;
}

export interface ResourceLibraryResponse {
    items: ResourceItem[];
    total: number;
    categories: string[];
}

// Dashboards
export interface RetentionDataPoint {
    week: number;
    enrolled: number;
    active: number;
    retention_rate: number;
    forecast?: number;
}

export interface BarrierEngagementPoint {
    participant_id: string;
    barrier_index: number;
    disengagement_risk: number;
    access_tier?: string;
}

export interface SiteRetentionDashboard {
    site_id: string;
    site_name: string;
    total_enrolled: number;
    currently_active: number;
    high_risk_count: number;
    missed_visits_30d: number;
    retention_curve: RetentionDataPoint[];
    risk_scatter: BarrierEngagementPoint[];
}

export interface KPITile {
    label: string;
    value: number;
    change?: number;
    trend?: 'up' | 'down' | 'stable';
}

export interface OpsDashboard {
    kpis: KPITile[];
    risk_distribution: Record<string, number>;
}

export interface GroupMetrics {
    group_name: string;
    group_value: string;
    count: number;
    auc?: number;
    precision_at_k?: number;
    fpr?: number;
    fnr?: number;
    disparity_flag: boolean;
}

export interface HeatmapPoint {
    country: string;
    access_tier: string;
    average_risk: number;
    participant_count: number;
}

export interface DistanceRiskPoint {
    distance_range: string;
    average_risk: number;
    participant_count: number;
}

export interface LanguageRiskPoint {
    status: string;
    average_risk: number;
    participant_count: number;
}

export interface EquityDashboard {
    by_sex: GroupMetrics[];
    by_age_band: GroupMetrics[];
    by_language: GroupMetrics[];
    by_access_tier: GroupMetrics[];
    risk_heatmap: HeatmapPoint[];
    risk_by_distance: DistanceRiskPoint[];
    risk_by_language_match: LanguageRiskPoint[];
    overall_disparity_flag: boolean;
    disparity_threshold: number;
}

// Models
export interface ModelMetrics {
    auc?: number;
    c_index?: number;
    precision_at_10?: number;
    precision_at_20?: number;
    recall_at_10?: number;
    recall_at_20?: number;
    calibration_error?: number;
}

export interface ModelVersion {
    id: number;
    name: string;
    version: string;
    model_type: string;
    trained_at: string;
    metrics?: ModelMetrics;
    artifact_path?: string;
    is_active: boolean;
}

export interface ModelVersionList {
    items: ModelVersion[];
    total: number;
}
