# RescueDesk AI v4.1 — Product Requirements Document (PRD)

**Version:** v4.1 (Updated for Unified Geo-Dispatch, Voice Agent & HITL Gate)  
**Region Focus:** Pakistan Emergency Response Network  
**Status:** Production Ready / Demo Verified  

---

## 1. Executive Summary
RescueDesk AI v4.1 is a multi-agent emergency response command system designed to streamline emergency intake, verify report authenticity, route nearest response units across Pakistan, and keep human operators in final command through a Human-in-the-Loop (HITL) approval gate.

---

## 2. Core Functional Requirements

### 2.1 Live Voice Emergency Agent (Urdu & English)
- Supports browser-based speech recognition (`ur-PK` and `en-US`) with a manual text fallback.
- Automatically extracts hazard type (`fire`, `flood`, `accident`, `earthquake`, `medical`, `security`), city, coordinates, and incident description.
- Provides automated text and spoken (`speechSynthesis`) acknowledgment to the caller.

### 2.2 Authenticity Verification Engine
- Scores incoming reports on a `0.00–1.00` scale using:
  - Pakistan bounding-box coordinate validation (`23.5–37.2° N`, `60.8–77.8° E`).
  - Incident description detail length check.
  - Actionable hazard keyword detection (e.g., trapped, bleeding, building, highway).
  - Prank/test keyword filtering (e.g., prank, joke, mazak, fake).
- Assigns one of three verdicts: `LIKELY_TRUE`, `NEEDS_REVIEW`, or `LIKELY_FAKE`.

### 2.3 Pakistan Geo-Dispatch & Proximity Routing
- Interactive Leaflet map covering major Pakistan cities: Islamabad, Rawalpindi, Lahore, Karachi, Peshawar, Multan, Quetta, Faisalabad, and Sukkur.
- Color-coded hazard markers (`flood`, `fire`, `accident`, `earthquake`, `medical`, `security`).
- Clicking any incident marker activates and draws dashed route lines to the nearest **Fire**, **Police**, and **Hospital** facilities with distance (km) and ETA (minutes).

### 2.4 Human-in-the-Loop (HITL) Decision Gate
- All incoming incidents enter `PENDING_APPROVAL` status.
- Operators review authenticity badges and either **Approve / Dispatch** or **Reject** from the Command Queue or Incident Log table.
- Dispatched incidents automatically update the assigned unit status to `DEPLOYED`.

### 2.5 Period-Based Reporting & Audit Export
- Supports live filtering across **All Time**, **Daily**, **Weekly**, and **Monthly** reporting windows.
- Provides one-click CSV audit log export.

---

## 3. Updated Backend API Specification

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/geo/config` | Returns marker colors, Pakistan city coordinates, and emergency facility directory. |
| `GET` | `/api/v1/dispatch/nearby?hazard=&lat=&lon=` | Computes nearest Fire, Police, and Hospital units with distance and ETA. |
| `GET` | `/api/v1/dashboard/summary?period=` | Returns KPI counts (`total`, `active`, `resolved`, `pending`, `dispatched`, `rejected`). |
| `GET` | `/api/v1/dashboard/incidents?period=&status=` | Returns full incident list with normalized `location`, `hazard`, and `unit` fields. |
| `POST` | `/api/v1/incidents/{incident_id}/decide` | Unified HITL endpoint accepting `APPROVE`, `DISPATCH`, or `REJECT`. |
| `POST` | `/api/v1/voice/parse` | Parses raw call transcript into structured emergency fields. |
| `GET` | `/api/v1/incidents/export.csv` | Exports full emergency audit log as CSV. |

---

## 4. Architecture & Data Layer
- **Unified Database:** All core endpoints, HITL decision handlers, and dashboard reporting routes share a single SQLite database connection via `get_conn()` using `DB_PATH` (`RESCUEDESK_DB_PATH` environment variable supported).
- **Duplicate Guard:** Prevents duplicate `PENDING_APPROVAL` records for the same zone and hazard within a 10-minute window.
- **Session Auth:** Cookie-based session management (`rd_session`) with PBKDF2-HMAC-SHA256 password hashing.

---

## 5. Demo & Verification Flow
1. Load sample incidents via **Load Demo Data (Pakistan)** or submit a live call through the **Voice Agent**.
2. Inspect the **Authenticity Badge** (`LIKELY_TRUE`, `NEEDS_REVIEW`, `LIKELY_FAKE`).
3. Click any **map marker** to view dotted route lines to the nearest emergency stations.
4. Click **Approve / Dispatch** to trigger `/api/v1/incidents/{id}/decide` and switch between **Daily / Weekly / Monthly** report tabs.