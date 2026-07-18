# Requirement checklist schema

Create one checklist before editing and update the same checklist after every render cycle.

## JSON shape

```json
{
  "manuscript": "paper.docx",
  "mode": "format_only",
  "requirement_sources": ["journal-guide.pdf", "teacher-notes.txt"],
  "rules": [
    {
      "id": "R-001",
      "category": "abstract",
      "requirement": "Abstract must contain 300-500 Chinese characters",
      "source": "journal-guide.pdf, page 2",
      "target": {"min": 300, "max": 500, "unit": "characters"},
      "required": true,
      "automation": "deterministic",
      "status": "pass",
      "evidence": "Abstract contains 426 Chinese characters",
      "notes": ""
    }
  ]
}
```

## Allowed values

- `mode`: `format_only` or `full_compliance`
- `automation`: `deterministic`, `visual`, or `judgment`
- `status`: `pass`, `fail`, `needs_confirmation`, `user_fill`, or `not_applicable`

Use `user_fill` only for facts the user must supply. Use `needs_confirmation` only for an actual decision that can change meaning, scholarly integrity, or a material layout choice.

## Useful categories

- `page_geometry`
- `typography`
- `paragraph`
- `heading`
- `abstract`
- `body_length`
- `header_footer`
- `table`
- `figure`
- `equation`
- `caption_numbering`
- `citation`
- `bibliography`
- `user_information`
- `render_integrity`

## Evidence rules

- Cite the exact requirement source and page/section when available.
- Record a measured value for deterministic checks.
- Record inspected page numbers for visual checks.
- Never use `pass` for a rule that was inferred but not checked.
- Keep unresolved conflicts as `needs_confirmation`; do not choose silently.

