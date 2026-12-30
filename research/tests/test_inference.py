import json
from io import BytesIO
import pytest
from PIL import Image
from research.inference import Classifier, verified_run
from research.train import Fundus, torch


def test_missing_and_bad_weights(tmp_path):
    with pytest.raises(FileNotFoundError):
        Classifier(tmp_path)
    (tmp_path / "best.pt").write_bytes(b"broken")
    for temperature in (0, float("inf"), 1):
        (tmp_path / "metrics.json").write_text(
            json.dumps(dict(temperature=temperature, checkpoint_sha256="mismatch"))
        )
        with pytest.raises(ValueError):
            verified_run(tmp_path)


def test_preprocess_and_calibration_contract():
    # Fixed numerical tensor, no retinal model or patient record.
    raw = BytesIO()
    Image.new("RGB", (416, 256), (147, 83, 47)).save(raw, "PNG")
    adapter = object.__new__(Classifier)
    adapter.temperature = 2
    adapter.transform = Fundus([]).transform
    logits = torch.arange(5, dtype=torch.float32)[None]
    adapter.model = lambda _: logits
    index, score, base, image = adapter.predict(raw.getvalue())
    assert image.shape == (1, 3, 224, 224)
    assert base.size == (224, 224)
    assert index == 4 and score == pytest.approx(
        torch.softmax(logits / 2, 1)[0, 4].item()
    )
    for invalid in (torch.ones(1, 4), torch.full((1, 5), float("nan"))):
        adapter.model = lambda _: invalid
        with pytest.raises(ValueError):
            adapter.predict(raw.getvalue())
