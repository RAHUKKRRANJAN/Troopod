import base64
import hashlib
import io
from typing import Tuple

import httpx
from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


def to_base64(image_bytes: bytes, media_type: str) -> str:
    encoded = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:{media_type};base64,{encoded}"


async def validate_image(file: UploadFile, max_size_mb: int = 10) -> Tuple[bool, str]:
    if file.content_type not in ALLOWED_TYPES:
        return False, "Invalid image type. Allowed: JPEG, PNG, WEBP, GIF"

    content = await file.read()
    await file.seek(0)

    max_size_bytes = max_size_mb * 1024 * 1024
    if len(content) > max_size_bytes:
        return False, f"Image exceeds {max_size_mb}MB size limit"

    try:
        Image.open(io.BytesIO(content)).verify()
    except (UnidentifiedImageError, OSError):
        return False, "Image appears to be corrupt or unreadable"

    return True, ""


async def fetch_image_from_url(url: str, timeout: int = 15) -> bytes:
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        response = await client.get(url)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if not any(t in content_type for t in ALLOWED_TYPES):
            raise ValueError("URL does not point to a supported image type")
        return response.content


def get_image_hash(image_bytes: bytes) -> str:
    return hashlib.md5(image_bytes).hexdigest()
