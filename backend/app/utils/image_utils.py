from io import BytesIO
from PIL import Image
import base64


def validate_image_format(content: bytes) -> bool:
    try:
        with Image.open(BytesIO(content), formats=("PNG", "JPEG", "WEBP")) as image:
            if image.width * image.height > 20_000_000 or getattr(image, "is_animated", False):
                return False
            image.verify()
        with Image.open(BytesIO(content)) as image:
            image.load()
        return True
    except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
        return False


def encode_image_base64(content: bytes, img_format: str = "jpeg") -> str:
    encoded = base64.b64encode(content).decode('utf-8')
    return f"data:image/{img_format};base64,{encoded}"

