# DrishtiSetu website operations

The existing retinasathi-ai Vite frontend talks to FastAPI through same-origin routes. Nginx serves the production bundle. In development, export API_PROXY before starting Vite to override the loopback API target. The preview server uses the same proxy. Browser storage contains encrypted queued submissions and up to 50 synced summaries per account and facility.

Run the isolated example in the [README](../README.md) for synthetic demonstrations. No preconfigured user password or cloud service is required.

## PostgreSQL and Nginx

For a persistent local database, set POSTGRES_PASSWORD to a random hex value, JWT_SECRET to an independent high-entropy secret at least 32 characters long, and RECORD_KEY to a Fernet key. For a new installation only, this command creates a private root .env exclusively and refuses to overwrite an existing file.

```sh
backend/.venv/bin/python - <<'PY'
import os, secrets
from cryptography.fernet import Fernet
with os.fdopen(os.open(".env", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
    print("POSTGRES_PASSWORD=" + secrets.token_hex(32), file=f)
    print("JWT_SECRET=" + secrets.token_hex(48), file=f)
    print("RECORD_KEY=" + Fernet.generate_key().decode(), file=f)
PY
docker compose config --quiet
docker compose up --build -d
docker compose exec api python -m app.provision worker01 facility01 worker
```

Repeat provisioning with unique usernames for ophthalmologist, district and admin. Visit [localhost](http://127.0.0.1:8080). Compose binds only to loopback. It runs Alembic upgrade before API startup. Nginx limits login requests and upload size. It excludes the two unauthenticated legacy processing routes. Keep direct API ports private. The separate legacy backend/Dockerfile is for a trusted compiled MATLAB package only. Verify source and publisher before any build.

For a direct server setup copy backend/.env.example into an ignored backend/.env and supply DATABASE_URL using postgresql+psycopg, JWT_SECRET and RECORD_KEY. From backend run .venv/bin/alembic upgrade head, .venv/bin/alembic check and .venv/bin/python -m app.provision USERNAME FACILITY ROLE. Use .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --no-access-log. Never rotate RECORD_KEY without migrating or recovering existing ciphertext.

## API reference

The loopback API provides [interactive OpenAPI](http://127.0.0.1:8000/docs). All website operations except login require the bearer token. The server rechecks current account status, role and facility. Use opaque UUIDs. Validation errors omit submitted values.

| Method | Path under /api/v1 | Purpose |
|---|---|---|
| POST | /login | Username and password JSON, 15-minute access token |
| GET, POST | /patients | Facility list or register id, alias and true consent |
| GET | /patients/{id} | Encrypted record decoded after authorization, newest exams first |
| POST | /quality | Multipart image technical preflight |
| PUT | /patients/{id}/exams/{exam} | Multipart left and right, same IDs and bytes for retry |
| GET | /queue | Facility review states, decisions and follow-up dates |
| GET | /exams/{exam}/images/{side} | LEFT or RIGHT original |
| GET | /exams/{exam}/report.pdf | Research record with review status |
| POST | /exams/{exam}/decision | Ophthalmologist decision with notes and optional follow-up |
| GET, POST | /hospitals and /hospitals/search | Verified directory and location search |
| GET | /analytics | Assigned-facility aggregates, optional export=pdf or xlsx |
| GET | /admin | Facility accounts and event count |

A 409 needs reconciliation against the stored record. Never manufacture a new identifier for an ambiguous retry. GET /health is a liveness and configuration indicator only.

## Directory and production gates

Set HOSPITAL_DIRECTORY to a read-only JSON array accessible to the API process. For containers mount the file and set the variable explicitly. Each operator-verified entry requires id, name, phone, hours, latitude, longitude, ophthalmology, urgent_eye_care, schemes, source URL, verified_on and valid_until ISO dates. No records are bundled. Validate services and source dates before publication. Maps are opt-in. Loading map tiles discloses the viewed area to the tile service.

No external deployment has been made. Local development requires no hosted subscription. Hosting estimates remain open pending traffic, retention, storage region and GPU sizing. Before any field pilot, isolate a least-privileged DB role, enforce TLS, add token revocation and refresh, review logging, retention and consent withdrawal, test encrypted backups and restoration in isolation, validate map and storage permissions, and obtain Indian privacy, regulatory and clinical review. Neither Docker startup nor hosted Actions was verified here.
