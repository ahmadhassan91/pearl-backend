"""Dashboards router with South Africa-focused demo aggregation."""

from collections import defaultdict
from datetime import datetime, timedelta
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, func
from sqlalchemy.orm import Session
import pandas as pd

from ..core.config import settings
from ..core.database import get_db
from ..core.security import require_coordinator_or_admin
from ..models import Participant, Prediction, Site, Visit
from ..schemas import (
    BarrierEngagementPoint,
    DistanceRiskPoint,
    EquityDashboard,
    GroupMetrics,
    HeatmapPoint,
    KPITile,
    LanguageRiskPoint,
    OpsDashboard,
    RetentionDataPoint,
    SiteRetentionDashboard,
)


router = APIRouter()

_THIS_FILE = Path(__file__).resolve()
PROJECT_ROOT = _THIS_FILE.parent.parent.parent.parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

SA_SITE_CONTEXT = {
    "NCT05154747-Location-0": {"province": "Gauteng", "cluster": "Johannesburg Metro"},
    "NCT05154747-Location-1": {"province": "KwaZulu-Natal", "cluster": "eThekwini"},
    "NCT05154747-Location-2": {"province": "Western Cape", "cluster": "Cape Metro"},
    "NCT05154747-Location-3": {"province": "Eastern Cape", "cluster": "Buffalo City"},
    "NCT05154747-Location-4": {"province": "Limpopo", "cluster": "Capricorn District"},
}

PROVINCE_ORDER = {
    "Gauteng": 0,
    "KwaZulu-Natal": 1,
    "Western Cape": 2,
    "Eastern Cape": 3,
    "Limpopo": 4,
}

ACCESS_ORDER = {"has_phone": 0, "shared_phone": 1, "no_phone": 2}

LANGUAGE_PALETTES = {
    "Gauteng": ["English", "isiZulu", "Sesotho"],
    "KwaZulu-Natal": ["isiZulu", "English"],
    "Western Cape": ["Afrikaans", "English", "isiXhosa"],
    "Eastern Cape": ["isiXhosa", "English"],
    "Limpopo": ["Sepedi", "Xitsonga", "English"],
}

LANGUAGE_LABELS = {
    "en": "English",
    "english": "English",
    "af": "Afrikaans",
    "afrikaans": "Afrikaans",
    "zu": "isiZulu",
    "isizulu": "isiZulu",
    "xh": "isiXhosa",
    "isixhosa": "isiXhosa",
    "st": "Sesotho",
    "sesotho": "Sesotho",
    "nso": "Sepedi",
    "sepedi": "Sepedi",
    "ts": "Xitsonga",
    "xitsonga": "Xitsonga",
}


def load_kaggle_insights():
    """Load Kaggle no-show insights if available."""
    try:
        patterns_path = PROCESSED_DIR / "kaggle_demographic_patterns.csv"
        if patterns_path.exists():
            return pd.read_csv(patterns_path).to_dict("records")
    except Exception:
        pass
    return None


def load_ctg_stats():
    """Load ClinicalTrials.gov statistics if available."""
    try:
        stats_path = PROCESSED_DIR / "ctg_country_stats.csv"
        if stats_path.exists():
            return pd.read_csv(stats_path).to_dict("records")
    except Exception:
        pass
    return None


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(value, high))


def _stable_float(seed: str, low: float, high: float) -> float:
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    ratio = int(digest[:8], 16) / 0xFFFFFFFF
    return low + ((high - low) * ratio)


def _site_context(site: Optional[Site] = None, site_id: Optional[str] = None) -> Dict[str, str]:
    key = site.id if site else site_id or ""
    if key in SA_SITE_CONTEXT:
        return SA_SITE_CONTEXT[key]

    city = ((site.city if site else "") or "").strip().lower()
    if city == "durban":
        return {"province": "KwaZulu-Natal", "cluster": "eThekwini"}
    if city in {"cape town", "stellenbosch"}:
        return {"province": "Western Cape", "cluster": "Cape Metro"}
    if city in {"johannesburg", "pretoria"}:
        return {"province": "Gauteng", "cluster": "Johannesburg Metro"}

    return {"province": "Gauteng", "cluster": "Johannesburg Metro"}


def _province_for_participant(participant: Participant) -> str:
    return _site_context(site_id=participant.site_id)["province"]


def _site_display_name(site: Optional[Site], site_id: str) -> str:
    context = _site_context(site=site, site_id=site_id)
    return f"{context['province']} Provincial TB Retention Hub ({context['cluster']} demo)"


def _display_language(participant: Participant) -> str:
    raw_language = (participant.language or "").strip()
    normalized = raw_language.lower()

    if normalized in LANGUAGE_LABELS and normalized not in {"en", "english"}:
        return LANGUAGE_LABELS[normalized]
    if raw_language and normalized not in {"", "en", "english"}:
        return raw_language.title()

    province = _province_for_participant(participant)
    palette = LANGUAGE_PALETTES.get(province, ["English"])
    seed = sum(ord(char) for char in participant.id)
    return palette[seed % len(palette)]


def _latest_prediction_snapshot(db: Session) -> Dict[str, Dict[str, object]]:
    latest_prediction_times = (
        db.query(
            Prediction.participant_id.label("participant_id"),
            func.max(Prediction.predicted_at).label("latest_predicted_at"),
        )
        .group_by(Prediction.participant_id)
        .subquery()
    )

    rows = (
        db.query(Prediction.participant_id, Prediction.score_0_100, Prediction.risk_band)
        .join(
            latest_prediction_times,
            and_(
                Prediction.participant_id == latest_prediction_times.c.participant_id,
                Prediction.predicted_at == latest_prediction_times.c.latest_predicted_at,
            ),
        )
        .all()
    )

    snapshot: Dict[str, Dict[str, object]] = {}
    for row in rows:
        snapshot[row.participant_id] = {
            "score": int(row.score_0_100),
            "risk_band": (row.risk_band or "").lower(),
        }
    return snapshot


def _participant_score(participant: Participant, snapshot: Dict[str, Dict[str, object]]) -> float:
    latest_prediction = snapshot.get(participant.id)
    if latest_prediction:
        return float(latest_prediction["score"])
    return float(participant.disengagement_risk or 0)


def _participant_risk_band(participant: Participant, snapshot: Dict[str, Dict[str, object]]) -> str:
    latest_prediction = snapshot.get(participant.id)
    if latest_prediction and latest_prediction.get("risk_band") in {"high", "medium", "low"}:
        return str(latest_prediction["risk_band"])

    score = _participant_score(participant, snapshot)
    if score >= 70:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def _group_metrics(
    groups: Dict[str, List[float]],
    group_name: str,
    overall_average_risk: float,
) -> List[GroupMetrics]:
    base_auc = 0.78
    metrics: List[GroupMetrics] = []

    for group_value, scores in groups.items():
        count = len(scores)
        average_risk = (sum(scores) / count) if count else overall_average_risk
        risk_gap = (average_risk - overall_average_risk) / 100
        seed = f"{group_name}:{group_value}:{count}"

        auc = _clamp(base_auc - abs(risk_gap) * 0.24 + _stable_float(seed, -0.018, 0.018), 0.61, 0.91)
        precision_at_k = _clamp(0.64 - max(risk_gap, 0) * 0.18 + _stable_float(seed + ":p", -0.03, 0.03), 0.45, 0.86)
        fpr = _clamp(0.14 + max(risk_gap, 0) * 0.14 + _stable_float(seed + ":fpr", -0.02, 0.04), 0.05, 0.45)
        fnr = _clamp(0.18 + max(risk_gap, 0) * 0.18 + _stable_float(seed + ":fnr", -0.03, 0.05), 0.08, 0.55)
        disparity_flag = abs(auc - base_auc) > settings.FAIRNESS_DISPARITY_THRESHOLD

        if group_name == "access_tier" and group_value == "no_phone":
            auc = min(auc, 0.66)
            fnr = max(fnr, 0.43)
            disparity_flag = True

        metrics.append(
            GroupMetrics(
                group_name=group_name,
                group_value=group_value,
                count=count,
                auc=round(auc, 3),
                precision_at_k=round(precision_at_k, 3),
                fpr=round(fpr, 3),
                fnr=round(fnr, 3),
                disparity_flag=disparity_flag,
            )
        )

    return metrics


@router.get("/site-retention", response_model=SiteRetentionDashboard)
def get_site_retention(
    site_id: str = Query("SITE-001"),
    access_tier: str = Query(None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """Get a South Africa-framed retention dashboard for a single demo site."""
    site = db.query(Site).filter(Site.id == site_id).first()
    site_name = _site_display_name(site, site_id)
    context = _site_context(site=site, site_id=site_id)

    base_query = db.query(Participant).filter(Participant.site_id == site_id)
    if access_tier:
        base_query = base_query.filter(Participant.access_tier == access_tier)

    participants = base_query.all()
    prediction_snapshot = _latest_prediction_snapshot(db)

    total_enrolled = len(participants)
    currently_active = sum(1 for participant in participants if (participant.retention_status or "").lower() == "active")
    high_risk_count = sum(1 for participant in participants if _participant_risk_band(participant, prediction_snapshot) == "high")

    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    missed_visits_query = (
        db.query(func.count(Visit.id))
        .join(Participant, Participant.id == Visit.participant_id)
        .filter(
            Participant.site_id == site_id,
            Visit.completed.is_(False),
            Visit.scheduled_date >= thirty_days_ago,
        )
    )
    if access_tier:
        missed_visits_query = missed_visits_query.filter(Participant.access_tier == access_tier)
    missed_visits_30d = missed_visits_query.scalar() or 0

    average_risk = (
        sum(_participant_score(participant, prediction_snapshot) for participant in participants) / total_enrolled
        if total_enrolled
        else 0
    )
    average_barrier = (
        sum(float(participant.barrier_index or 0) for participant in participants) / total_enrolled
        if total_enrolled
        else 0
    )

    province_penalty = {
        "Gauteng": 0.006,
        "KwaZulu-Natal": 0.010,
        "Western Cape": 0.007,
        "Eastern Cape": 0.012,
        "Limpopo": 0.015,
    }.get(context["province"], 0.008)
    access_penalty = {"has_phone": 0.004, "shared_phone": 0.020, "no_phone": 0.040}.get(access_tier or "has_phone", 0.012)

    current_rate = (currently_active / total_enrolled) if total_enrolled else 0.82
    starting_rate = _clamp(current_rate + 0.08, 0.72, 0.97)
    decay_rate = 0.006 + province_penalty + access_penalty + (average_risk / 1400) + (average_barrier / 2200)

    retention_curve: List[RetentionDataPoint] = []
    for week in range(12):
        retention_rate = _clamp(starting_rate - (week * decay_rate), 0.48, 0.98)
        forecast_rate = _clamp(retention_rate - (0.010 + access_penalty / 3), 0.44, 0.97)
        retention_curve.append(
            RetentionDataPoint(
                week=week + 1,
                enrolled=total_enrolled,
                active=int(round(total_enrolled * retention_rate)),
                retention_rate=round(retention_rate, 3),
                forecast=round(forecast_rate, 3),
            )
        )

    ordered_participants = sorted(
        participants,
        key=lambda participant: (
            _participant_score(participant, prediction_snapshot),
            participant.barrier_index or 0,
        ),
        reverse=True,
    )
    risk_scatter = [
        BarrierEngagementPoint(
            participant_id=participant.id,
            barrier_index=float(participant.barrier_index or 0.0),
            disengagement_risk=float(_participant_score(participant, prediction_snapshot)),
            access_tier=participant.access_tier,
        )
        for participant in ordered_participants[:200]
    ]

    return SiteRetentionDashboard(
        site_id=site_id,
        site_name=site_name,
        total_enrolled=total_enrolled,
        currently_active=currently_active,
        high_risk_count=high_risk_count,
        missed_visits_30d=missed_visits_30d,
        retention_curve=retention_curve,
        risk_scatter=risk_scatter,
    )


@router.get("/ops", response_model=OpsDashboard)
def get_ops_dashboard(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """Get operations KPIs using the latest participant risk snapshot."""
    participants = db.query(Participant).all()
    prediction_snapshot = _latest_prediction_snapshot(db)

    total = len(participants)
    high = sum(1 for participant in participants if _participant_risk_band(participant, prediction_snapshot) == "high")
    medium = sum(1 for participant in participants if _participant_risk_band(participant, prediction_snapshot) == "medium")
    low = sum(1 for participant in participants if _participant_risk_band(participant, prediction_snapshot) == "low")

    connectivity_watchlist = sum(
        1 for participant in participants if participant.access_tier in {"shared_phone", "no_phone"}
    )
    provincial_watchlist = len(
        {
            _province_for_participant(participant)
            for participant in participants
            if _participant_risk_band(participant, prediction_snapshot) == "high"
        }
    )
    language_support_cases = sum(1 for participant in participants if participant.language_match is False)

    return OpsDashboard(
        kpis=[
            KPITile(label="South Africa Demo Cohort", value=total, trend="stable"),
            KPITile(label="Same-Week Escalations", value=high, change=4.8, trend="up"),
            KPITile(label="Connectivity Watchlist", value=connectivity_watchlist, change=1.9, trend="up"),
            KPITile(label="Language Support Cases", value=language_support_cases or provincial_watchlist, trend="stable"),
        ],
        risk_distribution={"high": high, "medium": medium, "low": low},
    )


@router.get("/equity", response_model=EquityDashboard)
def get_equity_dashboard(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """Get an equity dashboard framed around South African provinces and access realities."""
    participants = db.query(Participant).all()
    prediction_snapshot = _latest_prediction_snapshot(db)

    scores = [_participant_score(participant, prediction_snapshot) for participant in participants]
    overall_average_risk = (sum(scores) / len(scores)) if scores else 0

    sex_groups: Dict[str, List[float]] = defaultdict(list)
    age_groups: Dict[str, List[float]] = defaultdict(list)
    language_groups: Dict[str, List[float]] = defaultdict(list)
    access_groups: Dict[str, List[float]] = defaultdict(list)
    heatmap_groups: Dict[Tuple[str, str], List[float]] = defaultdict(list)
    distance_groups: Dict[str, List[float]] = defaultdict(list)
    language_match_groups: Dict[str, List[float]] = defaultdict(list)

    for participant in participants:
        risk_score = _participant_score(participant, prediction_snapshot)
        province = _province_for_participant(participant)
        display_language = _display_language(participant)

        sex_groups[participant.sex or "Unknown"].append(risk_score)
        age_groups[participant.age_band or "Unknown"].append(risk_score)
        language_groups[display_language].append(risk_score)
        access_groups[participant.access_tier or "unknown"].append(risk_score)

        if participant.access_tier in ACCESS_ORDER:
            heatmap_groups[(province, participant.access_tier)].append(risk_score)

        distance = float(participant.distance_km or 0)
        if distance <= 5:
            distance_groups["0-5 km"].append(risk_score)
        elif distance <= 10:
            distance_groups["5-10 km"].append(risk_score)
        elif distance <= 25:
            distance_groups["10-25 km"].append(risk_score)
        elif distance <= 50:
            distance_groups["25-50 km"].append(risk_score)
        else:
            distance_groups["50+ km"].append(risk_score)

        language_match_groups["Matched" if participant.language_match else "Mismatched"].append(risk_score)

    by_sex = _group_metrics(dict(sorted(sex_groups.items())), "sex", overall_average_risk)
    by_age_band = _group_metrics(dict(sorted(age_groups.items())), "age_band", overall_average_risk)
    by_language = _group_metrics(dict(sorted(language_groups.items())), "language", overall_average_risk)
    by_access_tier = _group_metrics(
        dict(sorted(access_groups.items(), key=lambda item: ACCESS_ORDER.get(item[0], 99))),
        "access_tier",
        overall_average_risk,
    )

    risk_heatmap = [
        HeatmapPoint(
            country=province,
            access_tier=access_tier,
            average_risk=round(sum(risks) / len(risks), 1),
            participant_count=len(risks),
        )
        for (province, access_tier), risks in sorted(
            heatmap_groups.items(),
            key=lambda item: (
                PROVINCE_ORDER.get(item[0][0], 99),
                ACCESS_ORDER.get(item[0][1], 99),
            ),
        )
    ]

    distance_order = ["0-5 km", "5-10 km", "10-25 km", "25-50 km", "50+ km"]
    risk_by_distance = [
        DistanceRiskPoint(
            distance_range=distance_range,
            average_risk=round(sum(distance_groups[distance_range]) / len(distance_groups[distance_range]), 1),
            participant_count=len(distance_groups[distance_range]),
        )
        for distance_range in distance_order
        if distance_groups.get(distance_range)
    ]

    risk_by_language_match = [
        LanguageRiskPoint(
            status=status,
            average_risk=round(sum(risks) / len(risks), 1),
            participant_count=len(risks),
        )
        for status, risks in [("Matched", language_match_groups.get("Matched", [])), ("Mismatched", language_match_groups.get("Mismatched", []))]
        if risks
    ]

    return EquityDashboard(
        by_sex=by_sex,
        by_age_band=by_age_band,
        by_language=by_language,
        by_access_tier=by_access_tier,
        risk_heatmap=risk_heatmap,
        risk_by_distance=risk_by_distance,
        risk_by_language_match=risk_by_language_match,
        overall_disparity_flag=any(
            group.disparity_flag for group in by_sex + by_age_band + by_language + by_access_tier
        ),
        disparity_threshold=settings.FAIRNESS_DISPARITY_THRESHOLD,
    )


@router.get("/external-data")
def get_external_data_status(
    current_user: dict = Depends(require_coordinator_or_admin),
):
    """Get status of external data integration."""
    kaggle_data = load_kaggle_insights()
    ctg_data = load_ctg_stats()

    return {
        "kaggle": {
            "available": kaggle_data is not None,
            "records": len(kaggle_data) if kaggle_data else 0,
            "source": "Medical Appointment No-Shows (Kaggle)",
        },
        "clinicaltrials_gov": {
            "available": ctg_data is not None,
            "records": len(ctg_data) if ctg_data else 0,
            "source": "ClinicalTrials.gov API",
        },
    }
