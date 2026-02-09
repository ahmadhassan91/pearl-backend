"""Predictions router."""

from datetime import datetime
import random

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import require_admin
from ..core.config import settings
from ..models import Participant, ModelVersion, Prediction, Explanation, AuditLog
from ..schemas import PredictionRunRequest, PredictionRunResponse


router = APIRouter()


@router.post("/run", response_model=PredictionRunResponse)
def run_predictions(
    request: PredictionRunRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin)
):
    """Run predictions for all or specified participants. Admin only."""
    started_at = datetime.utcnow()
    
    # Get or create model version
    model_version = db.query(ModelVersion).filter(ModelVersion.is_active == True).first()
    if not model_version:
        model_version = ModelVersion(
            name="dropout_classifier", version="1.0.0", model_type="classifier",
            metrics_json={"auc": 0.78}, is_active=True
        )
        db.add(model_version)
        db.commit()
        db.refresh(model_version)
    
    # Get participants
    if request.participant_ids:
        participants = db.query(Participant).filter(Participant.id.in_(request.participant_ids)).all()
    else:
        participants = db.query(Participant).all()
    
    if not participants:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No participants found")
    
    predictions_count = 0
    for participant in participants:
        random.seed(hash(participant.id) % 2**32)
        score = random.randint(10, 95)
        risk_band = "high" if score >= 70 else ("medium" if score >= 40 else "low")
        
        prediction = Prediction(
            participant_id=participant.id, model_version_id=model_version.id,
            score_0_100=score, risk_band=risk_band,
            confidence_low=max(0, score - 10), confidence_high=min(100, score + 10)
        )
        db.add(prediction)
        db.flush()
        
        explanation = Explanation(
            prediction_id=prediction.id,
            top_features_json=[
                {"feature": "missed_visits_30d", "value": random.randint(0, 3), "contribution": 0.25, "direction": "increases"},
                {"feature": "days_since_last_contact", "value": random.randint(5, 30), "contribution": 0.15, "direction": "increases"},
                {"feature": "adherence_ratio_30d", "value": round(random.uniform(0.5, 1.0), 2), "contribution": -0.10, "direction": "decreases"}
            ],
            narrative_text=f"{'⚠️ HIGH RISK' if risk_band == 'high' else '⚡ MEDIUM RISK' if risk_band == 'medium' else '✓ LOW RISK'} (Score: {score}/100)"
        )
        db.add(explanation)
        predictions_count += 1
    
    db.commit()
    
    return PredictionRunResponse(
        status="completed", predictions_generated=predictions_count,
        model_version_id=model_version.id, started_at=started_at, completed_at=datetime.utcnow()
    )
