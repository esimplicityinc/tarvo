import argparse

import tarvo.doctor as _doctor
import tarvo.jira as _jira


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tarvo",
        description="tarvo: read-only API clients for Jira, GitHub, Slack, and more.",
    )
    sub = parser.add_subparsers(dest="service", metavar="<service>")
    sub.add_parser("jira", help="Jira read-only client. Run 'tarvo jira --help'.", add_help=False)
    sub.add_parser("doctor", help="Validate credentials and connectivity.", add_help=False)

    ns, rest = parser.parse_known_args(argv)

    if ns.service == "jira":
        return _jira.main(rest)
    if ns.service == "doctor":
        return _doctor.main(rest)

    parser.print_help()
    return 1
