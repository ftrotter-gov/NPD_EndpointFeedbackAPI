#!/usr/bin/env python3
"""Compile the NPD endpoint connection issue vocabulary into Markdown."""

import json
import re
from pathlib import Path

SOURCE = Path(__file__).resolve().with_name("npd_endpoint_connection_issue_vocabulary.json")
OUTPUT = SOURCE.with_suffix(".md")


def index_link(value, heading):
    """Link a wire value to its GitHub Markdown heading."""
    anchor = re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
    return f"[`{value}`](#{anchor})"


def stage_title(stage):
    return stage["stage"].replace("-", " ").capitalize().replace("Fhir", "FHIR")


def field_table(label, fields):
    rows = [f"| {label} | Meaning |", "| --- | --- |"]
    for name, meaning in fields.items():
        meaning = meaning.replace("|", r"\|").replace("\n", "<br>")
        rows.append(f"| `{name}` | {meaning} |")
    return "\n".join(rows)


def render_issue(stage, issue):
    requirement = " · **Description required**" if issue.get("descriptionRequired") else ""
    blocks = [
        f"### {issue['title']}",
        f"**Stage** `{stage}` · **Code** `{issue['code']}`<br>\n"
        f"**Typical severity** `{issue['typicalSeverity']}` "
        f"· **Typical outcome** `{issue['typicalOutcome']}`{requirement}",
        issue["whenToUse"],
    ]
    if issue.get("notFor"):
        blocks.append(f"> **When to use a different code**\n>\n> {issue['notFor']}")
    if issue.get("notes"):
        blocks.append(issue["notes"])
    if issue.get("cases"):
        blocks.append("**Cases**\n\n" + "\n".join(
            f"- **Case {case['case']} ({case['label']})** {case['detail']}"
            for case in issue["cases"]
        ))
    if issue.get("guidance"):
        blocks.append("**Reporting guidance**\n\n" + "\n".join(
            f"- {line}" for line in issue["guidance"]
        ))
    for section in issue.get("guidanceSections", []):
        items = "\n".join(f"- {item}" for item in section["items"])
        blocks.append(f"**{section['title']}**\n\n{items}")
    if "example" in issue:
        example = json.dumps(issue["example"], indent=2, ensure_ascii=False)
        blocks.append(f"**Example issue**\n\n```json\n{example}\n```")
    return "\n\n".join(blocks)


def render(data):
    stages = data["stages"]
    usage = data["usage"]
    index = ["| Stage | Issue codes |", "| --- | --- |"]
    for stage in stages:
        name = index_link(stage["stage"], stage_title(stage))
        codes = ", ".join(index_link(p["code"], p["title"]) for p in stage["problems"])
        index.append(f"| {name} | {codes} |")

    blocks = [
        f"# {data['title']}",
        "> [!IMPORTANT]\n"
        f"> This page is a **compiled view** of [`{SOURCE.name}`]({SOURCE.name}).\n"
        f"> Edit the JSON, then run `python3 {Path(__file__).name}` from the repository root "
        "to regenerate this page.",
        f"**Document version** {data['documentVersion']} · **Schema version** {data['schemaVersion']}",
        data["description"],
        "## Find an issue",
        "\n".join(index),
        "## How to report an issue",
        field_table("Issue field", usage["issueShape"]),
        field_table("Severity", usage["severityMeaning"]),
        "\n".join(f"- {rule}" for rule in usage["rules"]),
    ]
    for stage in stages:
        blocks.extend([f"## {stage_title(stage)}", stage["summary"]])
        blocks.extend(render_issue(stage["stage"], issue) for issue in stage["problems"])
        blocks.append("[Back to the issue index](#find-an-issue)")

    blocks.append("## Sources")
    blocks.append("\n".join(f"- [{source}]({source})" for source in data["sources"]))
    return "\n\n".join(blocks) + "\n"


if __name__ == "__main__":
    vocabulary = json.loads(SOURCE.read_text(encoding="utf-8"))
    OUTPUT.write_text(render(vocabulary), encoding="utf-8")
    print(f"Wrote {OUTPUT.name}")
