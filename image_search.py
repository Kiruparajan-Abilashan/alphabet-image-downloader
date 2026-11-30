"""Pixabay search client with short-lived-result handling and deduplication."""

from __future__ import annotations

import os
import re
from pathlib import Path
from dataclasses import dataclass
from typing import Any, Callable

import requests
import streamlit as st
from dotenv import dotenv_values, load_dotenv

from vocabulary import get_words

API_URL = "https://pixabay.com/api/"
MAX_RESULTS = 100
SEARCH_HITS_PER_WORD = 10
TIMEOUT = (5, 20)
PROJECT_DIR = Path(__file__).resolve().parent
DOTENV_PATH = PROJECT_DIR / ".env"
load_dotenv(DOTENV_PATH, override=False)


class ImageSearchError(RuntimeError):
    """Understandable failure returned by the Pixabay client."""


@dataclass(frozen=True)
class SearchOutcome:
    images: list[dict[str, Any]]
    warnings: list[str]
    terms_searched: int
    unavailable_words: list[str]


@dataclass(frozen=True)
class APIConnectionResult:
    status: str
    message: str


def get_api_key() -> str:
    """Return the configured key in secrets, environment, then project .env order."""
    try:
        secret_key = st.secrets.get("PIXABAY_API_KEY", "")
    except Exception:
        secret_key = ""
    if str(secret_key).strip():
        return str(secret_key).strip()

    env_key = os.getenv("PIXABAY_API_KEY", "")
    if env_key.strip():
        return env_key.strip()

    file_key = dotenv_values(DOTENV_PATH).get("PIXABAY_API_KEY", "")
    return str(file_key).strip()


def test_pixabay_connection(api_key: str | None = None) -> APIConnectionResult:
    """Make a small, uncached request and describe the API connection state."""
    key = (api_key if api_key is not None else get_api_key()).strip()
    if not key:
        return APIConnectionResult(
            "missing",
            f"No API key found. Create {DOTENV_PATH} and add PIXABAY_API_KEY=your_key, or configure PIXABAY_API_KEY in Streamlit secrets.",
        )
    try:
        response = requests.get(
            API_URL,
            params={"key": key, "q": "apple", "image_type": "photo", "safesearch": "true", "per_page": 3},
            timeout=TIMEOUT,
        )
    except requests.Timeout:
        return APIConnectionResult("network_error", "Pixabay did not respond before the timeout. Check your connection and try again.")
    except requests.RequestException:
        return APIConnectionResult("network_error", "Could not connect to Pixabay. Check that internet access is available.")

    if response.status_code in (401, 403):
        return APIConnectionResult("invalid", "Pixabay rejected the API key. Verify or regenerate it in your Pixabay API settings.")
    if response.status_code == 429:
        return APIConnectionResult("rate_limited", "Pixabay is rate limiting requests. Wait before testing or searching again.")
    if response.status_code == 400:
        return APIConnectionResult("bad_request", "Pixabay rejected the test search. Check the API configuration and try again.")
    if not response.ok:
        return APIConnectionResult("network_error", f"Pixabay returned HTTP {response.status_code}. Try again later.")
    try:
        payload = response.json()
    except ValueError:
        return APIConnectionResult("invalid_response", "Pixabay returned a response that was not valid JSON.")
    hits = payload.get("hits") if isinstance(payload, dict) else None
    if isinstance(hits, list) and hits:
        return APIConnectionResult("connected", f"Connected to Pixabay. The apple test returned {len(hits)} photo result(s).")
    if isinstance(hits, list):
        return APIConnectionResult("no_results", "Pixabay accepted the key, but the apple test returned no photos.")
    return APIConnectionResult("invalid_response", "Pixabay's JSON response did not contain valid search results.")


@st.cache_data(ttl=24 * 60 * 60, show_spinner=False)
def _cached_search(term: str, per_page: int, api_key: str) -> list[dict[str, Any]]:
    """Cache each API term for 24 hours, as required by Pixabay."""
    try:
        response = requests.get(
            API_URL,
            params={
                "key": api_key,
                "q": term,
                "image_type": "photo",
                "safesearch": "true",
                "per_page": per_page,
                "page": 1,
                "order": "popular",
            },
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        raise ImageSearchError("Could not reach Pixabay. Check your connection and try again.") from exc

    if response.status_code == 429:
        raise ImageSearchError("Pixabay's request limit was reached. Wait a little while and try again.")
    if response.status_code in (401, 403):
        raise ImageSearchError("Pixabay did not accept the API key. Verify it in your Streamlit secrets or project .env file.")
    if response.status_code == 400:
        raise ImageSearchError("Pixabay rejected the search request. Check the API settings and try again.")
    try:
        response.raise_for_status()
        payload = response.json()
    except (requests.HTTPError, ValueError) as exc:
        raise ImageSearchError("Pixabay returned an unexpected response. Please try again later.") from exc

    hits = payload.get("hits", []) if isinstance(payload, dict) else []
    if not isinstance(hits, list):
        return []
    return hits


def _match_tags(tags: str, term: str) -> bool:
    """Reject results whose returned tags do not contain the searched concept."""
    tokens = set(re.findall(r"[a-z0-9]+", tags.lower()))
    term_tokens = re.findall(r"[a-z0-9]+", term.lower())
    return bool(term_tokens) and all(token in tokens for token in term_tokens)


ALTERNATIVE_QUERIES: dict[str, tuple[str, ...]] = {
    "aeroplane": ("airplane",),
    "airplane": ("aeroplane",),
    "alarm clock": ("alarm clock bedside",),
    "acorn tree": ("oak tree acorns",),
    "allium": ("ornamental onion flower",),
    "anemone": ("anemone flower",),
}


def _best_matching_hit(hits: list[dict[str, Any]], query: str, seen_urls: set[str]) -> dict[str, Any] | None:
    """Choose the highest resolution unique photo whose tags match this query."""
    candidates = []
    for hit in hits:
        url = hit.get("largeImageURL") or hit.get("webformatURL")
        if not url or url in seen_urls or not _match_tags(str(hit.get("tags", "")), query):
            continue
        width = int(hit.get("imageWidth") or hit.get("webformatWidth") or 0)
        height = int(hit.get("imageHeight") or hit.get("webformatHeight") or 0)
        candidates.append((width * height, hit))
    return max(candidates, key=lambda candidate: candidate[0])[1] if candidates else None


def search_images(
    letter: str,
    count: int,
    api_key: str | None = None,
    progress: Callable[[int, int, str], None] | None = None,
) -> SearchOutcome:
    """Return at most one unique photo for each requested vocabulary example."""
    if letter.strip().upper() not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" or len(letter.strip()) != 1:
        raise ImageSearchError("Choose one English letter from A to Z.")
    if isinstance(count, bool) or not isinstance(count, int) or count < 1 or count > MAX_RESULTS:
        raise ImageSearchError(f"Choose a number of images from 1 to {MAX_RESULTS}.")
    key = str(api_key).strip() if api_key is not None else get_api_key()
    if not key:
        raise ImageSearchError(f"Pixabay API key is missing. Create {DOTENV_PATH} and add PIXABAY_API_KEY=your_key, or configure PIXABAY_API_KEY in Streamlit secrets.")

    images: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    warnings: list[str] = []
    unavailable_words: list[str] = []
    terms_searched = 0
    vocabulary = get_words(letter)
    requested_words = vocabulary[:count]
    if count > len(vocabulary):
        warnings.append(f"Only {len(vocabulary)} vocabulary examples are available for {letter.upper()}; {count} were requested.")

    for index, word in enumerate(requested_words, start=1):
        if progress:
            progress(index, len(requested_words), word)
        queries = (word, *ALTERNATIVE_QUERIES.get(word, ()))
        selected = None
        selected_query = word
        for query in queries:
            terms_searched += 1
            try:
                hits = _cached_search(query, SEARCH_HITS_PER_WORD, key)
            except ImageSearchError as exc:
                if "request limit" in str(exc).lower() or "did not accept" in str(exc).lower():
                    raise
                warnings.append(f"Search for {word.title()} using '{query}' failed: {exc}")
                continue
            selected = _best_matching_hit(hits, query, seen_urls)
            if selected:
                selected_query = query
                break

        if not selected:
            unavailable_words.append(word)
            warnings.append(f"No suitable unique photo was found for {word.title()}.")
            continue

        url = selected.get("largeImageURL") or selected.get("webformatURL")
        seen_urls.add(url)
        images.append({
            "id": selected.get("id"),
            "url": url,
            "preview_url": selected.get("previewURL") or selected.get("webformatURL") or url,
            "tags": str(selected.get("tags", "")),
            "word": word,
            "search_query": selected_query,
            "photographer": selected.get("user", "Unknown contributor"),
            "source_url": selected.get("pageURL", ""),
        })

    return SearchOutcome(images=images, warnings=warnings, terms_searched=terms_searched, unavailable_words=unavailable_words)

