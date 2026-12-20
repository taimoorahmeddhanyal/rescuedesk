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
