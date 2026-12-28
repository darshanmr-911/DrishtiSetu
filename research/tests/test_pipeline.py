import numpy as np
import pytest
from PIL import Image
from research.data import read_manifest, split, preprocess, Sample
from research.metrics import evaluate, fit_temperature


def test_group_split():
    rows = [
        Sample(None, i % 5, str(i), str(i * 2 + j))
        for i in range(100)
        for j in range(2)
    ]
    parts = split(rows, 38)
    assert parts == split(rows, 38)
    assert sum(len({r.group for r in p}) for p in parts.values()) == 100


def test_duplicate(tmp_path):
    im = Image.new("RGB", (20, 20), "red")
    im.save(tmp_path / "a.png")
    im.save(tmp_path / "b.bmp")
    manifest = tmp_path / "dev.csv"
    manifest.write_text("path,grade\na.png,0\nb.bmp,1\n")
    with pytest.raises(ValueError, match="Duplicate"):
        read_manifest(manifest)
    assert preprocess(im).size == (224, 224)


def test_metrics():
    y = np.arange(5)
    result = evaluate(y, np.eye(5), y, 38)
    assert result["kappa"] == result["report"]["2"]["specificity"] == 1
    assert result["ece"] == 0
    assert fit_temperature(np.eye(5), y) > 0


def test_b0_forward(tmp_path):
    from research.train import predict, efficientnet_b0, torch

    torch.set_num_threads(2)
    path = tmp_path / "fixture.png"
    Image.effect_noise((256, 256), 50).save(path)
    model = efficientnet_b0(weights=None, num_classes=5)
    scores, _, _ = predict(model, [Sample(path, 0, "fixture", "")])
    assert scores.shape == (1, 5)


@pytest.mark.parametrize("method", ["gradcam", "gradcam++"])
def test_attention(method):
    import torch
    from types import SimpleNamespace
    from research.attention import attention

    model = SimpleNamespace(
        training=False,
        features=torch.nn.AvgPool2d(32),
        avgpool=torch.nn.AdaptiveAvgPool2d(1),
        classifier=torch.nn.Identity(),
    )
    image = torch.zeros(1, 3, 224, 224)
    assert attention(model, image, method) is None
    image[0, 0, :32, :32] = 1
    cam = attention(model, image, method)
    assert cam[0, 0] > cam[-1, -1]


def test_export_contract(tmp_path):
    import torch
    from research.export import export

    # Numerical transport fixture only. No retinal predictions or retained weights.
    model = torch.nn.Sequential(
        torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten(), torch.nn.Linear(3, 5)
    )
    result = export(model, tmp_path / "transport.onnx")
    assert len(result["reference"]) == 5
