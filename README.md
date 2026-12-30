# DrishtiSetu — Explainable AI for Diabetic Retinopathy Screening in Rural India

**SIH26038 · Website-only engineering prototype · Synthetic records only**

Health workers can register patients, submit paired fundus images and track follow-up. Ophthalmologists can inspect images, request a retake, record their assessment and refer to a verified facility. The default installation has no retinal classifier or hospital directory. Technically usable images enter manual review without an AI grade. No clinical validation or regulatory clearance is claimed.

## Run the website locally

Use Python 3.12 and Node 24 or 26. In the first terminal run the temporary demo server. Choose a unique throwaway password at the prompts.

```sh
cd backend
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python local_demo.py
```

For optional research inference, install the matching MATLAB Runtime and compiled `retinasathimodel` package in the backend environment. Start the demo with `.venv/bin/python local_demo.py --compiled-model-version VERSION`, replacing VERSION with the installed classifier release. The default remains manual review. Existing reports retain the results recorded at submission. The screening PDF includes both submitted image previews and the patient alias. Handle downloaded copies accordingly.

In the second terminal build the website so the service worker is available.

```sh
cd retinasathi-ai
npm ci
npm run build
npm run start -- --host 127.0.0.1
```

Open [the local website](http://127.0.0.1:4173). Use the username worker, ophthalmologist, district or admin and the temporary password. Each account is scoped to this demo session. The isolated SQLite server removes its temporary records on exit. Sync before stopping. Clear this site's browser storage after the demo to remove locally queued data. For development, npm run dev uses Vite on port 5173. The active frontend lives in retinasathi-ai/web. It reuses React components from src and works in desktop and mobile browsers.

## Workflow and limits

- **Worker** — Register a synthetic alias with consent. Select Screen and choose one distinct image per eye. Use only permitted fundus exports for screening. Run quality checks, submit, open history and download the PDF. Each return visit gets a new exam ID.
- **Ophthalmologist** — Open Doctor review. Review each eye and any supplied attention map. Record notes and optional clinician grades separately. Choose retake, complete or refer. Confirm a subsequent visit from Referrals. No correction triggers training.
- **District** — Inspect distinct screened counts and monthly groups for the assigned facility. Small cells and small complements are suppressed. Overlapping groups are possible. The dashboard does not estimate population prevalence.
- **Administrator** — Review facility accounts and audit volume. Settings includes an ONNX numerical transport check. Use the operator CLI for provisioning.
- **Offline** — Sign in online first. The production build caches the shell. In an open session, registration and paired submissions use an encrypted IndexedDB queue with stable IDs, reconnect and one-minute retries. Basic technical image checks and the last 50 encrypted synced summaries per account and facility also work offline within the active session. Summaries reflect submission time and may predate clinician updates. Reauthenticate after 15 minutes. Offline login, full history, inference, PDF generation and background sync after tab closure are unavailable. The browser holds a nonextractable key in the same origin. This does not protect against compromised same-origin scripts or an unlocked shared profile.
- **Language** — English, Kannada and Hindi preferences cover the entry screen and navigation. Clinical forms, reports and many messages remain English.

## Architecture

```mermaid
flowchart LR
  UI[React / Vite] --> SW[Service worker shell]
  UI --> Q[Encrypted IndexedDB outbox and summaries]
  Q --> N[Nginx]
  UI --> N
  N --> API[FastAPI]
  API --> P[(PostgreSQL)]
  API --> G[Technical quality gate]
  G --> R[Manual review]
  G --> M[Optional compiled MATLAB engine]
  Research[PyTorch B0 / OpenCV] --> E[ONNX export]
  E --> V[Browser parity probe]
```

```mermaid
erDiagram
  PATIENTS ||--o{ EXAMS : has
  ACCOUNTS ||--o{ EVENTS : records
  PATIENTS {
    uuid id PK
    string facility
    bytes details
    datetime consent_at
  }
  EXAMS {
    uuid id PK
    uuid patient FK
    string facility
    bytes report
    bytes left_image
    bytes right_image
    string state
  }
  ACCOUNTS {
    uuid id PK
    string facility
    string role
    string username
    string password_hash
  }
  EVENTS {
    uuid id PK
    uuid actor FK
    string facility
    uuid target
    string action
    bytes notes
  }
```

Event targets are polymorphic IDs. Clinical content and notes are encrypted. IDs, facility labels, timestamps, workflow states and account names remain queryable.

## Further reading

[DrishtiSetu repository](https://github.com/darshanmr-911/DrishtiSetu) · [Dataset and model setup](DATASET_SETUP.md) · [Development ledger](DEVELOPMENT_PLAN.md) · [API and deployment guide](docs/OPERATIONS.md) · [Test evidence, model limits and SIH rehearsal](docs/VERIFICATION.md)
