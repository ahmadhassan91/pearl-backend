"""
Prediction Pipeline for CITE Drop-Off
======================================
Generates predictions for all participants using trained models.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
import joblib


def load_latest_model(models_dir: str = "data/processed/models"):
    """Load the most recent trained model."""
    models_path = Path(models_dir)
    versions = sorted([d for d in models_path.iterdir() if d.is_dir()], reverse=True)
    if not versions:
        raise FileNotFoundError("No trained models found")
    
    latest = versions[0]
    model_path = latest / "classifier.joblib"
    if not model_path.exists():
        raise FileNotFoundError(f"No classifier found in {latest}")
    
    return joblib.load(model_path), latest.name


def score_to_risk_band(score: int) -> str:
    """Convert 0-100 score to risk band."""
    if score >= 70:
        return "high"
    elif score >= 40:
        return "medium"
    return "low"


def generate_narrative(score: int, top_features: List[Dict]) -> str:
    """Generate human-readable explanation."""
    if score >= 70:
        prefix = "⚠️ HIGH RISK"
    elif score >= 40:
        prefix = "⚡ MEDIUM RISK"
    else:
        prefix = "✓ LOW RISK"
    
    reasons = []
    for f in top_features[:3]:
        direction = "due to" if f['contribution'] > 0 else "despite"
        reasons.append(f"{direction} {f['feature']}")
    
    return f"{prefix} (Score: {score}/100). Key factors: {', '.join(reasons)}."


def predict_all(
    features_csv: str = "data/processed/features.csv",
    models_dir: str = "data/processed/models",
    output_csv: str = "data/processed/predictions.csv"
) -> pd.DataFrame:
    """Generate predictions for all participants."""
    print("Loading model...")
    model, version = load_latest_model(models_dir)
    
    print(f"Loading features from {features_csv}...")
    df = pd.read_csv(features_csv)
    
    # Get feature columns
    exclude = ['participant_id', 'time_slice_date', 'dropout_within_30d_flag', 'dropout_flag', 'dropout_date']
    feature_cols = [c for c in df.columns if c not in exclude]
    
    X = df[feature_cols].fillna(0)
    
    print("Generating predictions...")
    try:
        proba = model.predict(X)
    except:
        proba = model.predict_proba(X)[:, 1]
    
    # Convert to 0-100 score
    scores = np.clip(np.round(proba * 100), 0, 100).astype(int)
    
    # Build predictions DataFrame
    predictions = pd.DataFrame({
        'participant_id': df['participant_id'],
        'time_slice_date': df.get('time_slice_date', datetime.now().isoformat()),
        'score_0_100': scores,
        'risk_band': [score_to_risk_band(s) for s in scores],
        'confidence_low': np.clip(scores - 10, 0, 100),
        'confidence_high': np.clip(scores + 10, 0, 100),
        'model_version': version,
        'predicted_at': datetime.now().isoformat()
    })
    
    predictions.to_csv(output_csv, index=False)
    print(f"Saved {len(predictions)} predictions to {output_csv}")
    
    # Summary
    print(f"\nPrediction Summary:")
    print(f"  High risk: {(predictions['risk_band'] == 'high').sum()}")
    print(f"  Medium risk: {(predictions['risk_band'] == 'medium').sum()}")
    print(f"  Low risk: {(predictions['risk_band'] == 'low').sum()}")
    
    return predictions


if __name__ == "__main__":
    predict_all()
