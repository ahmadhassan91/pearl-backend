# Data Contract

## Core Tables

### sites
| Column | Type | Description |
|--------|------|-------------|
| id | VARCHAR(50) | Primary key, e.g., "SITE-001" |
| site_name | VARCHAR(255) | Human-readable site name |
| city | VARCHAR(100) | City location |
| state | VARCHAR(100) | State/Province |
| country | VARCHAR(100) | Country (default: USA) |
| baseline_dropout_rate | FLOAT | Historical dropout rate (0.0-1.0) |
| capacity | INTEGER | Maximum participant capacity |
| created_at | TIMESTAMP | Record creation time |

### participants
| Column | Type | Description |
|--------|------|-------------|
| id | VARCHAR(50) | Primary key (hashed from source ID) |
| site_id | VARCHAR(50) | FK to sites |
| enrollment_date | TIMESTAMP | Date of enrollment |
| age_band | VARCHAR(20) | Age range (18-29, 30-44, 45-59, 60-74, 75+) |
| sex | CHAR(1) | M or F |
| language | VARCHAR(10) | Primary language (en, es, zh, pt, vi) |
| distance_km | FLOAT | Distance to site in kilometers |
| created_at | TIMESTAMP | Record creation time |

### visits
| Column | Type | Description |
|--------|------|-------------|
| id | VARCHAR(50) | Primary key |
| participant_id | VARCHAR(50) | FK to participants |
| scheduled_date | TIMESTAMP | Scheduled visit date |
| completed | BOOLEAN | Whether visit was completed |
| completed_date | TIMESTAMP | Actual completion date (nullable) |
| visit_type | ENUM | baseline, follow_up, treatment, assessment, final |

### contact_events
| Column | Type | Description |
|--------|------|-------------|
| id | VARCHAR(50) | Primary key |
| participant_id | VARCHAR(50) | FK to participants |
| timestamp | TIMESTAMP | When contact was attempted |
| outcome | ENUM | no_answer, voicemail, answered |
| duration_seconds | INTEGER | Call duration |

### labels
| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| participant_id | VARCHAR(50) | FK to participants |
| dropout_date | TIMESTAMP | Date of dropout (nullable) |
| dropout_flag | BOOLEAN | Whether participant dropped out |
| dropout_within_30d_flag | BOOLEAN | Whether dropout within 30 days of time slice |
| label_generated_at | TIMESTAMP | When label was computed |
| time_slice_date | TIMESTAMP | Prediction reference date |

## Prediction Tables

### model_versions
| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| name | VARCHAR(100) | Model name |
| version | VARCHAR(50) | Version string |
| model_type | VARCHAR(50) | classifier or survival |
| trained_at | TIMESTAMP | Training timestamp |
| metrics_json | JSON | Performance metrics |
| artifact_path | VARCHAR(500) | Path to saved model |
| is_active | BOOLEAN | Whether this is the active version |

### predictions
| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| participant_id | VARCHAR(50) | FK to participants |
| model_version_id | INTEGER | FK to model_versions |
| score_0_100 | INTEGER | Risk score (0-100) |
| risk_band | ENUM | low, medium, high |
| confidence_low | FLOAT | Lower confidence bound |
| confidence_high | FLOAT | Upper confidence bound |
| predicted_at | TIMESTAMP | Prediction timestamp |

### explanations
| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| prediction_id | INTEGER | FK to predictions (unique) |
| top_features_json | JSON | Array of {feature, value, contribution, direction} |
| narrative_text | TEXT | Human-readable explanation |

## Data Quality Rules

1. **No nulls** in primary keys
2. **Valid enums** for categorical fields
3. **Date consistency**: completed_date >= scheduled_date when both present
4. **Risk band mapping**: score >= 70 → high, >= 40 → medium, < 40 → low
5. **Reproducible IDs**: Participant IDs derived from SHA256 hash of source ID
