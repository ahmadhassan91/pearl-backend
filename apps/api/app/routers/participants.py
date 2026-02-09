"""Participants router."""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, desc, and_
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import require_coordinator_or_admin
from ..models import Participant, Visit, ContactEvent, Prediction, Explanation
from ..schemas import (
    ParticipantSummary, ParticipantDetail, PaginatedParticipants,
    PredictionSchema, ExplanationSchema, FeatureExplanation,
    VisitSchema, ContactEventSchema, RiskBand, InterventionRecommendation
)
from ..services.interventions import intervention_service


router = APIRouter()


@router.get("", response_model=PaginatedParticipants)
def list_participants(
    risk_band: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin)
):
    """Get paginated list of participants with risk scores."""
    now = datetime.utcnow()
    thirty_days_ago = now - timedelta(days=30)
    
    # Count total
    total = db.query(func.count(Participant.id)).scalar() or 0
    
    # Fetch participants with pagination
    offset = (page - 1) * page_size
    participants = db.query(Participant).offset(offset).limit(page_size).all()
    
    items = []
    for p in participants:
        # Get latest prediction
        latest_pred = db.query(Prediction).filter(
            Prediction.participant_id == p.id
        ).order_by(desc(Prediction.predicted_at)).first()
        
        # Get missed visits in last 30 days
        missed_30d = db.query(func.count(Visit.id)).filter(
            and_(Visit.participant_id == p.id, Visit.completed == False, Visit.scheduled_date >= thirty_days_ago)
        ).scalar() or 0
        
        # Get last completed visit
        last_visit = db.query(Visit.completed_date).filter(
            and_(Visit.participant_id == p.id, Visit.completed == True)
        ).order_by(desc(Visit.completed_date)).first()
        
        # Get days since last contact
        last_contact = db.query(ContactEvent.timestamp).filter(
            ContactEvent.participant_id == p.id
        ).order_by(desc(ContactEvent.timestamp)).first()
        
        days_since_contact = None
        if last_contact and last_contact[0]:
            days_since_contact = (now - last_contact[0]).days
        
        item = ParticipantSummary(
            id=p.id,
            site_id=p.site_id,
            enrollment_date=p.enrollment_date,
            age_band=p.age_band,
            sex=p.sex,
            language=p.language,
            distance_km=p.distance_km,
            access_tier=p.access_tier,
            barrier_index=p.barrier_index,
            disengagement_risk=p.disengagement_risk,
            study_arm=p.study_arm,
            phq9_score=p.phq9_score,
            retention_status=p.retention_status,
            language_match=p.language_match,
            risk_score=latest_pred.score_0_100 if latest_pred else 0,
            risk_band=RiskBand(latest_pred.risk_band.lower()) if latest_pred and latest_pred.risk_band else None,
            last_completed_visit=last_visit[0] if last_visit else None,
            missed_visits_30d=missed_30d,
            days_since_last_contact=days_since_contact
        )
        items.append(item)
    
    # Sort by risk score
    items.sort(key=lambda x: x.risk_score or 0, reverse=True)
    
    # Filter by risk band if specified
    if risk_band:
        items = [i for i in items if i.risk_band and i.risk_band.value == risk_band]
    
    return PaginatedParticipants(
        items=items, total=total, page=page, page_size=page_size,
        total_pages=(total + page_size - 1) // page_size
    )


@router.get("/{participant_id}", response_model=ParticipantDetail)
def get_participant(
    participant_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin)
):
    """Get detailed participant information."""
    participant = db.query(Participant).filter(Participant.id == participant_id).first()
    
    if not participant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Participant {participant_id} not found")
    
    # Get visits
    visits = db.query(Visit).filter(Visit.participant_id == participant_id).order_by(Visit.scheduled_date).all()
    
    # Get contacts
    contacts = db.query(ContactEvent).filter(ContactEvent.participant_id == participant_id).order_by(ContactEvent.timestamp).all()
    
    # Get latest prediction with explanation
    latest_pred = db.query(Prediction).filter(
        Prediction.participant_id == participant_id
    ).order_by(desc(Prediction.predicted_at)).first()
    
    prediction_schema = None
    if latest_pred:
        explanation = db.query(Explanation).filter(Explanation.prediction_id == latest_pred.id).first()
        explanation_schema = None
        if explanation:
            top_features = [
                FeatureExplanation(feature=f.get("feature", ""), value=f.get("value"), 
                                  contribution=f.get("contribution", 0), direction=f.get("direction", "increases"))
                for f in (explanation.top_features_json or [])
            ]
            explanation_schema = ExplanationSchema(top_features=top_features, narrative_text=explanation.narrative_text or "")
        
        prediction_schema = PredictionSchema(
            score_0_100=latest_pred.score_0_100, risk_band=RiskBand(latest_pred.risk_band.lower()),
            confidence_low=latest_pred.confidence_low, confidence_high=latest_pred.confidence_high,
            predicted_at=latest_pred.predicted_at, explanation=explanation_schema
        )
    
    # Get Intervention Recommendations
    recommendations_data = intervention_service.get_recommendations({
        "access_tier": participant.access_tier,
        "disengagement_risk": participant.disengagement_risk,
        "barrier_index": participant.barrier_index,
        "language_match": participant.language_match
    })
    
    recommendations = [
        InterventionRecommendation(**rec) for rec in recommendations_data
    ]
    
    return ParticipantDetail(
        id=participant.id, site_id=participant.site_id, enrollment_date=participant.enrollment_date,
        age_band=participant.age_band, sex=participant.sex, language=participant.language,
        distance_km=participant.distance_km,
        access_tier=participant.access_tier,
        barrier_index=participant.barrier_index,
        disengagement_risk=participant.disengagement_risk,
        study_arm=participant.study_arm,
        phq9_score=participant.phq9_score,
        retention_status=participant.retention_status,
        language_match=participant.language_match,
        visits=[VisitSchema(id=v.id, scheduled_date=v.scheduled_date, completed=v.completed,
                           completed_date=v.completed_date, visit_type=v.visit_type) for v in visits],
        contact_events=[ContactEventSchema(id=c.id, timestamp=c.timestamp, outcome=c.outcome,
                                          duration_seconds=c.duration_seconds) for c in contacts],
        latest_prediction=prediction_schema,
        recommendations=recommendations
    )
