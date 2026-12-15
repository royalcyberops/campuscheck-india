"""Terminal interface to the same assessment used by FastAPI."""
import argparse
import json
import sys


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(3, f"Invalid arguments: {message}\n")


def main(argv=None):
    parser = Parser(description="Check an Indian institution against public records.",
                    epilog='Examples: python cli.py "Mangalore University" | python cli.py "Unlisted Academy" --json')
    parser.add_argument("name")
    parser.add_argument("--website", default="")
    parser.add_argument("--email", default="")
    parser.add_argument("--programme", default="")
    parser.add_argument("--year", type=int, help="Intake year")
    parser.add_argument("--founded", type=int, help="Claimed founding year")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--live", action="store_true", help="Check TLS and registration for registered hosts")
    fields = vars(parser.parse_args(argv))
    as_json = fields.pop("json")
    fields["q"] = fields.pop("name")
    if fields["year"] is None:
        fields.pop("year")

    from fastapi import HTTPException
    from pydantic import ValidationError
    from app.assessment import Assessment, assess
    from app.main import verify
    try:
        data = Assessment(**fields)
        report = assess(data, verify(data.q))
    except (ValidationError, HTTPException) as exc:
        message = exc.detail if isinstance(exc, HTTPException) else "Check field lengths and years."
        if as_json:
            print(json.dumps({"error": message}))
        else:
            print(message, file=sys.stderr)
        return 3

    if as_json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print(report["verdict"])
        print("Passed {pass} | Failed {fail} | Unknown {unknown}".format(**report["totals"]))
        for check in report["checks"]:
            evidence = " ".join(check["evidence"].split())
            print(f'{check["status"].upper()} | {check["title"]} | {evidence}')
    return {"Genuine": 0, "Likely Fake": 1, "Unverified": 2}[report["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
