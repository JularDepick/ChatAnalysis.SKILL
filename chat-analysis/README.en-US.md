# chat-analysis Developer Notes

This directory is the SKILL package of ChatAnalysis.SKILL. See the repository README (`README_en-US.md`, available in the repository and not shipped in the standalone skill package) for user-facing installation and feature documentation.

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
│       ├── context_gate_chat.md
│       ├── group_sample.jsonl
│       └── injection_chat.md
├── references/
│   ├── agent_workspace.md
│   ├── chat-analysis.input.v1.schema.json
│   ├── data_adapters.md
│   ├── event-timeline.v1.schema.json
│   ├── event_timeline.md
│   ├── execution_guide.md
│   ├── frontend_spec.md
│   ├── handbook.md
│   ├── html_output_routes.md
│   ├── information_architecture.md
│   ├── information_architecture.schema.json
│   ├── input_conversion_excel.md
│   ├── input_conversion_json.md
│   ├── input_conversion_text.md
│   ├── input_format.md
│   ├── methodology.md
│   ├── output_structure.md
│   ├── personality_guide.md
│   ├── play_guide.md
│   ├── play_statistics.md
│   ├── presentation_guide.md
│   ├── script_writing_guide.md
│   ├── security.md
│   ├── sensitive_content.md
│   ├── startup_flow.md
│   ├── subagent_guide.md
│   ├── text_plays.md
│   ├── topic_patterns.md
│   └── validation_examples.md
├── ui/
│   ├── README.md
│   ├── body.html
│   ├── base.css
│   ├── preview.html
│   ├── preview.js
│   ├── themes/
│   │   ├── apple.css
│   │   ├── nord.css
│   │   ├── dracula.css
│   │   ├── gruvbox.css
│   │   └── solarized.css
│   └── layouts/
│       ├── standard.css
│       ├── wide.css
│       ├── magazine.css
│       └── compact.css
```

Before execution read [startup_flow.md](references/startup_flow.md) and [presentation_guide.md](references/presentation_guide.md); see [play_guide.md](references/play_guide.md) for the meaning and appeal of every play, and [subagent_guide.md](references/subagent_guide.md) for sub-agent dispatch and acceptance.

The development-time UI reference is in [ui/README.md](ui/README.md): `body.html` is the semantic skeleton without CSS/JS links, and `base.css`, `themes/` and `layouts/` are adjustable references. Humans can open [ui/preview.html](ui/preview.html) to switch five themes, four layouts and light/dark; this is not a report delivery template. After Phase 1 authorization, the Agent copies `ui/` to `.output/ui-preview/` and points the user to `.output/ui-preview/preview.html` when previews are requested.

## Output Contract

- Output modes are `md`, `html`, and `all`; the user must explicitly select one. For `html` / `all`, the user must explicitly select the HTML implementation route in the configuration card before entering Phase 1; there is no default route. If the route is missing or times out, stop at pending configuration confirmation, ask only about the route, and do not enter Phase 1, generate HTML, or choose on the user's behalf.
- Before recommending a route, collect whether `file://` direct opening and full interaction under `file://` are required, whether HTTP(S) static hosting is acceptable, whether Node.js and npm are available, whether dependency installation is authorized, and whether the user accepts alpha. Recommend `static` when zero build dependencies are required or Node is unavailable. `static` and `vitepress` deliver the same report-style static website: design, structure, play components, themes and layouts, accessibility, print, responsive behavior, relative paths, arbitrary nginx subpaths, and offline reading are judged by the same acceptance criteria. Route choice affects only the generation method and build dependencies, not the quality tier or feature scope. Every local `href` / `src` and page link in delivered HTML must be relative; this is a hard gate.
- Zero-dependency hand-written static package (`static`): hand-written HTML + CSS + JS with no framework, CDN or external dependency; supports all form directories plus `file://` offline browsing; implements the full design system in [references/frontend_spec.md](references/frontend_spec.md). Use it only after the user explicitly selects it; it is not the default route.
- VitePress custom-theme build (`vitepress`): sources live in `.output/vitepress/sites/<name>/`, build to `.output/vitepress/dist/<name>/`, then publish to `.output/html/<form>/`. Requires Node.js and user-authorized dependency installation. It must use a custom Vue theme, components or equivalent extensions to implement the full design system and report components in [references/frontend_spec.md](references/frontend_spec.md); the VitePress default theme is only a build skeleton, and enabling it alone, adjusting brand colors only, or changing only navigation is not acceptable. Prefer 2.x alpha with `base: './'`; stable 1.x output that contains root-absolute references must remove asset hashing or post-process every reference and pass revalidation, otherwise it must not be delivered. `alpha_accepted: true` may only follow an explicit affirmative option.
- New runs write `.output/output_manifest.json` (mode, effective route, forms, entry, fallback, `design.requested` / `design.effective`). Both routes must genuinely implement the user's selected layout and theme, and `effective` must equal `requested`; if the user explicitly agrees to a change, first update `requested` to the newly agreed value before validation. Do not preset the VitePress effective design to a default-theme value. `design.custom_theme` may be `true` only when a custom VitePress theme is actually implemented with source and browser evidence. `design.differences` records only the actual differences from a change the user explicitly agreed to; it is never a shield for downgrading to the default theme or for unimplemented design. Do not deliver when requested and effective differ without the user's explicit consent. Legacy top-level `layout`/`theme` values count only as requested values, not as implemented design. Write your own validation following the examples in references/validation_examples.md and save the validation record.
- **Delivery system independence:** The only human-readable deliverables are the whole `md/` directory and each selected `html/<form>/` directory; each system stands alone and systems do not connect to or point at one another. Do not reference any internal file under `.output` (`chat_stats.json`, `normalized/`, `README.ai.md`, `output_manifest.json`, `validation.json`, `scripts/`, etc.) or any external data source; HTML must depend only on static files inside its own form directory. Acceptance copies only that system directory into an empty directory and serves it under any nginx subpath. `.whole` is only an optional standalone form: its page is `html/.whole/chat.html`, and it must be generated, entered, and deployed on its own. No form (including `.full`/`.pure`) may include buttons, navigation, placeholder links, or resource references to `.whole` or to another form.
- A qualified form directory from either route can be served at the nginx root or any subpath such as `/chat-analysis/reports/full/`. Pages, CSS, JS, fonts, media, and pagination links resolve from the current page location and do not require `base` to match the deployment path. Each form directory is its own deployment unit and does not depend on or point to another form. See [references/output_structure.md](references/output_structure.md) for the contract and [references/html_output_routes.md](references/html_output_routes.md) for route details.
- **Human-facing presentation and all-page themes:** Build a display view before md/HTML. Do not show `message_id`, derived IDs, raw timestamps, pipeline keys or internal paths by default. Group chat excerpts with `.time-group`: one local time at the group head, a 5-minute default gap and a new group across local dates. Every page in a form shares one design source, the same page shell and paired light/dark themes (`static` shares one `.assets/style.css` and `.assets/theme.js`; VitePress shares the same custom theme entry, Layout and built assets, which may have hashed names); resolve assets per page depth and verify every page, including `more/`, the sensitive showcase and long pages. See [references/presentation_guide.md](references/presentation_guide.md).

## Optional Play: Event Timeline

- Off by default; enabled only when selected by the user in Phase 0.3. Works for both private and group chats.
- When enabled it writes `.output/event_timeline/events.json`, `.output/md/event-timeline.md`, and `html/<form>/more/event-timeline/` (page plus a self-contained events.json copy), and adds an optional `event_timeline` block to `output_manifest.json`. The events.json copy must stay inside that form directory and be referenced by a page-relative link; never link to `.output/event_timeline/`.
- Two orthogonal axes: the time axis records each event's start, end, duration, overlaps, and gaps; the event axis records the multiple active intervals of one event. Each confirmed event has a stable event_id, a neutral title, an evidence-only summary, complete untruncated chat fragments, participants, evidence roles, confidence, and uncertainties.
- Full contract: [references/event_timeline.md](references/event_timeline.md); schema: [references/event-timeline.v1.schema.json](references/event-timeline.v1.schema.json); synthetic example: [examples/event_timeline.example.json](examples/event_timeline.example.json).

## Optional Plays: Text-only Plays (People Cards, Chat Data Poster, Maxim Extraction)

- Off by default; enabled only when the user selects them in Phase 0.3. They use only qualified human `kind: text` messages, do not depend on images, avatars, media or OCR, and have no interactive controls.
- People Cards: `.output/md/person-cards.md` and `html/<form>/more/person-cards/index.html`; extended from the catchphrase card and must include the required disclaimer on every card.
- Chat Data Poster: `.output/md/chat-poster.md` and `html/<form>/more/chat-poster/index.html`; reuses existing statistics and falls back to a short data card below thresholds.
- Maxim Extraction: `.output/maxims/maxims.json`, `.output/md/maxims.md` and `html/<form>/more/maxims/index.html` with a maxims.json copy; each item includes speaker, verbatim quote and an AI-generated interpretation disclaimer. The maxims.json copy must stay inside that form directory and be referenced by a page-relative link; never link to `.output/maxims/`.
- Full specification: [references/text_plays.md](references/text_plays.md); statistics: P12-P14.

## Optional Play: Sensitive Content Showcase (explicit user request only)

- Off by default and never prompted proactively. It is enabled only when the user explicitly requests it, and the assistant must then ask for the display depth `sensitive_award_detail`: `full_details` (complete content) or `categories_only` (category overview without details). The user must choose; never select or default for them.
- It is a display play for the user to inspect, verify and revisit their own material, not a default public “safe sharing package”. Never downgrade it to a categories-only summary for supposed public safety. With `full_details`, `.sensitive/` shows real sensitive source text, link text and context (not visible message IDs; IDs may stay in non-visible data-* attributes); with `categories_only`, it shows only categories, counts and positions and visibly labels the page 按用户选择,仅分类概览.
- When enabled it generates `html/.sensitive/` and `html/.parts/`; sensitive `.parts` chunks follow the selected depth. `output_manifest.json` records `sensitive_award: {enabled, detail_mode, pages}`. Safe rendering (escaping, no raw HTML/script execution, external links as text only, independent details) and identity display (alias or explicitly authorized real identity) are separate requirements.
- Full contract: [references/sensitive_content.md](references/sensitive_content.md); page design: [references/frontend_spec.md](references/frontend_spec.md) 4.12.

## Development Checks (Repository Development Only)

The repository-level `scripts/` directory contains development tools for SKILL maintainers and delivery tests only. They are not part of the SKILL package, and an Agent using the SKILL must not assume they exist. Agents should write their own validation based on [references/validation_examples.md](references/validation_examples.md) and the actual data.

- Repository development commands and notes: repository-root `scripts/README.md` (repository-only; not shipped in the standalone skill package).
- Evaluation assets and fixtures: see [evals/README.md](evals/README.md).

Automated checks do not replace semantic review; browser hydration, Vue template injection, and JavaScript search-index content still need manual inspection. For acceptance follow the delivery-system isolation checks in [references/validation_examples.md](references/validation_examples.md): copy only the whole `md/` directory and then each selected `html/<form>/` directory into a fresh empty directory, serve it under any nginx subpath, and confirm every page, relative link, CSS/JS/font/media file, data file, and download resolves with no dangling reference, external request, or dependency on other files under `.output` or on the build environment. Scan every delivered file: no internal artifact names such as `chat_stats.json`, `normalized.jsonl`, `conversion_report.json`, `deep_analysis.json`, `README.ai.md`, `output_manifest.json`, `validation.json`, `scripts/`, or `.cache/`, and no external data-source annotation; no `../` escape, root-absolute path, `file://`, or cross-form link; no external links (including http(s) and `mailto:`); external links must not serve as data sources. Both routes are accepted against the same design system, components, accessibility, and offline reading criteria; a custom VitePress theme must genuinely implement the full frontend_spec design, and unimplemented design must not be accepted.
