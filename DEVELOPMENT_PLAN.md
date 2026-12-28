# DrishtiSetu • SIH26038

Baseline eb7223d on main, local development branch feat/netrasetu-complete-platform.
Requirements source is the pasted brief. Neither SIH2026-IDEA-Presentation-Format.pdf nor DOC-20260826-WA0009.pdf was found locally or in connected Drive. Reconcile slide constraints and problem wording before sign-off. NetraMitra is the existing UI name and RetinaSathi the repository name.

## Phase 0 audit

| Feature | Current status | Problems | Required improvements | Priority |
|---|---|---|---|---|
| Next.js interface | Partially implemented | TypeScript passes, no browser proof. English, Kannada and Hindi resources exist | Preserve design and test accessibility, translations and devices | P1 |
| FastAPI screening | Broken | Default emits grade 2 and original as attention. Eye ignored, bytes unbounded, header-only check, internal errors exposed | Fail closed, decode safely, test malformed model responses | P0 |
| MATLAB classifier | Requires validation | Docker expects external retinasathimodel. No runtime on PATH, weights, training sources or labeled data in checkout | Verify provenance, contract and independent results | P0 |
| Training and evaluation | Not implemented | No split manifests or reproducible metrics | Phase 1 below | P0 |
| Explanation | Partially implemented | Optional Gemini trusts supplied grades, disabled mode fabricates text. No independent lesion evidence | Local evidence only, consent gate external use, calibrate | P0 |
| Storage and security | Not implemented | No schema, migrations, authentication, facility checks, audit, limits or consent. Browser session stores images | Restrict to synthetic testing, implement phases 5 and 12 before real use | P0 |
| Patients, review, analytics and reports | Partially implemented | API service inherits mock service, demo fixtures and ephemeral state duplicate server concepts | Isolate demo routes and replace with authorized persistence | P0 |
| Flutter and offline | Not implemented | No Flutter project, local database, device model or sync | Add companion app, retain web | P1 |
| Referral and notifications | Not implemented | No verified directory, protocol, messaging or follow-up system | Obtain verified sources and clinical approval | P1 |
| Vessel analysis and simulation | Requires validation | Simulation UI alone cannot demonstrate DRIVE results or measured throughput | Phase 11 | P2 |
| Operations | Partially implemented | Health endpoint reports configuration, Docker downloads unchecked artifacts, no CI or Compose | Verify build, pin artifacts, separate readiness | P1 |
| Tests | Partially implemented | Python 3.12 baseline 9 passed, compiled test skipped. Web tsc passes. No cross-system proof | Add failure paths and real artifact gates | P0 |

## Acceptance ledger

Progress = passed whole phase gates / 16, equally weighted. Initially 0/16 (0%). Partial work earns no completed phase. Each row remains open until evidence is recorded.

0. Reconcile both PDFs and verify audit inventory.
1. Validate licensed APTOS, IDRiD or Messidor manifests, prevent group leakage, reproduce B0 checkpoint and report held-out and external metrics. DRIVE is for vessels.
2. Check CAM/++ alignment and controls, calibration, uncertainty, disagreement and independent four-lesion mask performance.
3. Test pre-inference quality and retake guidance on labeled capture failures including orientation, obstruction and non-retinal inputs.
4. Round-trip repeated bilateral exams with image provenance, review and approved combined referral.
5. Migrate PostgreSQL, exercise JWT, four roles, facility isolation, patient history, referrals, reminders and audit via OpenAPI.
6. Test Flutter registration through report, progression, voice, settings and sync in three languages on low-end Android.
7. Airplane-mode device test with encrypted SQLite, measured quantization, model versions, local PDF, voice and hospital search, retry/conflict replay.
8. Verify directory, distance, hours, urgency, scheme caveats, maps, consent, sharing and visit tracking.
9. Exercise authorized image review, corrections, recapture, notes and immutable history without retraining.
10. Verify district aggregates, suppression, workload, geographic trends, planning and PDF/XLSX exports.
11. Score MATLAB masks against DRIVE manual labels. Document optional queue simulation assumptions separately.
12. Verify TLS, token lifecycle, image authorization, retention, backup restore and applicable Indian privacy/device review.
13. Pass negative, performance, integration and end-to-end suites including offline recovery.
14. Verify Compose, CI, migrations, monitoring, cost plan and signed build if keys available. No external deployment.
15. Rehearse synthetic SIH workflow online and offline with evidence, diagrams, manuals, slides and Q&A.

## Run log

Audit inspected tracked sources, branch history, configuration and dependencies. Installed missing dependencies in ignored environments. Baseline commands from backend and web respectively were .venv/bin/python -m pytest -q and npx tsc --noEmit. Next remove fabricated results before research work. Use git show --name-status for file lists per commit.

Safety fixes • 11 Python passes, compiled test skipped, web type check passed. Updated FastAPI config, upload validation, schemas, MATLAB adapter, explanation defaults, tests, web service and banner, environment template and README. API methods without endpoints return unavailable. Memory-only results expire on reload. Multipart ingress still needs a proxy cap. No browser or runtime sign-off. Next train and evaluate B0 if licensed data is supplied.

cd80270 safety fixes. Phase 1 partial • added research/data.py, train.py, metrics.py, pinned requirements, fixture tests, DATASET_SETUP.md and artifact ignores. Four research tests passed outside the sandbox (sandbox PyTorch import aborted in Xbyak). Verified torchvision ImageNet V1 download. No licensed grading cohort or external labels, hence no retinal training, accuracy or latency claim. Next test attention calculation and remove synthetic overlays.

e136ce9 classification pipeline. Phase 2 partial • research/attention.py and tests implement B0 Grad-CAM and Grad-CAM++ in input coordinates. Removed CSS heatmap fallback in GradCAMViewer. Six research checks and web types passed. No lesion masks, second model, calibrated clinical threshold or validation evidence. Next preflight quality.

30df8b2 attention maps. Phase 3 partial • added services/quality.py and updated screening route and tests. 14 backend passes, one compiled skip. Conservative size, exposure, obscuration and detail rejection only. Orientation and retinal identity require validation. Next bilateral data contract and persistence.

bdd0421 quality checks. Phase 4 partial • new bilateral service and updated route, schema and tests. 15 backend passes, one compiled skip. Explicit laterality, duplicate-byte rejection, per-eye evidence and pending clinician decision. No authorized referral protocol. Next storage and access controls.

79e5072 bilateral contract. Phase 5 partial • backend registry, migration c6047f13a736, operator provisioning, auth and tests added. Config, Docker exclusions and requirements updated. 17 passes and 1 compiled skip with SQLite migration and schema check, encrypted bilateral retry, conflict, consent and facility tests. Docker daemon unavailable and no psql, PostgreSQL pending. Stateless legacy endpoints remain local-only by deployment convention. Next Flutter companion.

d2fe9ad registry. Phase 6 partial • new mobile Android project, API client, login, registration, dual upload and grade/retake text. Flutter analyze clean, one widget test passed. Partial translations only. No device verification or signing. Next encrypted queue.

4d0e849 mobile client. Phase 7 partial • mobile/lib/outbox.dart, main.dart and README implement SQLCipher queue, secure key, owner separation, local summaries and foreground retries with stable IDs. Flutter analysis and login widget test passed. Only macOS detected. No Android test, background sync, offline unlock or retinal checkpoint for export. Next referrals.

ff0e0f7 encrypted queue. Phase 8 partial • backend routes/referrals.py, config, main and registry tests. 18 passes, 1 compiled skip. Search accepts verified operators’ JSON with validity dates, services and distance. Only doctors can decide and confirm visits. No directory supplied, no scheme eligibility claims, no automatic sharing. Next review portal.

## DrishtiSetu website-only revision

c178e1e referrals. The subsequent website-only request supersedes all Flutter, APK and mobile release gates. The existing mobile directory remains untouched pending explicit deletion approval. Its paired upload, consent, stable retry IDs, encrypted queue and account isolation guide the browser implementation. Replace gate 6 with responsive browser testing, gate 7 with offline PWA and ONNX equivalence, gate 14 with Vite/Nginx deployment. Branding is DrishtiSetu. Original PDFs still absent.
Website API • new workspace router, updated requirements, main and registry integration tests. 19 passed, compiled skipped. Serve role-specific patient/queue, review and aggregate workflows. District scope limited to assigned facility until district mapping exists. Next Vite integration.

964bbd0 website API. Browser integration • added retinasathi-ai/web, index, Vite, PWA, TypeScript, Playwright and isolated backend test server. Package scripts now default to Vite. Reused original three.js canvas and GradCAMViewer. Legacy Next pages remain outside the production bundle. SQLite reader locks surfaced in browser testing and were corrected in registry/workspace. npm run build passed with bundle-size warnings. Three real Chromium scenarios passed on synthetic records including offline shell, queued registration and reconnect, rejected images, PDF download, review and role restrictions. Translation coverage partial. Pending website work includes independent model verification, full offline inference, safety review and deployment tests.

a849f68 Vite website. Technical preflight and manual review • browser quality.ts and clinical screen now perform basic checks offline. Updated bilateral service, registry and tests to queue manual specialist review when inference is disabled. Technical pass never implies a retinal grade. Backend 20 passed and one compiled skip. Vite build and 3 browser tests passed including offline quality.

56b774c preflight and review. Five registry scenarios passed using disposable PostgreSQL via pgserver, including Alembic upgrade and schema comparison. Added research/export.py, browser_test.py, ONNX dependencies and tests, admin verification UI, runtime caching and Playwright coverage. Seven research tests and four browser scenarios passed. One numerical fixture validates transport only. No DR export, quantized evaluation or offline grading claim. Next deployment and documentation.

c4ac54a ONNX transport. Session and cache hardening • registry authentication, private response middleware, website session timeout, expiry and redaction tests. 21 backend passed, one compiled skipped, 6 PostgreSQL registry checks passed. Vite build passed. Tokens expire after 15 minutes and require fresh login. Refresh rotation and independent security review outstanding.

02c892e security. Website deployment configuration • added Compose, separate backend/Dockerfile.web, web Dockerfile, Nginx and GitHub Actions workflow. Local Chromium rerun passed all four cases. Container startup and hosted CI untested. Docker daemon unreachable and Compose plugin target missing. No external deployment or push.

898a937 operations. Documentation • README and component pointers updated, legacy guide archived, docs/OPERATIONS.md and docs/VERIFICATION.md added. New temporary local launcher verified via all four role logins. Next reconcile missing PDFs, obtain permitted labeled cohorts and artifacts, verify referral protocol and directory, and complete outstanding offline, localization and deployment acceptance.

### Current acceptance

0 of 16 original whole-phase gates signed off (0% by the strict rule above). This measure excludes partial engineering work. Browser smoke scenarios pass 4 of 4 and PostgreSQL registry scenarios pass 6 of 6. Neither suite implies full phase acceptance. See docs/VERIFICATION.md for scope. Commit IDs and exact created/modified paths can be reproduced with git log --reverse --name-status --format='%h %s' eb7223d..HEAD. No push or deployment.
