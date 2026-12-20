# **RescueDesk AI v4 — Product Requirements Document** 

**Version:** 4.0  
**Last Updated:** December 20, 2026  
**Project Type:** Unified Agentic Emergency Response & Geo-Dispatch Command Platform (Pakistan)  
**Author / Owner:** Taimoor Ahmed Dhanyal

# **1\. Executive Summary**

RescueDesk AI v4 is an end-to-end, AI-assisted emergency command and dispatch web application designed for rapid emergency intake, verification, geospatial visualization, and human-in-the-loop (HITL) unit dispatch across Pakistan. It integrates a bilingual (Urdu/English) Voice Emergency Agent, rule-based report authenticity scoring, Haversine-based nearest facility activation (Fire, Police, Hospital), live admin notifications, post-incident user feedback, and daily/weekly/monthly reporting.

# **2\. Goals & Non-Goals**

## **Goals**

* Reduce emergency intake-to-dispatch latency via automated voice extraction and triage.  
* Filter out prank or low-credibility reports using automated authenticity scoring (LIKELY\_TRUE, NEEDS\_REVIEW, LIKELY\_FAKE).  
* Provide interactive Pakistan-wide geospatial incident mapping with colored hazard markers and dotted route lines to nearest response units.  
* Maintain strict Human-in-the-Loop (HITL) approval before dispatching units.  
* Enable real-time operational tracking through KPIs, search, notifications, feedback, and CSV exports.

## **Non-Goals**

* Fully autonomous unit dispatch without human operator approval.  
* Live hardware IoT / GSM telecom tower integration in v4 (voice relies on browser Web Speech API and manual fallback).

# **3\. Target Users & Roles**

* **Emergency Caller / Citizen:** Reports incidents via phone/voice transcript (Urdu or English) or manual form with GPS/city coordinates, and submits post-response feedback.  
* **Duty Officer / Dispatcher (Admin):** Logs into the command dashboard, reviews AI triage outputs and authenticity scores, approves or rejects dispatches, monitors notifications, releases deployed units, and exports audit logs.

# **4\. System Architecture & Tech Stack**

* **Backend:** Python, FastAPI (main.py), SQLite database (rescuedesk.db).  
* **AI / Dispatch Modules:** app.agents.pipeline (run\_agent\_pipeline, ZONE\_DIRECTORY), app.agents.voice\_agent (extract\_call\_fields), app.geo\_dispatch (INCIDENT\_MARKERS, PAKISTAN\_CITIES, FACILITIES, activate\_nearby\_facilities).  
* **Frontend:** HTML5, CSS3 (static/css/styles.css), Vanilla JavaScript (static/js/app.js, static/js/login.js, static/js/voice.js), Leaflet.js \+ OpenStreetMap tiles, Web Speech API (SpeechRecognition & SpeechSynthesis).  
* **Security:** PBKDF2-HMAC-SHA256 salted password hashing and HTTP-only session cookies (rd\_session).

# **5\. Core Functional Requirements (Updated v4)**

| Feature Module | Description & Behavior |
| :---- | :---- |
| **Voice Emergency Agent (Urdu/English)** | Live mic capture (ur-PK / en-US), automatic hazard/city extraction, spoken auto-reply, and one-click submission. |
| **Authenticity Scoring** | Rule-based check using Pakistan geographic bounds, description length, actionable keywords, and prank keyword detection; outputs score percentage and verdict. |
| **Duplicate Guard** | Blocks duplicate pending reports in the same zone and hazard type within a 10-minute window. |
| **Pakistan Map & Proximity Routing** | Interactive Leaflet map centered on Pakistan with color-coded hazard markers (flood, fire, accident, earthquake, medical, security) and dotted route polylines to nearest Fire, Police, and Hospital units. |
| **HITL Dispatch Queue** | Pending approval queue with one-click Approve / Dispatch and Reject actions that update unit status (AVAILABLE \<-\> DEPLOYED). |
| **Period Reports & KPIs** | All Time, Daily, Weekly, and Monthly filters updating KPI cards (Total, Active, Resolved, Pending, Dispatched, Rejected) and CSV export. |
| **Dashboard Search (New in v4)** | Real-time client-side search across ID, code, hazard, city, location, status, and assigned unit. |
| **Admin Notifications (New in v4)** | Alert bell counter polling every 15 seconds, expandable alert panel, and Mark All Read functionality backed by the notifications SQLite table. |
| **User Feedback System (New in v4)** | 1–5 star rating, timeliness flag (on\_time), comment submission, average rating, and on-time percentage stats backed by the feedback table. |
| **Admin Contact Info (New in v4)** | Shift-based emergency escalation contacts directory backed by the admin\_contacts table. |
| **Demo Mode Fallback** | One-click Load Demo Data (Pakistan) button providing 6 pre-seeded incidents across Lahore, Islamabad, Karachi, Quetta, Peshawar, and Multan for live testing. |

# **6\. Database Schema (SQLite)**

1. **users**: id, username, full\_name, role, password\_hash  
2. **sessions**: token, username, created\_at  
3. **units**: unit\_name, status, assigned\_code, updated\_at  
4. **incidents**: id, code, created\_at, source, zone, hazard\_type, note, image\_filename, visual\_cue, is\_authentic, authenticity\_pct, severity, confidence\_pct, recommended\_unit, eta\_minutes, approval\_prompt, agent\_trace\_json, status, decided\_by, decided\_at  
5. **notifications**: id, incident\_id, title, message, severity, is\_read, created\_at  
6. **feedback**: id, incident\_id, rating, on\_time, comment, created\_at  
7. **admin\_contacts**: id, name, shift, phone, channel, active

# **7\. API Endpoints Summary**

| Domain | Method & Endpoint | Description |
| :---- | :---- | :---- |
| **Authentication** | POST /api/v1/auth/login | Authenticates dispatcher credentials; sets session cookie. |
|  | POST /api/v1/auth/logout | Clears dispatcher session cookie and token. |
|  | GET /api/v1/auth/me | Retrieves profile of currently authenticated user. |
| **Voice & Metadata** | GET /api/v1/meta | Returns system metadata and operational configuration. |
|  | POST /api/v1/voice/parse | Parses incoming transcript to extract hazard and location fields. |
| **Units** | GET /api/v1/units | Lists response units and operational availability. |
|  | POST /api/v1/units/{unit\_name}/release | Releases unit back to AVAILABLE status. |
| **Incidents** | POST /api/v1/incidents | Intake endpoint handling FormData/multipart incident reports. |
|  | GET /api/v1/incidents | Retrieves all registered incident records. |
|  | POST /api/v1/incidents/{incident\_id}/decide | Approves or rejects incident dispatch decision. |
|  | GET /api/v1/incidents/export.csv | Exports complete incident operational log to CSV. |
| **Geo & Dispatch** | GET /api/v1/geo/config | Retrieves Pakistan geospatial configurations and boundaries. |
|  | GET /api/v1/dispatch/nearby | Computes nearest emergency facilities via Haversine logic. |
| **Dashboard & Reports** | GET /api/v1/dashboard/summary | Aggregated counts for KPI display across time intervals. |
|  | GET /api/v1/dashboard/incidents | Filtered list of incidents based on reporting period. |
| **Notifications (v4)** | GET /api/v1/notifications | Returns active alerts and unread counts (polled 15s). |
|  | POST /api/v1/notifications/read-all | Marks all active alerts as read. |
| **Feedback (v4)** | POST /api/v1/incidents/{incident\_id}/feedback | Submits rating, timeliness, and user feedback notes. |
|  | GET /api/v1/feedback | Returns aggregated metrics and qualitative feedback logs. |
| **Admin Contacts (v4)** | GET /api/v1/admin/contacts | Fetches directory of shift escalation contacts. |
|  | POST /api/v1/admin/contacts | Adds or updates operational contact records. |

# **8\. File Structure & Frontend Wiring**

* **main.py**: FastAPI backend, database initialization (init\_db()), and all API routes.  
* **templates/dashboard.html**: Main command interface, map, forms, KPIs, search, notifications panel, feedback form, and admin contacts.  
* **templates/login.html**: Dispatcher login page.  
* **static/css/styles.css**: External stylesheet.  
* **static/js/app.js**: Dashboard search, notifications polling, feedback submission, and admin contacts loader.  
* **static/js/login.js**: Authentication logic.  
* **static/js/voice.js**: Voice recognition and transcript parsing logic.

# **9\. Recent Fixes & Technical Notes**

* **Fixed dashboard.html Form Submission:** Switched submitEmergency() from JSON payload to FormData to match FastAPI Form(...) parameters on POST /api/v1/incidents and prevent HTTP 422 errors.  
* **Fixed CSS Typo:** Corrected \- { box-sizing: border-box; } to \* { box-sizing: border-box; }.  
* **Database Cleanup:** Consolidated stray conn.execute(...) table creation blocks into init\_db() inside main.py.  
* **Separated JS Structure:** Placed the v4 search, notifications, feedback, and contacts functions inside static/js/app.js to match the existing project layout.

# **10\. Future Roadmap (v5)**

* Role-based access control (RBAC) for multiple dispatch centers.  
* WebSocket-based real-time push alerts replacing 15-second HTTP polling.  
* SMS / WhatsApp escalation gateway integration for on-duty admins.  
* Persistent photo/evidence analysis metrics on the Reports tab.

## **11\. Team Members**

| \# | Name | Email | Phone | LinkedIn |
| :---- | :---- | :---- | :---- | :---- |
| 1 | Taimoor Ahmed | taimoorahmeddhanyal@gmail.com | 03231595300 | [https\://www\.linkedin.com/in/taimoor-ahmed-9037b0290](https://www.linkedin.com/in/taimoor-ahmed-9037b0290) |
| 2 | Jannat Ul Mawa | janatsaqibnazir@gmail.com | 03159073071 | [https\://www\.linkedin.com/in/jannat-ul-mawa-606115457](https://www.linkedin.com/in/jannat-ul-mawa-606115457) |
| 3 | Muhammad Arsalan | arsalanayub694@gmail.com | 03255009063 | [https\://www\.linkedin.com/in/muhammad-arsalan-ayub-777b75355](https://www.linkedin.com/in/muhammad-arsalan-ayub-777b75355) |
| 4 | Kiran Asif | kiranasif1376@gmail.com | 03148955830 | [https\://www\.linkedin.com/in/kiran-asif-026601457](https://www.linkedin.com/in/kiran-asif-026601457) |
| 5 | Muqadas Dua | muqadasdua89@gmail.com | 03415232955 | — |
| 6 | Noor ul Ain Fatima | noorulain160808@gmail.com | 03335589585 | — |

