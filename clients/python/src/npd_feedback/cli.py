"""NPD Endpoint Feedback API — command-line client.

Zero dependencies (Python standard library only). Submit interaction reports,
read receipts, print bundled examples, and validate a payload locally against
the proposed schema.

  npd-feedback usage                      # the self-documenting usage doc (no key)
  npd-feedback submit                     # POST a fresh success (auto id + timestamps)
  npd-feedback submit --file report.json  # POST a JSON file verbatim
  npd-feedback submit --outcome failure --status 401 \
                      --issue authentication:credentials-rejected:error:"token rejected"
  npd-feedback receipt <reportId>         # read a receipt back
  npd-feedback example [name]             # print a bundled example (or list them)
  npd-feedback validate report.json       # local validation, no network

Key resolution (first that is set): --key, --key-file, $NPD_REPORT_KEY,
then ~/.npd_feedback_api_key if it exists. Base URL: --base, $NPD_FEEDBACK_BASE_URL,
else https://directory.cms.gov.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import uuid
from datetime import datetime, timedelta, timezone
from importlib.resources import files
import urllib.error
import urllib.request

from .directory import add_directory_arguments, add_directory_fields, validate_directory

DEFAULT_BASE = "https://directory.cms.gov"
API_PATH = "/api/v1/interaction-reports"
KEY_ENV = "NPD_REPORT_KEY"
BASE_ENV = "NPD_FEEDBACK_BASE_URL"
DEFAULT_KEY_FILE = os.path.expanduser("~/.npd_feedback_api_key")

UUID_V4 = re.compile(r"\A[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\Z", re.I)
RFC_3339 = re.compile(r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})\Z")


# --------------------------------------------------------------------------- #
# resources
# --------------------------------------------------------------------------- #
def _schema() -> dict:
    return json.loads((files("npd_feedback") / "interaction_report_schema.json").read_text())


def _examples_dir():
    return files("npd_feedback") / "examples"


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def now_z(offset_seconds: int = 0) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=offset_seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def base_url(args) -> str:
    return (args.base or os.environ.get(BASE_ENV) or DEFAULT_BASE).rstrip("/")


def _read_key_file(path: str) -> str:
    try:
        with open(os.path.expanduser(path)) as fh:
            return fh.read().strip()
    except OSError as exc:
        sys.exit("cannot read key file %s: %s" % (path, exc))


def resolve_key(args):
    if getattr(args, "key", None):
        return args.key.strip()
    if getattr(args, "key_file", None):
        return _read_key_file(args.key_file)
    env = os.environ.get(KEY_ENV)
    if env:
        return env.strip()
    if os.path.exists(DEFAULT_KEY_FILE):
        return _read_key_file(DEFAULT_KEY_FILE)
    return None


def require_key(args) -> str:
    key = resolve_key(args)
    if not key:
        sys.exit(
            "No API key found. Set $%s, pass --key, or --key-file "
            "(default %s). Reading the usage doc needs no key." % (KEY_ENV, DEFAULT_KEY_FILE)
        )
    return key


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
def call(method: str, url: str, key=None, body=None, timeout: int = 30):
    headers = {"Accept": "application/json, application/problem+json"}
    data = None
    if body is not None:
        data = body if isinstance(body, (bytes, bytearray)) else json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if key:
        headers["X-API-Key"] = key
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", "replace"), dict(resp.headers)
    except urllib.error.HTTPError as exc:  # 4xx / 5xx still carry a problem+json body
        return exc.code, exc.read().decode("utf-8", "replace"), dict(exc.headers)
    except urllib.error.URLError as exc:
        sys.exit("network error: %s" % (exc.reason,))


def show(status: int, text: str, headers=None, raw: bool = False) -> int:
    out = text
    if not raw:
        try:
            out = json.dumps(json.loads(text), indent=2)
        except ValueError:
            pass
    print(out)
    loc = (headers or {}).get("Location")
    if loc:
        print("# Location: %s" % loc, file=sys.stderr)
    print("# HTTP %s" % status, file=sys.stderr)
    return 0 if 200 <= status < 300 else 1


# --------------------------------------------------------------------------- #
# local validation against the proposed report schema
# --------------------------------------------------------------------------- #
def _parse_time(value):
    if not (isinstance(value, str) and RFC_3339.match(value)):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def validate(body) -> list:
    if not isinstance(body, dict):
        return ["body must be a JSON object"]
    schema = _schema()
    props = schema["properties"]
    limits = schema["x-limits"]
    stage_codes = schema["x-stageCodes"]
    errors = validate_directory(body, schema)

    for key in schema["required"]:
        if key not in body:
            errors.append("missing required field: %s" % key)

    for field in ("schemaVersion", "reporterRole", "outcome"):
        allowed = props[field].get("enum")
        if field in body and allowed and body[field] not in allowed:
            errors.append("$.%s: must be one of %s" % (field, ", ".join(allowed)))

    rid = body.get("reportId")
    if isinstance(rid, str) and not UUID_V4.match(rid):
        errors.append("$.reportId: must be a canonical UUID v4")

    rating = body.get("rating")
    if rating is not None and (not isinstance(rating, int) or isinstance(rating, bool)
                               or not (limits["ratingMin"] <= rating <= limits["ratingMax"])):
        errors.append("$.rating: must be an integer from %s to %s" % (limits["ratingMin"], limits["ratingMax"]))

    inter = body.get("interaction")
    if isinstance(inter, dict):
        started, ended = inter.get("startedAt"), inter.get("endedAt")
        for field, value in (("startedAt", started), ("endedAt", ended)):
            if not (isinstance(value, str) and RFC_3339.match(value)):
                errors.append("$.interaction.%s: must be an RFC 3339 timestamp" % field)
        p_start, p_end = _parse_time(started), _parse_time(ended)
        if p_start and p_end:
            now = datetime.now(timezone.utc)
            skew = timedelta(seconds=limits["maxClockSkewSeconds"])
            if p_end < p_start:
                errors.append("$.interaction.endedAt: must not precede startedAt")
            if p_start > now + skew or p_end > now + skew:
                errors.append("$.interaction: timestamps must not be in the future")
            if p_end < now - timedelta(days=limits["maxAgeDays"]):
                errors.append("$.interaction.endedAt: must be within the last %s days" % limits["maxAgeDays"])

    issues = body.get("issues")
    if isinstance(issues, list):
        if len(issues) > limits["issuesMaxItems"]:
            errors.append("$.issues: must have at most %s entries" % limits["issuesMaxItems"])
        severities = props["issues"]["items"]["properties"]["severity"]["enum"]
        for i, issue in enumerate(issues):
            path = "$.issues[%d]" % i
            if not isinstance(issue, dict):
                errors.append("%s: must be an object" % path)
                continue
            if issue.get("severity") not in severities:
                errors.append("%s.severity: must be one of %s" % (path, ", ".join(severities)))
            stage, code = issue.get("stage"), issue.get("code")
            if stage not in stage_codes:
                errors.append("%s.stage: must be a known stage" % path)
            elif code != "other" and code not in stage_codes[stage]:
                errors.append("%s.code: is not valid for its stage" % path)
            desc = issue.get("description")
            if code == "other" and not desc:
                errors.append("%s.description: is required when code is other" % path)
            if isinstance(desc, str) and len(desc) > limits["descriptionMaxLength"]:
                errors.append("%s.description: must be at most %s characters" % (path, limits["descriptionMaxLength"]))
    return errors


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #
def cmd_usage(args) -> int:
    status, text, headers = call("GET", base_url(args) + API_PATH)
    return show(status, text, headers, args.raw)


def build_body(args) -> dict:
    body = {
        "schemaVersion": "1.0",
        "reportId": args.report_id or str(uuid.uuid4()),
        "reporterRole": args.role,
        "interaction": {"startedAt": args.started or now_z(-5), "endedAt": args.ended or now_z()},
        "outcome": args.outcome,
        "issues": [],
    }
    interaction = body["interaction"]
    for field, value in (("fhirVersion", args.fhir_version), ("operation", args.operation),
                         ("resourceType", args.resource_type), ("httpMethod", args.http_method)):
        if value is not None:
            interaction[field] = value
    if args.status is not None:
        interaction["httpStatus"] = args.status
    for field, value in (("counterpartyReference", args.counterparty),
                         ("counterpartyFpi", args.counterparty_fpi),
                         ("endpointReference", args.endpoint)):
        if value is not None:
            body[field] = value
    add_directory_fields(body, args)
    if args.rating is not None:
        body["rating"] = args.rating
    for spec in args.issue or []:
        parts = spec.split(":", 3)
        if len(parts) < 3:
            sys.exit("--issue must be stage:code:severity[:description], got %r" % spec)
        issue = {"stage": parts[0], "code": parts[1], "severity": parts[2]}
        if len(parts) == 4 and parts[3]:
            issue["description"] = parts[3]
        body["issues"].append(issue)
    return body


def cmd_submit(args) -> int:
    key = require_key(args)
    if args.file:
        try:
            raw = open(args.file, "rb").read()
        except OSError as exc:
            sys.exit("cannot read %s: %s" % (args.file, exc))
        try:
            body = json.loads(raw)
        except ValueError as exc:
            sys.exit("%s: invalid JSON (%s)" % (args.file, exc))
        payload = raw  # send verbatim
    else:
        body = build_body(args)
        payload = body

    if not args.no_validate:
        errs = validate(body)
        if errs:
            print("Local validation failed (use --no-validate to send anyway, e.g. to see the server's 400):",
                  file=sys.stderr)
            for err in errs:
                print("  - %s" % err, file=sys.stderr)
            return 1

    status, text, headers = call("POST", base_url(args) + API_PATH, key=key, body=payload)
    rc = show(status, text, headers, args.raw)
    if isinstance(body, dict) and body.get("reportId"):
        print("# reportId=%s" % body["reportId"], file=sys.stderr)
    return rc


def cmd_receipt(args) -> int:
    key = require_key(args)
    status, text, headers = call("GET", base_url(args) + API_PATH + "/" + args.report_id, key=key)
    return show(status, text, headers, args.raw)


def cmd_example(args) -> int:
    names = sorted(p.name[:-5] for p in _examples_dir().iterdir() if p.name.endswith(".json"))
    if not args.name:
        print("available examples (npd-feedback example <name>):")
        for name in names:
            print("  %s" % name)
        return 0
    want = args.name[:-5] if args.name.endswith(".json") else args.name
    match = [n for n in names if n == want] or [n for n in names if want in n]
    if not match:
        sys.exit("no example matching %r. Run `npd-feedback example` to list them." % args.name)
    print((_examples_dir() / (match[0] + ".json")).read_text().rstrip())
    return 0


def cmd_validate(args) -> int:
    try:
        body = json.loads(open(args.file, "rb").read())
    except OSError as exc:
        sys.exit("cannot read %s: %s" % (args.file, exc))
    except ValueError as exc:
        print("%s: invalid JSON (%s)" % (args.file, exc), file=sys.stderr)
        return 1
    errs = validate(body)
    if errs:
        print("INVALID: %s" % args.file, file=sys.stderr)
        for err in errs:
            print("  - %s" % err, file=sys.stderr)
        return 1
    print("valid: %s" % args.file)
    return 0


# --------------------------------------------------------------------------- #
# argument parsing
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="npd-feedback",
        description="Client for the NPD Endpoint Feedback API.",
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--base", help="API base URL (env %s, default %s)" % (BASE_ENV, DEFAULT_BASE))
    common.add_argument("--key", help="reporter API key (env %s)" % KEY_ENV)
    common.add_argument("--key-file", help="read the key from a file (default %s if present)" % DEFAULT_KEY_FILE)
    common.add_argument("--raw", action="store_true", help="print the response body unformatted")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("usage", parents=[common],
                   help="GET the self-documenting usage doc (no key)").set_defaults(func=cmd_usage)

    sp = sub.add_parser("submit", parents=[common],
                        help="POST a report (a fresh success by default, from --file, or built from flags)")
    sp.add_argument("--file", help="send this JSON file verbatim (skips the flag builder)")
    sp.add_argument("--role", choices=["requester", "responder"], default="requester")
    sp.add_argument("--outcome", choices=["success", "partial-success", "failure", "unknown"], default="success")
    sp.add_argument("--status", type=int, help="interaction.httpStatus")
    sp.add_argument("--rating", type=int, help="1-5")
    sp.add_argument("--report-id", help="UUID v4 (default: generated)")
    sp.add_argument("--started", help="interaction.startedAt (RFC 3339; default: 5s ago)")
    sp.add_argument("--ended", help="interaction.endedAt (RFC 3339; default: now)")
    sp.add_argument("--counterparty", help="counterpartyReference, e.g. Organization/<id>")
    sp.add_argument("--counterparty-fpi", help="counterpartyFpi (bare UUID, payer FPI)")
    sp.add_argument("--endpoint", help="endpointReference, e.g. Endpoint/<id>")
    add_directory_arguments(sp)
    sp.add_argument("--fhir-version")
    sp.add_argument("--operation")
    sp.add_argument("--resource-type")
    sp.add_argument("--http-method")
    sp.add_argument("--issue", action="append", metavar="stage:code:severity[:description]",
                    help="add an issue (repeatable)")
    sp.add_argument("--no-validate", action="store_true", help="skip local validation and send as-is")
    sp.set_defaults(func=cmd_submit)

    rp = sub.add_parser("receipt", parents=[common], help="GET a receipt by reportId")
    rp.add_argument("report_id")
    rp.set_defaults(func=cmd_receipt)

    ep = sub.add_parser("example", parents=[common], help="print a bundled example payload (or list them)")
    ep.add_argument("name", nargs="?")
    ep.set_defaults(func=cmd_example)

    vp = sub.add_parser("validate", parents=[common], help="validate a JSON file locally (no network, no key)")
    vp.add_argument("file")
    vp.set_defaults(func=cmd_validate)

    return parser


def main(argv=None) -> None:
    args = build_parser().parse_args(argv)
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
