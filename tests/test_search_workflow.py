from io import BytesIO
import csv
import zipfile

from PIL import Image

import image_search
from vocabulary import get_words
from zip_generator import create_image_zip


def _hit(query, url=None, hit_id=1):
    safe_query = query.replace(" ", "-")
    photo_url = url or f"https://images.example/{safe_query}.jpg"
    return {
        "id": hit_id,
        "largeImageURL": photo_url,
        "webformatURL": photo_url,
        "previewURL": f"{photo_url}?preview=1",
        "tags": f"{query} photo",
        "user": f"Photographer {hit_id}",
        "pageURL": f"https://pixabay.com/photos/{hit_id}/",
        "imageWidth": 1200,
        "imageHeight": 800,
    }


def test_a_30_returns_one_differently_labelled_photo_for_each_word(monkeypatch):
    calls = []

    def fake_search(query, per_page, api_key):
        calls.append((query, per_page))
        return [_hit(query, hit_id=len(calls))]

    monkeypatch.setattr(image_search, "_cached_search", fake_search)
    progress = []
    result = image_search.search_images("A", 30, "test-key", lambda done, total, word: progress.append((done, total, word)))

    expected_words = list(get_words("A"))
    assert len(result.images) == 30
    assert [item["word"] for item in result.images] == expected_words
    assert len({item["word"] for item in result.images}) == 30
    assert len({item["url"] for item in result.images}) == 30
    assert [call[0] for call in calls] == expected_words
    assert all(per_page == image_search.SEARCH_HITS_PER_WORD for _, per_page in calls)
    assert progress[-1] == (30, 30, expected_words[-1])


def test_duplicate_urls_and_missing_word_do_not_get_mislabeled(monkeypatch):
    shared_url = "https://images.example/shared.jpg"

    def fake_search(query, per_page, api_key):
        if query == "apple":
            return [_hit(query, shared_url)]
        if query == "ant":
            return [_hit(query, shared_url)]
        return []

    monkeypatch.setattr(image_search, "_cached_search", fake_search)
    result = image_search.search_images("A", 2, "test-key")

    assert [(item["word"], item["url"]) for item in result.images] == [("apple", shared_url)]
    assert result.unavailable_words == ["ant"]


def test_partial_search_failure_keeps_correct_labels(monkeypatch):
    def fake_search(query, per_page, api_key):
        if query == "apple":
            raise image_search.ImageSearchError("temporary network failure")
        return [_hit(query, hit_id=2)]

    monkeypatch.setattr(image_search, "_cached_search", fake_search)
    result = image_search.search_images("A", 2, "test-key")

    assert [item["word"] for item in result.images] == ["ant"]
    assert result.unavailable_words == ["apple"]
    assert any("apple" in warning.lower() for warning in result.warnings)


def test_alternative_query_preserves_original_vocabulary_label(monkeypatch):
    calls = []

    def fake_search(query, per_page, api_key):
        calls.append(query)
        return [] if query == "aeroplane" else [_hit(query)]

    monkeypatch.setattr(image_search, "_cached_search", fake_search)
    result = image_search.search_images("A", 4, "test-key")

    aeroplane = next(item for item in result.images if item["word"] == "aeroplane")
    assert aeroplane["search_query"] == "airplane"
    assert calls[:5] == ["apple", "ant", "alligator", "aeroplane", "airplane"]


def test_custom_count_and_vocabulary_limit(monkeypatch):
    monkeypatch.setattr(image_search, "_cached_search", lambda query, per_page, api_key: [_hit(query, hit_id=hash(query))])
    custom_result = image_search.search_images("B", 15, "test-key")
    assert len(custom_result.images) == 15
    assert len({item["word"] for item in custom_result.images}) == 15

    limited_result = image_search.search_images("B", 50, "test-key")
    assert len(limited_result.images) == len(get_words("B"))
    assert any("Only 30 vocabulary examples" in warning for warning in limited_result.warnings)


def test_zip_uses_vocabulary_names_and_records_search_query():
    image_bytes = BytesIO()
    Image.new("RGB", (2, 2), "orange").save(image_bytes, format="JPEG")
    data, included, errors = create_image_zip(
        "A",
        [{"url": "photo", "word": "alarm clock", "search_query": "alarm clock bedside", "photographer": "Ada", "source_url": "https://pixabay.com/a"}],
        downloader=lambda _: (image_bytes.getvalue(), ".jpg"),
    )

    assert included == ["01_Alarm_Clock.jpg"]
    assert errors == []
    with zipfile.ZipFile(BytesIO(data)) as archive:
        assert "A/01_Alarm_Clock.jpg" in archive.namelist()
        rows = list(csv.DictReader(archive.read("manifest.csv").decode("utf-8-sig").splitlines()))
    assert rows[0]["vocabulary_word"] == "alarm clock"
    assert rows[0]["search_query"] == "alarm clock bedside"
    assert rows[0]["photographer"] == "Ada"
