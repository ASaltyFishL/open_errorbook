import base64
import io
from typing import Tuple

from PIL import Image


ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def decode_base64_image(image_data: str) -> bytes:
    encoded = image_data.split(",")[1] if "," in image_data else image_data
    return base64.b64decode(encoded)


def crop_image_bytes(image_bytes: bytes, crop: dict) -> Tuple[bytes, str]:
    x, y, width, height = crop["x"], crop["y"], crop["width"], crop["height"]
    img = Image.open(io.BytesIO(image_bytes))
    cropped_img = img.crop((x, y, x + width, y + height))
    img_bytes = io.BytesIO()
    cropped_img.save(img_bytes, format="PNG")
    return img_bytes.getvalue(), "PNG"
