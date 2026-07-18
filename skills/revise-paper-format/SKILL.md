---
name: revise-paper-format
description: Format, revise, restyle, or compliance-check academic manuscripts from teacher, university, conference, or journal requirements. Use whenever a user asks in Chinese or English to 修改/调整/检查论文格式, 按导师/学校/期刊/会议要求排版, 学位论文排版, 投稿格式检查, 论文格式整改, 调整摘要或引言字数, 整理参考文献格式, 保留修订痕迹, or 检查表格分页/裁切; also trigger for requests such as format my paper, thesis or dissertation formatting, journal manuscript formatting, paper template compliance, manuscript revision, or submission-format QA, even when the skill name is not mentioned. Extract requirements from DOCX, PDF, webpages, text, or images; preserve the original and visible revision history; support format-only and full-compliance text editing; highlight user-supplied identity/contact fields in yellow; and enforce strict rendered QA. Limit scope to the main manuscript, including figures, tables, equations, citations, and references; exclude source code, datasets, supplements, forms, slides, and submission portals.
---

# Revise Paper Format

Apply requirements to an existing academic manuscript, preserve a reviewable change history, and deliver only one revised manuscript version after structural and visual checks pass.

## Establish the source and scope

1. Identify the editable manuscript source and every requirement source.
2. Prefer DOCX for Word work. Treat PDF as a requirement source or visual baseline, not as an editable manuscript when revision history is required. Ask for DOCX or TeX if only a manuscript PDF is available.
3. Keep the manuscript, its figures, tables, equations, citations, and bibliography in scope. Keep source code, datasets, supplements, submission forms, slides, and portal actions out of scope.
4. Preserve the original file unchanged. Work on a copy with a distinct output name.
5. Deliver one revised manuscript version. Keep render PDFs, PNGs, checklists, and diagnostic JSON internal; summarize their results in chat.

## Select one editing mode

Use `format_only` by default unless the user explicitly selects broader editing.

- `format_only`: change typography, styles, margins, spacing, headings, page numbers, headers/footers, table/figure/equation layout, numbering, and the formatting of existing citations and references. Do not change meaning or add references.
- `full_compliance`: also make requirement-driven wording or length changes, such as revising an abstract or limiting an introduction. Ask before adding references, changing claims, data, conclusions, citation meaning, or author order. Add only real, relevant, verifiable references and place corresponding citations in the manuscript; never pad the bibliography or invent metadata.

Read [revision-policy.md](references/revision-policy.md) before making edits or asking questions.

## Convert requirements into a checklist

Extract explicit and implied requirements before editing. Record each rule with its source, target, severity, automation confidence, status, and evidence. Use [requirements-schema.md](references/requirements-schema.md).

Apply this precedence unless the user states otherwise:

1. Explicit user instruction for the current task
2. Official journal/university instructions and supplied template
3. Teacher or reviewer written instructions
4. Existing manuscript style

Do not silently resolve material conflicts. Combine all blocking choices into one short confirmation message.

## Keep confirmation brief

Separate two categories:

- `Needs confirmation`: choices that affect meaning, scholarly integrity, or a material layout strategy. Ask once in a compact numbered list.
- `User must fill`: identity, affiliation, email, funding number, ethics identifier, date, or other facts only the user can supply. Do not ask whether to keep them. Insert `【待填写：字段名】`, apply yellow text highlighting, and list them as reminders.

Continue with unambiguous work while awaiting non-blocking facts. Do not claim full compliance while required user-fill items remain.

## Preserve real revision history

For DOCX:

1. Preserve existing revisions and comments.
2. Enable Word revision tracking and formatting tracking before editing.
3. Create true OOXML revisions for text insertions/deletions and formatting changes. Do not simulate revisions with colored text, strikethrough, or comments alone.
4. Prefer native Microsoft Word editing/automation when available. If using programmatic OOXML edits, use the document toolchain's tracked-change helpers and verify `w:trackRevisions` plus actual change records.
5. Render the revised DOCX and confirm revisions remain visible. If the environment cannot create or verify real revisions, stop and state the limitation instead of returning an untracked file.

For TeX, preserve the original source and use a reviewable diff such as `latexdiff`; compile the revised version for visual QA. Read [latex-workflow.md](references/latex-workflow.md) only for TeX manuscripts.

Run the structural preflight on the revised DOCX:

```bash
python scripts/docx_preflight.py revised.docx --require-tracking --require-change-records --require-format-change-records --json preflight.json
```

## Edit conservatively

1. Change only what the checklist requires.
2. Prefer styles and exact document geometry over scattered direct formatting.
3. Preserve fields, cross-references, captions, footnotes, equations, hyperlinks, and section breaks unless a requirement explicitly changes them.
4. Avoid fixed table row heights that can clip text. Use repeatable header rows and prevent row splitting when appropriate.
5. Recount words, references, figures, and tables after content-affecting edits.
6. Re-run structural checks after every meaningful batch.

## Enforce the render gate

Do not infer layout quality from DOCX XML or extracted text. Render the latest DOCX to page PNGs and an internal PDF with the available document renderer. Use Microsoft Word export when exact Word pagination is required and available; otherwise use the standard DOCX renderer and disclose renderer limitations.

On Windows with Microsoft Word, export both internal views: `final` for accepted-result layout and `markup` for visible revision-history inspection. These are QA intermediates, not deliverables.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/word_export_pdf.ps1 -InputPath revised.docx -OutputPath final.pdf -View final
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/word_export_pdf.ps1 -InputPath revised.docx -OutputPath markup.pdf -View markup
```

Inspect every page at 100% zoom. Check fonts, glyphs, headings, spacing, margins, page numbers, headers/footers, section transitions, figures, equations, captions, cross-references, and revision marks.

For tables, read and follow [table-qa.md](references/table-qa.md). Run the guard after rendering:

```bash
python scripts/pdf_table_guard.py revised.docx final.pdf --json table-guard.json --render-dir all-pages --render-all
```

Treat the script as a conservative detector, not a replacement for page-image inspection. A suspected clipped table, missing row/column, missing cell text, broken border, or page-edge collision fails the render gate until fixed or briefly confirmed by the user.

Use the bundled workspace Python runtime for document/PDF scripts when available. On Windows, `pdf_table_guard.py` automatically retries with the bundled runtime if the active Python lacks `pdfplumber`.

## Close the loop

After each edit-render cycle:

1. Re-evaluate every requirement against the latest source and render.
2. Mark each rule `pass`, `fail`, `needs_confirmation`, `user_fill`, or `not_applicable`.
3. Run the checklist gate:

```bash
python scripts/checklist_gate.py checklist.json --json gate.json
```

4. Return to editing if any required rule fails.
5. Ask one concise question if a blocking judgment remains.
6. Never label a heuristic or uninspected page as verified.

## Deliver

Return only the revised manuscript artifact requested by the user. Keep the original untouched and do not deliver internal PDF/PNG/JSON QA files unless asked.

Report one final state in chat:

- `Ready`: all required checks pass and no user-fill items remain.
- `Ready after user fill`: automated checks pass; yellow-highlighted user facts remain.
- `Not fully compliant`: a failed or unresolved blocking item remains. State it plainly and do not claim accuracy.
