"""Reporting assistant router for grounded demo and OpenAI-backed responses."""

from collections import Counter
from datetime import datetime
from typing import Any, List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import get_db
from ..core.security import require_coordinator_or_admin
from ..models import AuditLog, Participant, Site
from ..models.database import Alert
from ..schemas.api import (
    AlertStatus,
    AlertSchema,
    AlertSeverity,
    ReportingAssistantBriefResponse,
    ReportingAssistantBriefSection,
    ReportingAssistantAction,
    ReportingAssistantEvidence,
    ReportingAssistantRequest,
    ReportingAssistantResponse,
    ResourceItemSchema,
    ResourceLibraryResponse,
)
from ..services.reporting_assistant import generate_reporting_assistant_output
from .alerts import ensure_demo_alerts


router = APIRouter()


RESOURCE_LIBRARY: List[ResourceItemSchema] = [
    ResourceItemSchema(
        id="resource-sa-retention-playbook",
        title="South Africa Retention Playbook",
        category="Retention",
        description="A practical checklist for same-day outreach, escalation ownership, and culturally resonant follow-up in South Africa study operations.",
        tags=["retention", "south-africa", "study-ops"],
        audience=["study_ops", "site_team"],
        format="Guide",
        province="National",
        linked_alert_types=["contact_gap", "shared_phone_dependency"],
        href="#retention-playbook",
        updated_at=datetime.utcnow(),
    ),
    ResourceItemSchema(
        id="resource-language-outreach",
        title="Preferred Language Outreach Scripts",
        category="Cultural Support",
        description="Suggested outreach framing for language-mismatch scenarios, including handoff guidance for site coordinators and community liaisons.",
        tags=["language", "outreach", "cultural-fit"],
        audience=["study_ops", "participant_engagement"],
        format="Script Pack",
        province="Western Cape",
        linked_alert_types=["language_mismatch"],
        href="#language-scripts",
        updated_at=datetime.utcnow(),
    ),
    ResourceItemSchema(
        id="resource-biostat-risk-brief",
        title="Biostatistician Risk Review Template",
        category="Reporting",
        description="A weekly template for summarising high-risk participants, contact gaps, and region-specific drivers before sponsor or CRO reviews.",
        tags=["biostatistics", "reporting", "weekly-review"],
        audience=["biostatistics", "executive"],
        format="Template",
        province="National",
        linked_alert_types=["contact_gap", "travel_barrier", "language_mismatch"],
        href="#risk-review-template",
        updated_at=datetime.utcnow(),
    ),
    ResourceItemSchema(
        id="resource-transport-support",
        title="Transport Barrier Triage Checklist",
        category="Operations",
        description="Decision tree for transport support, visit rescheduling, and field-worker coordination when travel burden threatens attendance.",
        tags=["transport", "triage", "operations"],
        audience=["study_ops", "site_team"],
        format="Checklist",
        province="KwaZulu-Natal",
        linked_alert_types=["travel_barrier"],
        href="#transport-triage",
        updated_at=datetime.utcnow(),
    ),
]

_SEVERITY_ORDER = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
}


def _serialize_participant(participant: Participant) -> dict[str, Any]:
    return {
        "id": participant.id,
        "site_id": participant.site_id,
        "age_band": participant.age_band,
        "sex": participant.sex,
        "language": participant.language,
        "distance_km": participant.distance_km,
        "access_tier": participant.access_tier,
        "barrier_index": participant.barrier_index,
        "disengagement_risk": participant.disengagement_risk,
        "study_arm": participant.study_arm,
        "phq9_score": participant.phq9_score,
        "retention_status": participant.retention_status,
        "language_match": participant.language_match,
    }


def _serialize_site(site: Site) -> dict[str, Any]:
    return {
        "id": site.id,
        "site_name": site.site_name,
        "city": site.city,
        "state": site.state,
        "country": site.country,
        "baseline_dropout_rate": site.baseline_dropout_rate,
        "capacity": site.capacity,
    }


def _serialize_alert_for_context(alert: Alert) -> dict[str, Any]:
    return {
        "id": alert.id,
        "participant_id": alert.participant_id,
        "site_id": alert.site_id,
        "alert_type": alert.alert_type,
        "severity": alert.severity,
        "status": alert.status,
        "title": alert.title,
        "summary": alert.summary,
        "signal_source": alert.signal_source,
        "province": alert.province,
        "recommended_owner": alert.recommended_owner,
        "recommended_channel": alert.recommended_channel,
        "next_step": alert.next_step,
        "metadata": alert.metadata_json or {},
        "created_at": alert.created_at,
        "due_at": alert.due_at,
    }


def _serialize_resource(item: ResourceItemSchema) -> dict[str, Any]:
    return item.model_dump(mode="json")


def _select_resource_context(alerts: List[Alert], request: ReportingAssistantRequest) -> List[ResourceItemSchema]:
    alert_types = {alert.alert_type for alert in alerts}
    provinces = {(alert.province or "").lower() for alert in alerts if alert.province}
    question_terms = {
        term.strip(".,!?()[]{}:;\"'").lower()
        for term in request.question.split()
        if len(term.strip(".,!?()[]{}:;\"'")) >= 4
    }
    scored_items: list[tuple[int, ResourceItemSchema]] = []

    for item in RESOURCE_LIBRARY:
        score = 0
        linked_alert_types = {entry.lower() for entry in item.linked_alert_types}
        if linked_alert_types & {alert_type.lower() for alert_type in alert_types}:
            score += 4
        if item.province:
            province = item.province.lower()
            if province == "national":
                score += 1
            if province in provinces:
                score += 2
            if request.province and province == request.province.lower():
                score += 2
        audience = {entry.lower() for entry in item.audience}
        requested_audience = (request.audience or "study_ops").lower()
        if requested_audience in audience:
            score += 2
        if {"study_ops", "site_team"} & audience:
            score += 1
        haystack = " ".join(
            filter(
                None,
                [
                    item.title,
                    item.category,
                    item.description,
                    " ".join(item.tags),
                ],
            )
        ).lower()
        score += sum(1 for term in question_terms if term in haystack)
        scored_items.append((score, item))

    scored_items.sort(key=lambda entry: (-entry[0], entry[1].title))
    selected = [item for score, item in scored_items if score > 0][:3]
    if not selected:
        selected = [item for _, item in scored_items[:2]]
    return selected


def _build_reporting_context(
    question: str,
    request: ReportingAssistantRequest,
    participant: Participant | None,
    site: Site | None,
    alerts: List[Alert],
    resources: List[ResourceItemSchema],
    brief: ReportingAssistantBriefResponse,
    conversation: list[dict[str, str]],
    scope_fallback_used: bool,
) -> dict[str, Any]:
    severity_counts: dict[str, int] = {}
    province_counts: dict[str, int] = {}
    channel_counts: dict[str, int] = {}

    for alert in alerts:
        severity_counts[alert.severity] = severity_counts.get(alert.severity, 0) + 1
        province = alert.province or "Unspecified"
        province_counts[province] = province_counts.get(province, 0) + 1
        channel = alert.recommended_channel or "Not assigned"
        channel_counts[channel] = channel_counts.get(channel, 0) + 1

    top_province = max(province_counts, key=province_counts.get) if province_counts else None
    critical_high_count = sum(1 for alert in alerts if alert.severity in {"critical", "high"})

    summary = {
        "alert_count": len(alerts),
        "critical_high_count": critical_high_count,
        "severity_counts": severity_counts,
        "province_counts": province_counts,
        "channel_counts": channel_counts,
        "top_province": top_province,
        "scope_fallback_used": scope_fallback_used,
    }

    return {
        "question": question,
        "filters": {
            "participant_id": request.participant_id,
            "site_id": request.site_id,
            "province": request.province,
            "audience": request.audience,
            "focus": request.focus,
        },
        "brief": brief.model_dump(mode="json"),
        "conversation": conversation,
        "participant": _serialize_participant(participant) if participant else None,
        "site": _serialize_site(site) if site else None,
        "alerts": [_serialize_alert_for_context(alert) for alert in alerts],
        "resources": [_serialize_resource(item) for item in resources],
        "summary": summary,
    }


def _filter_alerts(alerts: List[Alert], request: ReportingAssistantRequest) -> tuple[List[Alert], bool]:
    """Apply optional request filters to the active alert set."""
    filtered = alerts
    if request.province:
        filtered = [alert for alert in filtered if (alert.province or "").lower() == request.province.lower()]
    if request.site_id:
        filtered = [alert for alert in filtered if alert.site_id == request.site_id]
    if request.participant_id:
        filtered = [alert for alert in filtered if alert.participant_id == request.participant_id]
    return (filtered or alerts), not bool(filtered)


def _build_answer(question: str, alerts: List[Alert]) -> str:
    """Generate a grounded mock answer from the alert queue."""
    lowered = question.lower()
    province_counts = Counter(alert.province or "Unspecified" for alert in alerts)
    top_province, top_province_count = province_counts.most_common(1)[0]
    channel_counts = Counter(alert.recommended_channel or "Not assigned" for alert in alerts)
    top_channel, _ = channel_counts.most_common(1)[0]
    high_priority = sum(1 for alert in alerts if alert.severity in {"critical", "high"})

    if any(term in lowered for term in ["phone", "whatsapp", "shared", "contact"]):
        return (
            f"Phone access is the strongest operational signal in the current South Africa demo. "
            f"{high_priority} active alerts are marked high priority, and the most common response path is "
            f"{top_channel}. This suggests site teams should not rely on SMS only, especially where participants "
            f"share devices or need a safer contact window."
        )

    if any(term in lowered for term in ["province", "regional", "gauteng", "cape", "kwazulu"]):
        return (
            f"The current alert concentration is highest in {top_province}, with {top_province_count} open alerts. "
            f"Those signals are mostly tied to missed outreach, transport friction, and language-fit issues, so the "
            f"regional workflow should be tailored rather than treated as one national pattern."
        )

    if any(term in lowered for term in ["site", "clinic", "next step", "what should we do", "action", "mitigation"]):
        lead_alert = alerts[0]
        return (
            f"The clearest next move is to work the alert queue from highest severity down. Start with "
            f"'{lead_alert.title}' in {lead_alert.province or 'the current province focus'}, then assign the owner "
            f"and outreach channel already suggested in the alert so the study team has a concrete action path."
        )

    return (
        f"Across the current South Africa demo workspace there are {len(alerts)} active alerts, with {high_priority} "
        f"at critical or high severity. The main pressure is clustering in {top_province}, and the alert queue points "
        f"to retention actions that combine proactive outreach, language-fit support, and practical visit planning."
    )


def _build_evidence(alerts: List[Alert], request: ReportingAssistantRequest) -> List[ReportingAssistantEvidence]:
    """Assemble evidence points so the response feels grounded."""
    province_counts = Counter(alert.province or "Unspecified" for alert in alerts)
    channel_counts = Counter(alert.recommended_channel or "Not assigned" for alert in alerts)
    top_alert = alerts[0]

    evidence = [
        ReportingAssistantEvidence(
            label="Active alerts in scope",
            value=str(len(alerts)),
            context="Seeded alert queue for the demo workspace",
        ),
        ReportingAssistantEvidence(
            label="Highest-pressure province",
            value=province_counts.most_common(1)[0][0],
            context="Province with the greatest number of open alerts",
        ),
        ReportingAssistantEvidence(
            label="Most common action channel",
            value=channel_counts.most_common(1)[0][0],
            context="Recommended communication path across open alerts",
        ),
        ReportingAssistantEvidence(
            label="Lead alert",
            value=top_alert.title,
            context=top_alert.summary,
        ),
    ]

    if request.participant_id:
        evidence.append(
            ReportingAssistantEvidence(
                label="Participant filter",
                value=request.participant_id,
                context="Response prioritised alerts tied to this participant when available",
            )
        )

    return evidence


def _build_actions(alerts: List[Alert]) -> List[ReportingAssistantAction]:
    """Turn the highest-severity alerts into suggested next actions."""
    actions: List[ReportingAssistantAction] = []
    for alert in alerts[:3]:
        actions.append(
            ReportingAssistantAction(
                title=alert.next_step or alert.title,
                owner=alert.recommended_owner or "Study operations lead",
                due_window="Within 24 hours" if alert.severity in {"critical", "high"} else "Within 3 business days",
                rationale=alert.summary,
            )
        )
    return actions


def _serialize_alerts(alerts: List[Alert]) -> List[AlertSchema]:
    return [
        AlertSchema(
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
        for alert in alerts
    ]


def _build_brief(audience: str, focus: str, alerts: List[Alert]) -> ReportingAssistantBriefResponse:
    province_counts = Counter(alert.province or "Unspecified" for alert in alerts)
    top_province, top_count = province_counts.most_common(1)[0]
    high_priority = sum(1 for alert in alerts if alert.severity in {"critical", "high"})

    sections = [
        ReportingAssistantBriefSection(
            heading="Operational Snapshot",
            body=(
                f"There are {len(alerts)} active alerts in the current South Africa demo workspace, "
                f"with {high_priority} at critical or high severity."
            ),
            bullets=[
                f"Top pressure point: {top_province}",
                "Shared-phone and language-fit issues are driving retention risk",
                "Transport and contact gaps should be addressed before the next visit window",
            ],
            emphasis="warning",
        ),
        ReportingAssistantBriefSection(
            heading="What To Review Next",
            body="This brief is designed to give study operations and biostatistics teams a common view before the next working session.",
            bullets=[
                "Validate the dropout threshold against South Africa site workflows",
                "Confirm province-level outreach channels and escalation owners",
                "Review whether no-phone participants require field-worker fallback by default",
            ],
            emphasis="neutral",
        ),
    ]

    return ReportingAssistantBriefResponse(
        title="South Africa Reporting Assistant Brief",
        generated_at=datetime.utcnow(),
        audience=audience,
        focus=focus,
        summary=(
            f"The current demo indicates the highest alert concentration in {top_province} "
            f"({top_count} open alerts), with operational pressure clustering around missed contact windows, "
            f"shared-phone dependency, and transport friction."
        ),
        recommended_actions=[
            "Prioritise same-day outreach for critical contact-gap alerts",
            "Route language-mismatch cases through preferred-language coordinators",
            "Review transport support and rescheduling for travel-burden cohorts",
        ],
        suggested_questions=[
            "Which province should we prioritise first?",
            "What should study operations do when a participant has no phone access?",
            "Summarise the top dropout drivers for next Friday's working session.",
        ],
        sections=sections,
        alerts=_serialize_alerts(alerts[:3]),
    )


@router.get("/reporting-brief", response_model=ReportingAssistantBriefResponse)
def get_reporting_brief(
    audience: str = Query("study_ops"),
    focus: str = Query("retention"),
    province: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """Return a seeded assistant overview suitable for the demo landing page."""
    ensure_demo_alerts(db)
    active_alerts = db.query(Alert).filter(Alert.status == AlertStatus.ACTIVE.value).order_by(Alert.created_at.desc()).all()
    scoped_alerts = active_alerts
    if province:
        scoped_alerts = [alert for alert in active_alerts if (alert.province or "").lower() == province.lower()]
    if not scoped_alerts:
        scoped_alerts = active_alerts
    return _build_brief(audience, focus, scoped_alerts)


@router.get("/resources", response_model=ResourceLibraryResponse)
def get_resource_library(
    category: str | None = Query(None),
    audience: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """Return a static resource library tailored to South Africa study operations."""
    items = RESOURCE_LIBRARY
    if category:
        items = [item for item in items if item.category.lower() == category.lower()]
    if audience:
        items = [item for item in items if audience.lower() in [a.lower() for a in item.audience]]

    categories = sorted({item.category for item in RESOURCE_LIBRARY})
    return ResourceLibraryResponse(items=items, total=len(items), categories=categories)


@router.post("/query", response_model=ReportingAssistantResponse)
def query_reporting_assistant(
    request: ReportingAssistantRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """Return a grounded assistant answer with suggested actions."""
    ensure_demo_alerts(db)

    participant = None
    site = None
    if request.participant_id:
        participant = db.query(Participant).filter(Participant.id == request.participant_id).first()
    if request.site_id:
        site = db.query(Site).filter(Site.id == request.site_id).first()
    if participant and not site:
        site = db.query(Site).filter(Site.id == participant.site_id).first()

    active_alerts = (
        db.query(Alert)
        .filter(Alert.status == AlertStatus.ACTIVE.value)
        .order_by(Alert.created_at.desc())
        .all()
    )
    scoped_alerts, scope_fallback_used = _filter_alerts(active_alerts, request)
    sorted_alerts = sorted(
        scoped_alerts,
        key=lambda alert: (_SEVERITY_ORDER.get(alert.severity, 99), alert.created_at),
    )
    resources = _select_resource_context(sorted_alerts, request)
    brief = _build_brief(request.audience or "study_ops", request.focus or "retention", sorted_alerts)
    conversation = [
        {"role": message.role, "content": message.content}
        for message in request.messages[-6:]
        if message.content.strip()
    ]
    context = _build_reporting_context(
        question=request.question,
        request=request,
        participant=participant,
        site=site,
        alerts=sorted_alerts,
        resources=resources,
        brief=brief,
        conversation=conversation,
        scope_fallback_used=scope_fallback_used,
    )

    assistant_output = generate_reporting_assistant_output(context)

    audit_meta = {
        "question": request.question,
        "province": request.province,
        "audience": request.audience,
        "focus": request.focus,
        "participant_id": request.participant_id,
        "site_id": request.site_id,
        "participant_found": bool(participant),
        "site_found": bool(site),
        "alerts_considered": len(sorted_alerts),
        "resource_count": len(resources),
        "messages_count": len(conversation),
        "used_openai": assistant_output.used_openai,
        "fallback_reason": assistant_output.fallback_reason,
        "assistant_model": settings.OPENAI_ASSISTANT_MODEL,
        "scope_fallback_used": scope_fallback_used,
    }
    db.add(
        AuditLog(
            actor_role=current_user.get("role", "coordinator"),
            actor_id=int(current_user["id"]) if str(current_user.get("id", "")).isdigit() else None,
            action="assistant_query",
            entity_type="reporting_assistant",
            entity_id=request.participant_id or request.site_id,
            timestamp=datetime.utcnow(),
            meta_json=audit_meta,
        )
    )
    db.commit()

    return ReportingAssistantResponse(
        question=request.question,
        answer=assistant_output.answer,
        evidence=[ReportingAssistantEvidence(**item) for item in assistant_output.evidence],
        suggested_actions=[ReportingAssistantAction(**item) for item in assistant_output.suggested_actions],
        follow_up_prompts=assistant_output.follow_up_prompts[:3],
        generated_at=datetime.utcnow(),
        disclaimer=(
            "Generated from the scoped local context only. If the records do not support an answer, the assistant should say so."
            if assistant_output.used_openai
            else "OpenAI was unavailable or not configured, so this response used a local grounded fallback from the same scoped context."
        ),
    )
