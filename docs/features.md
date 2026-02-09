# Feature Definitions

## Visit Adherence Features

| Feature | Description | Type | Missingness Handling |
|---------|-------------|------|----------------------|
| `missed_visits_7d` | Number of missed visits in the last 7 days | int | Fill with 0 (no visits = no misses) |
| `missed_visits_14d` | Number of missed visits in the last 14 days | int | Fill with 0 |
| `missed_visits_30d` | Number of missed visits in the last 30 days | int | Fill with 0 |
| `adherence_ratio_30d` | Ratio of completed to scheduled visits in last 30 days | float | Fill with 1.0 (if no scheduled visits, assume adherent) |
| `days_since_last_completed_visit` | Days since participant's last completed visit | int | Fill with 999 (never completed = very high) |

## Engagement Features

| Feature | Description | Type | Missingness Handling |
|---------|-------------|------|----------------------|
| `calls_7d` | Number of contact attempts in last 7 days | int | Fill with 0 |
| `calls_14d` | Number of contact attempts in last 14 days | int | Fill with 0 |
| `calls_30d` | Number of contact attempts in last 30 days | int | Fill with 0 |
| `answered_ratio_30d` | Ratio of answered calls to total calls in last 30 days | float | Fill with 0.5 (neutral assumption if no calls) |
| `days_since_last_contact` | Days since last contact attempt | int | Fill with 999 (no contacts = very high) |

## Structural Features

| Feature | Description | Type | Missingness Handling |
|---------|-------------|------|----------------------|
| `distance_km` | Distance from participant to site in kilometers | float | Fill with median distance |
| `site_baseline_dropout_rate` | Historical dropout rate at the participant's site | float | Fill with global mean dropout rate |

## Demographic Features (One-Hot Encoded)

| Feature | Description | Type | Missingness Handling |
|---------|-------------|------|----------------------|
| `age_band_18-29` | One-hot: Age band 18-29 | int | Fill with 0 |
| `age_band_30-44` | One-hot: Age band 30-44 | int | Fill with 0 |
| `age_band_45-59` | One-hot: Age band 45-59 | int | Fill with 0 |
| `age_band_60-74` | One-hot: Age band 60-74 | int | Fill with 0 |
| `age_band_75+` | One-hot: Age band 75+ | int | Fill with 0 |
| `sex_M` | One-hot: Sex male | int | Fill with 0 |
| `sex_F` | One-hot: Sex female | int | Fill with 0 |
| `language_en` | One-hot: Language English | int | Fill with 0 |
| `language_es` | One-hot: Language Spanish | int | Fill with 0 |
| `language_zh` | One-hot: Language Chinese | int | Fill with 0 |
| `language_pt` | One-hot: Language Portuguese | int | Fill with 0 |
| `language_vi` | One-hot: Language Vietnamese | int | Fill with 0 |

## Feature Importance (Typical)

Based on model training, typical feature importance order:

1. `missed_visits_30d` - Most predictive
2. `days_since_last_completed_visit`
3. `adherence_ratio_30d`
4. `answered_ratio_30d`
5. `distance_km`
6. `site_baseline_dropout_rate`
7. Demographic features (lower individual importance but important for fairness)
