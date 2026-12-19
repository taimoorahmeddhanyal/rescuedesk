from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
from typing import Dict, List, Optional

INCIDENT_MARKERS: Dict[str, Dict[str, str]] = {
    "flood": {"label": "Flood / Silab", "color": "#0284C7", "icon": "water"},
    "fire": {"label": "Fire / Aag", "color": "#DC2626", "icon": "flame"},
    "accident": {"label": "Road Accident", "color": "#EA580C", "icon": "car-crash"},
    "earthquake": {"label": "Earthquake", "color": "#7C3AED", "icon": "activity"},
    "medical": {"label": "Medical Emergency", "color": "#DB2777", "icon": "heart-pulse"},
    "security": {"label": "Security Alert", "color": "#1E293B", "icon": "shield"},
}

FACILITIES: List[Dict] = [
    {"id": "FS-ISB-01", "name": "Margalla Fire Station", "type": "fire", "city": "Islamabad", "lat": 33.710, "lon": 73.055},
    {"id": "PS-ISB-02", "name": "Kohsar Police Station", "type": "police", "city": "Islamabad", "lat": 33.729, "lon": 73.075},
    {"id": "HP-ISB-03", "name": "PIMS Hospital", "type": "hospital", "city": "Islamabad", "lat": 33.707, "lon": 73.052},
    {"id": "FS-LHR-01", "name": "Rescue 1122 HQ Fire", "type": "fire", "city": "Lahore", "lat": 31.520, "lon": 74.358},
    {"id": "PS-LHR-02", "name": "Model Town Police Station", "type": "police", "city": "Lahore", "lat": 31.482, "lon": 74.324},
    {"id": "HP-LHR-03", "name": "Jinnah Hospital Lahore", "type": "hospital", "city": "Lahore", "lat": 31.488, "lon": 74.304},
    {"id": "FS-KHI-01", "name": "Central Fire Brigade", "type": "fire", "city": "Karachi", "lat": 24.861, "lon": 67.010},
    {"id": "PS-KHI-02", "name": "Clifton Police Station", "type": "police", "city": "Karachi", "lat": 24.827, "lon": 67.030},
    {"id": "HP-KHI-03", "name": "Civil / Trauma Hospital", "type": "hospital", "city": "Karachi", "lat": 24.859, "lon": 67.003},
    {"id": "FS-PEW-01", "name": "Hayatabad Fire Unit", "type": "fire", "city": "Peshawar", "lat": 33.996, "lon": 71.452},
    {"id": "PS-PEW-02", "name": "Cantt Police Station", "type": "police", "city": "Peshawar", "lat": 34.008, "lon": 71.545},
    {"id": "HP-PEW-03", "name": "Lady Reading Hospital", "type": "hospital", "city": "Peshawar", "lat": 34.015, "lon": 71.563},
    {"id": "FS-MUX-01", "name": "Multan Rescue Fire", "type": "fire", "city": "Multan", "lat": 30.157, "lon": 71.525},
    {"id": "PS-MUX-02", "name": "Cantt Police Multan", "type": "police", "city": "Multan", "lat": 30.198, "lon": 71.468},
    {"id": "HP-MUX-03", "name": "Nishtar Hospital", "type": "hospital", "city": "Multan", "lat": 30.205, "lon": 71.482},
    {"id": "FS-UET-01", "name": "Quetta Fire Station", "type": "fire", "city": "Quetta", "lat": 30.179, "lon": 66.975},
    {"id": "PS-UET-02", "name": "Civil Lines Police", "type": "police", "city": "Quetta", "lat": 30.200, "lon": 67.015},
    {"id": "HP-UET-03", "name": "Sandeman Provincial Hospital", "type": "hospital", "city": "Quetta", "lat": 30.192, "lon": 67.001},
]

PAKISTAN_CITIES: Dict[str, Dict[str, float]] = {
    "Islamabad": {"lat": 33.6844, "lon": 73.0479},
    "Rawalpindi": {"lat": 33.5651, "lon": 73.0169},
    "Lahore": {"lat": 31.5204, "lon": 74.3587},
    "Karachi": {"lat": 24.8607, "lon": 67.0011},
    "Peshawar": {"lat": 34.0151, "lon": 71.5249},
    "Multan": {"lat": 30.1575, "lon": 71.5249},
    "Quetta": {"lat": 30.1798, "lon": 66.9750},
    "Faisalabad": {"lat": 31.4504, "lon": 73.1350},
    "Sukkur": {"lat": 27.7052, "lon": 68.8574},
}

REQUIRED_TYPES_BY_HAZARD: Dict[str, List[str]] = {
    "fire": ["fire", "hospital", "police"],
    "flood": ["hospital", "police", "fire"],
    "accident": ["hospital", "police"],
    "earthquake": ["hospital", "fire", "police"],
    "medical": ["hospital", "police"],
    "security": ["police", "hospital"],
}

FAKE_KEYWORDS = [
    "prank", "joke", "mazak", "مذاق", "جھوٹ", "fake", "test call", "bakwas"
]
REAL_DETAIL_KEYWORDS = [
    "trapped", "bleeding", "unconscious", "building", "highway", "motorway",
    "bridge", "market", "factory", "hospital", "پھنسے", "خون", "عمارت", "شاہراہ"
]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def activate_nearby_facilities(hazard: str, lat: float, lon: float) -> List[Dict]:
    hazard_key = hazard.lower().strip()
    marker = INCIDENT_MARKERS.get(hazard_key, INCIDENT_MARKERS["security"])
    needed_types = REQUIRED_TYPES_BY_HAZARD.get(hazard_key, ["police", "hospital"])

    activated = []
    for f_type in needed_types:
        candidates = [f for f in FACILITIES if f["type"] == f_type]
        nearest = min(candidates, key=lambda f: haversine_km(lat, lon, f["lat"], f["lon"]))
        dist_km = round(haversine_km(lat, lon, nearest["lat"], nearest["lon"]), 1)
        eta_min = max(2, int(round(dist_km * 1.8)))
        activated.append({
            **nearest,
            "status": "ACTIVE_FOR_DISPATCH",
            "distance_km": dist_km,
            "eta_min": eta_min,
            "marker_color": marker["color"],
        })
    return activated


def score_incident_authenticity(
    description: str,
    location: str,
    lat: float,
    lon: float,
    recent_incidents: Optional[List[Dict]] = None,
) -> Dict:
    text = (description or "").strip()
    lower = text.lower()
    score = 0.55
    reasons: List[str] = []

    in_pk = (23.5 <= lat <= 37.2) and (60.8 <= lon <= 77.8)
    if in_pk:
        score += 0.10
        reasons.append("Coordinates within Pakistan bounds")
    else:
        score -= 0.25
        reasons.append("Coordinates outside Pakistan bounds")

    if len(text) >= 25:
        score += 0.10
        reasons.append("Specific incident description provided")
    elif len(text) < 8:
        score -= 0.15
        reasons.append("Very short/vague report")

    if any(k in lower or k in text for k in REAL_DETAIL_KEYWORDS):
        score += 0.10
        reasons.append("Actionable hazard details present")

    if any(k in lower or k in text for k in FAKE_KEYWORDS):
        score -= 0.35
        reasons.append("Prank/test keywords detected")

    recent = recent_incidents or []
    loc_lower = (location or "").lower()
    matches = 0
    now = datetime.now(timezone.utc)
    for inc in recent:
        inc_loc = str(inc.get("location") or inc.get("zone") or "").lower()
        if loc_lower and loc_lower in inc_loc:
            created = inc.get("created_at")
            try:
                dt = datetime.fromisoformat(str(created).replace(" ", "T"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                if now - dt <= timedelta(minutes=30):
                    matches += 1
            except Exception:
                matches += 1
    if matches >= 1:
        score += min(0.15, 0.08 * matches)
        reasons.append(f"Corroborated by {matches} recent nearby report(s)")

    score = max(0.0, min(1.0, round(score, 2)))
    if score >= 0.75:
        verdict = "LIKELY_TRUE"
    elif score >= 0.45:
        verdict = "NEEDS_REVIEW"
    else:
        verdict = "LIKELY_FAKE"

    return {
        "authenticity_score": score,
        "verdict": verdict,
        "reasons": reasons,
    }