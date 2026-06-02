import pytest

from tarvo import jira


class _FakeIssue:
    def __init__(self, raw: dict[str, object]):
        self.raw = raw


def test_make_client_prefers_bearer(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    class FakeJIRA:
        def __init__(
            self,
            *,
            options: dict[str, str],
            token_auth: str | None = None,
            basic_auth: tuple[str, str] | None = None,
        ):
            captured["options"] = options
            captured["token_auth"] = token_auth
            captured["basic_auth"] = basic_auth

    monkeypatch.setattr(jira, "JIRA", FakeJIRA)
    monkeypatch.setattr(jira.settings, "jira_bearer_token", "token-abc")
    monkeypatch.setattr(jira.settings, "jira_email", "")
    monkeypatch.setattr(jira.settings, "jira_api_token", "")
    monkeypatch.setattr(jira.settings, "jira_cloud_id", "cloud-xyz")

    jira.make_client()

    assert captured["options"] == {
        "server": "https://api.atlassian.com/ex/jira/cloud-xyz",
        "rest_api_version": "3",
    }
    assert captured["token_auth"] == "token-abc"
    assert captured["basic_auth"] is None


def test_make_client_uses_basic_auth(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    class FakeJIRA:
        def __init__(
            self,
            *,
            options: dict[str, str],
            token_auth: str | None = None,
            basic_auth: tuple[str, str] | None = None,
        ):
            captured["options"] = options
            captured["token_auth"] = token_auth
            captured["basic_auth"] = basic_auth

    monkeypatch.setattr(jira, "JIRA", FakeJIRA)
    monkeypatch.setattr(jira.settings, "jira_bearer_token", "")
    monkeypatch.setattr(jira.settings, "jira_email", "user@example.com")
    monkeypatch.setattr(jira.settings, "jira_api_token", "secret")
    monkeypatch.setattr(jira.settings, "jira_cloud_id", "cloud-xyz")

    jira.make_client()

    assert captured["options"] == {
        "server": "https://api.atlassian.com/ex/jira/cloud-xyz",
        "rest_api_version": "3",
    }
    assert captured["token_auth"] is None
    assert captured["basic_auth"] == ("user@example.com", "secret")


def test_make_client_missing_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(jira.settings, "jira_bearer_token", "")
    monkeypatch.setattr(jira.settings, "jira_email", "")
    monkeypatch.setattr(jira.settings, "jira_api_token", "")
    with pytest.raises(RuntimeError):
        jira.make_client()


def test_get_fetches_and_parses_issue(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeClient:
        def issue(self, issue_key: str) -> _FakeIssue:
            assert issue_key == "TMET-42"
            return _FakeIssue({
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
            })

    monkeypatch.setattr(jira, "make_client", lambda: FakeClient())

    issue = jira.get("TMET-42")
    assert issue.key == "TMET-42"
    assert issue.summary == "Investigate thing"
    assert issue.status == "To Do"
    assert issue.labels == ["security", "infra"]


def test_query_builds_project_scoped_jql(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(jira.settings, "jira_project_key", "TMET")
    captured: dict[str, object] = {}

    class FakeClient:
        def search_issues(
            self, *, jql_str: str, maxResults: int, fields: str
        ) -> list[_FakeIssue]:
            captured["jql"] = jql_str
            captured["max_results"] = maxResults
            captured["fields"] = fields
            return []

    monkeypatch.setattr(jira, "make_client", lambda: FakeClient())

    issues = jira.query('status = "To Do"', max_results=5)
    assert issues == []
    assert captured["jql"] == 'project = TMET AND status = "To Do"'
    assert captured["max_results"] == 5
    assert captured["fields"] == "summary,status,issuetype,priority,assignee,labels,description"
