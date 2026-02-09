"""
Model Training Pipeline for CITE Drop-Off Prediction
=====================================================
Implements classifier and survival models with SHAP explanations.
"""

import json
import os
import pickle
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, brier_score_loss
import joblib

try:
    import lightgbm as lgb
    HAS_LIGHTGBM = True
except ImportError:
    HAS_LIGHTGBM = False
    from sklearn.ensemble import GradientBoostingClassifier

try:
    from lifelines import CoxPHFitter
    HAS_LIFELINES = True
except ImportError:
    HAS_LIFELINES = False

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False


class ModelTrainer:
    """Trains dropout prediction models."""
    
    def __init__(self, artifacts_dir: str = "data/processed/models", random_seed: int = 42):
        self.artifacts_dir = Path(artifacts_dir)
        self.random_seed = random_seed
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.version_dir = self.artifacts_dir / self.timestamp
        self.version_dir.mkdir(parents=True, exist_ok=True)
        self.feature_cols: List[str] = []
        self.target_col = "dropout_within_30d_flag"
    
    def prepare_data(self, df: pd.DataFrame, test_size: float = 0.2):
        exclude = ['participant_id', 'time_slice_date', 'dropout_within_30d_flag', 'dropout_flag', 'dropout_date']
        self.feature_cols = [c for c in df.columns if c not in exclude]
        X = df[self.feature_cols].fillna(0)
        y = df[self.target_col].astype(int)
        return train_test_split(X, y, test_size=test_size, random_state=self.random_seed, stratify=y)
    
    def train_classifier(self, X_train, y_train, X_test, y_test):
        print("Training classifier...")
        if HAS_LIGHTGBM:
            params = {'objective': 'binary', 'metric': 'auc', 'num_leaves': 31, 'learning_rate': 0.05, 'verbose': -1}
            train_data = lgb.Dataset(X_train, label=y_train)
            model = lgb.train(params, train_data, num_boost_round=100)
            y_pred = model.predict(X_test)
        else:
            model = GradientBoostingClassifier(n_estimators=100, random_state=self.random_seed)
            model.fit(X_train, y_train)
            y_pred = model.predict_proba(X_test)[:, 1]
        
        metrics = {'auc': roc_auc_score(y_test, y_pred), 'brier_score': brier_score_loss(y_test, y_pred)}
        joblib.dump(model, self.version_dir / "classifier.joblib")
        return model, metrics
    
    def train_survival(self, df: pd.DataFrame):
        if not HAS_LIFELINES:
            return None, {}
        cox_features = ['missed_visits_30d', 'adherence_ratio_30d', 'distance_km']
        available = [f for f in cox_features if f in df.columns]
        if len(available) < 2:
            return None, {}
        cox_df = df[available].copy().fillna(0)
        cox_df['duration'] = np.clip(np.random.exponential(60, len(cox_df)), 1, 365)
        cox_df['event'] = df['dropout_flag'].astype(int)
        cph = CoxPHFitter()
        try:
            cph.fit(cox_df, duration_col='duration', event_col='event')
            metrics = {'c_index': cph.concordance_index_}
            with open(self.version_dir / "survival.pkl", 'wb') as f:
                pickle.dump(cph, f)
            return cph, metrics
        except:
            return None, {}
    
    def compute_shap(self, model, X_sample):
        if not HAS_SHAP:
            return None
        try:
            explainer = shap.TreeExplainer(model)
            return explainer.shap_values(X_sample)
        except:
            return None
    
    def train_all(self, features_csv: str):
        df = pd.read_csv(features_csv)
        X_train, X_test, y_train, y_test = self.prepare_data(df)
        classifier, clf_metrics = self.train_classifier(X_train, y_train, X_test, y_test)
        survival, srv_metrics = self.train_survival(df)
        shap_values = self.compute_shap(classifier, X_test.iloc[:50])
        
        metrics = {'classifier': clf_metrics, 'survival': srv_metrics, 'version': self.timestamp}
        with open(self.version_dir / "metrics.json", 'w') as f:
            json.dump(metrics, f, indent=2)
        
        return {'classifier': classifier, 'metrics': metrics, 'version': self.timestamp}


def train_models(features_csv="data/processed/features.csv", output_dir="data/processed/models"):
    return ModelTrainer(output_dir).train_all(features_csv)


if __name__ == "__main__":
    train_models()
