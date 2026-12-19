import os
from typing import Any, Dict, List, Optional
import joblib
import pandas as pd
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models")

SEVERITY_MODEL = joblib.load(os.path.join(MODELS_DIR, "severity_rf.joblib"))
AUTH_MODEL = joblib.load(os.path.join(MODELS_DIR, "authenticity_rf.joblib"))

ZONE_DIRECTORY = {
    "Nullah Leh Basin": ("Flood", "Rescue Boat #02"),
    "Faizabad Interchange": ("Flood", "Relief Convoy #03"),
    "Zero Point Underpass": ("Flood", "Relief Convoy #03"),
    "I-9 Industrial Sector": ("Fire", "Fire Truck #04"),
    "H-9 Warehouse Zone": ("Hazmat", "Hazmat & Ladder #01"),
    "Blue Area High-Rise": ("Fire", "Hazmat & Ladder #01"),
    "Saddar Transit Hub": ("Structural", "Urban Search & Rescue #07"),
    "Margalla Forest Edge": ("Fire", "Forestry Fire Unit #06"),
}


def inspect_image_signal(image_path: Optional[str]) -> Dict[str, Any]:
    if not image_path or not os.path.exists(image_path):
        return {"analyzed": False, "visual_cue": "No photo attached", "visual_risk_boost": 0.0}
    try:
        img = Image.open(image_path).convert("RGB").resize((120, 120))
        pixels = list(img.getdata())
        n = len(pixels)
        fire_ratio = sum(1 for r, g, b in pixels if r > 180 and g < 130 and b < 90) / n
        smoke_ratio = sum(1 for r, g, b in pixels if abs(r - g) < 18 and abs(g - b) < 18 and 95 <= r <= 205) / n
        water_ratio = sum(1 for r, g, b in pixels if b > r + 20 and b > g + 5) / n
        if fire_ratio > 0.10:
            return {"analyzed": True, "visual_cue": f"Flame signature ({fire_ratio*100:.1f}%)", "visual_risk_boost": 0.10}
        if smoke_ratio > 0.25:
            return {"analyzed": True, "visual_cue": f"Smoke signature ({smoke_ratio*100:.1f}%)", "visual_risk_boost": 0.07}
        if water_ratio > 0.22:
            return {"analyzed": True, "visual_cue": f"Standing water cue ({water_ratio*100:.1f}%)", "visual_risk_boost": 0.07}
        return {"analyzed": True, "visual_cue": "Photo verified", "visual_risk_boost": 0.03}
    except Exception:
        return {"analyzed": False, "visual_cue": "Image unreadable", "visual_risk_boost": 0.0}


def run_agent_pipeline(payload: Dict[str, Any], image_path: Optional[str] = None) -> Dict[str, Any]:
    zone = payload.get("zone", "Nullah Leh Basin")
    source = payload.get("source", "Phone Call")
    note = (payload.get("note") or "").strip()
    desc_len = len(note)
    has_image = 1 if image_path else 0

    vision = inspect_image_signal(image_path)
    water = float(payload.get("water_level_m", 0.2))
    rain = float(payload.get("rainfall_mm_h", 0.0))
    temp = float(payload.get("temp_c", 72.0))
    smoke = float(payload.get("smoke_aqi", 290.0))
    struct = float(payload.get("structural_risk", 0.5))
    trapped = int(payload.get("trapped_count", 2))

    auth_df = pd.DataFrame([{
        "water_level_m": water, "rainfall_mm_h": rain, "temp_c": temp,
        "smoke_aqi": smoke, "structural_risk": struct, "trapped_count": trapped,
        "has_image": has_image, "desc_len": desc_len,
    }])
    auth_prob = float(AUTH_MODEL.predict_proba(auth_df)[0][1])
    lower_note = note.lower()
    if any(w in lower_note for w in ("test", "prank", "fake", "just checking", "hello")):
        auth_prob = max(0.08, auth_prob - 0.55)
    auth_prob = min(0.99, auth_prob + vision["visual_risk_boost"])
    is_authentic = auth_prob >= 0.50

    sev_df = pd.DataFrame([{
        "water_level_m": water, "rainfall_mm_h": rain, "temp_c": temp,
        "smoke_aqi": smoke, "structural_risk": struct, "trapped_count": trapped,
    }])
    probs_arr = SEVERITY_MODEL.predict_proba(sev_df)[0]
    classes = list(SEVERITY_MODEL.classes_)
    probs = {c: round(float(p), 4) for c, p in zip(classes, probs_arr)}
    severity = max(probs, key=probs.get)
    confidence = round(probs[severity] * 100, 1)

    hazard, unit = ZONE_DIRECTORY.get(zone, ("Flood", "Rescue Boat #02"))
    if any(k in lower_note for k in ("chemical", "hazmat", "gas", "leak")):
        hazard, unit = "Hazmat", "Hazmat & Ladder #01"
    elif any(k in lower_note for k in ("fire", "flame", "smoke", "burning")):
        hazard, unit = "Fire", "Fire Truck #04"
    elif any(k in lower_note for k in ("collapse", "crack", "rubble", "trapped")):
        hazard, unit = "Structural", "Urban Search & Rescue #07"

    eta = 4 if severity.startswith("P1") else (8 if severity.startswith("P2") else 15)
    auth_pct = round(auth_prob * 100, 1)

    if is_authentic:
        approval_prompt = f"Verified {hazard} incident ({auth_pct}% authentic) at {zone}. Severity: {severity}. Should I dispatch {unit} now? (ETA ~{eta} min)"
    else:
        approval_prompt = f"Low authenticity ({auth_pct}% — possible false/test report) from {source} at {zone}. Do you still want to dispatch {unit}?"

    trace: List[Dict[str, str]] = [
        {"agent": "Intake Agent", "status": "ok", "summary": f"Received {source} report for {zone}. {vision['visual_cue']}."},
        {"agent": "Authenticity Agent", "status": "verified" if is_authentic else "flagged", "summary": f"Authenticity score: {auth_pct}%."},
        {"agent": "Triage Agent", "status": "ok", "summary": f"Classified as {severity} ({confidence}% confidence)."},
        {"agent": "Dispatch Agent", "status": "awaiting_human", "summary": f"Prepared {unit} (ETA {eta} min). Awaiting operator approval."},
    ]

    return {
        "zone": zone, "source": source, "hazard_type": hazard,
        "is_authentic": is_authentic, "authenticity_pct": auth_pct,
        "severity": severity, "confidence_pct": confidence, "probabilities": probs,
        "recommended_unit": unit, "eta_minutes": eta, "visual_cue": vision["visual_cue"],
        "approval_prompt": approval_prompt, "agent_trace": trace,
    }
