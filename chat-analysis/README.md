# chat-analysis 开发说明

本目录是 ChatAnalysis.SKILL 的 SKILL 本体。面向使用者的安装与功能说明见仓库根 [README](../README.md)。

## 目录结构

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

## 输出契约

- 输出模式为 `md`、`html`(默认)或 `all`;`html` / `all` 需在 Phase 0.3 选择 HTML 路线。
- 手写静态路线(`static`,默认): 零外部依赖,直接生成 `.output/html/<形式>/` 的 HTML + CSS + JS,支持 `.full`、`.pure`、`.whole`、`.sensitive`、`.parts` 全部形式目录与 `file://` 浏览。
- VitePress 路线(`vitepress`,可选): 源在 `.output/vitepress/sites/<name>/`,构建到 `.output/vitepress/dist/<name>/`,再发布到 `.output/html/<形式>/`;需要 Node.js 与用户授权的依赖安装。
- 新任务生成 `.output/output_manifest.json`,记录模式、路线、形式、入口与回退;建议用 `validate_run.py --report .output/validation.json` 保存校验记录。
- 完整契约见 [references/output_structure.md](references/output_structure.md);路线细节与官方来源见 [references/html_output_routes.md](references/html_output_routes.md)。

## 可选玩法: 事件时间线

- 默认关闭;仅 Phase 0.3 用户选择后启用,私聊与群聊均可。启用时生成 `.output/event_timeline/events.json`、`.output/md/event-timeline.md` 与 `html/<形式>/more/event-timeline/` 页面及 events.json 副本,并在 `output_manifest.json` 增加可选 `event_timeline` 块。
- 双轴: 时间轴记录事件首尾、持续、重叠与空档;事件轴记录同一事件的多个活跃区间。每个 confirmed 事件含稳定 event_id、中性标题、证据简述、完整未截断片段、参与者、证据角色、置信度与不确定性。
- 完整规范见 [references/event_timeline.md](references/event_timeline.md),数据结构见 [references/event-timeline.v1.schema.json](references/event-timeline.v1.schema.json),合成示例见 [examples/event_timeline.example.json](examples/event_timeline.example.json)。

## 开发校验

- 技能包结构与 frontmatter: `python chat-analysis/scripts/validate_skill.py`
- 标准输入 `chat-analysis.input.v1`: `python chat-analysis/scripts/validate_input.py .output/normalized/normalized.jsonl`
- 事件时间线(启用时): `python chat-analysis/scripts/validate_event_timeline.py .output/event_timeline/events.json --normalized .output/normalized/normalized.jsonl`
- 运行时输出: `python chat-analysis/scripts/validate_run.py --output .output --stage all`
- 保存校验记录: `python chat-analysis/scripts/validate_run.py --output .output --stage all --report .output/validation.json`
- 评测资产与夹具见 [evals/README.md](evals/README.md)。

脚本只依赖 Python 标准库;`validate_run.py` 应在 Phase 1 后与交付前运行。它读取 `output_manifest.json`,识别手写静态与 VitePress 路线;自动校验不覆盖浏览器水合、Vue 模板注入与 JS 搜索索引内容。
