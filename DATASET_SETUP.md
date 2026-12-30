# DrishtiSetu research data setup

Keep datasets and trained weights outside the Vite public directory. Use the administrator Settings page for browser export checks. The service worker must never cache raw patient images or dataset archives.

No dataset, trained retinal model, MATLAB package, checkpoint or training script was present in the baseline working tree. The PNGs under docs are UI screenshots. Never train on screenshots or treat ImageNet parameters as retinal predictions.

## Access

- [APTOS 2019](https://www.kaggle.com/competitions/aptos2019-blindness-detection/data) — sign into Kaggle, check competition rules and accept them if offered and authorized. Download training images and train.csv manually. No configured Kaggle CLI here. Current competition access could not be confirmed from the public page.
- [IDRiD](https://idrid.grand-challenge.org/) directs research users to [IEEE DataPort](https://ieee-dataport.org/open-access/indian-diabetic-retinopathy-image-dataset-idrid). Use the dataset download control, sign in if prompted, retain attribution to Porwal et al. (2018), DOI 10.21227/H25W98 and record license and modifications. No direct archive was available in the static response. Separate disease grading labels from segmentation masks and macular edema labels.
- [DRIVE download](https://drive.grand-challenge.org/Download/) — use Grand Challenge registration and Join if prompted. Verify current terms before downloading. Anonymous retrieval did not provide an archive. Preserve train/test and field masks. Use for vessel evaluation only.
- [Messidor-2](https://www.adcis.net/en/third-party/messidor2/) — applicant submits personal details and accepts license to receive a seven-day email link. Do not share the link. Obtain separately authorized reference grades and verify eye versus patient labels before external evaluation.

No account registration, license acceptance or personal information submission was performed. Keep permitted files in access-controlled local storage. Document permission, version, citation, checksums, grader protocol, patient grouping and exclusions for each cohort.

## Layout

    datasets/aptos/train_images/...
    datasets/aptos/train.csv
    datasets/aptos/dev.csv
    datasets/idrid/external.csv
    datasets/idrid/images/...
    datasets/idrid/masks/...
    datasets/drive/{training,test}/...
    datasets/messidor2/...
    artifacts/run-001/

Manifests are UTF-8 CSV with path,grade,patient_id. Paths are relative to each manifest. Use pseudonymous stable patient keys across visits and eyes. Omit the whole patient_id column only when identifiers are unavailable. Then splitting and confidence intervals are image-based and cannot exclude patient leakage. For APTOS map id_code to train_images/<id_code>.png and diagnosis to grade. Use 0 absent, 1 mild, 2 moderate, 3 severe, 4 proliferative. Check dataset-specific grading compatibility before mapping. Never substitute missing grades. Respect official holdouts and do not pool external cohorts into development.

## CPU baseline from repository root (Python 3.12)

    python3.12 -m venv backend/.venv
    backend/.venv/bin/python -m pip install -r backend/requirements.txt -r research/requirements.txt
    backend/.venv/bin/python -m pytest research -q
    backend/.venv/bin/python -m research.train datasets/aptos/dev.csv artifacts/run-001 --external datasets/idrid/external.csv

First run fetches torchvision ImageNet V1 B0 weights. Development uses five stratified group folds (3/1/1), decoded RGB duplicate detection, border cropping, LAB CLAHE, padded 224px input, training-only rotation and jitter, inverse frequency loss and early stopping. Review near duplicates separately. Temperature is fitted on validation only. Omit --external when unavailable and report that gap.

Keep run.json, history.jsonl, best.pt and metrics.json together with source revision and package freeze. Metrics include group-bootstrap accuracy interval, ten-bin ECE and median CPU forward time excluding decoding. Never promote a checkpoint without independent validation, class mapping, preprocessing version, calibration, approved triage thresholds, signed provenance and device equivalence checks. This research checkpoint is incompatible with the existing compiled MATLAB interface.

## Browser transport verification

From the repository root, run `backend/.venv/bin/python -m research.export artifacts/run-001` on an existing matching checkpoint and metrics file. This checks the checkpoint digest, exports the five-logit model, runs a fixed non-image tensor through PyTorch and ONNX Runtime CPU, and writes classifier.onnx and probe.json. Use the administrator Settings form to compare the browser WASM output. Trust only operator-supplied artifacts. A matching digest checks file pairing, not publisher identity. This probe excludes image preprocessing, calibration, real-data performance and clinical validation.

Historical commit 6085a32 contains netTrained.mat and a compiled MATLAB archive under backend/deployment_artifacts. They were removed from the working tree in 8708449. Their provenance, preprocessing and evaluation remain unverified. They are not loaded by the website or used for reported tests.

## Local research inference on Apple Silicon

Use the native arm64 Python 3.12 environment and the CPU training commands above.
Use only an authorized five-grade development cohort or obtain a trusted run from
the training operator. Confirm the operator used this repository's grade order,
preprocessing and EfficientNet-B0 architecture. Verify provenance independently.
A hash only detects mismatched files. Never use random or ImageNet-only weights.

From the project root after training and evaluation, run

    cd backend
    .venv/bin/python local_demo.py --research-model-dir ../artifacts/run-001

The folder must contain run.json with train and validation splits, best.pt
(five-output state dictionary), and metrics.json with a matching checkpoint_sha256,
test metrics and a positive validation temperature. The version includes the
checkpoint fingerprint and temperature. The adapter uses CPU execution, the
training evaluation transform and temperature-scaled softmax. The score is
model confidence only. No referral threshold is assumed. Grad-CAM appears only
for a nonconstant finite map and is aligned to the processed image.

For persistent installations put the repository root and backend on PYTHONPATH,
set RESEARCH_MODEL_DIR to an absolute path and MATLAB_MODE=disabled, and restart
the API. Check /health for model_status ready and model_version. The default
web container lacks the optional research package and dependencies. Install
those in the serving environment first. The compiled MATLAB option uses its own
runtime and model version and cannot load best.pt. Only one engine may be selected.
Never restart a temporary demo to change weights if its records must survive.
