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

- Output modes are `md`, `html` (default), and `all`. For `html` / `all`, the user must explicitly select the HTML implementation route in Phase 0.3; there is no default route. If the configuration card omits the route or the user has not selected one, re-ask before entering HTML generation and never choose on the user's behalf.
- Before recommending a route, collect whether `file://` is required, whether report-specific visuals are required, whether the user accepts a default documentation site, and whether the user accepts alpha. When report-specific visuals or full offline interaction are required, explicitly recommend `static`. Every local `href` / `src` and page link in delivered HTML must be relative; this is a hard gate.
- Zero-dependency hand-written static package (`static`): hand-written HTML + CSS + JS with no framework, CDN or external dependency; supports all form directories plus `file://` offline browsing. Use it only after the user explicitly selects it; it is not the default route.
- VitePress documentation-site build (`vitepress`): sources live in `.output/vitepress/sites/<name>/`, build to `.output/vitepress/dist/<name>/`, then publish to `.output/html/<form>/`. Requires Node.js and user-authorized dependency installation. Prefer 2.x alpha with `base: './'`; stable 1.x output that contains root-absolute references must remove asset hashing or post-process every reference and pass revalidation, otherwise it must not be delivered. The default theme promises only documentation-style navigation, sidebars, local search and default appearance; it does not provide or record as implemented Magazine/Wide/Compact hand-written layouts or the full Apple/five-theme design. `alpha_accepted: true` may only follow an explicit affirmative option.
- New runs write `.output/output_manifest.json` (mode, effective route, forms, entry, fallback, `design.requested` / `design.effective`). Without a genuinely custom theme, a VitePress manifest fixes `effective.layout` to `vitepress-default-docs` and `effective.theme` to `vitepress-default`; a requested Magazine/Apple value may remain only in `requested`. When requested and effective differ, `differences` must be non-empty and `README.ai.md` must disclose each difference. Optional `design.custom_theme` may be `true` only when a custom theme is actually implemented with source and browser evidence. Legacy top-level `layout`/`theme` values count only as requested values, not as implemented design. Write your own validation following the examples in references/validation_examples.md and save the validation record.
- `.whole` remains at `html/.whole/chat.html` and is self-contained. Only when the user explicitly requests it and it is actually generated may `.full`/`.pure` pages include an optional navigation `<a>` link to it: `../.whole/chat.html` from a form-root page, adding one `../` per deeper directory level; do not output an entry when it was not generated. Only this navigation link is allowed; CSS/JS/image/iframe and other resources must not be referenced across forms, and other cross-form links remain forbidden.
- A qualified form directory can be served at the nginx root or any subpath such as `/chat-analysis/reports/full/`. Pages, CSS, JS, fonts, media, and pagination links resolve from the current page location and do not require `base` to match the deployment path. See [references/output_structure.md](references/output_structure.md) for the contract and [references/html_output_routes.md](references/html_output_routes.md) for route details.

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

Automated checks do not replace semantic review; browser hydration, Vue template injection, and JavaScript search-index content still need manual inspection. Acceptance must scan every HTML file in `dist` and the published copy: after excluding protocol links, `#` anchors, and `mailto:`, no local `href` / `src` may start with `/`, every local target must resolve inside the form directory, and nginx subpath equivalence must be confirmed with a headless browser or static validation. Review the VitePress route only against the actual capabilities of its default theme; do not accept unimplemented designs as delivered.
