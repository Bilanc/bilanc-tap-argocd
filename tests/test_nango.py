from unittest import mock

import pytest

from tap_argocd import nango

NANGO_CONFIG = {
    "start_date": "2026-01-01T00:00:00Z",
    "nango_secret_key": "secret",
    "nango_connection_id": "conn-1",
}


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code
        self.ok = status_code < 400
        self.reason = ""

    def json(self):
        return self.payload


def connection(api_key="token-1", hostname="argocd.acme.io"):
    return FakeResponse(
        {
            "credentials": {"type": "API_KEY", "apiKey": api_key},
            "connection_config": {"hostname": hostname},
        }
    )


@pytest.fixture
def mock_get():
    with mock.patch("tap_argocd.nango.requests.get") as patched:
        yield patched


def test_token_and_base_url_come_from_the_connection(mock_get):
    mock_get.return_value = connection()

    config = nango.resolve_config(NANGO_CONFIG)

    assert config["token"] == "token-1"
    assert config["base_url"] == "https://argocd.acme.io"
    args, kwargs = mock_get.call_args
    assert args[0].endswith("/connection/conn-1")
    assert kwargs["params"] == {"provider_config_key": "argo-cd"}
    assert kwargs["headers"]["Authorization"] == "Bearer secret"


def test_configured_base_url_wins_over_the_hostname(mock_get):
    mock_get.return_value = connection()

    config = nango.resolve_config({**NANGO_CONFIG, "base_url": "https://cd.internal"})

    assert config["base_url"] == "https://cd.internal"


def test_hostname_with_scheme_is_kept(mock_get):
    mock_get.return_value = connection(hostname="http://argocd.local/")

    assert nango.resolve_config(NANGO_CONFIG)["base_url"] == "http://argocd.local"


def test_connection_without_api_key_fails(mock_get):
    mock_get.return_value = connection(api_key=None)

    with pytest.raises(nango.NangoError, match="has no API key"):
        nango.resolve_config(NANGO_CONFIG)


def test_connection_without_hostname_or_base_url_fails(mock_get):
    mock_get.return_value = connection(hostname=None)

    with pytest.raises(nango.NangoError, match="Missing base_url"):
        nango.resolve_config(NANGO_CONFIG)


def test_client_error_is_raised_without_retry(mock_get):
    mock_get.return_value = FakeResponse(
        {"error": {"code": "unknown_connection", "message": "gone"}}, 404
    )

    with pytest.raises(nango.NangoError, match="unknown_connection: gone"):
        nango.resolve_config(NANGO_CONFIG)
    assert mock_get.call_count == 1


def test_direct_config_skips_nango(mock_get):
    config = nango.resolve_config(
        {"start_date": "2026-01-01T00:00:00Z", "base_url": "https://cd", "token": "t"}
    )

    assert config["token"] == "t"
    mock_get.assert_not_called()


def test_direct_config_without_token_fails(mock_get):
    with pytest.raises(nango.NangoError, match="Missing token"):
        nango.resolve_config({"start_date": "2026-01-01T00:00:00Z", "base_url": "https://cd"})
