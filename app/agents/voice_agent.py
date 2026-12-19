import re
from typing import Any, Dict

ZONE_KEYWORDS = {
    "Nullah Leh Basin": ["nullah leh", "leh", "nala leh"],
    "Faizabad Interchange": ["faizabad"],
    "Zero Point Underpass": ["zero point", "underpass"],
    "I-9 Industrial Sector": ["i-9", "i 9", "industrial"],
    "H-9 Warehouse Zone": ["h-9", "h 9", "warehouse"],
    "Blue Area High-Rise": ["blue area", "high-rise", "high rise"],
    "Saddar Transit Hub": ["saddar", "transit", "bus stand"],
    "Margalla Forest Edge": ["margalla", "forest", "trail"],
}


def extract_call_fields(transcript: str) -> Dict[str, Any]:
    text = (transcript or "").strip()
    low = text.lower()

    zone = "Nullah Leh Basin"
    for z, keys in ZONE_KEYWORDS.items():
        if any(k in low for k in keys):
            zone = z
            break

    def _num(patterns, default):
        for pat in patterns:
            m = re.search(pat, low)
            if m:
                try:
                    return float(m.group(1))
                except ValueError:
                    pass
        return default

    water = _num(
        [
            r"(\d+(?:\.\d+)?)\s*(?:m|meter|meters|feet|ft)\s*(?:of\s*)?water",
            r"water\s*(?:level)?\s*(?:is|at)?\s*(\d+(?:\.\d+)?)",
        ],
        0.2,
    )
    rain = _num([r"(\d+(?:\.\d+)?)\s*(?:mm|mm/h|rain)"], 0.0)
    temp = _num(
        [r"(\d+(?:\.\d+)?)\s*(?:c|celsius|degrees|deg)"],
        92.0 if "fire" in low else 28.0,
    )
    smoke = _num(
        [r"(\d+(?:\.\d+)?)\s*(?:aqi|smoke)"],
        390.0 if ("fire" in low or "smoke" in low or "gas" in low) else 85.0,
    )
    trapped = int(
        _num(
            [r"(\d+)\s*(?:people|persons|workers|trapped)"],
            4 if "trapped" in low else 0,
        )
    )

    struct_risk = 0.55
    if any(w in low for w in ("collapse", "collapsed", "crack", "rubble")):
        struct_risk = 0.85
    elif any(w in low for w in ("fire", "flame", "burning")):
        struct_risk = 0.65

    return {
        "source": "Voice Call",
        "zone": zone,
        "water_level_m": min(15.0, max(0.0, water)),
        "rainfall_mm_h": min(250.0, max(0.0, rain)),
        "temp_c": min(200.0, max(-10.0, temp)),
        "smoke_aqi": min(1000.0, max(0.0, smoke)),
        "structural_risk": struct_risk,
        "trapped_count": min(500, max(0, trapped)),
        "note": text,
    }
