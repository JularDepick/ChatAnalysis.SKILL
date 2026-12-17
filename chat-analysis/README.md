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
│   ├── text_plays.md
│   ├── topic_patterns.md
│   └── validation_examples.md
```

## 输出契约

- 输出模式为 `md`、`html`(默认)或 `all`;`html` / `all` 需在 Phase 0.3 选择 HTML 路线。
- 手写静态路线(`static`,默认): 零外部依赖,直接生成 `.output/html/<形式>/` 的 HTML + CSS + JS,支持 `.full`、`.pure`、`.whole`、`.sensitive`、`.parts` 全部形式目录与 `file://` 浏览。
- VitePress 路线(`vitepress`,可选): 源在 `.output/vitepress/sites/<name>/`,构建到 `.output/vitepress/dist/<name>/`,再发布到 `.output/html/<形式>/`;需要 Node.js 与用户授权的依赖安装。
- 新任务生成 `.output/output_manifest.json`,记录模式、路线、形式、入口与回退;可按 references/validation_examples.md 的验收思路自行编写校验并保存校验记录。
- 完整契约见 [references/output_structure.md](references/output_structure.md);路线细节与官方来源见 [references/html_output_routes.md](references/html_output_routes.md)。

## 可选玩法: 事件时间线

- 默认关闭;仅 Phase 0.3 用户选择后启用,私聊与群聊均可。启用时生成 `.output/event_timeline/events.json`、`.output/md/event-timeline.md` 与 `html/<形式>/more/event-timeline/` 页面及 events.json 副本,并在 `output_manifest.json` 增加可选 `event_timeline` 块。
- 双轴: 时间轴记录事件首尾、持续、重叠与空档;事件轴记录同一事件的多个活跃区间。每个 confirmed 事件含稳定 event_id、中性标题、证据简述、完整未截断片段、参与者、证据角色、置信度与不确定性。
- 完整规范见 [references/event_timeline.md](references/event_timeline.md),数据结构见 [references/event-timeline.v1.schema.json](references/event-timeline.v1.schema.json),合成示例见 [examples/event_timeline.example.json](examples/event_timeline.example.json)。

## 可选玩法: 纯文本玩法(人物名片、聊天数据海报、名言提取)

- 默认关闭;仅 Phase 0.3 用户选择后启用;仅使用 `kind: text` 的合格人类文本,不依赖图片、头像、媒体或 OCR,无交互控件。
- 人物名片: `.output/md/person-cards.md` 与 `html/<形式>/more/person-cards/index.html`;由口头禅名片扩展,每张须带规范声明。
- 聊天数据海报: `.output/md/chat-poster.md` 与 `html/<形式>/more/chat-poster/index.html`;复用既有统计,未达门槛为简版数据卡。
- 名言提取: `.output/maxims/maxims.json`、`.output/md/maxims.md` 与 `html/<形式>/more/maxims/index.html` + maxims.json 副本;每条有发言人、逐字原话与 AI 生成释义声明。
- 完整规范见 [references/text_plays.md](references/text_plays.md);统计口径见 P12-P14。

## 开发校验(仅仓库开发)

仓库根 [scripts/](../scripts/README.md) 是开发期脚本目录,仅供 SKILL 维护者与开发测试使用,不属于 SKILL 本体;使用 SKILL 的 Agent 不应假定这些脚本存在。Agent 应按 [references/validation_examples.md](references/validation_examples.md) 的样例与验收思路,结合实际数据自行编写校验。

- 仓库开发校验命令与说明见 [scripts/README.md](../scripts/README.md)。
- 评测资产与夹具见 [evals/README.md](evals/README.md)。

自动校验不能替代语义复核;浏览器水合、Vue 模板注入与 JS 搜索索引仍需人工检查。
