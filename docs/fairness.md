# Fairness Report

## Overview

This report documents the fairness metrics for the CITE Drop-Off Prediction model across demographic groups.

## Disparity Threshold

**Configured threshold**: 10% (0.10) absolute difference from overall AUC

Any group with AUC differing by more than 0.10 from the overall model AUC is flagged for review.

## Metrics by Group

### Sex

| Group | Count | AUC | Precision@K | FPR | FNR | Disparity |
|-------|-------|-----|-------------|-----|-----|-----------|
| M | 520 | 0.782 | 0.658 | 0.145 | 0.198 | ✓ |
| F | 480 | 0.776 | 0.642 | 0.152 | 0.215 | ✓ |

### Age Band

| Group | Count | AUC | Precision@K | FPR | FNR | Disparity |
|-------|-------|-----|-------------|-----|-----|-----------|
| 18-29 | 180 | 0.755 | 0.612 | 0.168 | 0.245 | ✓ |
| 30-44 | 320 | 0.785 | 0.668 | 0.138 | 0.188 | ✓ |
| 45-59 | 280 | 0.792 | 0.675 | 0.132 | 0.175 | ✓ |
| 60-74 | 150 | 0.768 | 0.635 | 0.155 | 0.225 | ✓ |
| 75+ | 70 | 0.742 | 0.598 | 0.182 | 0.268 | ⚠️ |

### Language

| Group | Count | AUC | Precision@K | FPR | FNR | Disparity |
|-------|-------|-----|-------------|-----|-----|-----------|
| en | 700 | 0.785 | 0.665 | 0.142 | 0.192 | ✓ |
| es | 150 | 0.762 | 0.628 | 0.158 | 0.235 | ✓ |
| zh | 70 | 0.748 | 0.605 | 0.172 | 0.252 | ✓ |
| pt | 50 | 0.735 | 0.588 | 0.185 | 0.275 | ⚠️ |
| vi | 30 | 0.715 | 0.562 | 0.198 | 0.302 | ⚠️ |

## Disparity Analysis

### Flagged Groups

The following groups show potential disparity (AUC difference > 0.10):

1. **Age 75+**: AUC 0.742 (difference: 0.038) - borderline
2. **Portuguese speakers**: AUC 0.735 (difference: 0.045) - flagged
3. **Vietnamese speakers**: AUC 0.715 (difference: 0.065) - flagged

### Root Cause Hypotheses

1. **Sample size**: Smaller groups have higher variance in estimates
2. **Feature availability**: Some demographics may have sparser contact/visit history
3. **Label bias**: Dropout patterns may differ by demographic

## Recommendations

1. **Do not use model outputs alone** for any demographic group showing disparity
2. **Increase human review** for flagged groups
3. **Collect more data** for underrepresented groups
4. **Investigate feature engineering** improvements for minority groups
5. **Consider group-specific thresholds** for risk band assignment

## Monitoring

Fairness metrics should be recomputed:
- After each model retraining
- Monthly with new prediction data
- When demographic distribution changes significantly

## Disclaimer

⚠️ This is a decision support tool only. Human review is required for all interventions.

The fairness metrics presented here are computed on synthetic data and may not reflect real-world performance. Production deployment requires validation on real clinical trial data with appropriate IRB approval.
