"""Database Models for CITE Drop-Off Prediction."""

from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text, Index
from sqlalchemy.orm import relationship

from ..core.database import Base


class Site(Base):
    __tablename__ = "sites"
    
    id = Column(String(50), primary_key=True)
    site_name = Column(String(255), nullable=False)
    city = Column(String(100))
    state = Column(String(100))
    country = Column(String(100), default="USA")
    baseline_dropout_rate = Column(Float, default=0.15)
    capacity = Column(Integer, default=100)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    participants = relationship("Participant", back_populates="site")
    alerts = relationship("Alert", back_populates="site")


class Participant(Base):
    __tablename__ = "participants"
    
    id = Column(String(50), primary_key=True)
    site_id = Column(String(50), ForeignKey("sites.id"), nullable=False)
    enrollment_date = Column(DateTime, nullable=False)
    age_band = Column(String(20), nullable=False)
    sex = Column(String(10), nullable=False)
    language = Column(String(10), default="en")
    distance_km = Column(Float, default=10.0)
    
    # Equity Fields
    access_tier = Column(String(20), nullable=True) # has_phone, no_phone, shared_phone
    barrier_index = Column(Float, default=0.0)
    disengagement_risk = Column(Float, default=0.0)
    study_arm = Column(String(255), nullable=True)
    phq9_score = Column(Integer, nullable=True)
    retention_status = Column(String(20), default="Active")
    language_match = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    site = relationship("Site", back_populates="participants")
    visits = relationship("Visit", back_populates="participant")
    contact_events = relationship("ContactEvent", back_populates="participant")
    predictions = relationship("Prediction", back_populates="participant")
    alerts = relationship("Alert", back_populates="participant")


class Visit(Base):
    __tablename__ = "visits"
    
    id = Column(String(50), primary_key=True)
    participant_id = Column(String(50), ForeignKey("participants.id"), nullable=False)
    scheduled_date = Column(DateTime, nullable=False)
    completed = Column(Boolean, default=False)
    completed_date = Column(DateTime, nullable=True)
    visit_type = Column(String(20), default="follow_up")
    
    participant = relationship("Participant", back_populates="visits")


class ContactEvent(Base):
    __tablename__ = "contact_events"
    
    id = Column(String(50), primary_key=True)
    participant_id = Column(String(50), ForeignKey("participants.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    outcome = Column(String(20), nullable=False)
    duration_seconds = Column(Integer, default=0)
    
    participant = relationship("Participant", back_populates="contact_events")


class ModelVersion(Base):
    __tablename__ = "model_versions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    version = Column(String(50), nullable=False)
    model_type = Column(String(50), nullable=False)
    trained_at = Column(DateTime, default=datetime.utcnow)
    metrics_json = Column(JSON, nullable=True)
    artifact_path = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=False)
    
    predictions = relationship("Prediction", back_populates="model_version")


class Prediction(Base):
    __tablename__ = "predictions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    participant_id = Column(String(50), ForeignKey("participants.id"), nullable=False)
    model_version_id = Column(Integer, ForeignKey("model_versions.id"), nullable=False)
    score_0_100 = Column(Integer, nullable=False)
    risk_band = Column(String(10), nullable=False)
    confidence_low = Column(Float, nullable=True)
    confidence_high = Column(Float, nullable=True)
    predicted_at = Column(DateTime, default=datetime.utcnow)
    
    participant = relationship("Participant", back_populates="predictions")
    model_version = relationship("ModelVersion", back_populates="predictions")
    explanation = relationship("Explanation", back_populates="prediction", uselist=False)


class Explanation(Base):
    __tablename__ = "explanations"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    prediction_id = Column(Integer, ForeignKey("predictions.id"), nullable=False, unique=True)
    top_features_json = Column(JSON, nullable=False)
    narrative_text = Column(Text, nullable=True)
    
    prediction = relationship("Prediction", back_populates="explanation")


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(String(20), default="coordinator")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    actor_role = Column(String(50), nullable=False)
    actor_id = Column(Integer, nullable=True)
    action = Column(String(100), nullable=False)
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(String(100), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    meta_json = Column(JSON, nullable=True)


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (
        Index("ix_alerts_status_severity", "status", "severity"),
        Index("ix_alerts_participant_status", "participant_id", "status"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    participant_id = Column(String(50), ForeignKey("participants.id"), nullable=True)
    site_id = Column(String(50), ForeignKey("sites.id"), nullable=True)
    alert_type = Column(String(50), nullable=False)
    severity = Column(String(20), nullable=False, default="medium")
    status = Column(String(20), nullable=False, default="active")
    title = Column(String(255), nullable=False)
    summary = Column(Text, nullable=False)
    signal_source = Column(String(100), nullable=True)
    province = Column(String(100), nullable=True)
    recommended_owner = Column(String(100), nullable=True)
    recommended_channel = Column(String(100), nullable=True)
    next_step = Column(Text, nullable=True)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    due_at = Column(DateTime, nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)

    participant = relationship("Participant", back_populates="alerts")
    site = relationship("Site", back_populates="alerts")
