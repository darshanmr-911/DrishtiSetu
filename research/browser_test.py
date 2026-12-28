"""Run the production website against a disposable numerical ONNX fixture."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import torch
from research.export import export


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        path = Path(folder)
        network = torch.nn.Sequential(
            torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten(), torch.nn.Linear(3, 5)
        )
        probe = export(network, path / "classifier.onnx")
        (path / "probe.json").write_text(json.dumps(probe))
        subprocess.run(
            ["npm", "run", "test:web"],
            cwd="retinasathi-ai",
            env={**os.environ, "PROBE_DIR": folder},
            check=True,
        )
