"""Model versions router."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import require_coordinator_or_admin
from ..models import ModelVersion
from ..schemas import ModelVersionSchema, ModelVersionList, ModelMetrics


router = APIRouter()


@router.get("", response_model=ModelVersionList)
def list_model_versions(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin)
):
    """List all registered model versions."""
    models = db.query(ModelVersion).order_by(ModelVersion.trained_at.desc()).all()
    
    items = []
    for m in models:
        metrics = None
        if m.metrics_json:
            metrics = ModelMetrics(
                auc=m.metrics_json.get("auc"),
                c_index=m.metrics_json.get("c_index"),
                precision_at_10=m.metrics_json.get("precision_at_10"),
            )
        items.append(ModelVersionSchema(
            id=m.id, name=m.name, version=m.version, model_type=m.model_type,
            trained_at=m.trained_at, metrics=metrics, artifact_path=m.artifact_path, is_active=m.is_active
        ))
    
    return ModelVersionList(items=items, total=len(items))


@router.get("/{model_id}", response_model=ModelVersionSchema)
def get_model_version(
    model_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin)
):
    """Get details for a specific model version."""
    model = db.query(ModelVersion).filter(ModelVersion.id == model_id).first()
    
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Model version {model_id} not found")
    
    metrics = None
    if model.metrics_json:
        metrics = ModelMetrics(auc=model.metrics_json.get("auc"), c_index=model.metrics_json.get("c_index"))
    
    return ModelVersionSchema(
        id=model.id, name=model.name, version=model.version, model_type=model.model_type,
        trained_at=model.trained_at, metrics=metrics, artifact_path=model.artifact_path, is_active=model.is_active
    )
