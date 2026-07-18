#!/usr/bin/env python3
"""Validate a manuscript-requirement checklist and compute the delivery gate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Iterable

ALLOWED = {"pass", "fail", "needs_confirmation", "user_fill", "not_applicable"}


def evaluate(payload: dict[str, Any]) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    rules = payload.get("rules")
    if not isinstance(rules, list):
        return {"status": "not_ready", "issues": [{"code": "rules_missing", "message": "rules must be a list"}]}

    counts = {status: 0 for status in ALLOWED}
    for index, rule in enumerate(rules, start=1):
        if not isinstance(rule, dict):
            issues.append({"code": "invalid_rule", "rule": index, "message": "Rule must be an object"})
            continue
        rule_id = rule.get("id", f"rule-{index}")
        status = rule.get("status")
        if status not in ALLOWED:
            issues.append({"code": "invalid_status", "rule": rule_id, "message": f"Invalid status: {status!r}"})
            continue
        counts[status] += 1
        if rule.get("required", True) and status in {"fail", "needs_confirmation"}:
            issues.append({
                "code": "blocking_rule",
                "rule": rule_id,
                "status": status,
                "message": rule.get("requirement", "Required rule is unresolved"),
            })
        if status == "pass" and not str(rule.get("evidence", "")).strip():
            issues.append({"code": "pass_without_evidence", "rule": rule_id, "message": "Passing rule has no evidence"})

    blocking = [item for item in issues if item["code"] in {"invalid_rule", "invalid_status", "blocking_rule", "pass_without_evidence"}]
    if blocking:
        status = "not_ready"
    elif counts["user_fill"]:
        status = "ready_after_user_fill"
    else:
        status = "ready"
    return {"status": status, "counts": counts, "issues": issues}


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checklist", type=Path)
    parser.add_argument("--json", type=Path, dest="json_output")
    args = parser.parse_args(argv)
    try:
        payload = json.loads(args.checklist.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        report = {"status": "not_ready", "issues": [{"code": "invalid_json", "message": str(exc)}]}
    else:
        report = evaluate(payload)
    output = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(output + "\n", encoding="utf-8")
    print(output)
    return 0 if report["status"] in {"ready", "ready_after_user_fill"} else 2


if __name__ == "__main__":
    sys.exit(main())
