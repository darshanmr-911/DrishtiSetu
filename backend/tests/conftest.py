from io import BytesIO

import pytest
from PIL import Image, ImageDraw


@pytest.fixture
def camera_field():
    """Geometric upload fixture. Never used to measure classifier performance."""
    def make(offset=0):
        image = Image.new("RGB", (512, 512))
        draw = ImageDraw.Draw(image)
        draw.ellipse((10, 10, 502, 502), fill=(185, 82, 36))
        for y in range(90, 420, 12):
            draw.line((95, y, 410, y+offset), fill=(107, 38, 22), width=2)
        buf = BytesIO()
        image.save(buf, "PNG")
        return buf.getvalue()
    return make
