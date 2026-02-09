"""Initial schema

Revision ID: 001_initial
Revises: 
Create Date: 2024-01-14

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Sites table
    op.create_table(
        'sites',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('site_name', sa.String(255), nullable=False),
        sa.Column('city', sa.String(100)),
        sa.Column('state', sa.String(100)),
        sa.Column('country', sa.String(100), default='USA'),
        sa.Column('baseline_dropout_rate', sa.Float, default=0.15),
        sa.Column('capacity', sa.Integer, default=100),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
    )
    
    # Participants table
    op.create_table(
        'participants',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('site_id', sa.String(50), sa.ForeignKey('sites.id'), nullable=False),
        sa.Column('enrollment_date', sa.DateTime, nullable=False),
        sa.Column('age_band', sa.String(20), nullable=False),
        sa.Column('sex', sa.String(1), nullable=False),
        sa.Column('language', sa.String(10), default='en'),
        sa.Column('distance_km', sa.Float, default=10.0),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
    )
    op.create_index('ix_participants_site_id', 'participants', ['site_id'])
    op.create_index('ix_participants_enrollment_date', 'participants', ['enrollment_date'])
    
    # Visits table
    op.create_table(
        'visits',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('participant_id', sa.String(50), sa.ForeignKey('participants.id'), nullable=False),
        sa.Column('scheduled_date', sa.DateTime, nullable=False),
        sa.Column('completed', sa.Boolean, default=False),
        sa.Column('completed_date', sa.DateTime, nullable=True),
        sa.Column('visit_type', sa.String(20), default='follow_up'),
    )
    op.create_index('ix_visits_participant_id', 'visits', ['participant_id'])
    op.create_index('ix_visits_scheduled_date', 'visits', ['scheduled_date'])
    
    # Contact events table
    op.create_table(
        'contact_events',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('participant_id', sa.String(50), sa.ForeignKey('participants.id'), nullable=False),
        sa.Column('timestamp', sa.DateTime, nullable=False),
        sa.Column('outcome', sa.String(20), nullable=False),
        sa.Column('duration_seconds', sa.Integer, default=0),
    )
    op.create_index('ix_contact_events_participant_id', 'contact_events', ['participant_id'])
    op.create_index('ix_contact_events_timestamp', 'contact_events', ['timestamp'])
    
    # Labels table
    op.create_table(
        'labels',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('participant_id', sa.String(50), sa.ForeignKey('participants.id'), nullable=False),
        sa.Column('dropout_date', sa.DateTime, nullable=True),
        sa.Column('dropout_flag', sa.Boolean, default=False),
        sa.Column('dropout_within_30d_flag', sa.Boolean, default=False),
        sa.Column('label_generated_at', sa.DateTime, default=sa.func.now()),
        sa.Column('time_slice_date', sa.DateTime, nullable=True),
    )
    op.create_index('ix_labels_participant_id', 'labels', ['participant_id'])
    op.create_index('ix_labels_time_slice_date', 'labels', ['time_slice_date'])
    
    # Model versions table
    op.create_table(
        'model_versions',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('version', sa.String(50), nullable=False),
        sa.Column('model_type', sa.String(50), nullable=False),
        sa.Column('trained_at', sa.DateTime, default=sa.func.now()),
        sa.Column('metrics_json', sa.JSON, nullable=True),
        sa.Column('artifact_path', sa.String(500), nullable=True),
        sa.Column('is_active', sa.Boolean, default=False),
    )
    op.create_index('ix_model_versions_is_active', 'model_versions', ['is_active'])
    
    # Predictions table
    op.create_table(
        'predictions',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('participant_id', sa.String(50), sa.ForeignKey('participants.id'), nullable=False),
        sa.Column('model_version_id', sa.Integer, sa.ForeignKey('model_versions.id'), nullable=False),
        sa.Column('score_0_100', sa.Integer, nullable=False),
        sa.Column('risk_band', sa.String(10), nullable=False),
        sa.Column('confidence_low', sa.Float, nullable=True),
        sa.Column('confidence_high', sa.Float, nullable=True),
        sa.Column('predicted_at', sa.DateTime, default=sa.func.now()),
    )
    op.create_index('ix_predictions_participant_id', 'predictions', ['participant_id'])
    op.create_index('ix_predictions_risk_band', 'predictions', ['risk_band'])
    op.create_index('ix_predictions_predicted_at', 'predictions', ['predicted_at'])
    
    # Explanations table
    op.create_table(
        'explanations',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('prediction_id', sa.Integer, sa.ForeignKey('predictions.id'), nullable=False, unique=True),
        sa.Column('top_features_json', sa.JSON, nullable=False),
        sa.Column('narrative_text', sa.Text, nullable=True),
    )
    
    # Users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('email', sa.String(255), unique=True, nullable=False),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255), nullable=True),
        sa.Column('role', sa.String(20), default='coordinator'),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('created_at', sa.DateTime, default=sa.func.now()),
        sa.Column('last_login', sa.DateTime, nullable=True),
    )
    op.create_index('ix_users_email', 'users', ['email'])
    
    # Audit logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('actor_role', sa.String(50), nullable=False),
        sa.Column('actor_id', sa.Integer, sa.ForeignKey('users.id'), nullable=True),
        sa.Column('action', sa.String(100), nullable=False),
        sa.Column('entity_type', sa.String(100), nullable=False),
        sa.Column('entity_id', sa.String(100), nullable=True),
        sa.Column('timestamp', sa.DateTime, default=sa.func.now()),
        sa.Column('meta_json', sa.JSON, nullable=True),
    )
    op.create_index('ix_audit_logs_timestamp', 'audit_logs', ['timestamp'])
    op.create_index('ix_audit_logs_action', 'audit_logs', ['action'])


def downgrade() -> None:
    op.drop_table('audit_logs')
    op.drop_table('users')
    op.drop_table('explanations')
    op.drop_table('predictions')
    op.drop_table('model_versions')
    op.drop_table('labels')
    op.drop_table('contact_events')
    op.drop_table('visits')
    op.drop_table('participants')
    op.drop_table('sites')
