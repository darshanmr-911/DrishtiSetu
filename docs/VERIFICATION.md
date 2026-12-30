# DrishtiSetu website verification and SIH rehearsal

## Screening repair report

The demo explicitly disabled the compiled runtime. No trained checkpoint or
installed MATLAB package was found. Startup logs showed normal API startup.
The research training code previously had no serving adapter. The optional CPU
adapter now shares the training preprocessing and calibration. See the
[model setup procedure](../DATASET_SETUP.md#local-research-inference-on-apple-silicon)
for obtaining a compatible run, configuration and health checks.

The registry previously used PENDING for clinician review while omitting an
independent inference state. Each encrypted report now records PROCESSING before
model work, then COMPLETED, FAILED, MANUAL_REVIEW or RETAKE. Review remains
pending until a clinician acts. The retry endpoint reuses the stored images,
retains successful eyes and rejects a model change for partial results. A claim
older than three minutes is treated as interrupted on read. Processing runs
inside the API request. There is no background worker or automatic inference retry.
Existing reports are interpreted on read without a database migration.

The old chart included empty points and used position for laterality. It now
plots only completed grades by eye, including zero. Result cards use the active
theme. The PDF includes both image previews, separate model and clinician
information, patient alias and IDs, and a research disclaimer.

## Local checks

Run on native macOS arm64 with Python 3.12 and CPU PyTorch. Install
scikit-image==0.26.0 and pypdf==7.4.2 alongside the project dependencies for
the photographic and PDF checks. ESLint passed. The sample fundus image from
scikit-image passed technical screening. Its astronaut portrait and an external
eye crop were rejected. Color, border, detail and exposure checks are heuristics.
Cropped or atypically colored fundus images may be rejected and lookalikes may
pass. Rejected images cannot receive a grade. Quality failures can be retained
for recapture review. No retinal identity classifier was validated.

The successful response path uses an isolated API contract fixture. Failure
and retry tests exercise storage, preserved left-eye results, right-eye retry
and PDF extraction. Numerical probes check preprocessing, calibration, invalid
logits and gradients. No patient-facing predictions or maps were synthesized.
The compiled MATLAB test requires a package and authorized APTOS fixture.
No trained retinal inference, clinical accuracy, device equivalence, production
deployment or Safari automation was verified.

| Check | Observed result |
|---|---|
| .venv/bin/python -m pytest -q from backend | 25 passed, compiled MATLAB test skipped |
| TEST_TEMP_POSTGRES=1 .venv/bin/python -m pytest tests/test_registry.py -q from backend with pgserver 0.1.4 | 8 passed on isolated PostgreSQL databases |
| backend/.venv/bin/python -m pytest research -q | 9 passed including CAM variants, split integrity and numerical ONNX transport |
| npm run build in retinasathi-ai | TypeScript and Vite passed, large chunk warnings for application and 3D view |
| backend/.venv/bin/python -m research.browser_test | 7 checks passed including grade-series logic and Chromium against a real loopback API |
| Temporary launcher | Worker login and health verified through Vite. All four roles exercised in isolated tests. |

To reproduce the browser check, install research dependencies, run npm ci, npx playwright install chromium --only-shell and npm run build in retinasathi-ai, then execute the Python browser test from the repository root. This uses synthetic data and a disposable tensor fixture. npm run test:web without the fixture skips ONNX parity. The PostgreSQL tests overlap the backend suite. Do not add these counts as distinct tests.

## Model card and performance

The research baseline uses torchvision EfficientNet-B0, pretrained on ImageNet, with five logits for absent, mild, moderate, severe and proliferative DR. It has no retinal checkpoint in this checkout. The compiled engine requires a separately installed retinasathimodel and an identified model version. Current production website defaults disable classification. Research CAMs operate in preprocessed coordinates. The viewer accepts supplied maps. A map cannot establish lesion location or count.

No real retinal performance measurements are available. Accuracy, sensitivity, specificity, precision, recall, F1, ROC-AUC, kappa, ECE, per-class results, confidence intervals, size, throughput and latency must come from a documented retinal run. ONNX parity checks numerical transport only. Automated quality rejection has synthetic tests. Orientation, retinal identity, robustness across cameras, uncertainty thresholds, segmentation and independent clinical review remain outstanding.

## Rehearsal

1. Open the website, sign in as worker and register a synthetic alias with consent. Demonstrate the language preference and dark mode.
2. Select distinct permitted fundus exports. Without permitted images use the automated black and white rejection fixtures only. Explain the retake message. Avoid claiming successful disease detection.
3. Open the record and download its PDF. With AI disabled demonstrate manual review and absent grade. Only demonstrate confidence and model attention when a genuine compatible engine produces them.
4. Sign in as ophthalmologist. Open the pending case, enter notes, request a retake or record a clinician decision. Referral requires a verified destination. Show the empty directory when none is configured.
5. Sign in as district. Demonstrate suppression for a small cohort. Show the aggregate export. As admin inspect account status and the numerical probe.
6. Return to the worker account. Disconnect after login, save another alias, review pending count and saved dashboard summaries, restore connectivity and check that the record appears once. Browser automation covers disconnection and reconnection. A field network test is pending.

## Presentation outline

1. Rural referral delays and a shared bilateral screening record.
2. Worker capture, quality feedback, consent and clinician verification.
3. Server-side authorization, encrypted offline retries and facility boundaries.
4. Model evidence, unsupported findings and external validation design.
5. Demonstrated workflows, failed-image handling and open risks.
6. Pilot prerequisites, verified hospital partnerships and clinical oversight.

**Can it diagnose DR?** No diagnostic claim is supported. A clinician reviews the screening record.

**What happens without connectivity?** An already authenticated browser can queue records and check basic image quality. Server inference, clinical review and history require connectivity.

**Why are analytics empty?** Small cohorts and small complements are suppressed. Counts refer to screened patients and can overlap.

**What proves the AI works?** Current tests verify software behavior. A licensed held-out cohort, an external cohort and site-specific validation are still necessary.

## Screening repair commits

- 66f2057 Build facility-scoped bilateral PDF reports with patient and review details
- 73141b7 Gate inference on color fundus field and technical quality checks
- 1300e49 Load verified CPU EfficientNet runs with training transforms, calibration and Grad-CAM
- 1e93d58 Persist inference progress independently of review and retry failed eyes safely
- f393599 Show screening progress, retries and graded history with aligned model attention
- 0c9c7f1 Match screening cards and chart colors to theme and test responsive navigation
- 1c3e670 Exercise previous visit selection and retry when grading is unavailable

## Changed paths including this report

- `DATASET_SETUP.md`
- `README.md`
- `backend/app/config.py`
- `backend/app/main.py`
- `backend/app/registry.py`
- `backend/app/routes/referrals.py`
- `backend/app/routes/registry.py`
- `backend/app/routes/screening.py`
- `backend/app/routes/workspace.py`
- `backend/app/schemas.py`
- `backend/app/services/bilateral.py`
- `backend/app/services/engine.py`
- `backend/app/services/matlab_service.py`
- `backend/app/services/quality.py`
- `backend/app/services/screening_pdf.py`
- `backend/local_demo.py`
- `backend/tests/conftest.py`
- `backend/tests/test_registry.py`
- `backend/tests/test_screening.py`
- `docs/VERIFICATION.md`
- `research/inference.py`
- `research/tests/test_inference.py`
- `retinasathi-ai/e2e/grades.spec.ts`
- `retinasathi-ai/e2e/site.spec.ts`
- `retinasathi-ai/playwright.config.ts`
- `retinasathi-ai/src/components/screening/GradCAMViewer.tsx`
- `retinasathi-ai/web/api.ts`
- `retinasathi-ai/web/clinical.tsx`
- `retinasathi-ai/web/grades.ts`
- `retinasathi-ai/web/main.tsx`
- `retinasathi-ai/web/style.css`
