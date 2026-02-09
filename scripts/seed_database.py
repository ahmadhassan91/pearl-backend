#!/usr/bin/env python3
"""
Seed Database Script
====================
Loads processed CSV data into PostgreSQL database.
"""

import os
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from apps.api.app.models import Site, Participant, Visit, ContactEvent, ModelVersion
from apps.api.app.core.database import Base


def get_database_url():
    return os.getenv(
        "DATABASE_URL",
        "postgresql://cite:cite_secret_2024@localhost:5432/cite_dropoff"
    )


def load_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        print(f"Warning: {path} not found")
        return pd.DataFrame()
    return pd.read_csv(path)


def seed_sites(session, data_dir: Path):
    df = load_csv(data_dir / "sites.csv")
    if df.empty:
        print("No sites data found")
        return
    
    count = 0
    for _, row in df.iterrows():
        existing = session.query(Site).filter_by(id=row["site_id"]).first()
        if not existing:
            site = Site(
                id=row["site_id"],
                site_name=row.get("site_name", f"Site {row['site_id']}"),
                city=row.get("city", "Boston"),
                state=row.get("state", "MA"),
                country=row.get("country", "USA"),
                baseline_dropout_rate=row.get("baseline_dropout_rate", 0.15),
                capacity=row.get("capacity", 100),
            )
            session.add(site)
            count += 1
    
    session.commit()
    print(f"Seeded {count} sites")


def seed_participants(session, data_dir: Path):
    df = load_csv(data_dir / "participants.csv")
    if df.empty:
        print("No participants data found")
        return
    
    count = 0
    for _, row in df.iterrows():
        existing = session.query(Participant).filter_by(id=row["id"]).first()
        if not existing:
            participant = Participant(
                id=row["id"],
                site_id=row["site_id"],
                enrollment_date=pd.to_datetime(row["enrollment_date"]),
                age_band=row["age_band"],
                sex=row["sex"],
                language=row.get("language", "en"),
                distance_km=row.get("distance_km", 10.0),
            )
            session.add(participant)
            count += 1
    
    session.commit()
    print(f"Seeded {count} participants")


def seed_visits(session, data_dir: Path):
    df = load_csv(data_dir / "visits.csv")
    if df.empty:
        print("No visits data found")
        return
    
    count = 0
    for _, row in df.iterrows():
        existing = session.query(Visit).filter_by(id=row["id"]).first()
        if not existing:
            visit = Visit(
                id=row["id"],
                participant_id=row["participant_id"],
                scheduled_date=pd.to_datetime(row["scheduled_date"]),
                completed=row.get("completed", False),
                completed_date=pd.to_datetime(row["completed_date"]) if pd.notna(row.get("completed_date")) else None,
                visit_type=row.get("visit_type", "follow_up"),
            )
            session.add(visit)
            count += 1
    
    session.commit()
    print(f"Seeded {count} visits")


def seed_contacts(session, data_dir: Path):
    df = load_csv(data_dir / "contact_events.csv")
    if df.empty:
        print("No contact events data found")
        return
    
    count = 0
    for _, row in df.iterrows():
        existing = session.query(ContactEvent).filter_by(id=row["id"]).first()
        if not existing:
            contact = ContactEvent(
                id=row["id"],
                participant_id=row["participant_id"],
                timestamp=pd.to_datetime(row["timestamp"]),
                outcome=row["outcome"],
                duration_seconds=row.get("duration_seconds", 0),
            )
            session.add(contact)
            count += 1
    
    session.commit()
    print(f"Seeded {count} contact events")


def seed_model_version(session):
    """Create a default model version for testing."""
    existing = session.query(ModelVersion).filter_by(name="dropout_classifier").first()
    if not existing:
        model = ModelVersion(
            name="dropout_classifier",
            version="1.0.0",
            model_type="classifier",
            trained_at=datetime.now(),
            metrics_json={
                "auc": 0.78,
                "precision_at_10": 0.65,
                "recall_at_10": 0.45,
            },
            artifact_path="data/processed/models/initial",
            is_active=True,
        )
        session.add(model)
        session.commit()
        print("Seeded default model version")


def main():
    print("=" * 60)
    print("  CITE Drop-Off - Database Seeding")
    print("=" * 60)
    
    database_url = get_database_url()
    print(f"Database: {database_url.split('@')[1] if '@' in database_url else database_url}")
    
    engine = create_engine(database_url)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Create tables if not exist
    Base.metadata.create_all(engine)
    
    data_dir = Path(__file__).parent.parent / "data" / "processed"
    print(f"Data directory: {data_dir}")
    
    try:
        seed_sites(session, data_dir)
        seed_participants(session, data_dir)
        seed_visits(session, data_dir)
        seed_contacts(session, data_dir)
        seed_model_version(session)
        
        print("\n" + "=" * 60)
        print("  Seeding complete!")
        print("=" * 60)
        
    except Exception as e:
        print(f"Error: {e}")
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
