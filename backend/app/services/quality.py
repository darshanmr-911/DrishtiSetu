"""Conservative technical rejection checks. Passing does not establish gradability."""
from io import BytesIO

import numpy as np
from PIL import Image, ImageOps


def retake_reason(data: bytes) -> str | None:
    with Image.open(BytesIO(data)) as source:
        oriented = ImageOps.exif_transpose(source)
        image = oriented.convert("L")
        if min(image.size) < 224:
            return "Upload the full-resolution fundus camera image."
        image.thumbnail((512, 512))
        values = np.asarray(image, dtype=np.float32)
    h, w = values.shape
    center = values[h//4:3*h//4, w//4:3*w//4]
    if np.mean(center < 12) > .90:
        return "Image too dark. Check illumination and realign the fundus camera."
    if np.mean(center > 245) > .80:
        return "Image too bright. Reduce exposure and avoid reflections."
    if np.mean(center < 12) > .45:
        return "Central field obscured. Check alignment and remove obstructions."
    laplacian = (center[:-2, 1:-1] + center[2:, 1:-1] + center[1:-1, :-2]
                 + center[1:-1, 2:] - 4 * center[1:-1, 1:-1])
    if laplacian.var() < 3:
        return "Insufficient detail. Refocus the fundus camera and hold steady."
    return field_error(oriented)


def field_error(source: Image.Image) -> str | None:
    """Conservative color fundus camera preflight, not anatomical verification."""
    rgb = np.asarray(source.convert("RGB").resize((224, 224)), dtype=np.float32)
    red, green, blue = rgb[40:-40, 40:-40].transpose(2, 0, 1)
    # Demand a predominantly warm field with a dark surround. Use all four
    # corners to avoid accepting portraits with a single dark background edge.
    corners = np.stack([rgb[i, j] for i in (slice(22), slice(-22, None))
                        for j in (slice(22), slice(-22, None))])
    dark = (corners.max(axis=3) < 42).mean(axis=(1, 2))
    warm = (red > green * 1.18) & (green > blue * 1.04) & (green > 16)
    if (dark > 0.55).sum() < 3 or warm.mean() < 0.70 or green.std() < 4:
        return ("Retinal field not recognized. Use a full color fundus camera export "
                "with the retinal field and dark border visible. External eye photos "
                "and selfies cannot be screened.")
    return None
