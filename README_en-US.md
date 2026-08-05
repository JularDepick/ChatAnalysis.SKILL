# ChatAnalysis.SKILL

English | [中文](README.md)

A deep analysis tool for chat records. Feed in raw chat data, get back structured statistical reports, personality profiles, topic breakdowns, and curated highlights — all rendered as browsable HTML pages. The whole process is guided step by step by an AI assistant (Agent) — no coding required.

## Feature Overview

```
Raw chat data ──→ Parsing & Stats ──→ Deep Analysis Reports ──→ Markdown (core)
                   │                    │                         │
                   │                    ├─ Statistical (5)        └─→ HTML (recommended)
                   │                    ├─ Comprehensive (4)          ├─ 5 preset themes
                   │                    ├─ Topic reports (N)          ├─ Light / dark mode
                   │                    ├─ Personality profiles       ├─ TOP N leaderboard
                   │                    ├─ Highlights / Legends       ├─ Breadcrumb nav
                   │                    └─ Chat Adventures (opt.)     └─ Responsive layout
                   └─ Message stats, time distribution, word freq,
                      interaction patterns, reply speed, activity cliffs
```

## Supported Scenarios

| Scenario | Description | Highlights |
|:---:|:---:|:---:|
| **Private Chat** | One-on-one conversation | Relationship dynamics, side-by-side profiles |
| **Group Chat** | Multi-user group | Social network, activity rankings, Bot interactions, meme culture |

## Data Formats

**No format restrictions.** As long as your data contains three elements — timestamps, senders, and messages — it can be analyzed. Scripts are generated at runtime based on the actual data format.

Common format examples:

| Format | Description |
|:---:|:---:|
| JSONL batch files | Structured JSON Lines (e.g., exported by QQ Chat Exporter), with `timestamp` + `sender` fields |
| Plain text | Chat log text from any platform, with date headers and sender prefixes (e.g., `## 2026-01-01 09:30` / `UserA: content`) |

## Quick Start

> Prerequisites: an Agent platform that supports Agent features (see "Installation"); chat data must contain timestamps, senders, and messages (see "Data Formats").

### Glossary

| Term | Meaning |
|:---:|:---:|
| Agent | An AI assistant capable of autonomous planning and execution, able to complete multi-step tasks per your instructions |
| SKILL | A capability unit packaged as files that an Agent can load and reuse; the `ChatAnalysis/` directory in this repository is a SKILL |
| Sub-agent | A parallel worker spawned by the main Agent to handle bulk or independent subtasks |
| TOKEN | The basic unit of billing and context for large language models; more text means higher consumption |

> **TOKEN warning:** This SKILL consumes significant TOKEN (often millions). Make sure you can afford it before proceeding.

### Steps

1. **Register the SKILL** — clone or download the repository and place the `ChatAnalysis/` directory into the skill directory agreed by your Agent platform (see "Installation" for details)
2. **Trigger analysis** — send the trigger command in conversation (e.g., `/chat-analysis` with Claude Code)
3. **Provide the data path** — tell the Agent where your chat record file or directory is
4. **Confirm configuration** — answer prompts about chat platform, chat mode, output options, etc. (see "Usage")
5. **Wait for output** — the Agent automatically completes parsing, deep analysis, and HTML rendering; open `html/.full/index.html` in the output directory to browse

**Configuration flow:** after startup, the Agent first confirms the chat data path (file or directory, corresponding to directory initialization in Phase 0.0), then asks configuration items one by one (corresponding to Phase 0.3; group chats have extra items).

## Installation

### Prerequisites

- An Agent platform compatible with the [AgentSkill specification](https://github.com/anthropics/claude-code/blob/main/docs/agent_skills.md) (e.g., [Claude Code](https://docs.anthropic.com/en/docs/claude-code), [OpenCode](https://github.com/sst/opencode), [AstrBot](https://github.com/Soulter/AstrBot))

### Obtaining and Registering

This SKILL is not a standalone program — it is a "skill pack" for Agents to load. Registration steps:

1. **Obtain** — Clone or download this repository; the `ChatAnalysis/` directory inside is the SKILL itself
2. **Register** — Place the `ChatAnalysis/` directory into the skill directory agreed by your Agent platform (the path varies by platform, e.g., Claude Code's skills directory; see your platform docs), or import it in the platform's own way

```bash
# Clone the repository
git clone https://github.com/JularDepick/ChatAnalysis.SKILL.git
cd ChatAnalysis.SKILL
```

### Recommended Environment

- Python 3.8+ (parsing and HTML rendering scripts are generated at runtime; Python is recommended)
- `pip install markdown` (required for HTML rendering; the tool will prompt you at runtime)

> This SKILL is a general-purpose specification, not tied to any specific Agent platform or environment. The Agent adapts the script implementation based on what's actually available; if something is missing, just follow the prompts.

### Repository Structure (for developers)

```
ChatAnalysis/                 ← The SKILL itself (point to this directory when registering)
├── SKILL.md                  ← SKILL definition and full workflow specification
├── examples/
│   └── sample_chat.md        ← Sample chat data
└── references/               ← Reference documents
    ├── script_writing_guide.md   ← Parser / statistics / rendering script patterns
    ├── methodology.md            ← Statistical dimensions, deep analysis framework
    ├── topic_patterns.md         ← Topic detection patterns
    ├── personality_guide.md      ← Personality profile writing guide
    ├── frontend_spec.md          ← CSS design system, layout specification
    ├── sensitive_content.md      ← Sensitive content definition and handling
    └── output_structure.md       ← Full output directory structure
```

## Usage

### Configuration Items

1. **Chat platform** — QQ, WeChat, Telegram, Discord, WhatsApp, or auto-detect
2. **Chat mode** — Private or group (auto-detectable)
3. **Focus user** — The user to analyze in depth (usually your own account)
4. **Output directory** — Where to write results
5. **Output mode** — `md` (core only), `html` (core + rendering, recommended by default), or `all` (core + rendering + keep md)
6. **HTML style theme** — 5 preset visual styles (asked only in HTML/ALL mode)
7. **HTML page layout** — 4 layout structures (asked only in HTML/ALL mode)
8. **Full chat record long page** — Optional, off by default. Sensitive content hidden with `<details>`, media inserted as links, messages grouped into 5-minute intervals
9. **Footer tech support link** — Optional, whether to show the project GitHub link in the HTML footer
10. **Narrative perspective** — Third-person (default) or first-person
11. **Sensitive content scope** — Media files only (default) or all content
12. **Sensitive content showcase** — Optional, requires explicit request
13. **Max parallel sub-agents** — Private chat default 3, group chat default 5, max 9
14. **Avatar embedding** — Optional, if the raw data contains avatars

### Extra Options for Group Chats

In group chat mode, you will be asked additionally:

15. **TOP N** — Generate personality profiles for the top N active users (default 10)
16. **more/ standalone pages** — Multi-select, confirmed item by item: Highlights (20-30 quotes), Legends (10-20 quotes), all off by default
17. **Chat Adventures** — Adventure diaries written from different users' first-person perspectives (off by default)
18. **Real identity data** — Whether to allow real identities (real names, phone numbers, etc.) in group chat output (anonymized by default)

### Output

**Private chat:**
- Homepage title (both nicknames, e.g., "Chat Analysis: Zhang San & Li Si")
- Side-by-side statistics comparison
- Relationship dynamics analysis
- Topic reports
- Dual personality profiles

**Group chat:**
- Homepage title (group name) + TOP N activity leaderboard (clickable to jump to profiles)
- Personality profiles per user
- Topic reports
- Highlights / Legends showcase pages (optional)
- Activity cliff detection (tier-based)
- Chat Adventures (optional)

## Design Philosophy

### Breadth-first, Deep-parallel

Scan the full picture first (statistics, time, content, interaction, media, topics, user profiles), then use sub-agents to process in-depth reports for each dimension in parallel.

### Leverage Sub-agents

When the workload is large and parallelism is needed, sub-agents are the most efficient approach. The main conversation handles decisions, confirmations, interactions, and reviews; sub-agents handle execution, generation, conversion, and batch operations; small tasks can be done directly in the main conversation.

Typical division of labor: deep analysis reports are generated by multiple sub-agents in parallel; data cleaning and script execution can run in sub-agents while the main conversation continues configuration; repetitive work (batch file processing, format conversion) is batch-processed by sub-agents.

### Evidence-based Analysis

Every conclusion must be supported by original chat record quotes. Objectively describe observable behavior; do not pre-assume stances or impose moral judgments. Use qualifying language ("observable from chat", "exhibits in this scenario").

### Relative Path Principle (T0)

All paths in output must use relative paths. Absolute paths, the `file://` protocol, and hardcoded domains are forbidden. In-page `#id` anchors use the bare `#id` format.

### Partial Perspective

Chat records are only a slice of a user's life. Analysis of any user is partial and lacks real-life context. Subjective outputs (sharp commentary, highlights, etc.) should avoid overgeneralizing.

## Output Directory Structure

The `md/` directory contains the core cleaned output; `html/` is rendered from `md/` (recommended). Below is the full directory structure for HTML output mode:

```
workdir/
├── data/                          ← Raw data (read-only, never modified)
└── .output/                      ← All output
    ├── chat_stats.json           ← Statistics (JSON)
    ├── README.ai.md              ← Reuse guide for agents
    ├── scripts/                  ← Runtime-generated scripts
    ├── .cache/                   ← Temp files / intermediates (cleaned after completion)
    ├── md/                       ← Markdown reports (core output)
    │   ├── *.md                  ← Flat by default
    │   ├── analyse/              ← Statistical analysis (when grouped)
    │   ├── report/               ← Comprehensive reports
    │   ├── topic/                ← Topic reports
    │   ├── personality/          ← Personality profiles
    │   ├── brilliant.md          ← Highlights
    │   ├── legendary.md          ← Legends
    │   └── adventures/              ← Chat Adventures (optional)
    └── html/                     ← HTML pages (each .xxx/ is independently deployable)
        ├── .full/    ← Full version (default; sensitive content hidden in <details>)
        │   ├── .assets/          ← CSS/JS
        │   ├── resources/        ← Media files
        │   ├── index.html        ← Homepage + leaderboard
        │   ├── analyse/          ← Statistical analysis
        │   ├── report/           ← Comprehensive reports
        │   ├── topic/            ← Topic reports
        │   ├── personality/      ← Personality profiles
        │   ├── adventures/          ← Chat Adventures
        │   │   ├── index.html   ← Entry page (user list / navigation)
        │   │   └── <user>.html
        │   └── more/             ← Standalone fun pages
        │       ├── brilliant/
        │       │   └── index.html
        │       └── legendary/
        │           └── index.html
        ├── .parts/     ← Chunked output (optional)
        │   ├── .assets/          ← CSS/JS
        │   ├── resources/        ← Media files
        │   └── parts/            ← Chunked pages
        ├── .whole/← Full chat record long page (optional)
        │   ├── .assets/          ← CSS/JS
        │   ├── resources/        ← Media files
        │   └── chat.html         ← All messages in a single page
        ├── .pure/                ← Clean version (sensitive blocks removed, same structure)
        │   ├── .assets/          ← CSS/JS
        │   ├── resources/        ← Media files
        │   ├── index.html
        │   ├── analyse/
        │   ├── report/
        │   ├── topic/
        │   ├── personality/
        │   ├── adventures/
        │   │   ├── index.html
        │   │   └── <user>.html
        │   └── more/
        │       ├── brilliant/
        │       │   └── index.html
        │       └── legendary/
        │           └── index.html
        └── .sensitive/           ← Sensitive markers / showcase (optional)
            ├── .assets/          ← CSS/JS
            └── resources/        ← Media files
```

Open `html/.full/index.html` to browse all content.

## Optional Modules

The following modules are off by default and must be explicitly enabled when starting a task:

### Highlights / Legends

Automatically suggested in group chat mode. Highlights: 20-30 curated quotes. Legends: 10-20 extraordinary quotes. Each comes with deep analysis and meme culture tracing.

### Chat Adventures

Adventure diaries written from different users' first-person perspectives. Each entry is 150-250 lines, based on real chat events — creative but not fabricated. Strictly marked with AI-generated disclaimers. The directory contains an `index.html` entry page (user list / navigation) and individual pages per user.

### Full Chat Record Long Page

Generates a single-page HTML with all messages, browsable along the timeline. Messages are grouped into 5-minute intervals. Sensitive content is individually collapsible via `<details>`. Media files are inserted as links (not embedded). Contains footer links (if allowed by user). Outputs to `html/.whole/`, independently deployable.

### TOP N Leaderboard + Activity Cliff Detection

In group chat mode, generates an activity ranking. Top three are highlighted; clicking jumps to the personality profile. Automatically detects activity cliffs (tier-based), distinguishing core active, moderately engaged, and lurking users.

### HTML Style Themes

5 preset visual styles, chosen at task startup:

| Theme | Style | Accent |
|:---:|:---:|:---:|
| Apple (default) | Apple-inspired, clean and minimal | `#007aff` blue |
| Nord | Nordic cool tones, soft and muted | `#88c0d0` frost blue |
| Dracula | Dark purple, predominantly dark | `#bd93f9` purple |
| Gruvbox | Retro warm tones, nostalgic feel | `#d79921` gold |
| Solarized | Balanced low contrast, eye-friendly | `#268bd2` cyan |

### HTML Page Layouts

4 layout structures, chosen at task startup:

| Layout | Max Width | Navigation | Description |
|:---:|:---:|:---:|:---:|
| Standard (default) | 880px | Breadcrumb | Single-column centered, suits most scenarios |
| Wide | 1200px | Right-side TOC | Wide-screen layout, great for long reports |
| Magazine | 880px | Breadcrumb | Homepage two-column card grid, great for multi-topic group chats |
| Compact | 880px | Breadcrumb | Dense and compact, ideal for browsing lots of content |

## Page Features

- **Pure frontend** — Strictly HTML + CSS + JS, no external dependencies
- **Independently deployable** — Each `.xxx/` directory is fully self-contained (.assets + resources + pages), deployable to any static server
- **Light / dark mode** — One-click toggle, persisted across pages
- **Relative paths** — All links use relative paths, freely portable
- **Responsive** — Mobile-friendly, 768px breakpoint

## Important Notes

### TOKEN Consumption

This SKILL consumes significant TOKEN (often millions). Make sure you can afford it before proceeding.

### Sensitive Content Handling

Analysis output includes multiple form directories, each handling sensitive content differently:

- **`.full/`** — Full version (default). Serious illegal/pornographic content is automatically collapsed with `<details>` (HTML) or wrapped in comment markers (Markdown); general sensitive content (controversial remarks, etc.) stays in the main text with visual warnings (md blockquotes / HTML red-bordered divs)
- **`.pure/`** — Clean version. Automatically removes serious sensitive blocks, derived from `.full/`
- **`.sensitive/`** — Sensitive markers / sensitive content showcase (optional). Contains only markers by default; upgraded to full content excerpts when the "sensitive content showcase" is enabled
- **`.parts/`** — Chunked output (optional). Full content split into chunks, part of the "sensitive content showcase" module
- **`.whole/`** — Full chat record long page (optional). All messages in a single-page HTML, independently deployable

By default, sensitive judgment applies to media files only; optionally extended to all content. Media sensitivity must be judged in the context of the conversation.

### Privacy

- Real identities (real names, phone numbers, etc.) of group chat members are anonymized by default
- In private chats, both parties' identities are allowed (both already know each other)
- At task startup, you will be asked whether to allow real identity data in the output

### Data Requirements

- All data for a single task must come from **the same private or group chat** — mixing across chats is prohibited
- You may append new chat data mid-task, but must confirm it belongs to the same chat (incremental data support)
- To analyze multiple chats, start separate tasks for each

### Narrative Perspective

- Third-person narrative by default (no "I")
- First-person available (you must specify which account "I" refers to)

### Key Rules

- Do not perform git operations (commit/push/merge, etc.) during the task unless explicitly requested
- All output paths must use relative paths; absolute paths and `file://` protocol are forbidden

## FAQ

**Q: I have no experience with Agents. Can I still use this?**
Yes. The SKILL runs on an Agent platform, and the configuration process is guided step by step by the Agent. Just follow the "Quick Start" — no need to understand the internal implementation.

**Q: Do I need to write code?**
No. The parsing and HTML rendering scripts are generated automatically by the Agent at runtime based on the actual data format.

**Q: How is a SKILL different from a regular program?**
A SKILL is not a standalone program — it is a specification document pack for Agents to load. The Agent reads it and executes the analysis accordingly, which is why it adapts to different data formats and environments.

**Q: The Agent does not respond after registration. What should I do?**
First confirm that the `ChatAnalysis/` directory is placed in the platform's agreed skill directory, and check that the trigger command follows the platform's convention. If it still fails, consult your platform's skill documentation.

**Q: What Python command should I use on Windows?**
Use `python`, not `python3`.

**Q: How long does analysis take?**
It depends on message volume and the number of parallel sub-agents, as well as the runtime environment and model speed. We recommend starting with a smaller dataset to evaluate.

**Q: A Bot account generates too many messages — what do I do?**
Consider excluding the Bot from the "active users" ranking and analyzing it separately.

**Q: Can I deploy the output to a web page?**
Yes. All output is pure frontend HTML with relative paths. Just upload to any static hosting.

## Related Links

| Project | Description |
|:---:|:---:|
| [QQ Chat Exporter (QCE)](https://github.com/shuakami/qq-chat-exporter) | QQ chat record export tool. The JSONL format in this SKILL is primarily designed for QCE exports |
| [ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Recommended page design SKILL to pair with |
| [AGENTS.md-Best-Practices](https://github.com/JularDepick/AGENTS.md-Best-Practices) | Recommended constrained prompt guidance |
| [OpenCode](https://github.com/anomalyco/opencode) | Recommended Agent tool |
| [DeepSeek Platform](https://platform.deepseek.com) | Recommended model API provider |

## License

This project is released under the [MIT License](LICENSE). Copyright and contact information can be found in [COPYRIGHT](COPYRIGHT).

This project is for personal study and research purposes only. Please comply with the relevant platform terms of service and local laws and regulations.
