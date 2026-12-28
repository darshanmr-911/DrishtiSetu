"""CPU reference experiment. Run with python -m research.train."""

import argparse
import hashlib
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
from scipy.special import softmax
from torch import nn
from torch.utils.data import DataLoader
from torchvision import transforms as T
from torchvision.models import efficientnet_b0, EfficientNet_B0_Weights

from .data import read_manifest, split, preprocess, rgb
from .metrics import evaluate, fit_temperature


class Fundus:
    def __init__(self, rows, training=False):
        self.rows = rows
        augmentation = (
            [T.RandomRotation(10), T.ColorJitter(0.1, 0.1)] if training else []
        )
        self.transform = T.Compose(
            augmentation
            + [T.ToTensor(), T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])]
        )

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        return self.transform(preprocess(rgb(row.path))), row.grade


@torch.inference_mode()
def predict(model, rows):
    model.eval()
    outputs, elapsed = [], []
    for x, _ in DataLoader(Fundus(rows), batch_size=1):
        start = time.perf_counter()
        outputs.append(model(x))
        elapsed.append((time.perf_counter() - start) * 1000)
    return (
        torch.cat(outputs),
        torch.tensor([r.grade for r in rows]),
        float(np.median(elapsed)),
    )


def train(manifest, out, external=None, seed=38, epochs=20):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    rows = read_manifest(manifest)
    parts = split(rows, seed)
    if external:
        parts["external"] = read_manifest(external, rows)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    weights = EfficientNet_B0_Weights.IMAGENET1K_V1
    config = dict(
        seed=seed,
        epochs=epochs,
        torch=str(torch.__version__),
        weights=str(weights),
        manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
        splits={k: [r.digest for r in v] for k, v in parts.items()},
    )
    (out / "run.json").write_text(json.dumps(config))
    model = efficientnet_b0(weights=weights)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 5)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0001)
    counts = torch.bincount(torch.tensor([r.grade for r in parts["train"]]))
    objective = nn.CrossEntropyLoss(weight=counts.float().reciprocal())
    loader = DataLoader(Fundus(parts["train"], True), batch_size=16, shuffle=True)
    checkpoint = out / "best.pt"
    best, stale = float("inf"), 0
    for epoch in range(epochs):
        model.train()
        for x, y in loader:
            optimizer.zero_grad()
            loss = objective(model(x), y)
            loss.backward()
            optimizer.step()
        logits, labels, _ = predict(model, parts["validation"])
        score = nn.functional.cross_entropy(logits, labels).item()
        with (out / "history.jsonl").open("a") as log:
            print(
                json.dumps(dict(epoch=epoch, validation_loss=score), allow_nan=False),
                file=log,
            )
        if score < best:
            torch.save(model.state_dict(), checkpoint)
            best, stale = score, 0
        else:
            stale += 1
            if stale >= 4:
                break
    model.load_state_dict(torch.load(checkpoint, weights_only=True))
    logits, labels, _ = predict(model, parts["validation"])
    temperature = fit_temperature(logits.numpy(), labels.numpy())
    results = dict(
        temperature=temperature,
        bytes=checkpoint.stat().st_size,
        checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
    )
    for name in ("test", "external"):
        if name in parts:
            logits, labels, latency = predict(model, parts[name])
            probs = softmax(logits.numpy() / temperature, axis=1)
            results[name] = evaluate(
                labels.numpy(), probs, [r.group for r in parts[name]], seed
            )
            results[name]["median_cpu_forward_ms"] = latency
    (out / "metrics.json").write_text(json.dumps(results, indent=2, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--external", type=Path)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--seed", type=int, default=38)
    train(**vars(parser.parse_args()))
