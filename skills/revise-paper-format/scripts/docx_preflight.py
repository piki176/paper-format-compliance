#!/usr/bin/env python3
"""Conservative structural preflight for revised academic DOCX files."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any, Iterable
from xml.etree import ElementTree as ET

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}
W = f"{{{W_NS}}}"
PLACEHOLDER_RE = re.compile(r"[【\[]\s*待填写\s*[:：]\s*[^】\]]+[】\]]")
CHANGE_NAMES = (
    "ins",
    "del",
    "moveFrom",
    "moveTo",
    "rPrChange",
    "pPrChange",
    "tblPrChange",
    "trPrChange",
    "tcPrChange",
    "sectPrChange",
)
FORMAT_CHANGE_NAMES = (
    "rPrChange",
    "pPrChange",
    "tblPrChange",
    "trPrChange",
    "tcPrChange",
    "sectPrChange",
)


def _read_xml(package: zipfile.ZipFile, name: str) -> ET.Element | None:
    try:
        return ET.fromstring(package.read(name))
    except KeyError:
        return None


def _word_bool(element: ET.Element | None) -> bool:
    if element is None:
        return False
    value = element.get(W + "val")
    return value is None or value.strip().lower() not in {"0", "false", "off", "no"}


def _visible_text(element: ET.Element, deleted: bool = False) -> str:
    is_deleted = deleted or element.tag in {W + "del", W + "moveFrom"}
    if element.tag == W + "t" and not is_deleted:
        return element.text or ""
    if element.tag in {W + "tab", W + "br"} and not is_deleted:
        return " "
    return "".join(_visible_text(child, is_deleted) for child in element)


def _highlighted_text(paragraph: ET.Element) -> str:
    parts: list[str] = []
    for run in paragraph.findall(".//w:r", NS):
        highlight = run.find("./w:rPr/w:highlight", NS)
        value = "" if highlight is None else (highlight.get(W + "val") or "").lower()
        if value in {"yellow", "ffff00"}:
            parts.append(_visible_text(run))
    return "".join(parts)


def _compact(text: str) -> str:
    return re.sub(r"\s+", "", text)


def inspect_docx(
    path: Path,
    require_tracking: bool = False,
    require_change_records: bool = False,
    require_format_change_records: bool = False,
) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    if not path.is_file():
        return {"status": "fail", "issues": [{"severity": "error", "code": "file_missing", "message": str(path)}]}

    try:
        package = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as exc:
        return {"status": "fail", "issues": [{"severity": "error", "code": "invalid_docx", "message": str(exc)}]}

    with package:
        document = _read_xml(package, "word/document.xml")
        settings = _read_xml(package, "word/settings.xml")
        if document is None:
            return {"status": "fail", "issues": [{"severity": "error", "code": "missing_document_xml", "message": "word/document.xml is missing"}]}

        track_revisions = settings is not None and settings.find("./w:trackRevisions", NS) is not None
        no_track_formatting = settings.find("./w:doNotTrackFormatting", NS) if settings is not None else None
        formatting_tracking = not _word_bool(no_track_formatting)
        change_records = {name: len(document.findall(f".//w:{name}", NS)) for name in CHANGE_NAMES}
        change_total = sum(change_records.values())
        format_change_total = sum(change_records[name] for name in FORMAT_CHANGE_NAMES)

        if require_tracking and not track_revisions:
            issues.append({"severity": "error", "code": "tracking_disabled", "message": "w:trackRevisions is not enabled"})
        if require_tracking and not formatting_tracking:
            issues.append({"severity": "error", "code": "format_tracking_disabled", "message": "Formatting change tracking is disabled"})
        if require_change_records and change_total == 0:
            issues.append({"severity": "error", "code": "no_change_records", "message": "No OOXML revision records were found"})
        if require_format_change_records and format_change_total == 0:
            issues.append({
                "severity": "error",
                "code": "no_format_change_records",
                "message": "No OOXML formatting revision records were found",
            })

        placeholders: list[dict[str, Any]] = []
        for index, paragraph in enumerate(document.findall(".//w:p", NS), start=1):
            text = _visible_text(paragraph)
            highlighted = _compact(_highlighted_text(paragraph))
            for match in PLACEHOLDER_RE.finditer(text):
                token = match.group(0)
                is_yellow = _compact(token) in highlighted
                placeholders.append({"paragraph": index, "text": token, "yellow": is_yellow})
                if not is_yellow:
                    issues.append({
                        "severity": "error",
                        "code": "placeholder_not_yellow",
                        "message": f"User-fill placeholder is not fully yellow-highlighted: {token}",
                        "paragraph": index,
                    })

        tables: list[dict[str, Any]] = []
        for table_index, table in enumerate(document.findall(".//w:tbl", NS), start=1):
            grid_columns = len(table.findall("./w:tblGrid/w:gridCol", NS))
            layout = table.find("./w:tblPr/w:tblLayout", NS)
            rows: list[dict[str, Any]] = []
            for row_index, row in enumerate(table.findall("./w:tr", NS), start=1):
                cells = row.findall("./w:tc", NS)
                header = row.find("./w:trPr/w:tblHeader", NS) is not None
                cant_split = row.find("./w:trPr/w:cantSplit", NS) is not None
                height = row.find("./w:trPr/w:trHeight", NS)
                exact_height = height is not None and (height.get(W + "hRule") or "").lower() == "exact"
                if exact_height:
                    issues.append({
                        "severity": "warning",
                        "code": "exact_row_height",
                        "message": "Exact table row height can clip text",
                        "table": table_index,
                        "row": row_index,
                    })
                rows.append({
                    "index": row_index,
                    "cell_count": len(cells),
                    "header": header,
                    "cant_split": cant_split,
                    "exact_height": exact_height,
                    "cells": [_visible_text(cell).strip() for cell in cells],
                })

            if rows and len(rows) > 1 and not rows[0]["header"]:
                issues.append({
                    "severity": "warning",
                    "code": "header_not_repeating",
                    "message": "First row is not marked as a repeating table header",
                    "table": table_index,
                })
            tables.append({
                "index": table_index,
                "grid_columns": grid_columns,
                "layout": None if layout is None else layout.get(W + "type"),
                "row_count": len(rows),
                "rows": rows,
            })

        error_count = sum(1 for issue in issues if issue["severity"] == "error")
        warning_count = sum(1 for issue in issues if issue["severity"] == "warning")
        return {
            "status": "fail" if error_count else ("warn" if warning_count else "pass"),
            "file": str(path.resolve()),
            "summary": {
                "paragraphs": len(document.findall(".//w:p", NS)),
                "tables": len(tables),
                "placeholders": len(placeholders),
                "tracked_change_records": change_total,
                "format_change_records": format_change_total,
                "errors": error_count,
                "warnings": warning_count,
            },
            "tracking": {
                "track_revisions": track_revisions,
                "formatting_tracking": formatting_tracking,
                "records": change_records,
            },
            "placeholders": placeholders,
            "tables": tables,
            "issues": issues,
        }


def _write_report(report: dict[str, Any], output: Path | None) -> None:
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(payload + "\n", encoding="utf-8")
    print(payload)


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", type=Path)
    parser.add_argument("--require-tracking", action="store_true")
    parser.add_argument("--require-change-records", action="store_true")
    parser.add_argument("--require-format-change-records", action="store_true")
    parser.add_argument("--json", type=Path, dest="json_output")
    args = parser.parse_args(argv)
    report = inspect_docx(
        args.docx,
        args.require_tracking,
        args.require_change_records,
        args.require_format_change_records,
    )
    _write_report(report, args.json_output)
    return 2 if report.get("status") == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
