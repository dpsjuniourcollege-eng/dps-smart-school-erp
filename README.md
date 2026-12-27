# DSP SMART SCHOOL - Professional UI / Admission Upgrade (TEST ONLY)

This is an additive upgrade for the earlier simple FastAPI test build. It provides blue sidebar dashboard, school logo, comprehensive student admission, student photo only, search, edit, printable admission, fee entry and printable receipt. It preserves existing `users`, `students`, `payments` tables and adds new student fields using additive SQL ALTER TABLE statements. Back up the database before deployment and test with dummy data. This is NOT a production-ready school ERP.

## Deploy to existing Render service
1. Back up/export your test database. Use the **same existing private GitHub repository** connected to Render, rather than creating a new service. Extract this ZIP and upload its CONTENTS to the repository root, replacing existing app/main.py and requirements.txt. Preserve directory structure (`app/main.py`, `app/logo.jpeg`). Do not upload ZIP as-is.
2. Render Web Service: Python; build command `pip install -r requirements.txt`; start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
3. Existing Render environment variables must remain: `DATABASE_URL` (Postgres internal URL), `SESSION_SECRET` (random 32+ characters), `INITIAL_ADMIN_PASSWORD` (only used when first admin is created), `COOKIE_HTTPS=1`.
4. Deploy and verify /health, /login, /students, /students/new, /payments, and a dummy printable receipt.

Do not publish secrets, passwords, DB URLs or real student records in GitHub. Photos are stored in Postgres in this testing version, not in ephemeral Render filesystem. Only one student photo is supported; no parent photos. Photo max 2MB JPG/PNG.

## Important limits
- Existing basic payment model is preserved, but there is no fee schedule, pending balance, accountant creation interface, audit log, CSRF defense, rate limiting, automated backups, complete academic-session administration, or offline sync.
- The migration is intentionally simple and should be reviewed before real-world use. Do not use real personal or financial data.
- Free Render PostgreSQL has expiry; make a backup before deploying and keep only dummy data.
