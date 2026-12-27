# DSP SMART SCHOOL - CLOUD TEST DEMO

This is a newly reconstructed **test-only** FastAPI build, not the earlier integrated ZIP. It has Admin login, read-only student access for accountant, admissions, payments and printable receipts. It does NOT include complete accounting, backups, session management, secure audit logs, accountant creation UI, or offline sync. Do not use real student data.

## Local test
Python 3.11+ recommended.

```
python -m pip install -r requirements.txt
```
Set `SESSION_SECRET` to a random string of 32+ characters, and `INITIAL_ADMIN_PASSWORD` to a unique 12+ character password in your own environment. Never commit them. Then:

```
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/login . Username: admin, password: the value of INITIAL_ADMIN_PASSWORD.

## Render test deploy
Upload extracted files to a **private** GitHub repository. Create a Render Python Web Service from the repo.
Build command: `pip install -r requirements.txt`
Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
Environment variables: `DATABASE_URL` = Render Postgres **internal** connection string; `SESSION_SECRET` = unique random secret (32+ chars); `INITIAL_ADMIN_PASSWORD` = unique password (12+ chars); `COOKIE_HTTPS` = `1`.
Never put passwords or URLs containing credentials in GitHub or screenshots. Configure environment variables in Render's secret settings.

Free Render Postgres expires; free web instances sleep and have ephemeral filesystems. Do not use SQLite on free Render hosting. Only use dummy data. This demo is not production-ready and should be reviewed, tested and hardened before handling real records.
