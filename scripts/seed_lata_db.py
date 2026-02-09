import json
import sys
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add api path to sys.path to import models
sys.path.append(os.path.join(os.path.dirname(__file__), '../apps/api'))

from app.core.database import Base
from app.core.config import settings
from app.models.database import Participant, Site, Visit, ContactEvent, Prediction, Explanation

def seed_db():
    # Use settings from config to ensure consistency with API
    # Force replacement of postgres:// to postgresql:// for SQLAlchemy 1.4+
    db_url = str(settings.DATABASE_URL).replace("postgres://", "postgresql://")
    print(f"Seeding database at: {db_url}")
    
    engine = create_engine(db_url, connect_args={"check_same_thread": False} if "sqlite" in db_url else {})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Rebuild Schema
    print("Dropping existing tables to update schema...")
    Base.metadata.drop_all(bind=engine)
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()

    # Create Default Model Version (ID=1)
    from app.models.database import ModelVersion
    model = ModelVersion(
        id=1,
        name="LATA-Base-Model",
        version="v1.0.0",
        model_type="RandomForest",
        is_active=True,
        metrics_json={"auc": 0.85}
    )
    db.add(model)
    db.commit()
    print("Created default ModelVersion.")
    
    # Load JSON data
    data_path = os.path.join(os.path.dirname(__file__), '../data/processed/lata_participants.json')
    with open(data_path, 'r') as f:
        participants_data = json.load(f)
        
    print(f"Seeding {len(participants_data)} participants...")
    
    # Create Sites first (deduplicate)
    sites_map = {}
    for p_data in participants_data:
        site_id = p_data['site_id']
        if site_id not in sites_map:
            site = Site(
                id=site_id,
                site_name=p_data['site_name'],
                city=p_data['site_city'],
                country=p_data['site_country']
            )
            sites_map[site_id] = site
            db.add(site)
    
    db.commit()
    
    # Create Participants
    for p_data in participants_data:
        p = Participant(
            id=p_data['participant_id'],
            site_id=p_data['site_id'],
            enrollment_date=datetime.now(), # Placeholder or parse if in JSON
            age_band=f"{p_data['age']}-{(p_data['age']//5)*5+4}", # Rough band
            sex=p_data['sex'],
            language="en", # Default for now or add to JSON
            distance_km=p_data['distance_km'],
            access_tier=p_data['access_tier'],
            barrier_index=p_data['barrier_index'],
            disengagement_risk=p_data['disengagement_risk'],
            study_arm=p_data['study_arm'],
            phq9_score=p_data['phq9_score'],
            retention_status=p_data['retention_status'],
            language_match=p_data['language_match']
        )
        db.add(p)
        
        # Add Visits
        for v_data in p_data.get('visits', []):
            visit = Visit(
                id=f"{p.id}-W{v_data['week']}",
                participant_id=p.id,
                scheduled_date=datetime.fromisoformat(v_data['date']),
                completed=v_data['status'] == 'Completed',
                completed_date=datetime.fromisoformat(v_data['date']) if v_data['status'] == 'Completed' else None,
                visit_type=f"Week {v_data['week']}"
            )
            db.add(visit)
            
        # Add Mock Prediction
        pred = Prediction(
            participant_id=p.id,
            model_version_id=1, # Mock ID
            score_0_100=int(p_data['disengagement_risk']), # Using risk as score
            risk_band='high' if p_data['disengagement_risk'] > 70 else 'medium' if p_data['disengagement_risk'] > 30 else 'low',
            confidence_low=0.8,
            confidence_high=0.9
        )
        db.add(pred)
        
    db.commit()
    print("Seeding complete.")
    db.close()

if __name__ == "__main__":
    from datetime import datetime
    seed_db()
