# chat-analysis Developer Notes

This directory is the SKILL package of ChatAnalysis.SKILL. See the repository [README](../README.md) for user-facing installation and feature documentation.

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
│   └── topic_patterns.md
└── scripts/
    ├── validate_event_timeline.py
    ├── validate_input.py
    ├── validate_skill.py
    └── validate_run.py
```

## Output Contract

- Output modes are `md`, `html` (default), and `all`. For `html` / `all`, Phase 0.3 selects the HTML implementation route.
- Static route (`static`, default): zero external runtime dependencies; generates `.output/html/<form>/` with HTML + CSS + JS and supports all form directories plus `file://` browsing.
- VitePress route (`vitepress`, optional): sources live in `.output/vitepress/sites/<name>/`, build to `.output/vitepress/dist/<name>/`, then publish to `.output/html/<form>/`. Requires Node.js and user-authorized dependency installation.
- New runs write `.output/output_manifest.json` (mode, route, forms, entry, fallback). Save the validation record with `validate_run.py --report .output/validation.json`.
- See [references/output_structure.md](references/output_structure.md) for the contract and [references/html_output_routes.md](references/html_output_routes.md) for route details and official sources.

## Optional Play: Event Timeline

- Off by default; enabled only when selected by the user in Phase 0.3. Works for both private and group chats.
- When enabled it writes `.output/event_timeline/events.json`, `.output/md/event-timeline.md`, and `html/<form>/more/event-timeline/` (page plus a self-contained events.json copy), and adds an optional `event_timeline` block to `output_manifest.json`.
- Two orthogonal axes: the time axis records each event's start, end, duration, overlaps, and gaps; the event axis records the multiple active intervals of one event. Each confirmed event has a stable event_id, a neutral title, an evidence-only summary, complete untruncated chat fragments, participants, evidence roles, confidence, and uncertainties.
- Full contract: [references/event_timeline.md](references/event_timeline.md); schema: [references/event-timeline.v1.schema.json](references/event-timeline.v1.schema.json); synthetic example: [examples/event_timeline.example.json](examples/event_timeline.example.json).

## Development Checks

- Package structure and frontmatter: `python chat-analysis/scripts/validate_skill.py`
- Normalized input `chat-analysis.input.v1`: `python chat-analysis/scripts/validate_input.py .output/normalized/normalized.jsonl`
- Event timeline (when enabled): `python chat-analysis/scripts/validate_event_timeline.py .output/event_timeline/events.json --normalized .output/normalized/normalized.jsonl`
- Runtime output: `python chat-analysis/scripts/validate_run.py --output .output --stage all`
- Save validation record: `python chat-analysis/scripts/validate_run.py --output .output --stage all --report .output/validation.json`
- Evaluation assets and fixtures: see [evals/README.md](evals/README.md).

The scripts use only the Python standard library. Run `validate_run.py` after Phase 1 and before delivery. It reads `output_manifest.json` and recognizes both static and VitePress routes; automated checks do not cover browser hydration, Vue template injection, or JavaScript search-index content.
