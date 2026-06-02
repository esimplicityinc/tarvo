import io

import httpx
import pytest

from tarvo import doctor


def test_doctor_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doctor.settings, "jira_bearer_token", "token")
    monkeypatch.setattr(doctor.settings, "jira_email", "")
    monkeypatch.setattr(doctor.settings, "jira_api_token", "")
    monkeypatch.setattr(doctor.settings, "jira_project_key", "TMET")
    monkeypatch.setattr(doctor.settings, "jira_project_id", "11470")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/project/TMET"):
            return httpx.Response(200, request=request, json={"id": "11470"})
        if request.url.path.endswith("/search/jql"):
            return httpx.Response(200, request=request, json={"issues": [{"key": "TMET-1"}]})
        return httpx.Response(404, request=request, json={})

    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        doctor,
        "make_client",
        lambda: httpx.Client(transport=transport, headers={"Authorization": "Bearer token"}),
    )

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

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/project/TMET"):
            return httpx.Response(200, request=request, json={"id": "99999"})
        if request.url.path.endswith("/search/jql"):
            return httpx.Response(200, request=request, json={"issues": []})
        return httpx.Response(404, request=request, json={})

    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        doctor,
        "make_client",
        lambda: httpx.Client(transport=transport, headers={"Authorization": "Bearer token"}),
    )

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
