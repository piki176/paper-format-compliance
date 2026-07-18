# TeX manuscript workflow

Use this path only when the manuscript source is TeX. Treat TeX project files as the manuscript source, not as unrelated submission source code.

1. Copy the full source project to a working location and preserve the original.
2. Identify the root `.tex`, document class, bibliography backend, engine, fonts, and build command.
3. Apply the same requirement checklist and two editing modes used for DOCX.
4. Preserve a reviewable change history with version control and generate a `latexdiff` view when available.
5. Compile with the manuscript's required engine. Do not replace a journal class or bibliography style unless the requirement explicitly says so.
6. Inspect the compiled PDF page by page, with the same table, figure, equation, header/footer, and page-boundary checks.
7. Treat overfull/underfull boxes, missing references, undefined citations, float loss, and compilation warnings that affect output as failures.
8. Deliver one revised manuscript version. If the manuscript requires multiple included files, treat the revised source package as one version and do not add unrelated submission artifacts.

Do not claim Word-style native tracked changes for TeX. State that the reviewable diff is the revision-history equivalent.

