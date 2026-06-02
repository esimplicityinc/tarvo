import base64
from typing import Any

import httpx
import pytest

from tarvo import jira


def _make_response(request: httpx.Request, payload: dict[str, Any]) -> httpx.Response:
    return httpx.Response(200, request=request, json=payload)


def test_auth_headers_prefers_bearer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(jira.settings, "jira_bearer_token", "token-abc")
    monkeypatch.setattr(jira.settings, "jira_email", "")
    monkeypatch.setattr(jira.settings, "jira_api_token", "")
    assert jira.auth_headers() == {"Authorization": "Bearer token-abc"}


def test_auth_headers_basic(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(jira.settings, "jira_bearer_token", "")
    monkeypatch.setattr(jira.settings, "jira_email", "user@example.com")
    monkeypatch.setattr(jira.settings, "jira_api_token", "secret")
    expected = base64.b64encode(b"user@example.com:secret").decode()
    assert jira.auth_headers() == {"Authorization": f"Basic {expected}"}


def test_auth_headers_missing_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(jira.settings, "jira_bearer_token", "")
    monkeypatch.setattr(jira.settings, "jira_email", "")
    monkeypatch.setattr(jira.settings, "jira_api_token", "")
    with pytest.raises(RuntimeError):
        jira.auth_headers()


def test_get_fetches_and_parses_issue(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(jira.settings, "jira_bearer_token", "token-abc")
    monkeypatch.setattr(jira.settings, "jira_cloud_id", "cloud-xyz")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path.endswith("/issue/TMET-42")
        payload = {
            "key": "TMET-42",
            "id": "10042",
            "fields": {
                "summary": "Investigate thing",
                "status": {"name": "To Do"},
                "issuetype": {"name": "Task"},
                "priority": {"name": "Medium"},
                "assignee": {"displayName": "Jane Doe"},
                "labels": ["security", "infra"],
                "description": {"type": "doc", "version": 1, "content": []},
            },
        }
        return _make_response(request, payload)

    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        jira,
        "make_client",
        lambda: httpx.Client(transport=transport, headers={"Authorization": "Bearer token-abc"}),
    )

    issue = jira.get("TMET-42")
    assert issue.key == "TMET-42"
    assert issue.summary == "Investigate thing"
    assert issue.status == "To Do"
    assert issue.labels == ["security", "infra"]


def test_query_builds_project_scoped_jql(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(jira.settings, "jira_bearer_token", "token-abc")
    monkeypatch.setattr(jira.settings, "jira_project_key", "TMET")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path.endswith("/search/jql")
        body = request.content.decode("utf-8")
        assert '"jql":"project = TMET AND status = \\"To Do\\""' in body
        assert '"maxResults":5' in body
        return _make_response(request, {"issues": []})

    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        jira,
        "make_client",
        lambda: httpx.Client(transport=transport, headers={"Authorization": "Bearer token-abc"}),
    )

    issues = jira.query('status = "To Do"', max_results=5)
    assert issues == []
