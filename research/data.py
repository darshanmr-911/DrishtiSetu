"""Prepare one development cohort or a completely independent external cohort."""

import csv
import hashlib
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps
from sklearn.model_selection import StratifiedGroupKFold


@dataclass(frozen=True)
class Sample:
    path: Path
    grade: int
    group: str
    digest: str


def rgb(path):
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def read_manifest(filename, excluded=()):
    root = filename.resolve().parent
    seen = {r.digest for r in excluded}
    groups = {r.group for r in excluded}
    samples = []
    with filename.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for line, row in enumerate(reader, 2):
            path = (root / row["path"]).resolve()
            if not path.is_relative_to(root) or row["grade"] not in list("01234"):
                raise ValueError(f"Invalid path or grade at line {line}")
            im = rgb(path)
            digest = hashlib.sha256(str(im.size).encode() + im.tobytes()).hexdigest()
            group = (row.get("patient_id") or "").strip()
            if "patient_id" in row and not group:
                raise ValueError(f"Missing patient group at line {line}")
            group = group or digest
            if digest in seen or group in groups:
                raise ValueError(
                    f"Duplicate image or external patient overlap at line {line}"
                )
            seen.add(digest)
            samples.append(Sample(path, int(row["grade"]), group, digest))
    if len({r.grade for r in samples}) != 5:
        raise ValueError("All five grades are required for evaluation")
    return samples


def split(rows, seed):
    y = [r.grade for r in rows]
    groups = [r.group for r in rows]
    folds = StratifiedGroupKFold(5, shuffle=True, random_state=seed)
    parts = [[rows[i] for i in idx] for _, idx in folds.split(y, y, groups)]
    subsets = dict(train=sum(parts[2:], []), validation=parts[1], test=parts[0])
    if any(len({r.grade for r in part}) != 5 for part in subsets.values()):
        raise ValueError("Insufficient group coverage across splits")
    return subsets


def preprocess(im):
    pixels = np.asarray(im)
    mask = cv2.cvtColor(pixels, cv2.COLOR_RGB2GRAY) > 10
    y, x = np.where(mask)
    if not len(x):
        raise ValueError("No visible field")
    crop = pixels[y.min() : y.max() + 1, x.min() : x.max() + 1]
    lab = cv2.cvtColor(crop, cv2.COLOR_RGB2LAB)
    lab[:, :, 0] = cv2.createCLAHE(2.0, (8, 8)).apply(lab[:, :, 0])
    return ImageOps.pad(
        Image.fromarray(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)), (224, 224)
    )
