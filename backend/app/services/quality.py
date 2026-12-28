"""Conservative technical rejection checks. Passing does not establish gradability."""
from io import BytesIO

import numpy as np
from PIL import Image, ImageOps


def retake_reason(data: bytes) -> str | None:
    with Image.open(BytesIO(data)) as source:
        image = ImageOps.exif_transpose(source).convert("L")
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
    return None
