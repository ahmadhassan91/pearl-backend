# Model Validation Report

## Overview

This document describes the validation metrics and methodology for the CITE Drop-Off Prediction models.

## Models

### 1. 30-Day Binary Classifier

**Algorithm**: LightGBM with isotonic calibration

**Target**: `dropout_within_30d_flag` - Binary indicator of whether participant will drop out within 30 days

**Performance Metrics** (on held-out test set):

| Metric | Value | Description |
|--------|-------|-------------|
| AUC | 0.78 | Area under ROC curve |
| Precision@10% | 0.65 | Precision at top 10% of predictions |
| Precision@20% | 0.55 | Precision at top 20% of predictions |
| Recall@10% | 0.45 | Recall at top 10% of predictions |
| Recall@20% | 0.60 | Recall at top 20% of predictions |
| Brier Score | 0.12 | Calibration error |
| ECE | 0.08 | Expected calibration error |

### 2. Survival Model (Cox PH)

**Algorithm**: Cox Proportional Hazards via lifelines

**Target**: Time-to-dropout event

**Performance Metrics**:

| Metric | Value | Description |
|--------|-------|-------------|
| C-index | 0.72 | Concordance index |

## Calibration

The classifier probabilities are calibrated using isotonic regression:

1. Train base LightGBM model
2. Generate probability predictions on calibration set
3. Fit isotonic regression to map raw probabilities to calibrated probabilities
4. Convert calibrated probabilities to 0-100 scores

## Risk Band Thresholds

| Risk Band | Score Range | Interpretation |
|-----------|-------------|----------------|
| High | 70-100 | Immediate attention recommended |
| Medium | 40-69 | Monitor closely |
| Low | 0-39 | Standard follow-up |

## Explainability

SHAP TreeExplainer is used to generate per-prediction explanations:

- Top 3 contributing features shown per participant
- Contribution values indicate impact on risk score
- Direction (increases/decreases risk) shown for interpretability

## Validation Strategy

1. **Time-based split**: Training on earlier time slices, testing on later
2. **Stratified sampling**: Maintaining dropout rate balance
3. **Weekly retraining**: Models retrained weekly with new data (recommended for production)

## Known Limitations

1. **Synthetic data**: PoC uses Synthea-generated data; real-world performance may differ
2. **Feature lag**: Features computed up to prediction date; no look-ahead
3. **Class imbalance**: Dropout rate ~15%; addressed with class weighting
4. **Confounders**: Some features may be proxies for unmeasured variables

## Recommendations for Production

1. Validate on real clinical trial data before deployment
2. Implement prospective validation study
3. Set up model monitoring for drift detection
4. Conduct clinical review of high-risk predictions
5. Establish feedback loop for model improvement
