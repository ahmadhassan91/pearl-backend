"""Participants router."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, desc
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import require_coordinator_or_admin
from ..models import ContactEvent, Explanation, Participant, Prediction, Visit
from ..schemas import (
    ContactEventSchema,
    ExplanationSchema,
    FeatureExplanation,
    InterventionRecommendation,
    PaginatedParticipants,
    ParticipantDetail,
    ParticipantSummary,
    PredictionSchema,
    RiskBand,
    VisitSchema,
)
from ..services.interventions import intervention_service


router = APIRouter()

SA_PROVINCE_BY_SITE_ID = {
    "NCT05154747-Location-0": "Gauteng",
    "NCT05154747-Location-1": "KwaZulu-Natal",
    "NCT05154747-Location-2": "Western Cape",
    "NCT05154747-Location-3": "Eastern Cape",
    "NCT05154747-Location-4": "Limpopo",
}

LANGUAGE_PALETTES = {
    "Gauteng": ["English", "isiZulu", "Sesotho"],
    "KwaZulu-Natal": ["isiZulu", "English"],
    "Western Cape": ["Afrikaans", "English", "isiXhosa"],
    "Eastern Cape": ["isiXhosa", "English"],
    "Limpopo": ["Sepedi", "Xitsonga", "English"],
}

LANGUAGE_LABELS = {
    "en": "English",
    "english": "English",
    "af": "Afrikaans",
    "afrikaans": "Afrikaans",
    "zu": "isiZulu",
    "isizulu": "isiZulu",
    "xh": "isiXhosa",
    "isixhosa": "isiXhosa",
    "st": "Sesotho",
    "sesotho": "Sesotho",
    "nso": "Sepedi",
    "sepedi": "Sepedi",
    "ts": "Xitsonga",
    "xitsonga": "Xitsonga",
}

FEATURE_LABELS = {
    "missed_visits_30d": "Missed visits (30 days)",
    "days_since_last_contact": "Days since last contact",
    "access_tier": "Phone access profile",
    "barrier_index": "Structural barrier index",
    "distance_km": "Travel burden",
    "language_match": "Language support alignment",
    "phq9_score": "Psychosocial burden",
}


def _site_demo_province(site_id: str) -> str:
    return SA_PROVINCE_BY_SITE_ID.get(site_id, "Gauteng")


def _display_language(participant: Participant) -> str:
    raw_language = (participant.language or "").strip()
    normalized = raw_language.lower()

    if normalized in LANGUAGE_LABELS and normalized not in {"en", "english"}:
        return LANGUAGE_LABELS[normalized]
    if raw_language and normalized not in {"", "en", "english"}:
        return raw_language.title()

    province = _site_demo_province(participant.site_id)
    palette = LANGUAGE_PALETTES.get(province, ["English"])
    seed = sum(ord(char) for char in participant.id)
    return palette[seed % len(palette)]


def _risk_score(participant: Participant, latest_prediction: Optional[Prediction]) -> int:
    if latest_prediction:
        return int(latest_prediction.score_0_100)
    return int(round(participant.disengagement_risk or 0))


def _risk_band(latest_prediction: Optional[Prediction], score: int) -> RiskBand:
    if latest_prediction and latest_prediction.risk_band:
        return RiskBand(latest_prediction.risk_band.lower())
    if score >= 70:
        return RiskBand.HIGH
    if score >= 40:
        return RiskBand.MEDIUM
    return RiskBand.LOW


def _visit_type(value: Optional[str]) -> str:
    visit_type = (value or "follow_up").lower()
    if "baseline" in visit_type:
        return "baseline"
    if "treatment" in visit_type:
        return "treatment"
    if "assessment" in visit_type:
        return "assessment"
    if "final" in visit_type or "close" in visit_type:
        return "final"
    return "follow_up"


def _contact_outcome(value: Optional[str]) -> str:
    outcome = (value or "answered").lower()
    if outcome in {"no_answer", "voicemail", "answered"}:
        return outcome
    if "voice" in outcome:
        return "voicemail"
    if "answer" in outcome or "complete" in outcome or "connected" in outcome:
        return "answered"
    return "no_answer"


def _participant_activity(
    participant_id: str,
    db: Session,
    now: datetime,
) -> Dict[str, Optional[datetime] | Optional[int]]:
    thirty_days_ago = now - timedelta(days=30)

    missed_30d = (
        db.query(Visit)
        .filter(
            and_(
                Visit.participant_id == participant_id,
                Visit.completed.is_(False),
                Visit.scheduled_date >= thirty_days_ago,
            )
        )
        .count()
    )

    last_visit = (
        db.query(Visit.completed_date)
        .filter(and_(Visit.participant_id == participant_id, Visit.completed.is_(True)))
        .order_by(desc(Visit.completed_date))
        .first()
    )

    last_contact = (
        db.query(ContactEvent.timestamp)
        .filter(ContactEvent.participant_id == participant_id)
        .order_by(desc(ContactEvent.timestamp))
        .first()
    )

    days_since_contact = None
    if last_contact and last_contact[0]:
        days_since_contact = (now - last_contact[0]).days

    return {
        "missed_visits_30d": missed_30d,
        "last_completed_visit": last_visit[0] if last_visit else None,
        "days_since_last_contact": days_since_contact,
    }


def _build_fallback_explanation(
    participant: Participant,
    visits: List[Visit],
    contacts: List[ContactEvent],
    latest_prediction: Optional[Prediction],
) -> ExplanationSchema:
    now = datetime.utcnow()
    province = _site_demo_province(participant.site_id)
    language = _display_language(participant)
    risk_score = _risk_score(participant, latest_prediction)

    missed_30d = sum(
        1
        for visit in visits
        if not visit.completed and visit.scheduled_date and visit.scheduled_date >= now - timedelta(days=30)
    )
    last_contact = max((contact.timestamp for contact in contacts if contact.timestamp), default=None)
    days_since_contact = (now - last_contact).days if last_contact else None

    features: List[FeatureExplanation] = []
    reasons: List[str] = []

    if missed_30d:
        features.append(
            FeatureExplanation(
                feature="Missed visits (30 days)",
                value=missed_30d,
                contribution=min(0.18 + (missed_30d * 0.08), 0.42),
                direction="increases",
            )
        )
        reasons.append(f"{missed_30d} missed visit(s) in the last 30 days")

    if days_since_contact is not None and days_since_contact >= 7:
        features.append(
            FeatureExplanation(
                feature="Days since last contact",
                value=days_since_contact,
                contribution=min(0.14 + (days_since_contact / 40), 0.38),
                direction="increases",
            )
        )
        reasons.append(f"a {days_since_contact}-day outreach gap")

    if participant.access_tier == "no_phone":
        features.append(
            FeatureExplanation(
                feature="Phone access profile",
                value="No direct phone",
                contribution=0.28,
                direction="increases",
            )
        )
        reasons.append("no direct phone access")
    elif participant.access_tier == "shared_phone":
        features.append(
            FeatureExplanation(
                feature="Phone access profile",
                value="Shared phone",
                contribution=0.16,
                direction="increases",
            )
        )
        reasons.append("shared phone dependency")

    if not participant.language_match:
        features.append(
            FeatureExplanation(
                feature="Language support alignment",
                value=f"Needs {language} outreach",
                contribution=0.19,
                direction="increases",
            )
        )
        reasons.append(f"preferred-language support needed ({language})")

    if participant.barrier_index is not None and participant.barrier_index >= 60:
        features.append(
            FeatureExplanation(
                feature="Structural barrier index",
                value=round(participant.barrier_index, 1),
                contribution=min(float(participant.barrier_index) / 220, 0.35),
                direction="increases",
            )
        )
        reasons.append("elevated structural barriers")
    elif participant.distance_km >= 25:
        features.append(
            FeatureExplanation(
                feature="Travel burden",
                value=round(participant.distance_km, 1),
                contribution=min(float(participant.distance_km) / 180, 0.24),
                direction="increases",
            )
        )
        reasons.append(f"{participant.distance_km:.0f} km travel burden")

    if participant.phq9_score is not None and participant.phq9_score >= 10:
        features.append(
            FeatureExplanation(
                feature="Psychosocial burden",
                value=participant.phq9_score,
                contribution=min(participant.phq9_score / 45, 0.22),
                direction="increases",
            )
        )
        reasons.append("psychosocial burden")

    if not features:
        features = [
            FeatureExplanation(
                feature="Phone access profile",
                value="Direct phone available" if participant.access_tier == "has_phone" else participant.access_tier or "standard",
                contribution=-0.14,
                direction="decreases",
            ),
            FeatureExplanation(
                feature="Language support alignment",
                value="Matched" if participant.language_match else "Needs support",
                contribution=-0.12 if participant.language_match else 0.12,
                direction="decreases" if participant.language_match else "increases",
            ),
        ]

    features = sorted(features, key=lambda item: abs(item.contribution), reverse=True)[:4]

    if reasons:
        joined_reasons = ", ".join(reasons[:3])
        narrative = (
            f"{province} demo cohort flag: current risk is {risk_score}/100, driven by {joined_reasons}. "
            "Use the workflow below to close the outreach loop before the next scheduled visit."
        )
    else:
        narrative = (
            f"{province} demo cohort flag: current risk is {risk_score}/100 with no major structural alerts. "
            "Continue the standard retention workflow and re-score after the next completed visit."
        )

    return ExplanationSchema(top_features=features, narrative_text=narrative)


def _serialize_explanation(
    participant: Participant,
    visits: List[Visit],
    contacts: List[ContactEvent],
    latest_prediction: Optional[Prediction],
    explanation: Optional[Explanation],
) -> ExplanationSchema:
    fallback = _build_fallback_explanation(participant, visits, contacts, latest_prediction)

    if not explanation:
        return fallback

    top_features: List[FeatureExplanation] = []
    for feature in explanation.top_features_json or []:
        raw_name = feature.get("feature", "") or ""
        normalized_name = FEATURE_LABELS.get(raw_name, raw_name.replace("_", " ").title() or "Risk factor")
        top_features.append(
            FeatureExplanation(
                feature=normalized_name,
                value=feature.get("value"),
                contribution=feature.get("contribution", 0),
                direction=feature.get("direction", "increases"),
            )
        )

    return ExplanationSchema(
        top_features=top_features or fallback.top_features,
        narrative_text=explanation.narrative_text or fallback.narrative_text,
    )


@router.get("", response_model=PaginatedParticipants)
def list_participants(
    risk_band: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """Get a prioritized participant queue for coordinator review."""
    now = datetime.utcnow()
    participants = db.query(Participant).all()

    items: List[ParticipantSummary] = []
    for participant in participants:
        latest_prediction = (
            db.query(Prediction)
            .filter(Prediction.participant_id == participant.id)
            .order_by(desc(Prediction.predicted_at))
            .first()
        )

        activity = _participant_activity(participant.id, db, now)
        score = _risk_score(participant, latest_prediction)
        band = _risk_band(latest_prediction, score)

        items.append(
            ParticipantSummary(
                id=participant.id,
                site_id=participant.site_id,
                enrollment_date=participant.enrollment_date,
                age_band=participant.age_band,
                sex=participant.sex,
                language=_display_language(participant),
                distance_km=participant.distance_km,
                access_tier=participant.access_tier,
                barrier_index=participant.barrier_index,
                disengagement_risk=participant.disengagement_risk,
                study_arm=participant.study_arm,
                phq9_score=participant.phq9_score,
                retention_status=participant.retention_status,
                language_match=participant.language_match,
                risk_score=score,
                risk_band=band,
                last_completed_visit=activity["last_completed_visit"],
                missed_visits_30d=activity["missed_visits_30d"],
                days_since_last_contact=activity["days_since_last_contact"],
            )
        )

    normalized_filter = (risk_band or "").lower()
    if normalized_filter:
        items = [item for item in items if item.risk_band and item.risk_band.value == normalized_filter]

    items.sort(
        key=lambda item: (
            item.risk_score or 0,
            item.missed_visits_30d or 0,
            item.days_since_last_contact if item.days_since_last_contact is not None else -1,
            item.barrier_index or 0,
        ),
        reverse=True,
    )

    total = len(items)
    start = (page - 1) * page_size
    end = start + page_size

    return PaginatedParticipants(
        items=items[start:end],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if total else 0,
    )


@router.get("/{participant_id}", response_model=ParticipantDetail)
def get_participant(
    participant_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """Get detailed participant information."""
    participant = db.query(Participant).filter(Participant.id == participant_id).first()

    if not participant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Participant {participant_id} not found")

    visits = (
        db.query(Visit)
        .filter(Visit.participant_id == participant_id)
        .order_by(Visit.scheduled_date)
        .all()
    )
    contacts = (
        db.query(ContactEvent)
        .filter(ContactEvent.participant_id == participant_id)
        .order_by(ContactEvent.timestamp)
        .all()
    )

    latest_prediction = (
        db.query(Prediction)
        .filter(Prediction.participant_id == participant_id)
        .order_by(desc(Prediction.predicted_at))
        .first()
    )

    score = _risk_score(participant, latest_prediction)
    band = _risk_band(latest_prediction, score)
    explanation = None
    if latest_prediction:
        explanation = db.query(Explanation).filter(Explanation.prediction_id == latest_prediction.id).first()

    explanation_schema = _serialize_explanation(participant, visits, contacts, latest_prediction, explanation)

    prediction_schema = None
    if latest_prediction or participant.disengagement_risk is not None:
        prediction_schema = PredictionSchema(
            score_0_100=score,
            risk_band=band,
            confidence_low=latest_prediction.confidence_low if latest_prediction else None,
            confidence_high=latest_prediction.confidence_high if latest_prediction else None,
            predicted_at=latest_prediction.predicted_at if latest_prediction else datetime.utcnow(),
            explanation=explanation_schema,
        )

    activity = _participant_activity(participant_id, db, datetime.utcnow())
    recommendations_data = intervention_service.get_recommendations(
        {
            "access_tier": participant.access_tier,
            "disengagement_risk": participant.disengagement_risk,
            "barrier_index": participant.barrier_index,
            "language_match": participant.language_match,
            "province_name": _site_demo_province(participant.site_id),
            "preferred_language": _display_language(participant),
            "risk_score": score,
            "risk_band": band.value,
            "missed_visits_30d": activity["missed_visits_30d"],
            "days_since_last_contact": activity["days_since_last_contact"],
            "distance_km": participant.distance_km,
        }
    )
    recommendations = [InterventionRecommendation(**recommendation) for recommendation in recommendations_data]

    return ParticipantDetail(
        id=participant.id,
        site_id=participant.site_id,
        enrollment_date=participant.enrollment_date,
        age_band=participant.age_band,
        sex=participant.sex,
        language=_display_language(participant),
        distance_km=participant.distance_km,
        access_tier=participant.access_tier,
        barrier_index=participant.barrier_index,
        disengagement_risk=participant.disengagement_risk,
        study_arm=participant.study_arm,
        phq9_score=participant.phq9_score,
        retention_status=participant.retention_status,
        language_match=participant.language_match,
        visits=[
            VisitSchema(
                id=visit.id,
                scheduled_date=visit.scheduled_date,
                completed=visit.completed,
                completed_date=visit.completed_date,
                visit_type=_visit_type(visit.visit_type),
            )
            for visit in visits
        ],
        contact_events=[
            ContactEventSchema(
                id=contact.id,
                timestamp=contact.timestamp,
                outcome=_contact_outcome(contact.outcome),
                duration_seconds=contact.duration_seconds,
            )
            for contact in contacts
        ],
        latest_prediction=prediction_schema,
        recommendations=recommendations,
    )
