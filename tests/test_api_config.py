from types import SimpleNamespace

import requests

import image_search


def test_api_key_lookup_uses_secrets_then_environment_then_project_file(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("PIXABAY_API_KEY=file-key\n", encoding="utf-8")
    monkeypatch.setattr(image_search, "DOTENV_PATH", env_file)
    monkeypatch.setattr(image_search.st, "secrets", {})
    monkeypatch.setenv("PIXABAY_API_KEY", " env-key ")
    assert image_search.get_api_key() == "env-key"

    monkeypatch.setattr(image_search.st, "secrets", {"PIXABAY_API_KEY": " secret-key "})
    assert image_search.get_api_key() == "secret-key"

    monkeypatch.setattr(image_search.st, "secrets", {})
    monkeypatch.delenv("PIXABAY_API_KEY")
    assert image_search.get_api_key() == "file-key"


def test_connection_test_reports_missing_key(monkeypatch):
    monkeypatch.setattr(image_search, "get_api_key", lambda: "")
    result = image_search.test_pixabay_connection()
    assert result.status == "missing"
    assert ".env" in result.message


def test_connection_test_classifies_success_auth_and_rate_limit(monkeypatch):
    monkeypatch.setattr(image_search, "get_api_key", lambda: "safe-test-key")
    monkeypatch.setattr(image_search.requests, "get", lambda *args, **kwargs: SimpleNamespace(status_code=200, ok=True, json=lambda: {"hits": [{"id": 1}]}))
    assert image_search.test_pixabay_connection().status == "connected"

    monkeypatch.setattr(image_search.requests, "get", lambda *args, **kwargs: SimpleNamespace(status_code=403, ok=False))
    assert image_search.test_pixabay_connection().status == "invalid"

    monkeypatch.setattr(image_search.requests, "get", lambda *args, **kwargs: SimpleNamespace(status_code=429, ok=False))
    assert image_search.test_pixabay_connection().status == "rate_limited"


def test_connection_test_handles_network_and_invalid_json(monkeypatch):
    monkeypatch.setattr(image_search, "get_api_key", lambda: "safe-test-key")

    def timeout(*args, **kwargs):
        raise requests.Timeout()

    monkeypatch.setattr(image_search.requests, "get", timeout)
    assert image_search.test_pixabay_connection().status == "network_error"

    monkeypatch.setattr(image_search.requests, "get", lambda *args, **kwargs: SimpleNamespace(status_code=200, ok=True, json=lambda: (_ for _ in ()).throw(ValueError())))
    assert image_search.test_pixabay_connection().status == "invalid_response"
