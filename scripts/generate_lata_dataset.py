import json
import pandas as pd
import numpy as np
import random
import os
from datetime import datetime, timedelta

# Set random seed for reproducibility
random.seed(42)
np.random.seed(42)

def load_fhir_metadata(file_path):
    """
    Parses the FHIR Bundle to extract:
    - Sites (Location)
    - Arms (Group)
    - Study Info (ResearchStudy)
    """
    with open(file_path, 'r') as f:
        bundle = json.load(f)
    
    sites = []
    arms = []
    study_info = {}

    for entry in bundle.get('entry', []):
        resource = entry.get('resource', {})
        res_type = resource.get('resourceType')
        
        if res_type == 'ResearchStudy':
            study_info = {
                'id': resource.get('identifier', [{}])[0].get('value'),
                'title': resource.get('title'),
                'phase': resource.get('phase', {}).get('coding', [{}])[0].get('display')
            }
            
            # Extract contained resources (Sites and Arms)
            for contained in resource.get('contained', []):
                c_type = contained.get('resourceType')
                
                if c_type == 'Location':
                    address = contained.get('address', {})
                    sites.append({
                        'id': contained.get('id'),
                        'name': contained.get('name'),
                        'city': address.get('city'),
                        'country': address.get('country'),
                        'lat': contained.get('position', {}).get('latitude'),
                        'lng': contained.get('position', {}).get('longitude')
                    })
                    
                elif c_type == 'Group' and 'comparison-group' in contained.get('id', ''):
                    arms.append({
                        'id': contained.get('id'),
                        'name': contained.get('title'),
                        'type': contained.get('code', {}).get('text'), 
                        'description': contained.get('description')
                    })
            
    return study_info, sites, arms

def generate_participant_id(site, index):
    """Generates ID like ZW-HAR-023"""
    country_code = site['country'][:2].upper()
    city_code = site['city'][:3].upper()
    return f"{country_code}-{city_code}-{str(index).zfill(3)}"

def calculate_risks(data):
    """
    Calculates Barrier Index (Structural) and Disengagement Risk (Behavioral)
    """
    # Weights for Barrier Index (0-100)
    # distance: 0.5 per km (cap at 50)
    # no_phone: +30
    # shared_phone: +15
    # language_mismatch: +25
    # injectable arm: +10 (higher clinic dependency)
    
    barrier_score = (
        np.minimum(data['distance_km'] * 0.5, 50) + 
        (30 if data['access_tier'] == 'no_phone' else 0) +
        (15 if data['access_tier'] == 'shared_phone' else 0) +
        (25 if not data['language_match'] else 0) +
        (10 if 'Injectable' in data['study_arm'] else 0)
    )
    
    # Weights for Disengagement Risk (0-100)
    # oral arm: +20 (daily burden)
    # mental_health (PHQ-9): + score (0-27)
    # young age (12-15): +10
    # base random: 0-20
    
    disengagement_score = (
        (20 if 'Control' in data['study_arm'] else 0) +
        data['phq9_score'] + 
        (10 if data['age'] < 16 else 0) +
        np.random.randint(0, 20)
    )
    
    return min(barrier_score, 100), min(disengagement_score, 100)

def generate_visit_history(start_date, arm_name, barrier_risk, disengagement_risk):
    """
    Simulates visit history based on protocol and risk.
    LATA Protocol: 96 weeks.
    Injectable: Weeks 0, 4, 8, 16, 24, 32... (+8w)
    Oral: Weeks 0, 4, 8, 12, 16... (assume 4-8w for monitoring, simplifying to match injectable cadence for dashboard clarity, or 12w)
    Let's align to the 8-week cadence mentioned in FHIR for dashboard uniformity.
    """
    visits = []
    current_date = start_date
    # Simplified schedule: Baseline, W4, W8, then every 8 weeks
    schedule_weeks = [0, 4] + list(range(8, 97, 8))
    
    for week in schedule_weeks:
        visit_date = start_date + timedelta(weeks=week)
        
        # Skip future visits
        if visit_date > datetime.now():
            break
            
        # Determine status
        # Barrier risk -> Late
        # Disengagement risk -> Missed
        
        is_missed = random.random() < (disengagement_risk / 200) # simpler prob
        is_late = random.random() < (barrier_risk / 150)
        
        if is_missed:
            status = 'Missed'
        elif is_late:
            status = 'Late'
        else:
            status = 'Completed'
            
        visits.append({
            'week': week,
            'date': visit_date.strftime('%Y-%m-%d'),
            'status': status
        })
        
    return visits

def main():
    fhir_path = '/Users/clustox_1/Documents/Pearl/cite-dropoff-poc/NCT05154747.fhir.json'
    output_path = '/Users/clustox_1/Documents/Pearl/cite-dropoff-poc/data/processed/lata_participants.csv'
    
    print(f"Loading FHIR metadata from {fhir_path}...")
    study, sites, arms = load_fhir_metadata(fhir_path)
    
    print(f"Study: {study.get('title')}")
    print(f"Found {len(sites)} sites: {[s['city'] for s in sites]}")
    print(f"Found {len(arms)} arms")
    
    participants = []
    total_participants = 460
    
    # Start dates randomized over last 18 months
    base_date = datetime.now() - timedelta(weeks=80)
    
    for i in range(total_participants):
        site = random.choice(sites)
        arm = random.choice(arms)
        
        # Demographics
        age = random.randint(12, 19)
        sex = random.choice(['Male', 'Female'])
        
        # Equity Fields
        access_tier = np.random.choice(['has_phone', 'shared_phone', 'no_phone'], p=[0.4, 0.4, 0.2])
        distance_km = int(np.random.exponential(scale=15)) # Skewed closer
        if distance_km > 100: distance_km = 100
        
        language_match = np.random.choice([True, False], p=[0.8, 0.2])
        
        # Clinical/Outcomes
        phq9_score = int(np.clip(np.random.normal(5, 4), 0, 27)) # Mean 5, SD 4
        
        # Build partial data dict for calculation
        p_data = {
            'age': age,
            'access_tier': access_tier,
            'distance_km': distance_km,
            'language_match': language_match,
            'study_arm': arm['name'],
            'phq9_score': phq9_score
        }
        
        barrier_index, disengagement_risk = calculate_risks(p_data)
        
        # Simulate timeline
        start_date = base_date + timedelta(days=random.randint(-100, 100))
        visits = generate_visit_history(start_date, arm['name'], barrier_index, disengagement_risk)
        
        # Derived metrics
        missed_count = sum(1 for v in visits if v['status'] == 'Missed')
        late_count = sum(1 for v in visits if v['status'] == 'Late')
        retention_status = 'Active' if missed_count < 2 else 'At Risk'
        if missed_count > 3: retention_status = 'Disengaged'
        
        # Last visit status
        last_visit = visits[-1] if visits else None
        days_since_last = (datetime.now() - datetime.strptime(last_visit['date'], '%Y-%m-%d')).days if last_visit else 0
        
        participants.append({
            'participant_id': generate_participant_id(site, i+1),
            'site_id': site['id'],
            'site_name': site['name'],
            'site_city': site['city'],
            'site_country': site['country'],
            'study_arm': arm['name'],
            'age': age,
            'sex': sex,
            'access_tier': access_tier,
            'distance_km': distance_km,
            'language_match': language_match,
            'barrier_index': round(barrier_index, 2),
            'disengagement_risk': round(disengagement_risk, 2),
            'phq9_score': phq9_score,
            'retention_status': retention_status,
            'missed_visits': missed_count,
            'late_visits': late_count,
            'last_visit_status': last_visit['status'] if last_visit else 'None',
            'visits': visits # Store full history for JSON
        })
        
    # Save to CSV (exclude nested visits)
    df = pd.DataFrame(participants)
    df_csv = df.drop(columns=['visits'])
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df_csv.to_csv(output_path, index=False)
    print(f"Generated {len(df)} participants in {output_path}")
    print(df.groupby(['site_country', 'access_tier']).size())

    # Save to JSON (include everything)
    json_path = output_path.replace('.csv', '.json')
    
    # Custom serializer for objects (if any non-serializable types remain)
    class DateTimeEncoder(json.JSONEncoder):
        def default(self, o):
            if isinstance(o, datetime):
                return o.isoformat()
            if isinstance(o, (np.bool_, bool)):
                return bool(o)
            if isinstance(o, (np.integer, int)):
                return int(o)
            if isinstance(o, (np.floating, float)):
                return float(o)
            return super().default(o)

    with open(json_path, 'w') as f:
        json.dump(participants, f, cls=DateTimeEncoder, indent=2)
    print(f"Generated JSON in {json_path}")

if __name__ == "__main__":
    main()
