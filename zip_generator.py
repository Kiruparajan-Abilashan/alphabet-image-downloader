"""Create selected-image ZIPs with a source and attribution manifest."""

from __future__ import annotations

import csv
import re
import zipfile
from io import BytesIO, StringIO
from typing import Any, Callable

from image_downloader import download_image


def _filename_label(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", value).strip("_").title() or "Image"


def create_image_zip(
    letter: str,
    images: list[dict[str, Any]],
    downloader: Callable[[str], tuple[bytes, str]] = download_image,
    progress: Callable[[int, int, str], None] | None = None,
) -> tuple[bytes, list[str], list[str]]:
    """Return (zip_bytes, included_filenames, errors); failed files are omitted."""
    letter = letter.strip().upper()
    if len(letter) != 1 or letter not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        raise ValueError("Choose one English letter from A to Z.")
    if not images:
        raise ValueError("Select at least one image before creating a ZIP file.")

    archive_buffer = BytesIO()
    included: list[str] = []
    errors: list[str] = []
    manifest_rows: list[dict[str, str]] = []
    with zipfile.ZipFile(archive_buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        total = len(images)
        for index, item in enumerate(images, start=1):
            word = str(item.get("word") or "image")
            try:
                data, extension = downloader(str(item["url"]))
                filename = f"{index:02d}_{_filename_label(word)}{extension}"
                archive.writestr(f"{letter}/{filename}", data)
                included.append(filename)
                manifest_rows.append({
                    "filename": filename,
                    "vocabulary_word": word,
                    "search_query": str(item.get("search_query", word)),
                    "source_url": str(item.get("source_url", "")),
                    "photographer": str(item.get("photographer", "Unknown contributor")),
                    "attribution": f"{item.get('photographer', 'Unknown contributor')} via Pixabay",
                })
            except Exception as exc:  # Keep the rest of the user-selected downloads usable.
                errors.append(f"{word}: {exc}")
            if progress:
                progress(index, total, word)

        manifest_buffer = StringIO(newline="")
        fieldnames = ["filename", "vocabulary_word", "search_query", "source_url", "photographer", "attribution"]
        writer = csv.DictWriter(manifest_buffer, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(manifest_rows)
        archive.writestr("manifest.csv", manifest_buffer.getvalue().encode("utf-8-sig"))

    if not included:
        raise ValueError("None of the selected images could be downloaded. Please select other images and try again.")
    return archive_buffer.getvalue(), included, errors

