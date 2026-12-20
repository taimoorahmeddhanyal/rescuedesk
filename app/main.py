import csv
import hashlib
import hmac
import io
import json
import os
import secrets
import sqlite3
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.agents.pipeline import ZONE_DIRECTORY, run_agent_pipeline
from app.agents.voice_agent import extract_call_fields
from app.geo_dispatch import (
    FACILITIES,
    INCIDENT_MARKERS,
    PAKISTAN_CITIES,
    activate_nearby_facilities,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("RESCUEDESK_DB_PATH", os.path.join(BASE_DIR, "data", "rescuedesk.db"))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

os.makedirs(UPLOAD_DIR, exist_ok=True)
ALL_UNITS = sorted(list({u for _, u in ZONE_DIRECTORY.values()}))
ALLOWED_MEDIA_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".webm", ".mov"}
SESSION_TTL_HOURS = 24


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return hmac.compare_digest(candidate, digest)


def get_conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS units (
                unit_name TEXT PRIMARY KEY,
                status TEXT NOT NULL DEFAULT 'AVAILABLE',
                assigned_code TEXT,
                updated_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL,
                created_at TEXT NOT NULL,
                source TEXT NOT NULL,
                zone TEXT NOT NULL,
                hazard_type TEXT NOT NULL,
                note TEXT,
                image_filename TEXT,
                visual_cue TEXT,
                is_authentic INTEGER NOT NULL,
                authenticity_pct REAL NOT NULL,
                severity TEXT NOT NULL,
                confidence_pct REAL NOT NULL,
                recommended_unit TEXT NOT NULL,
                eta_minutes INTEGER NOT NULL,
                approval_prompt TEXT NOT NULL,
                agent_trace_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PENDING_APPROVAL',
                decided_by TEXT,
                decided_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id INTEGER,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                severity TEXT NOT NULL DEFAULT 'INFO',
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id INTEGER,
                rating INTEGER NOT NULL,
                on_time INTEGER NOT NULL DEFAULT 1,
                comment TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                shift TEXT NOT NULL,
                phone TEXT NOT NULL,
                channel TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            )
        """)

        seed_users = [
            ("admin", "Rescue Operator", "OPERATOR", hash_password("rescue123")),
            ("manager@rescuedesk.pk", "Command Manager", "OPERATOR", hash_password("admin123")),
            ("reporter@rescuedesk.pk", "Field Reporter", "REPORTER", hash_password("user123")),
        ]
        for uname, fname, role, pw_hash in seed_users:
            conn.execute(
                "INSERT OR IGNORE INTO users (username, full_name, role, password_hash) VALUES (?, ?, ?, ?)",
                (uname, fname, role, pw_hash),
            )

        if conn.execute("SELECT COUNT(*) FROM admin_contacts").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO admin_contacts (name, shift, phone, channel, active) VALUES (?, ?, ?, ?, 1)",
                [
                    ("Duty Officer (HQ)", "Morning (08:00 - 16:00)", "1122 / +92-51-0000001", "Radio Ch-1 & Phone"),
                    ("Night Command Lead", "Evening/Night (16:00 - 08:00)", "1122 / +92-51-0000002", "Hotline & WhatsApp"),
                ],
            )
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for u in ALL_UNITS:
            conn.execute(
                "INSERT OR IGNORE INTO units (unit_name, status, assigned_code, updated_at) VALUES (?, 'AVAILABLE', NULL, ?)",
                (u, now),
            )


init_db()

app = FastAPI(title="RescueDesk AI — Multi-Agent Emergency Response", version="4.1.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


class LoginRequest(BaseModel):
    username: str
    password: str
    role: Optional[str] = None


class RegisterRequest(BaseModel):
    full_name: str
    email: str
    password: str
    role: str = "REPORTER"


class DecisionRequest(BaseModel):
    decision: str


class VoiceParseRequest(BaseModel):
    transcript: str


class FeedbackRequest(BaseModel):
    rating: int
    on_time: bool = True
    comment: str = ""


class AdminContactRequest(BaseModel):
    name: str
    shift: str
    phone: str
    channel: str = "Phone & Radio"


def get_current_user(request: Request) -> Optional[Dict[str, str]]:
    token = request.cookies.get("rd_session")
    if not token:
        return None
    cutoff = (datetime.now() - timedelta(hours=SESSION_TTL_HOURS)).strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT u.username, u.full_name, u.role
            FROM sessions s JOIN users u ON s.username = u.username
            WHERE s.token = ? AND s.created_at >= ?
            """,
            (token, cutoff),
        ).fetchone()
    return dict(row) if row else None


@app.get("/")
def root():
    dashboard_path = os.path.join(TEMPLATES_DIR, "dashboard.html")
    if os.path.exists(dashboard_path):
        return FileResponse(dashboard_path)
    return FileResponse(os.path.join(TEMPLATES_DIR, "login.html"))


@app.get("/login")
def login_page():
    dashboard_path = os.path.join(TEMPLATES_DIR, "dashboard.html")
    if os.path.exists(dashboard_path):
        return FileResponse(dashboard_path)
    return FileResponse(os.path.join(TEMPLATES_DIR, "login.html"))


@app.post("/api/v1/auth/register")
def register_user(payload: RegisterRequest):
    email = payload.email.strip().lower()
    role = (payload.role or "REPORTER").strip().upper()
    if role not in ("REPORTER", "OPERATOR"):
        role = "REPORTER"
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    with get_conn() as conn:
        exists = conn.execute("SELECT 1 FROM users WHERE LOWER(username) = ?", (email,)).fetchone()
        if exists:
            raise HTTPException(status_code=409, detail="Account already exists")
        conn.execute(
            "INSERT INTO users (username, full_name, role, password_hash) VALUES (?, ?, ?, ?)",
            (email, payload.full_name.strip(), role, hash_password(payload.password)),
        )
    return {"ok": True, "user": {"username": email, "full_name": payload.full_name.strip(), "role": role}}


@app.post("/api/v1/auth/login")
def login(payload: LoginRequest):
    username = payload.username.strip().lower()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE LOWER(username) = ?", (username,)).fetchone()
        if not row or not verify_password(payload.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid username or password")
        if payload.role:
            requested_role = payload.role.strip().upper()
            db_role = (row["role"] or "").upper()
            compatible = (
                (requested_role == "OPERATOR" and db_role in ("OPERATOR", "DISPATCHER", "ADMIN"))
                or (requested_role == db_role)
            )
            if not compatible:
                raise HTTPException(status_code=403, detail=f"Account belongs to {db_role} role")
        token = secrets.token_hex(24)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("INSERT INTO sessions (token, username, created_at) VALUES (?, ?, ?)", (token, row["username"], now))
    user = {"username": row["username"], "full_name": row["full_name"], "role": row["role"]}
    res = JSONResponse({"ok": True, "user": user})
    res.set_cookie(
        "rd_session",
        token,
        httponly=True,
        samesite="lax",
        max_age=SESSION_TTL_HOURS * 3600,
    )
    return res


@app.post("/api/v1/auth/logout")
def logout(request: Request):
    token = request.cookies.get("rd_session")
    if token:
        with get_conn() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    res = JSONResponse({"ok": True})
    res.delete_cookie("rd_session")
    return res


@app.get("/api/v1/auth/me")
def auth_me(request: Request):
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return {"user": user}


@app.get("/api/v1/meta")
def get_meta():
    with open(os.path.join(BASE_DIR, "models", "metadata.json"), "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/v1/voice/parse")
def parse_voice(req: VoiceParseRequest):
    return extract_call_fields(req.transcript)


@app.get("/api/v1/units")
def list_units():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM units ORDER BY unit_name ASC").fetchall()
    return {"items": [dict(r) for r in rows]}


@app.post("/api/v1/units/{unit_name}/release")
def release_unit(unit_name: str):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE units SET status = 'AVAILABLE', assigned_code = NULL, updated_at = ? WHERE unit_name = ?",
            (now, unit_name),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Unit not found")
    return {"ok": True, "unit_name": unit_name, "status": "AVAILABLE"}


@app.post("/api/v1/incidents")
async def submit_incident(
    zone: str = Form("Nullah Leh Basin"),
    source: str = Form("Phone Call"),
    water_level_m: float = Form(0.2),
    rainfall_mm_h: float = Form(0.0),
    temp_c: float = Form(72.0),
    smoke_aqi: float = Form(290.0),
    structural_risk: float = Form(0.55),
    trapped_count: int = Form(2),
    note: str = Form(""),
    photo: Optional[UploadFile] = File(None),
):
    saved_filename = None
    saved_path = None
    if photo and photo.filename:
        ext = os.path.splitext(photo.filename)[1].lower()
        if ext not in ALLOWED_MEDIA_EXTS:
            ext = ".jpg"
        saved_filename = f"{uuid.uuid4().hex}{ext}"
        saved_path = os.path.join(UPLOAD_DIR, saved_filename)
        content = await photo.read()
        with open(saved_path, "wb") as f:
            f.write(content)

    result = run_agent_pipeline(
        {
            "zone": zone,
            "source": source,
            "water_level_m": water_level_m,
            "rainfall_mm_h": rainfall_mm_h,
            "temp_c": temp_c,
            "smoke_aqi": smoke_aqi,
            "structural_risk": structural_risk,
            "trapped_count": trapped_count,
            "note": note,
        },
        image_path=saved_path,
    )

    ten_min_ago = (datetime.now() - timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        dup = conn.execute(
            """
            SELECT code FROM incidents
            WHERE zone = ? AND hazard_type = ? AND status = 'PENDING_APPROVAL' AND created_at >= ?
            ORDER BY id DESC LIMIT 1
            """,
            (result["zone"], result["hazard_type"], ten_min_ago),
        ).fetchone()
        if dup:
            return {
                "ok": False,
                "duplicate": True,
                "existing_code": dup[0],
                "message": f"Duplicate guard: {dup[0]} is already pending for {result['zone']} ({result['hazard_type']}).",
            }
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur = conn.execute(
            """
            INSERT INTO incidents (
                code, created_at, source, zone, hazard_type, note, image_filename, visual_cue,
                is_authentic, authenticity_pct, severity, confidence_pct, recommended_unit,
                eta_minutes, approval_prompt, agent_trace_json, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_APPROVAL')
            """,
            (
                "TEMP",
                now,
                result["source"],
                result["zone"],
                result["hazard_type"],
                note,
                saved_filename,
                result["visual_cue"],
                1 if result["is_authentic"] else 0,
                result["authenticity_pct"],
                result["severity"],
                result["confidence_pct"],
                result["recommended_unit"],
                result["eta_minutes"],
                result["approval_prompt"],
                json.dumps(result["agent_trace"]),
            ),
        )
        row_id = cur.lastrowid
        code = f"RD-{row_id:04d}"
        conn.execute("UPDATE incidents SET code = ? WHERE id = ?", (code, row_id))
        conn.execute(
            """
            INSERT INTO notifications (incident_id, title, message, severity, is_read, created_at)
            VALUES (?, ?, ?, ?, 0, ?)
            """,
            (
                row_id,
                f"New {result['hazard_type'].upper()} Alert ({code})",
                f"{result['zone']} — Severity: {result['severity']} | Unit: {result['recommended_unit']}",
                result["severity"],
                now,
            ),
        )

    return {"ok": True, "duplicate": False, "id": row_id, "code": code, **result}


@app.get("/api/v1/incidents")
def list_incidents(status: Optional[str] = None, limit: int = 50):
    with get_conn() as conn:
        if status and status != "ALL":
            rows = conn.execute("SELECT * FROM incidents WHERE status = ? ORDER BY id DESC LIMIT ?", (status, limit)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM incidents ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        all_statuses = [r[0] for r in conn.execute("SELECT status FROM incidents").fetchall()]

    items = []
    for r in rows:
        d = dict(r)
        raw_trace = d.pop("agent_trace_json", "[]")
        try:
            d["agent_trace"] = json.loads(raw_trace) if raw_trace else []
        except Exception:
            d["agent_trace"] = []
        d["image_url"] = f"/uploads/{d['image_filename']}" if d.get("image_filename") else None
        d.setdefault("location", d.get("zone", "Pakistan"))
        d.setdefault("hazard", d.get("hazard_type", "security"))
        d.setdefault("unit", d.get("recommended_unit", "Pending"))
        items.append(d)

    return {
        "count": len(items),
        "pending_count": all_statuses.count("PENDING_APPROVAL"),
        "dispatched_count": all_statuses.count("DISPATCHED"),
        "rejected_count": all_statuses.count("REJECTED"),
        "items": items,
    }


@app.post("/api/v1/incidents/{incident_id}/decide")
def decide_incident(incident_id: str, req: DecisionRequest, request: Request):
    if not incident_id.isdigit():
        raise HTTPException(
            status_code=400,
            detail="Demo/local incident IDs are client-side only; dispatch a database-backed incident.",
        )
    inc_id = int(incident_id)
    user = get_current_user(request)
    actor = user["username"] if user else "operator"
    decision = (req.decision or "").strip().upper()
    if decision in ("APPROVE", "DISPATCH"):
        new_status = "DISPATCHED"
    elif decision == "REJECT":
        new_status = "REJECTED"
    elif decision in ("RESOLVE", "RESOLVED"):
        new_status = "RESOLVED"
    else:
        raise HTTPException(status_code=400, detail="Decision must be DISPATCH, REJECT, or RESOLVE")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        row = conn.execute("SELECT code, recommended_unit FROM incidents WHERE id = ?", (inc_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Incident not found")
        code, unit_name = row["code"], row["recommended_unit"]
        conn.execute(
            "UPDATE incidents SET status = ?, decided_by = ?, decided_at = ? WHERE id = ?",
            (new_status, actor, now, inc_id),
        )
        if new_status == "DISPATCHED":
            conn.execute(
                "UPDATE units SET status = 'DEPLOYED', assigned_code = ?, updated_at = ? WHERE unit_name = ?",
                (code, now, unit_name),
            )
        elif new_status == "RESOLVED":
            conn.execute(
                "UPDATE units SET status = 'AVAILABLE', assigned_code = NULL, updated_at = ? WHERE assigned_code = ?",
                (now, code),
            )
    return {"ok": True, "id": inc_id, "status": new_status, "decided_by": actor, "decided_at": now}


@app.get("/api/v1/incidents/export.csv")
def export_csv():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT code, created_at, source, zone, hazard_type, authenticity_pct, severity, confidence_pct, recommended_unit, eta_minutes, status, decided_by, decided_at FROM incidents ORDER BY id DESC"
        ).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["code", "created_at", "source", "zone", "hazard_type", "authenticity_pct", "severity", "confidence_pct", "recommended_unit", "eta_minutes", "status", "decided_by", "decided_at"])
    for r in rows:
        writer.writerow([r[k] for k in r.keys()])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=rescuedesk_audit_log.csv"},
    )


@app.get("/api/v1/geo/config")
def get_geo_config():
    return {
        "markers": INCIDENT_MARKERS,
        "cities": PAKISTAN_CITIES,
        "facilities": FACILITIES,
    }


@app.get("/api/v1/dispatch/nearby")
def get_nearby_dispatch(hazard: str, lat: float, lon: float):
    marker = INCIDENT_MARKERS.get(hazard.lower(), INCIDENT_MARKERS["security"])
    activated = activate_nearby_facilities(hazard, lat, lon)
    return {
        "hazard": hazard,
        "marker": marker,
        "location": {"lat": lat, "lon": lon},
        "activated_facilities": activated,
    }


@app.get("/api/v1/dashboard/summary")
def get_dashboard_summary(period: str = "all"):
    now = datetime.now()
    where_clause = ""
    params = ()

    if period == "daily":
        since = (now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        where_clause = "WHERE created_at >= ?"
        params = (since,)
    elif period == "weekly":
        since = (now - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
        where_clause = "WHERE created_at >= ?"
        params = (since,)
    elif period == "monthly":
        since = (now - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
        where_clause = "WHERE created_at >= ?"
        params = (since,)

    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT status, COUNT(*) as cnt FROM incidents {where_clause} GROUP BY status",
            params,
        ).fetchall()

    counts = {str(r["status"]).upper(): r["cnt"] for r in rows}
    pending = counts.get("PENDING_APPROVAL", 0) + counts.get("PENDING", 0)
    dispatched = counts.get("DISPATCHED", 0)
    resolved = counts.get("RESOLVED", 0) + counts.get("CLOSED", 0)
    rejected = counts.get("REJECTED", 0)
    total = sum(counts.values())
    active = pending + dispatched

    return {
        "period": period,
        "total_emergencies": total,
        "active_emergencies": active,
        "resolved_emergencies": resolved,
        "pending": pending,
        "dispatched": dispatched,
        "rejected": rejected,
    }


@app.get("/api/v1/dashboard/incidents")
def get_dashboard_incidents(period: str = "all", status: Optional[str] = None):
    now = datetime.now()
    clauses = []
    params = []

    if period == "daily":
        clauses.append("created_at >= ?")
        params.append((now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"))
    elif period == "weekly":
        clauses.append("created_at >= ?")
        params.append((now - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S"))
    elif period == "monthly":
        clauses.append("created_at >= ?")
        params.append((now - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S"))

    if status and status.upper() != "ALL":
        clauses.append("UPPER(status) = ?")
        params.append(status.upper())

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM incidents {where_sql} ORDER BY id DESC LIMIT 200",
            tuple(params),
        ).fetchall()

    items = []
    for r in rows:
        d = dict(r)
        d.setdefault("location", d.get("zone", "Pakistan"))
        d.setdefault("hazard", d.get("hazard_type", "security"))
        d.setdefault("unit", d.get("recommended_unit", "Pending"))
        items.append(d)

    return {"period": period, "count": len(items), "incidents": items}


@app.get("/api/v1/notifications")
def list_notifications(unread_only: bool = False, limit: int = 30):
    with get_conn() as conn:
        if unread_only:
            rows = conn.execute(
                "SELECT * FROM notifications WHERE is_read = 0 ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM notifications ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        unread_count = conn.execute(
            "SELECT COUNT(*) FROM notifications WHERE is_read = 0"
        ).fetchone()[0]
    return {"unread_count": unread_count, "items": [dict(r) for r in rows]}


@app.post("/api/v1/notifications/read-all")
def mark_notifications_read():
    with get_conn() as conn:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE is_read = 0")
    return {"ok": True}


@app.post("/api/v1/incidents/{incident_id}/feedback")
def submit_feedback(incident_id: str, req: FeedbackRequest):
    if req.rating < 1 or req.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    inc_id = int(incident_id) if incident_id.isdigit() else None
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO feedback (incident_id, rating, on_time, comment, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (inc_id, req.rating, 1 if req.on_time else 0, req.comment.strip(), now),
        )
    return {"ok": True, "incident_id": incident_id, "rating": req.rating, "on_time": req.on_time}


@app.get("/api/v1/feedback")
def list_feedback(limit: int = 50):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM feedback ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        stats = conn.execute(
            "SELECT COUNT(*) as total, COALESCE(AVG(rating), 0) as avg_rating, COALESCE(AVG(on_time), 0) as on_time_rate FROM feedback"
        ).fetchone()
    return {
        "total": stats["total"],
        "avg_rating": round(float(stats["avg_rating"]), 2),
        "on_time_pct": round(float(stats["on_time_rate"]) * 100, 1),
        "items": [dict(r) for r in rows],
    }


@app.get("/api/v1/admin/contacts")
def list_admin_contacts():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM admin_contacts WHERE active = 1 ORDER BY id ASC"
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@app.post("/api/v1/admin/contacts")
def add_admin_contact(req: AdminContactRequest):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO admin_contacts (name, shift, phone, channel, active) VALUES (?, ?, ?, ?, 1)",
            (req.name.strip(), req.shift.strip(), req.phone.strip(), req.channel.strip()),
        )
    return {"ok": True, "id": cur.lastrowid}