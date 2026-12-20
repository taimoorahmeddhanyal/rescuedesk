<div align="center">

# 🚨 RescueDesk v4
### Unified Agentic Emergency Command & Dispatch System

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Leaflet](https://img.shields.io/badge/Leaflet-Interactive_Map-199900?style=for-the-badge&logo=leaflet&logoColor=white)](https://leafletjs.com)
[![Voice AI](https://img.shields.io/badge/Voice_Agent-Urdu_%7C_English-0F172A?style=for-the-badge)](#-key-features)

An AI-assisted emergency triage, verification, and dispatch dashboard built for **Pakistan**.  
Combines **Voice Intake (Urdu/English)**, **Rule-Based Authenticity Scoring**, **Live Geospatial Mapping**, and **Human-in-the-Loop (HITL)** operator approvals.

</div>

---

## ✨ Key Features

| Module | What It Does |
| :--- | :--- |
| 🎙️ **Live Voice Agent** | Captures Urdu (`ur-PK`) & English (`en-US`) speech, detects hazard/city, auto-fills the form, and replies via Text-to-Speech. |
| 🛡️ **Authenticity Engine** | Scores incoming reports as `LIKELY_TRUE`, `NEEDS_REVIEW`, or `LIKELY_FAKE` using coordinates, detail quality, and prank-keyword checks. |
| 🗺️ **Pakistan Incident Map** | Interactive Leaflet map with color-coded hazard markers (**Fire, Flood, Accident, Earthquake, Medical, Security**) and click-to-capture coordinates. |
| 🚒 **Proximity Dispatch** | Calculates nearest **Fire, Police & Hospital** units and draws dotted response route lines with distance and ETA. |
| 👤 **HITL Approval Queue** | Keeps final **Dispatch / Reject** control with the human operator before deploying units. |
| 🔔 **Alerts & Search** | Global header search bar and toggleable admin notification panel accessible from any tab. |
| 📊 **Reports & Logs** | Daily / Weekly / Monthly filtering, CSV export, **User Feedback**, and **Admin Escalation Contacts** scoped cleanly inside the Reports tab. |

---

## 🏗️ Project Structure

```text
rescuedesk_v4/
├── app/
│   ├── main.py                  # FastAPI backend & API routes
│   ├── static/
│   │   └── js/
│   │       └── app.js           # Client state, search, alerts, feedback, contacts & demo merge
│   └── templates/
│       └── dashboard.html       # Unified command center UI & Leaflet map
├── PRD.md                       # Product Requirements Document
└── README.md
