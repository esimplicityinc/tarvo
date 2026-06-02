import argparse
import sys
from typing import TextIO

import httpx

from tarvo.jira import make_client
from tarvo.settings import settings

REQUIRED_SETTINGS: list[tuple[str, str]] = [
    ("jira_cloud_id", "JIRA_CLOUD_ID"),
    ("jira_project_key", "JIRA_PROJECT_KEY"),
    ("jira_project_id", "JIRA_PROJECT_ID"),
    ("jira_email", "JIRA_EMAIL"),
    ("jira_api_token", "JIRA_API_TOKEN"),
    ("jira_bearer_token", "JIRA_BEARER_TOKEN"),
]


def _render_setting(env_key: str, value: str) -> str:
    if not value:
        return "empty"
    if env_key in {"JIRA_API_TOKEN", "JIRA_BEARER_TOKEN"}:
        if len(value) <= 8:
            return "********"
        return f"{value[:4]}...{value[-4:]}"
    return value


def run_doctor(
    jql: str | None = None,
    max_results: int = 1,
    *,
    out: TextIO = sys.stdout,
    err: TextIO = sys.stderr,
) -> int:
    ok = True

    print("-- Jira settings ------------------------------------------", file=out)
    for attr, env_key in REQUIRED_SETTINGS:
        value = getattr(settings, attr, "")
        status = _render_setting(env_key, value)
        print(f"  {env_key}: {status}", file=out)

    has_bearer = bool(settings.jira_bearer_token)
    has_basic = bool(settings.jira_email and settings.jira_api_token)
    if not has_bearer and not has_basic:
        print(
            "\n[error] No auth configured. Set JIRA_BEARER_TOKEN or both "
            "JIRA_EMAIL + JIRA_API_TOKEN.",
            file=err,
        )
        return 1

    auth_method = "Bearer token" if has_bearer else "Basic (email + API token)"
    print(f"\n  Auth method: {auth_method}", file=out)

    resolved_jql = jql or f"project = {settings.jira_project_key} ORDER BY created DESC"
    print("\n-- Live check ---------------------------------------------", file=out)
    print(f"  base_url : {settings.base_url}", file=out)
    print(f"  jql      : {resolved_jql}", file=out)

    try:
        with make_client() as client:
            project_response = client.get(
                f"{settings.base_url}/project/{settings.jira_project_key}"
            )
            project_response.raise_for_status()
            actual_id = str(project_response.json().get("id", ""))
            if actual_id and actual_id != settings.jira_project_id:
                print(
                    f"\n  [warning] JIRA_PROJECT_ID={settings.jira_project_id} "
                    f"but Jira reports id={actual_id}",
                    file=out,
                )
                ok = False
            else:
                print(f"  project  : OK (id={actual_id})", file=out)

            payload = {
                "jql": resolved_jql,
                "maxResults": max_results,
                "fields": ["id", "key"],
            }
            search_response = client.post(f"{settings.base_url}/search/jql", json=payload)
            search_response.raise_for_status()
            count = len(search_response.json().get("issues", []))
            print(f"  search   : OK (total issues visible: {count})", file=out)

    except httpx.HTTPStatusError as exc:
        print(
            f"\n[error] HTTP {exc.response.status_code}: {exc.response.text.strip()}",
            file=err,
        )
        return 1
    except httpx.HTTPError as exc:
        print(f"\n[error] Network/API error: {exc}", file=err)
        return 1

    if ok:
        print("\n[ok] All checks passed.", file=out)
        return 0

    print("\n[warn] Checks completed with warnings (see above).", file=err)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Jira credentials and connectivity.")
    parser.add_argument(
        "--jql",
        default=None,
        metavar="JQL",
        help="Custom JQL for the live search check.",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=1,
        metavar="N",
        help="Max issues to request in the validation search (default: 1).",
    )
    args = parser.parse_args(argv)
    return run_doctor(jql=args.jql, max_results=args.max_results)


if __name__ == "__main__":
    raise SystemExit(main())
