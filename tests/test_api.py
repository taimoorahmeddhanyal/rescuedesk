import os
import tempfile
from fastapi.testclient import TestClient

tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
tmp_db.close()
os.environ["RESCUEDESK_DB_PATH"] = tmp_db.name

from app.main import app  # noqa: E402

client = TestClient(app)


def test_login_and_voice_and_dispatch_flow():
    # Login
    r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "rescue123"})
    assert r.status_code == 200
    assert r.json()["ok"] is True

    # Voice parse
    vr = client.post("/api/v1/voice/parse", json={"transcript": "Heavy fire at I-9 Industrial Sector, 4 workers trapped"})
    assert vr.status_code == 200
    assert vr.json()["zone"] == "I-9 Industrial Sector"
    assert vr.json()["trapped_count"] == 4

    # Submit incident
    ir = client.post(
        "/api/v1/incidents",
        data={
            "zone": "I-9 Industrial Sector",
            "source": "Voice Call",
            "water_level_m": "0.1",
            "rainfall_mm_h": "0",
            "temp_c": "110",
            "smoke_aqi": "420",
            "structural_risk": "0.7",
            "trapped_count": "4",
            "note": "Heavy fire at I-9 Industrial Sector, 4 workers trapped",
        },
    )
    assert ir.status_code == 200
    inc = ir.json()
    assert inc["ok"] is True

    # Duplicate guard
    dup = client.post(
        "/api/v1/incidents",
        data={
            "zone": "I-9 Industrial Sector",
            "source": "Phone Call",
            "water_level_m": "0.1",
            "rainfall_mm_h": "0",
            "temp_c": "110",
            "smoke_aqi": "420",
            "structural_risk": "0.7",
            "trapped_count": "4",
            "note": "Duplicate call",
        },
    )
    assert dup.status_code == 200
    assert dup.json()["duplicate"] is True

    # Approve dispatch -> unit becomes DEPLOYED
    dec = client.post(f"/api/v1/incidents/{inc['id']}/decide", json={"decision": "DISPATCH"})
    assert dec.status_code == 200
    assert dec.json()["status"] == "DISPATCHED"

    units = client.get("/api/v1/units").json()["items"]
    fire_unit = next(u for u in units if u["unit_name"] == inc["recommended_unit"])
    assert fire_unit["status"] == "DEPLOYED"

    # Release unit
    rel = client.post(f"/api/v1/units/{inc['recommended_unit']}/release")
    assert rel.status_code == 200
    assert rel.json()["status"] == "AVAILABLE"

    # CSV export
    csv_res = client.get("/api/v1/incidents/export.csv")
    assert csv_res.status_code == 200
    assert "RD-0001" in csv_res.text
