#!/usr/bin/env python3
"""Cross-check DOCX table content against a rendered PDF and flag page-edge risks."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any, Iterable

from docx_preflight import inspect_docx


def _normalized(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    return "".join(char for char in text if char.isalnum())


def _distinctive(text: str) -> bool:
    value = _normalized(text)
    cjk = sum(1 for char in value if "\u3400" <= char <= "\u9fff")
    return len(value) >= 6 or cjk >= 3


def _find_pdftoppm() -> Path | None:
    if os.name == "nt":
        dependencies = Path.home() / ".cache" / "codex-runtimes" / "codex-primary-runtime" / "dependencies"
        candidates = (
            dependencies / "native" / "poppler" / "Library" / "bin" / "pdftoppm.exe",
            dependencies / "native" / "poppler" / "bin" / "pdftoppm.exe",
            dependencies / "bin" / "override" / "pdftoppm.cmd",
            dependencies / "bin" / "fallback" / "pdftoppm.cmd",
        )
        for candidate in candidates:
            if candidate.is_file():
                return candidate
    discovered = shutil.which("pdftoppm") or shutil.which("pdftoppm.cmd")
    if discovered:
        return Path(discovered)
    return None


def _bundled_python() -> Path | None:
    if os.name != "nt":
        return None
    candidate = Path.home() / ".cache" / "codex-runtimes" / "codex-primary-runtime" / "dependencies" / "python" / "python.exe"
    if candidate.is_file() and candidate.resolve() != Path(sys.executable).resolve():
        return candidate
    return None


def _run_pdftoppm(executable: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    command = [str(executable), *args]
    if os.name == "nt" and executable.suffix.lower() in {".cmd", ".bat"}:
        command = ["cmd.exe", "/d", "/c", *command]
    return subprocess.run(command, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace")


def _render_pages(
    pdf: Path,
    output_dir: Path,
    page_numbers: list[int],
    dpi: int,
    render_all: bool,
) -> tuple[list[str], str | None]:
    executable = _find_pdftoppm()
    if executable is None:
        return [], "pdftoppm was not found; page-image inspection could not be prepared"
    output_dir.mkdir(parents=True, exist_ok=True)
    created: list[str] = []
    if render_all:
        prefix = output_dir / "page"
        process = _run_pdftoppm(executable, ["-png", "-r", str(dpi), str(pdf), str(prefix)])
        if process.returncode != 0:
            return [], f"pdftoppm failed: {process.stderr.strip()}"
        created = [str(path) for path in sorted(output_dir.glob("page-*.png"))]
    else:
        for page_number in page_numbers:
            prefix = output_dir / f"page-{page_number}"
            process = _run_pdftoppm(executable, [
                "-png", "-r", str(dpi), "-f", str(page_number), "-l", str(page_number),
                "-singlefile", str(pdf), str(prefix),
            ])
            if process.returncode != 0:
                return created, f"pdftoppm failed on page {page_number}: {process.stderr.strip()}"
            output = prefix.with_suffix(".png")
            if output.is_file():
                created.append(str(output))
    return created, None


def guard(
    docx: Path,
    pdf: Path,
    render_dir: Path | None = None,
    dpi: int = 160,
    render_all: bool = False,
) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    preflight = inspect_docx(docx)
    if preflight.get("status") == "fail" and preflight.get("summary") is None:
        return preflight
    if not pdf.is_file():
        return {"status": "fail", "issues": [{"severity": "error", "code": "pdf_missing", "message": str(pdf)}]}

    try:
        import pdfplumber  # type: ignore
    except ImportError:
        return {
            "status": "fail",
            "issues": [{
                "severity": "error",
                "code": "missing_pdfplumber",
                "message": "pdfplumber is required. Use the bundled document/PDF runtime or install pdfplumber.",
            }],
        }

    pages_text: list[str] = []
    detected_tables: list[dict[str, Any]] = []
    flagged_pages: set[int] = set()
    table_pages: set[int] = set()

    try:
        with pdfplumber.open(pdf) as document:
            pdf_page_count = len(document.pages)
            for page_number, page in enumerate(document.pages, start=1):
                width = float(page.width)
                height = float(page.height)
                pages_text.append(page.extract_text() or "")
                for word in page.extract_words():
                    x0 = float(word["x0"])
                    x1 = float(word["x1"])
                    top = float(word["top"])
                    bottom = float(word["bottom"])
                    if x0 < -0.5 or top < -0.5 or x1 > width + 0.5 or bottom > height + 0.5:
                        issues.append({
                            "severity": "error",
                            "code": "text_outside_page",
                            "message": "Rendered text extends outside the PDF page",
                            "page": page_number,
                            "bbox": [x0, top, x1, bottom],
                        })
                        flagged_pages.add(page_number)

                try:
                    page_tables = page.find_tables()
                except Exception as exc:
                    issues.append({
                        "severity": "warning",
                        "code": "table_detector_failed",
                        "message": f"PDF table detector failed on page {page_number}: {exc}",
                        "page": page_number,
                    })
                    flagged_pages.add(page_number)
                    continue

                for table in page_tables:
                    x0, top, x1, bottom = (float(value) for value in table.bbox)
                    table_pages.add(page_number)
                    detected_tables.append({"page": page_number, "bbox": [x0, top, x1, bottom]})
                    if x0 < 1 or x1 > width - 1 or top < 1 or bottom > height - 1:
                        issues.append({
                            "severity": "error",
                            "code": "table_touches_page_edge",
                            "message": "Detected table touches or crosses a PDF page edge",
                            "page": page_number,
                            "bbox": [x0, top, x1, bottom],
                        })
                        flagged_pages.add(page_number)
                    elif top < height * 0.08 or bottom > height * 0.92:
                        issues.append({
                            "severity": "warning",
                            "code": "table_in_page_edge_zone",
                            "message": "Detected table enters the top or bottom 8% page zone; inspect at 100% zoom",
                            "page": page_number,
                            "bbox": [x0, top, x1, bottom],
                        })
                        flagged_pages.add(page_number)
    except Exception as exc:
        return {"status": "fail", "issues": [{"severity": "error", "code": "invalid_pdf", "message": str(exc)}]}

    pdf_text = _normalized("\n".join(pages_text))
    checked_cells = 0
    unchecked_short_cells = 0
    missing_cells: list[dict[str, Any]] = []
    seen: set[str] = set()
    for table in preflight.get("tables", []):
        for row in table["rows"]:
            for cell_index, cell_text in enumerate(row["cells"], start=1):
                normalized = _normalized(cell_text)
                if not normalized or normalized in seen:
                    continue
                seen.add(normalized)
                if not _distinctive(cell_text):
                    unchecked_short_cells += 1
                    continue
                checked_cells += 1
                if normalized not in pdf_text:
                    item = {
                        "table": table["index"],
                        "row": row["index"],
                        "cell": cell_index,
                        "text": cell_text[:160],
                    }
                    missing_cells.append(item)
                    issues.append({
                        "severity": "error",
                        "code": "table_cell_text_missing_from_pdf",
                        "message": "Distinctive DOCX table cell text was not found in the rendered PDF",
                        **item,
                    })

    docx_table_count = preflight.get("summary", {}).get("tables", 0)
    if docx_table_count and not detected_tables:
        issues.append({
            "severity": "warning",
            "code": "no_pdf_tables_detected",
            "message": "DOCX contains tables, but the PDF line detector found none; visual inspection is mandatory",
        })
        flagged_pages.update(range(1, pdf_page_count + 1))

    rendered_pages: list[str] = []
    if render_dir is not None:
        pages_to_render = list(range(1, pdf_page_count + 1)) if render_all else sorted(flagged_pages or table_pages)
        rendered_pages, render_error = _render_pages(pdf, render_dir, pages_to_render, dpi, render_all)
        if render_error:
            issues.append({"severity": "error", "code": "page_render_failed", "message": render_error})

    error_count = sum(1 for issue in issues if issue["severity"] == "error")
    warning_count = sum(1 for issue in issues if issue["severity"] == "warning")
    return {
        "status": "fail" if error_count else ("warn" if warning_count else "pass"),
        "docx": str(docx.resolve()),
        "pdf": str(pdf.resolve()),
        "summary": {
            "pdf_pages": pdf_page_count,
            "docx_tables": docx_table_count,
            "detected_pdf_table_fragments": len(detected_tables),
            "distinctive_cells_checked": checked_cells,
            "short_or_duplicate_cells_requiring_visual_review": unchecked_short_cells,
            "missing_cells": len(missing_cells),
            "flagged_pages": sorted(flagged_pages),
            "rendered_pages": len(rendered_pages),
            "errors": error_count,
            "warnings": warning_count,
        },
        "detected_tables": detected_tables,
        "missing_cells": missing_cells,
        "issues": issues,
    }


def _write(report: dict[str, Any], output: Path | None) -> None:
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(payload + "\n", encoding="utf-8")
    print(payload)


def main(argv: Iterable[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if importlib.util.find_spec("pdfplumber") is None:
        fallback = _bundled_python()
        if fallback is not None:
            process = subprocess.run([str(fallback), str(Path(__file__).resolve()), *raw_argv], check=False)
            return process.returncode
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", type=Path)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--json", type=Path, dest="json_output")
    parser.add_argument("--render-dir", type=Path)
    parser.add_argument("--render-all", action="store_true", help="Render every PDF page, not only table-risk pages")
    parser.add_argument("--dpi", type=int, default=160)
    args = parser.parse_args(raw_argv)
    report = guard(args.docx, args.pdf, args.render_dir, args.dpi, args.render_all)
    _write(report, args.json_output)
    return 2 if report.get("status") == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
