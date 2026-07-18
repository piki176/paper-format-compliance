# Table render QA

Use all three layers. Passing one layer never waives another.

## 1. DOCX structural inspection

Check every table for:

- expected row/column structure and merged cells;
- non-empty cell content and intact captions;
- explicit usable width within the section margins;
- no fixed exact row height that can clip content;
- wrapping and cell padding sufficient for the chosen font and line spacing;
- repeated header rows for multi-page tables when required;
- row splitting disabled when a row should remain intact;
- preserved borders, shading, alignment, footnotes, and references.

Run `scripts/docx_preflight.py` and review every table warning.

## 2. PDF/text cross-check

Export the latest DOCX to PDF. Run `scripts/pdf_table_guard.py` to compare distinctive DOCX cell text against extracted PDF text and identify tables or text near page boundaries.

Treat missing distinctive cell text as a failure until explained. Short labels such as `1`, `N`, or `Yes` are not reliably unique and still require visual review.

## 3. Page-image inspection

Render every page and inspect at 100% zoom. For each table, verify:

- the top and bottom rows are present;
- the leftmost and rightmost columns are present;
- no row, column, border, character, superscript, or footnote is cropped;
- text does not overlap or disappear against borders;
- a table that crosses a page has a complete continuation and repeated header when required;
- the previous page bottom and next page top join without lost content;
- no table collides with a header, footer, page number, figure, equation, or body text;
- landscape sections, rotated pages, and wide tables render correctly;
- revision balloons or inline redlines do not obscure table content.

Inspect the full page, then zoom into every table touching the top or bottom 8% of the printable area.

## Conservative failure rules

Fail the render gate when any of these occurs:

- cell text exists in DOCX but is missing from the PDF;
- a table boundary is outside or touches the printable page boundary;
- a page break appears to remove a row, column, border, or caption;
- a table region cannot be confidently inspected;
- the PDF and page PNGs disagree;
- the final render was not inspected page by page.

Fix and re-render when the repair is unambiguous. If multiple repairs materially change presentation, ask one brief confirmation question and state the recommended option first.

