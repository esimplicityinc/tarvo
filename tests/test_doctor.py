import io

import pytest

from tarvo import doctor


class _FakeProject:
    def __init__(self, project_id: str):
        self.raw = {"id": project_id}


def test_doctor_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor.settings, "jira_bearer_token", "token")
    monkeypatch.setattr(doctor.settings, "jira_email", "")
    monkeypatch.setattr(doctor.settings, "jira_api_token", "")
    monkeypatch.setattr(doctor.settings, "jira_project_key", "TMET")
    monkeypatch.setattr(doctor.settings, "jira_project_id", "11470")

    class FakeClient:
        def project(self, key: str) -> _FakeProject:
            assert key == "TMET"
            return _FakeProject("11470")

        def search_issues(self, *, jql_str: str, maxResults: int, fields: str) -> list[object]:
            assert jql_str.startswith("project = TMET")
            assert maxResults == 1
            assert fields == "id,key"
            return [object()]

    monkeypatch.setattr(doctor, "make_client", lambda: FakeClient())

    out = io.StringIO()
    err = io.StringIO()
    code = doctor.run_doctor(out=out, err=err)
    assert code == 0
    assert "[ok] All checks passed." in out.getvalue()
    assert err.getvalue() == ""


def test_doctor_warns_on_project_id_mismatch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor.settings, "jira_bearer_token", "token")
    monkeypatch.setattr(doctor.settings, "jira_email", "")
    monkeypatch.setattr(doctor.settings, "jira_api_token", "")
    monkeypatch.setattr(doctor.settings, "jira_project_key", "TMET")
    monkeypatch.setattr(doctor.settings, "jira_project_id", "11470")

    class FakeClient:
        def project(self, key: str) -> _FakeProject:
            assert key == "TMET"
            return _FakeProject("99999")

        def search_issues(self, *, jql_str: str, maxResults: int, fields: str) -> list[object]:
            assert jql_str.startswith("project = TMET")
            assert maxResults == 1
            assert fields == "id,key"
            return []

    monkeypatch.setattr(doctor, "make_client", lambda: FakeClient())

    out = io.StringIO()
    err = io.StringIO()
    code = doctor.run_doctor(out=out, err=err)
    assert code == 1
    assert "[warning]" in out.getvalue()
    assert "[warn]" in err.getvalue()


def test_doctor_fails_without_auth(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor.settings, "jira_bearer_token", "")
    monkeypatch.setattr(doctor.settings, "jira_email", "")
    monkeypatch.setattr(doctor.settings, "jira_api_token", "")

    out = io.StringIO()
    err = io.StringIO()
    code = doctor.run_doctor(out=out, err=err)
    assert code == 1
    assert "No auth configured" in err.getvalue()
