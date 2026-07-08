from unittest.mock import MagicMock, patch

import pytest

from repohealthbar.github_client import GitHubClientError, _exists, _get


def _mock_response(status_code: int, json_data=None, text: str = "") -> MagicMock:
    response = MagicMock()
    response.status_code = status_code
    response.ok = 200 <= status_code < 300
    response.json.return_value = json_data or {}
    response.text = text
    return response


@patch("repohealthbar.github_client.requests.get")
def test_get_raises_clear_error_on_404(mock_get):
    mock_get.return_value = _mock_response(404)
    with pytest.raises(GitHubClientError, match="not found"):
        _get("https://api.github.com/repos/x/y", token=None)


@patch("repohealthbar.github_client.requests.get")
def test_get_raises_clear_error_on_rate_limit(mock_get):
    mock_get.return_value = _mock_response(403, text="API rate limit exceeded")
    with pytest.raises(GitHubClientError, match="rate limit"):
        _get("https://api.github.com/repos/x/y", token=None)


@patch("repohealthbar.github_client.requests.get")
def test_get_raises_generic_error_on_other_failure(mock_get):
    mock_get.return_value = _mock_response(500, text="server exploded")
    with pytest.raises(GitHubClientError, match="500"):
        _get("https://api.github.com/repos/x/y", token=None)


@patch("repohealthbar.github_client.requests.get")
def test_get_succeeds_on_200(mock_get):
    mock_get.return_value = _mock_response(200, json_data={"ok": True})
    response = _get("https://api.github.com/repos/x/y", token=None)
    assert response.json() == {"ok": True}


@patch("repohealthbar.github_client.requests.get")
def test_get_includes_auth_header_when_token_given(mock_get):
    mock_get.return_value = _mock_response(200, json_data={})
    _get("https://api.github.com/repos/x/y", token="fake-token-123")
    _, kwargs = mock_get.call_args
    assert kwargs["headers"]["Authorization"] == "Bearer fake-token-123"


@patch("repohealthbar.github_client.requests.get")
def test_get_omits_auth_header_when_no_token(mock_get):
    mock_get.return_value = _mock_response(200, json_data={})
    _get("https://api.github.com/repos/x/y", token=None)
    _, kwargs = mock_get.call_args
    assert "Authorization" not in kwargs["headers"]


@patch("repohealthbar.github_client.requests.get")
def test_exists_returns_false_on_404_without_raising(mock_get):
    mock_get.return_value = _mock_response(404)
    found, data = _exists("https://api.github.com/repos/x/y/readme", token=None)
    assert found is False
    assert data is None


@patch("repohealthbar.github_client.requests.get")
def test_exists_returns_true_and_data_on_200(mock_get):
    mock_get.return_value = _mock_response(200, json_data={"size": 512})
    found, data = _exists("https://api.github.com/repos/x/y/readme", token=None)
    assert found is True
    assert data == {"size": 512}


@patch("repohealthbar.github_client.requests.get")
def test_exists_still_raises_on_rate_limit(mock_get):
    mock_get.return_value = _mock_response(403, text="API rate limit exceeded")
    with pytest.raises(GitHubClientError, match="rate limit"):
        _exists("https://api.github.com/repos/x/y/readme", token=None)


@patch("repohealthbar.github_client.requests.get")
def test_exists_still_raises_on_server_error(mock_get):
    mock_get.return_value = _mock_response(500, text="server exploded")
    with pytest.raises(GitHubClientError, match="500"):
        _exists("https://api.github.com/repos/x/y/readme", token=None)
