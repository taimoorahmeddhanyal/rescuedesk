# RescueDesk v4 — Agentic Emergency Response & Human-in-the-Loop Dispatch

Production-structured hackathon project built with **FastAPI**, **scikit-learn**, **Pillow**, **SQLite**, **Web Speech API**, and **pytest**.

## Key Upgrades in v4
- **Persistent SQLite sessions & PBKDF2-HMAC password hashing** (`app/main.py`).
- **5-fold stratified CV & model benchmark** (`training/train.py` -> `app/models/metadata.json`).
- **Voice Agent + multi-modal intake** (`app/agents/voice_agent.py`, `app/static/js/voice.js`).
- **Human-in-the-loop approval queue**, duplicate guard, unit readiness (`AVAILABLE`/`DEPLOYED`), status filters, and CSV audit export.
- **Automated API test suite** (`tests/test_api.py`).

## Run & Test
```bash
pip install -r requirements.txt
python training/train.py
pytest -q
uvicorn app.main:app --reload
```
Default login: `admin` / `rescue123`.
