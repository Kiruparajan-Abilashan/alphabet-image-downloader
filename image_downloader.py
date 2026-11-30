"""Safe image retrieval and validation for archive creation."""

from __future__ import annotations

from io import BytesIO

import requests
from PIL import Image, UnidentifiedImageError


class ImageDownloadError(RuntimeError):
    """Raised for failed or invalid downloaded image data."""


def download_image(url: str, timeout: tuple[int, int] = (5, 30)) -> tuple[bytes, str]:
    """Download and validate an image, returning bytes and a safe JPG/PNG extension."""
    try:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": "AlphabetImageDownloader/1.0"})
        response.raise_for_status()
    except requests.RequestException as exc:
        raise ImageDownloadError("The image could not be downloaded.") from exc

    try:
        with Image.open(BytesIO(response.content)) as image:
            image.verify()
            fmt = image.format
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageDownloadError("Pixabay returned a file that is not a valid image.") from exc

    extension = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "GIF": ".gif"}.get(fmt)
    if not extension:
        raise ImageDownloadError("This image format is not supported for ZIP downloads.")
    return response.content, extension

