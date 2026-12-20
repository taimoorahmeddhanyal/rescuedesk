<div align="center">

# 🚨 RescueDesk AI
### Multi-Agent Emergency Verification & Geo-Dispatch Platform

![Version](https://img.shields.io/badge/version-4.1.0-0d9488?style=for-the-badge)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?style=for-the-badge&logo=leaflet&logoColor=white)

**Automated emergency triaging with human-in-the-loop (HITL) dispatch for Pakistan.**  
Web Forms • Voice Agent (Urdu/English) • SMS Alerts • Proximity Station Routing

</div>

---

## ✨ Key Features

- **🔐 Unified Single-Card Role Auth:** One clean sign-in/sign-up card with **Admin (Operator)** and **Reporter** role switching + **Sign In / Sign Up** tabs. Secured with **PBKDF2-HMAC-SHA256** and **24-hour HTTP-only session cookies**.
- **🎙 Emergency Voice Agent:** Supports live browser speech recognition (`ur-PK` / `en-US`), automatic hazard extraction, form pre-fill, and optional voice reply.
- **🗺 Interactive Geo-Command Map:** Color-coded markers for Flood, Fire, Accident, Earthquake, Medical, and Security across major Pakistani cities (Islamabad, Rawalpindi, Lahore, Karachi, Peshawar, Multan, Quetta) with **dotted routing lines** to the nearest stations.
- **🤖 Multi-Agent AI Pipeline:** Evaluates report authenticity, predicts severity (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`), checks duplicates (**10-minute guard**), and recommends the nearest rescue unit.
- **⚡ HITL Approval Queue & Unit Lifecycle:** Operators review pending alerts to **Dispatch**, **Reject**, or **Mark Resolved** with automatic unit status updates (`DEPLOYED` → `AVAILABLE`).
- **📊 Live Analytics & Export:** Animated KPI cards, hazard donut chart, channel/status bar charts, global search (`/`), and one-click **CSV Audit Export**.
- **🛡 Media & API Guards:** Upload extension whitelist (`.jpg`, `.jpeg`, `.png`, `.webp`, `.mp4`, `.webm`, `.mov`), UUID filename renaming, and safe JSON trace parsing.
- **🔔 Notifications, Feedback & Escalation:** Unread alert polling, 1–5 star post-incident feedback with on-time tracking, and shift-based admin contacts.
- **🌙 Dark / Light Mode:** High-contrast dashboard theme persisted across reloads.

---

## 🏗 System Architecture

```text
[ Citizen / Caller / SMS ]
          │
          ▼
[ Web Dashboard / Voice Agent / Upload ]
          │
          ▼
[ FastAPI Backend (app/main.py) ]
          ├──► Auth & RBAC (PBKDF2 + 24h Sessions)
          ├──► Duplicate Guard (10-min window)
          ├──► AI Multi-Agent Pipeline (Severity + Authenticity)
          └──► Geo-Dispatch Engine (Haversine Distance)
          │
          ▼
[ SQLite Database + Uploads ] ──► [ Operator HITL Queue & Leaflet Map ]
```

---

## 🔑 Default Demo Credentials

| Role | Username / Email | Password |
| :--- | :--- | :--- |
| **Admin (Operator)** | `admin` | `rescue123` |
| **Command Manager** | `manager@rescuedesk.pk` | `admin123` |
| **Field Reporter** | `reporter@rescuedesk.pk` | `user123` |

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone <your-repo-url>
cd <your-repo-folder>
```

### 2. Install Dependencies
```bash
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
pip install fastapi uvicorn python-multipart pydantic
```

### 3. Run the Server
```bash
uvicorn app.main:app --reload
```
Open your browser and go to: **`http://127.0.0.1:8000`**

---

## 📁 Project Structure

```text
.
├── app/
│   ├── agents/
│   │   ├── pipeline.py         # Multi-agent AI verification & scoring
│   │   └── voice_agent.py      # Call transcript field extraction
│   ├── templates/
│   │   └── dashboard.html      # Unified Auth + Operator & Reporter Console
│   ├── static/                 # Static assets
│   ├── uploads/                # Uploaded photo/video evidence
│   ├── data/                   # SQLite database (rescuedesk.db)
│   ├── geo_dispatch.py         # Cities, stations & Haversine routing
│   └── main.py                 # FastAPI routes & DB initialization
├── PRD.md                      # Product Requirements Document
└── README.md                   # Project documentation
```

---

## 🛠 Key API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Create new Reporter/Operator account |
| `POST` | `/api/v1/auth/login` | Role-aware sign in (sets HTTP-only cookie) |
| `POST` | `/api/v1/auth/logout` | Clear active session |
| `GET` | `/api/v1/auth/me` | Fetch currently authenticated user |
| `POST` | `/api/v1/incidents` | Submit emergency report + optional media |
| `GET` | `/api/v1/incidents` | Fetch incidents with status filtering |
| `POST` | `/api/v1/incidents/{id}/decide` | `DISPATCH`, `REJECT`, or `RESOLVE` |
| `GET` | `/api/v1/units` | List all rescue units and live status |
| `POST` | `/api/v1/units/{unit_name}/release` | Release unit back to `AVAILABLE` |
| `GET` | `/api/v1/dispatch/nearby` | Find nearest emergency stations |
| `GET` | `/api/v1/dashboard/summary` | Period-based KPI aggregation |
| `GET` | `/api/v1/incidents/export.csv` | Export incident audit log as CSV |
| `POST` | `/api/v1/incidents/{id}/feedback` | Submit citizen response rating & comment |
| `GET` | `/api/v1/feedback` | View feedback logs and average rating |
| `GET` | `/api/v1/admin/contacts` | Fetch escalation contact directory |

---

## 🎬 Recommended Demo Flow
1. **Sign Up / Reporter:** Switch to *Sign in by Reporter* (or *Sign Up*), submit an emergency using the **Voice Agent** or **GPS + Photo/Video**.
2. **Operator Map:** Sign in as **Admin (`admin` / `rescue123`)**, view the pulsing marker on the Leaflet map, and click it to see dotted station routing lines.
3. **HITL Lifecycle:** In the Approval Queue, click **Dispatch** → **Mark Resolved** and verify unit release, then download the **CSV Audit Log**.

---

## 🧩 Troubleshooting & Notes
- **Browser Mic Unavailable:** Type the emergency transcript manually in the Voice Agent box and click **Extract & Reply**.
- **Custom DB Path:** Set `RESCUEDESK_DB_PATH` before starting Uvicorn if you want SQLite outside `app/data/rescuedesk.db`.
- **Full Spec:** See [`PRD.md`](./PRD.md) for the database schema, edge cases, and roadmap.

---


## 📄 License & Credits
Developed as an AI-assisted Emergency Response & Geo-Dispatch project using **FastAPI**, **Leaflet**, and **SQLite**.
