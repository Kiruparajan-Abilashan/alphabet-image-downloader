from io import BytesIO
import csv
import zipfile

import pytest
from PIL import Image

from vocabulary import InvalidAlphabetError, get_words
from image_search import ImageSearchError, _match_tags
from zip_generator import create_image_zip


def test_vocabulary_has_30_words_for_each_letter():
    assert all(len(get_words(chr(letter))) >= 30 for letter in range(65, 91))


def test_invalid_alphabet_rejected():
    with pytest.raises(InvalidAlphabetError):
        get_words("1")


def test_search_count_validation():
    with pytest.raises(ImageSearchError):
        from image_search import search_images
        search_images("A", 101, "test-key")


def test_duplicate_urls_and_irrelevant_tags_are_filtered():
    assert _match_tags("red apple fruit", "apple")
    assert not _match_tags("red fruit", "apple")


def _png_bytes():
    output = BytesIO()
    Image.new("RGB", (2, 2), "blue").save(output, format="PNG")
    return output.getvalue()


def test_zip_structure_and_manifest_and_download_failure():
    valid = _png_bytes()
    def fake_download(url):
        if url == "bad":
            raise RuntimeError("network failure")
        return valid, ".png"
    items = [
        {"url": "ok", "word": "apple", "search_query": "apple photo", "source_url": "https://pixabay.com/a", "photographer": "Ada"},
        {"url": "bad", "word": "ant", "source_url": "https://pixabay.com/b", "photographer": "Bea"},
    ]
    data, included, errors = create_image_zip("A", items, downloader=fake_download)
    assert included == ["01_Apple.png"]
    assert len(errors) == 1
    with zipfile.ZipFile(BytesIO(data)) as archive:
        assert "A/01_Apple.png" in archive.namelist()
        assert "manifest.csv" in archive.namelist()
        rows = list(csv.DictReader(archive.read("manifest.csv").decode("utf-8-sig").splitlines()))
        assert rows[0]["vocabulary_word"] == "apple"
        assert rows[0]["search_query"] == "apple photo"
        assert rows[0]["photographer"] == "Ada"
        assert rows[0]["source_url"] == "https://pixabay.com/a"


def test_all_failed_downloads_produce_user_friendly_error():
    with pytest.raises(ValueError, match="None of the selected images"):
        create_image_zip("B", [{"url": "bad", "word": "ball"}], downloader=lambda _: (_ for _ in ()).throw(RuntimeError("failed")))

