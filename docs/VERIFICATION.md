# DrishtiSetu website verification and SIH rehearsal

## Local checks

| Check | Observed result |
|---|---|
| .venv/bin/python -m pytest -q from backend | 21 passed, compiled MATLAB test skipped |
| TEST_TEMP_POSTGRES=1 .venv/bin/python -m pytest tests/test_registry.py -q from backend with pgserver 0.1.4 | 6 passed on isolated PostgreSQL databases |
| backend/.venv/bin/python -m pytest research -q | 7 passed including CAM variants, split integrity and numerical ONNX transport |
| npm run build in retinasathi-ai | TypeScript and Vite passed, large chunk warnings for application and 3D view |
| backend/.venv/bin/python -m research.browser_test | 5 Chromium scenarios passed with production build and real loopback API |
| Temporary launcher | All four role logins verified via FastAPI TestClient |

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
