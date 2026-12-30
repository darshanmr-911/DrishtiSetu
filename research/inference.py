"""Local CPU adapter for verified DrishtiSetu training runs."""

import hashlib
import json
import math
from io import BytesIO
from pathlib import Path

LABELS = (
    "No apparent diabetic retinopathy",
    "Mild",
    "Moderate",
    "Severe",
    "Proliferative diabetic retinopathy",
)


def verified_run(folder):
    root = Path(folder)
    metrics = json.loads((root / "metrics.json").read_text())
    temperature = float(metrics["temperature"])
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("Invalid calibration")
    raw = (root / "best.pt").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != metrics["checkpoint_sha256"]:
        raise ValueError("Checkpoint mismatch")
    run = json.loads((root / "run.json").read_text())
    if (
        not run["splits"]["train"]
        or not run["splits"]["validation"]
        or not metrics["test"]
    ):
        raise ValueError("Incomplete training run")
    return raw, temperature, digest


class Classifier:
    def __init__(self, folder):
        raw, self.temperature, digest = verified_run(folder)
        import torch
        from torchvision.models import efficientnet_b0
        from .train import Fundus

        self.transform = Fundus([]).transform
        self.model = efficientnet_b0(weights=None, num_classes=5)
        state = torch.load(BytesIO(raw), weights_only=True, map_location="cpu")
        self.model.load_state_dict(state, strict=True)
        self.model.eval()
        self.version = f"B0-{digest[:16]}-T{self.temperature:.8g}"

    def predict(self, content):
        import torch
        from .data import preprocess, rgb

        processed = preprocess(rgb(BytesIO(content)))
        image = self.transform(processed).unsqueeze(0)
        with torch.no_grad():
            logits = self.model(image)
            if logits.shape != (1, 5) or not torch.isfinite(logits).all():
                raise ValueError("Invalid model output")
            scores = (logits / self.temperature).softmax(1)
            if not scores.isfinite().all():
                raise ValueError("Invalid calibrated scores")
            level = scores.argmax(1).item()
            return level, scores[0, level].item(), processed, image

    def heatmap(self, image):
        import cv2
        from .attention import attention

        weights = attention(self.model, image)
        if weights is None:
            return None
        colors = cv2.applyColorMap(
            (weights.numpy() * 255).astype("uint8"), cv2.COLORMAP_INFERNO
        )
        return cv2.cvtColor(colors, cv2.COLOR_BGR2RGB)
