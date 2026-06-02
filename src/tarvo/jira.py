import argparse
import base64
import sys
from dataclasses import dataclass
from typing import Any

import httpx

from tarvo.settings import settings


@dataclass
class Issue:
    key: str
    id: str
    summary: str
    status: str
    issue_type: str
    priority: str | None
    assignee: str | None
    labels: list[str]
    description_raw: Any
    url: str


def auth_headers() -> dict[str, str]:
    if settings.jira_bearer_token:
        return {"Authorization": f"Bearer {settings.jira_bearer_token}"}

    if not settings.jira_email or not settings.jira_api_token:
        raise RuntimeError(
            "Jira credentials not found. Set JIRA_EMAIL + JIRA_API_TOKEN "
            "(or JIRA_BEARER_TOKEN) in the environment or .env file."
        )

    encoded = base64.b64encode(
        f"{settings.jira_email}:{settings.jira_api_token}".encode()
    ).decode()
    return {"Authorization": f"Basic {encoded}"}


def make_client() -> httpx.Client:
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        **auth_headers(),
    }
    return httpx.Client(headers=headers, timeout=30)


def parse_issue(data: dict[str, Any]) -> Issue:
    fields = data.get("fields", {})
    key = data.get("key", "")
    return Issue(
        key=key,
        id=data.get("id", ""),
        summary=fields.get("summary", ""),
        status=(fields.get("status") or {}).get("name", ""),
        issue_type=(fields.get("issuetype") or {}).get("name", ""),
        priority=(fields.get("priority") or {}).get("name"),
        assignee=(fields.get("assignee") or {}).get("displayName"),
        labels=fields.get("labels") or [],
        description_raw=fields.get("description"),
        url=f"https://esimplicity.atlassian.net/browse/{key}",
    )


def get(issue_key: str) -> Issue:
    with make_client() as client:
        response = client.get(f"{settings.base_url}/issue/{issue_key}")
        response.raise_for_status()
    return parse_issue(response.json())


def query(jql_fragment: str = "", max_results: int = 50) -> list[Issue]:
    base_jql = f"project = {settings.jira_project_key}"
    jql = f"{base_jql} AND {jql_fragment}" if jql_fragment.strip() else base_jql
    payload = {
        "jql": jql,
        "maxResults": max_results,
        "fields": [
            "summary",
            "status",
            "issuetype",
            "priority",
            "assignee",
            "labels",
            "description",
        ],
    }
    with make_client() as client:
        response = client.post(f"{settings.base_url}/search/jql", json=payload)
        response.raise_for_status()
    data = response.json()
    return [parse_issue(item) for item in data.get("issues", [])]


def _print_issue(issue: Issue) -> None:
    print(f"{issue.key} - {issue.summary}")
    print(f"  URL:      {issue.url}")
    print(f"  Type:     {issue.issue_type}")
    print(f"  Status:   {issue.status}")
    print(f"  Priority: {issue.priority}")
    print(f"  Assignee: {issue.assignee}")
    if issue.labels:
        print(f"  Labels:   {', '.join(issue.labels)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="tarvo Jira read-only client")
    sub = parser.add_subparsers(dest="command", required=True)

    p_get = sub.add_parser("get", help="Fetch one issue")
    p_get.add_argument("key")

    p_query = sub.add_parser("query", help="Query issues in configured project")
    p_query.add_argument("jql", nargs="?", default="")
    p_query.add_argument("--max-results", type=int, default=50)

    args = parser.parse_args(argv)
    try:
        if args.command == "get":
            _print_issue(get(args.key))
            return 0

        issues = query(args.jql, max_results=args.max_results)
        if not issues:
            print("No issues found.")
            return 0
        for issue in issues:
            print(f"{issue.key:12s}  [{issue.status:10s}]  {issue.summary}")
        return 0
    except httpx.HTTPStatusError as exc:
        print(f"HTTP {exc.response.status_code}: {exc.response.text}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
