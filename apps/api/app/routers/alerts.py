"""Alert center router with demo-ready South Africa-oriented alerts."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import require_coordinator_or_admin
from ..models import Participant, Prediction, Site
from ..models.database import Alert
from ..schemas.api import (
    AlertListResponse,
    AlertSchema,
    AlertSeverity,
    AlertStatus,
    AlertSummaryResponse,
    AlertUpdateRequest,
)


router = APIRouter()

DEMO_ALERT_BLUEPRINTS = [
    {
        "alert_type": "contact_gap",
        "severity": AlertSeverity.CRITICAL.value,
        "province": "Gauteng",
        "title": "High-risk participants need same-day outreach",
        "summary": (
            "Participants in Gauteng have crossed the contact gap threshold after missed follow-up "
            "touchpoints. The site team should not rely on SMS only for this cohort."
        ),
        "signal_source": "dropout_risk_monitor",
        "recommended_owner": "Regional retention lead",
        "recommended_channel": "Phone call + WhatsApp + community tracer",
        "next_step": "Launch same-day outreach and confirm a backup contact path before the next visit window closes.",
        "metadata_json": {
            "focus": "Shared-phone cohort",
            "operational_risk": "Missed outreach within 72 hours of elevated score",
        },
    },
    {
        "alert_type": "travel_barrier",
        "severity": AlertSeverity.HIGH.value,
        "province": "KwaZulu-Natal",
        "title": "Travel burden is driving likely visit slippage",
        "summary": (
            "Visit attendance pressure is clustering around participants with longer travel distances "
            "and limited appointment flexibility in KwaZulu-Natal."
        ),
        "signal_source": "visit_adherence_monitor",
        "recommended_owner": "Site coordinator",
        "recommended_channel": "Phone call + transport support check",
        "next_step": "Review next-week bookings and pre-arrange transport support for participants above the travel burden threshold.",
        "metadata_json": {
            "focus": "Distance-sensitive scheduling",
            "operational_risk": "Reschedule risk within 7 days",
        },
    },
    {
        "alert_type": "language_mismatch",
        "severity": AlertSeverity.HIGH.value,
        "province": "Western Cape",
        "title": "Language support gap may reduce retention",
        "summary": (
            "Recent follow-up notes suggest a mismatch between participant language preference and the "
            "current outreach script in Western Cape."
        ),
        "signal_source": "equity_monitor",
        "recommended_owner": "Participant engagement lead",
        "recommended_channel": "Local-language call + translated script",
        "next_step": "Route the next outreach touchpoint through a coordinator with the participant's preferred language.",
        "metadata_json": {
            "focus": "Preferred-language outreach",
            "operational_risk": "Reduced contact quality",
        },
    },
    {
        "alert_type": "shared_phone_dependency",
        "severity": AlertSeverity.MEDIUM.value,
        "province": "Eastern Cape",
        "title": "Shared-phone participants need alternate follow-up windows",
        "summary": (
            "Shared-phone access is creating missed connections in Eastern Cape, especially for participants "
            "who are only reachable outside standard clinic hours."
        ),
        "signal_source": "access_equity_monitor",
        "recommended_owner": "Community liaison",
        "recommended_channel": "Evening call window + community follow-up",
        "next_step": "Create an alternate outreach schedule and document the preferred safe contact window.",
        "metadata_json": {
            "focus": "Safe contact windows",
            "operational_risk": "Repeated no-answer outcomes",
        },
    },
]

SEVERITY_ORDER = {
    AlertSeverity.CRITICAL.value: 0,
    AlertSeverity.HIGH.value: 1,
    AlertSeverity.MEDIUM.value: 2,
    AlertSeverity.LOW.value: 3,
}


def _latest_predictions_by_participant(db: Session) -> Dict[str, Prediction]:
    """Get the latest prediction per participant for alert seeding."""
    latest: Dict[str, Prediction] = {}
    predictions = (
        db.query(Prediction)
        .order_by(Prediction.participant_id.asc(), Prediction.predicted_at.desc())
        .all()
    )
    for prediction in predictions:
        latest.setdefault(prediction.participant_id, prediction)
    return latest


def _serialize_alert(alert: Alert) -> AlertSchema:
    """Convert an alert ORM object to an API schema."""
    return AlertSchema(
        id=alert.id,
        participant_id=alert.participant_id,
        site_id=alert.site_id,
        alert_type=alert.alert_type,
        severity=AlertSeverity(alert.severity),
        status=AlertStatus(alert.status),
        title=alert.title,
        summary=alert.summary,
        signal_source=alert.signal_source,
        province=alert.province,
        recommended_owner=alert.recommended_owner,
        recommended_channel=alert.recommended_channel,
        next_step=alert.next_step,
        metadata=alert.metadata_json or {},
        created_at=alert.created_at,
        due_at=alert.due_at,
        acknowledged_at=alert.acknowledged_at,
        resolved_at=alert.resolved_at,
    )


def ensure_demo_alerts(db: Session) -> None:
    """Seed active alerts when the demo workspace has none yet."""
    existing_active = db.query(Alert).filter(Alert.status == AlertStatus.ACTIVE.value).count()
    if existing_active:
        return

    participants = (
        db.query(Participant)
        .order_by(Participant.disengagement_risk.desc(), Participant.barrier_index.desc())
        .limit(len(DEMO_ALERT_BLUEPRINTS))
        .all()
    )
    sites = {site.id: site for site in db.query(Site).all()}
    latest_predictions = _latest_predictions_by_participant(db)
    now = datetime.utcnow()

    for idx, blueprint in enumerate(DEMO_ALERT_BLUEPRINTS):
        participant = participants[idx] if idx < len(participants) else None
        site = sites.get(participant.site_id) if participant else None
        prediction = latest_predictions.get(participant.id) if participant else None

        summary = blueprint["summary"]
        metadata = dict(blueprint["metadata_json"])
        province = blueprint["province"]

        if participant:
            summary = (
                f"{summary} Participant {participant.id} is currently included in the flagged cohort"
                f"{f' with a score of {prediction.score_0_100}/100 ({prediction.risk_band}).' if prediction else '.'}"
            )
            metadata.update(
                {
                    "participant_language": participant.language,
                    "access_tier": participant.access_tier,
                    "retention_status": participant.retention_status,
                }
            )

        if site:
            province = site.state or province
            metadata["site_name"] = site.site_name

        alert = Alert(
            participant_id=participant.id if participant else None,
            site_id=participant.site_id if participant else None,
            alert_type=blueprint["alert_type"],
            severity=blueprint["severity"],
            status=AlertStatus.ACTIVE.value,
            title=blueprint["title"],
            summary=summary,
            signal_source=blueprint["signal_source"],
            province=province,
            recommended_owner=blueprint["recommended_owner"],
            recommended_channel=blueprint["recommended_channel"],
            next_step=blueprint["next_step"],
            metadata_json=metadata,
            created_at=now - timedelta(hours=idx * 5),
            due_at=now + timedelta(hours=24 + idx * 6),
        )
        db.add(alert)

    db.commit()


@router.get("", response_model=AlertListResponse)
def list_alerts(
    status: AlertStatus = Query(AlertStatus.ACTIVE),
    severity: Optional[AlertSeverity] = Query(None),
    province: Optional[str] = Query(None),
    limit: Optional[int] = Query(None, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """List alerts for the alert center."""
    ensure_demo_alerts(db)

    query = db.query(Alert).filter(Alert.status == status.value)
    if severity:
        query = query.filter(Alert.severity == severity.value)
    if province:
        query = query.filter(Alert.province == province)

    alerts = query.order_by(Alert.created_at.desc()).all()
    alerts.sort(key=lambda item: SEVERITY_ORDER.get(item.severity, 99))
    if limit:
        alerts = alerts[:limit]

    items = [_serialize_alert(alert) for alert in alerts]
    return AlertListResponse(items=items, total=len(items))


@router.get("/summary", response_model=AlertSummaryResponse)
def get_alert_summary(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """Get summary counts for active alerts."""
    ensure_demo_alerts(db)

    alerts = db.query(Alert).filter(Alert.status == AlertStatus.ACTIVE.value).all()
    by_severity: Dict[str, int] = {}
    by_province: Dict[str, int] = {}
    by_channel: Dict[str, int] = {}

    for alert in alerts:
        by_severity[alert.severity] = by_severity.get(alert.severity, 0) + 1
        province = alert.province or "Unspecified"
        by_province[province] = by_province.get(province, 0) + 1
        channel = alert.recommended_channel or "Not assigned"
        by_channel[channel] = by_channel.get(channel, 0) + 1

    urgent_actions = [alert.next_step for alert in alerts[:3] if alert.next_step]

    return AlertSummaryResponse(
        total_active=len(alerts),
        by_severity=by_severity,
        by_province=by_province,
        by_channel=by_channel,
        urgent_actions=urgent_actions,
        generated_at=datetime.utcnow(),
    )


@router.patch("/{alert_id}", response_model=AlertSchema)
def update_alert(
    alert_id: int,
    payload: AlertUpdateRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """Update alert workflow state for the demo alert center."""
    ensure_demo_alerts(db)

    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if payload.status:
        alert.status = payload.status.value
        if payload.status == AlertStatus.ACKNOWLEDGED:
            alert.acknowledged_at = datetime.utcnow()
        if payload.status == AlertStatus.RESOLVED:
            alert.resolved_at = datetime.utcnow()
        if payload.status == AlertStatus.ACTIVE:
            alert.acknowledged_at = None
            alert.resolved_at = None

    if payload.recommended_owner is not None:
        alert.recommended_owner = payload.recommended_owner.strip() or None
    if payload.recommended_channel is not None:
        alert.recommended_channel = payload.recommended_channel.strip() or None
    if payload.next_step is not None:
        alert.next_step = payload.next_step.strip() or None

    meta = dict(alert.metadata_json or {})
    meta["last_updated_by_role"] = current_user.get("role", "coordinator")
    meta["last_updated_at"] = datetime.utcnow().isoformat()
    alert.metadata_json = meta

    db.commit()
    db.refresh(alert)
    return _serialize_alert(alert)
