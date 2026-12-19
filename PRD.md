# **Product Requirements Document (PRD): RescueDesk v4**

* **Project Name:** RescueDesk  
* **Version:** 4.0.0  
* **Team:** Taimoor Ahmed, Jannat Ul Mawa, Muhammad Arsalan, Kiran Asif, Muqadas Dua, Noor ul Ain Fatima  
* **Event:** Pak Angels Generative & Agentic AI Training — Cohort 12 Mid-Term Hackathon  
* **Date:** December 2026  
* **Repository:** [https\://github.com/taimoorahmeddhanyal/rescuedesk](https://github.com/taimoorahmeddhanyal/rescuedesk)  
* **Default Demo Login:** admin / rescue123

# **Section 1: Problem Statement**

Emergency control rooms handle high-stress, unstructured inputs such as phone calls, text notes, field photos, and sensor alerts. Three common failure modes delay life-saving responses:

* **Slow Manual Triage:** Operators must listen or read, assess severity, and select the right unit under pressure.  
* **Prank & Duplicate Noise:** False alarms and repeated calls for the same zone clutter dispatch queues and waste scarce rescue units.  
* **Lack of Auditability:** Without persistent unit tracking and operator approval logs, teams lose visibility into who approved what and when.

# **Section 2: Solution Overview**

RescueDesk is a full-stack emergency response and human-in-the-loop dispatch web platform. Incoming voice calls, text reports, telemetry, and optional photo evidence pass through a 4-agent pipeline (Intake, Authenticity, Triage, Dispatch) that verifies the report, predicts severity using trained machine learning models, checks for duplicates, and sends one single approval notification to the operator:"Verified Fire incident at I-9 Industrial Sector. Severity: P1 \- Critical. Should I dispatch Fire Truck \#04 now? (ETA \~4 min)"

The AI never dispatches autonomously—a signed-in operator always makes the final Dispatch or Reject decision.

# **Section 3: Target Users**

* **Emergency Control Room Operators / Dispatchers:** Need fast triage, duplicate suppression, and one-click dispatch confirmation with audio alerts.  
* **Duty Officers / Supervisors:** Need live unit readiness visibility (AVAILABLE / DEPLOYED) and exportable CSV audit logs.

# **Section 4: Core Features & Functional Requirements**

* **Authentication & Persistent Sessions:** SQLite-backed session tokens with salted PBKDF2-HMAC-SHA256 password hashing.  
* **Multi-Modal Intake & Voice Agent:**  
  * Accepts voice calls (Web Speech API), text transcripts, telemetry inputs, and optional photo uploads (Pillow visual cue scanning for flame, smoke, and standing water).  
  * Voice parser endpoint extracts location zone, water, rain, temperature, smoke levels, structural risk, and trapped count from call transcripts.  
  * Text-to-speech announces new approval prompts with mute and replay controls.  
* **4-Agent AI Pipeline:**  
  1. **Intake Agent:** Normalizes call, text, and telemetry inputs and inspects attached photos.  
  2. **Authenticity Agent:** Scores report genuineness using a Random Forest model plus text and image cues.  
  3. **Triage Agent:** Predicts severity (P1 Critical, P2 High, P3 Moderate) with class probabilities.  
  4. **Dispatch Agent:** Checks the duplicate guard and prepares the single approval prompt with unit and ETA.  
* **10-Minute Duplicate Guard:** Prevents repeat pending incidents for the same zone and hazard within 10 minutes.  
* **Live Rescue Unit Readiness:** Tracks units in SQLite (AVAILABLE / DEPLOYED). Approving a dispatch flips the unit to DEPLOYED, and operators can release it back to AVAILABLE.  
* **Audit Log & Export:** Filterable incident history (All, Pending, Dispatched, Rejected) with one-click CSV export.

# **Section 5: ML Models & Evaluation Metrics**

Trained on 1,800 synthetic, noise-injected records with 5-fold stratified cross-validation:

| Task | Model | Test Accuracy | Macro F1 | 5-Fold CV Macro F1 |
| :---- | :---- | :---- | :---- | :---- |
| Severity Triage | Random Forest (Selected) | 82.78% | 82.70% | 82.76% |
| Severity Triage | Gradient Boosting | 81.11% | 80.84% | 81.51% |
| Severity Triage | Logistic Regression | 80.00% | 80.04% | 82.09% |
| Authenticity | Random Forest | 98.06% | 96.65% | — |

*Note: Authenticity test set: 360 samples (60 TN, 5 FP, 2 FN, 293 TP).*

# **Section 6: Tech Stack & Architecture**

* **Backend:** FastAPI, Uvicorn, Pydantic  
* **ML & Vision:** scikit-learn, pandas, NumPy, Pillow  
* **Database:** SQLite (users, sessions, units, incidents)  
* **Frontend:** Modular HTML, CSS, JavaScript, and Web Speech API  
* **Testing & Deployment:** pytest API suite and Dockerfile

# **Section 7: Known Limitations & Future Roadmap**

* **Current Scope Disclosure:** The 1,800-row training dataset is synthetic (with realistic noise and class overlap), and the 4-agent workflow uses structured local orchestration rather than autonomous tool-using LLMs.  
* **Next Phase:**  
  * Integrate live field telemetry and real historical dispatch datasets.  
  * Upgrade voice dialogue handling to tool-using LLM agents.  
  * Add live GIS map routing and real-time GPS ETA calculation.

# **Section 8: Team Members**

| \# | Name | Email | Phone | LinkedIn |
| :---- | :---- | :---- | :---- | :---- |
| 1 | Taimoor Ahmed | taimoorahmeddhanyal@gmail.com | 03231595300 | [https\://www\.linkedin.com/in/taimoor-ahmed-9037b0290](https://www.linkedin.com/in/taimoor-ahmed-9037b0290) |
| 2 | Jannat Ul Mawa | janatsaqibnazir@gmail.com | 03159073071 | [https\://www\.linkedin.com/in/jannat-ul-mawa-606115457](https://www.linkedin.com/in/jannat-ul-mawa-606115457) |
| 3 | Muhammad Arsalan | arsalanayub694@gmail.com | 03255009063 | [https\://www\.linkedin.com/in/muhammad-arsalan-ayub-777b75355](https://www.linkedin.com/in/muhammad-arsalan-ayub-777b75355) |
| 4 | Kiran Asif | kiranasif1376@gmail.com | 03148955830 | [https\://www\.linkedin.com/in/kiran-asif-026601457](https://www.linkedin.com/in/kiran-asif-026601457) |
| 5 | Muqadas Dua | muqadasdua89@gmail.com | 0341 5232955 | — |
| 6 | Noor ul Ain Fatima | noorulain160808@gmail.com | 03335589585 | — |

