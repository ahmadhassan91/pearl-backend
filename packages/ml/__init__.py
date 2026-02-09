"""ML Package for CITE Drop-Off Prediction."""

from .labeling import generate_labels, DropoutLabeler
from .features import compute_features, FeatureEngineer
from .train import train_models, ModelTrainer
from .fairness import compute_fairness_metrics, FairnessAnalyzer

__all__ = [
    "generate_labels",
    "DropoutLabeler",
    "compute_features", 
    "FeatureEngineer",
    "train_models",
    "ModelTrainer",
    "compute_fairness_metrics",
    "FairnessAnalyzer"
]
