"""Export an existing research checkpoint with an independent numerical smoke probe."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from torchvision.models import efficientnet_b0


def export(model, path):
    model.eval()
    probe = (
        torch.arange(3 * 224 * 224, dtype=torch.float32)
        .remainder(256)
        .div(128)
        .sub(1)
        .reshape(1, 3, 224, 224)
    )
    with torch.inference_mode():
        reference = model(probe).numpy()
    torch.onnx.export(
        model,
        (probe,),
        path,
        input_names=["image"],
        output_names=["logits"],
        external_data=False,
        opset_version=18,
    )
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    output = session.run(["logits"], {"image": probe.numpy()})[0]
    np.testing.assert_allclose(output, reference, atol=1e-4, rtol=1e-4)
    return {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "reference": reference[0].tolist(),
    }


def main(folder):
    checkpoint = folder / "best.pt"
    metrics = json.loads((folder / "metrics.json").read_text())
    if (
        hashlib.sha256(checkpoint.read_bytes()).hexdigest()
        != metrics["checkpoint_sha256"]
    ):
        raise ValueError("Run and checkpoint mismatch")
    model = efficientnet_b0(weights=None, num_classes=5)
    model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    manifest = export(model, folder / "classifier.onnx")
    manifest["temperature"] = metrics["temperature"]
    (folder / "probe.json").write_text(json.dumps(manifest, allow_nan=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
