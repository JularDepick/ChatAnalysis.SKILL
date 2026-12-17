# chat-analysis Developer Notes

This directory is the SKILL package of ChatAnalysis.SKILL. See the repository [README](../README_en-US.md) for user-facing installation and feature documentation.

## Directory Structure

```text
chat-analysis/
├── SKILL.md
├── README.md
├── README.en-US.md
├── examples/
│   ├── event_timeline.example.json
│   ├── event_timeline.normalized.jsonl
│   └── sample_chat.md
├── evals/
│   ├── README.md
│   ├── evals.json
│   ├── trigger_queries.json
│   └── files/
│       ├── group_sample.jsonl
│       └── injection_chat.md
├── references/
│   ├── chat-analysis.input.v1.schema.json
│   ├── data_adapters.md
│   ├── event-timeline.v1.schema.json
│   ├── event_timeline.md
│   ├── frontend_spec.md
│   ├── handbook.md
│   ├── html_output_routes.md
│   ├── input_conversion_excel.md
│   ├── input_conversion_json.md
│   ├── input_conversion_text.md
│   ├── input_format.md
│   ├── methodology.md
│   ├── output_structure.md
│   ├── personality_guide.md
│   ├── play_statistics.md
│   ├── script_writing_guide.md
│   ├── security.md
│   ├── sensitive_content.md
│   ├── text_plays.md
│   ├── topic_patterns.md
│   └── validation_examples.md
```

## Output Contract

- Output modes are `md`, `html` (default), and `all`. For `html` / `all`, Phase 0.3 selects the HTML implementation route.
- Static route (`static`, default): zero external runtime dependencies; generates `.output/html/<form>/` with HTML + CSS + JS and supports all form directories plus `file://` browsing.
- VitePress route (`vitepress`, optional): sources live in `.output/vitepress/sites/<name>/`, build to `.output/vitepress/dist/<name>/`, then publish to `.output/html/<form>/`. Requires Node.js and user-authorized dependency installation.
- New runs write `.output/output_manifest.json` (mode, route, forms, entry, fallback). Write your own validation following the examples in references/validation_examples.md and save the validation record.
- See [references/output_structure.md](references/output_structure.md) for the contract and [references/html_output_routes.md](references/html_output_routes.md) for route details and official sources.

## Optional Play: Event Timeline

- Off by default; enabled only when selected by the user in Phase 0.3. Works for both private and group chats.
- When enabled it writes `.output/event_timeline/events.json`, `.output/md/event-timeline.md`, and `html/<form>/more/event-timeline/` (page plus a self-contained events.json copy), and adds an optional `event_timeline` block to `output_manifest.json`.
- Two orthogonal axes: the time axis records each event's start, end, duration, overlaps, and gaps; the event axis records the multiple active intervals of one event. Each confirmed event has a stable event_id, a neutral title, an evidence-only summary, complete untruncated chat fragments, participants, evidence roles, confidence, and uncertainties.
- Full contract: [references/event_timeline.md](references/event_timeline.md); schema: [references/event-timeline.v1.schema.json](references/event-timeline.v1.schema.json); synthetic example: [examples/event_timeline.example.json](examples/event_timeline.example.json).

## Optional Plays: Text-only Plays (People Cards, Chat Data Poster, Maxim Extraction)

- Off by default; enabled only when the user selects them in Phase 0.3. They use only qualified human `kind: text` messages, do not depend on images, avatars, media or OCR, and have no interactive controls.
- People Cards: `.output/md/person-cards.md` and `html/<form>/more/person-cards/index.html`; extended from the catchphrase card and must include the required disclaimer on every card.
- Chat Data Poster: `.output/md/chat-poster.md` and `html/<form>/more/chat-poster/index.html`; reuses existing statistics and falls back to a short data card below thresholds.
- Maxim Extraction: `.output/maxims/maxims.json`, `.output/md/maxims.md` and `html/<form>/more/maxims/index.html` with a maxims.json copy; each item includes speaker, verbatim quote and an AI-generated interpretation disclaimer.
- Full specification: [references/text_plays.md](references/text_plays.md); statistics: P12-P14.

## Development Checks (Repository Development Only)

The repository-level [scripts/](../scripts/README.md) directory contains development tools for SKILL maintainers and delivery tests only. They are not part of the SKILL package, and an Agent using the SKILL must not assume they exist. Agents should write their own validation based on [references/validation_examples.md](references/validation_examples.md) and the actual data.

- Repository development commands and notes: [scripts/README.md](../scripts/README.md).
- Evaluation assets and fixtures: see [evals/README.md](evals/README.md).

Automated checks do not replace semantic review; browser hydration, Vue template injection, and JavaScript search-index content still need manual inspection.
