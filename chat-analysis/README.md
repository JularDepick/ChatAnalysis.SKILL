# chat-analysis 开发说明

本目录是 ChatAnalysis.SKILL 的 SKILL 本体。面向使用者的安装与功能说明见仓库根 `README.md`(仓库内文档,不随独立技能包分发)。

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

开始执行前先读 [startup_flow.md](references/startup_flow.md) 与 [presentation_guide.md](references/presentation_guide.md);玩法意义与趣味见 [play_guide.md](references/play_guide.md),子代理分派与验收见 [subagent_guide.md](references/subagent_guide.md)。

开发期 UI 样式参考见 [ui/README.md](ui/README.md):`body.html` 是无样式引用的语义骨架,`base.css` 与 `themes/`、`layouts/` 是可调整参考。人类可打开 [ui/preview.html](ui/preview.html) 切换五主题、四布局与亮暗;预览不是报告交付模板。Agent 在 Phase 1 授权后把 `ui/` 复制到 `.output/ui-preview/`,用户要求预览时告知其打开 `.output/ui-preview/preview.html`。

## 输出契约

- 输出模式为 `md`、`html` 或 `all`,由用户明确选择;`html` / `all` 的 HTML 路线须在进入 Phase 1 前的配置卡由用户明确选择,不存在默认路线。路线缺失或超时停在“待配置确认”并只补问路线,不得进入 Phase 1 或生成 HTML,不得代选。
- 路线选择前先采集是否必须 `file://` 直开及 `file://` 下完整交互、是否接受 HTTP(S) 静态托管、Node.js 与 npm 是否可用、是否愿意授权安装依赖、是否接受 alpha;要求零构建依赖或 Node 不可用时推荐 `static`。`static` 与 `vitepress` 交付同一份报告型静态网站,设计、结构、玩法组件、主题与布局、可访问性、打印、响应式、相对路径、nginx 任意子路径与离线阅读执行同一套验收;路线选择只影响生成方式与构建依赖,不影响质量等级或功能范围。产物 HTML 所有本地 `href` / `src` 与页面链接必须相对,这是硬门槛。
- 零依赖手写静态包(`static`): 运行时手写 HTML + CSS + JS,无框架、无 CDN、无外部依赖,支持 `.full`、`.pure`、`.whole`、`.sensitive`、`.parts` 全部形式目录与 `file://` 离线浏览;实现 [references/frontend_spec.md](references/frontend_spec.md) 全套设计系统。只有用户明确选择后使用,不是默认路线。
- VitePress 自定义主题构建(`vitepress`): 源在 `.output/vitepress/sites/<name>/`,构建到 `.output/vitepress/dist/<name>/`,再发布到 `.output/html/<形式>/`;需要 Node.js 与用户授权的依赖安装。必须用自定义 Vue 主题、组件或等价扩展实现 [references/frontend_spec.md](references/frontend_spec.md) 的完整设计系统与报告组件;VitePress 默认主题只是构建骨架,仅启用默认主题、只调品牌色或只改导航不合格。优先用 2.x alpha 的 `base: './'`;稳定 1.x 产生根绝对引用时必须取消资源哈希或后处理全部引用并重新验收,否则不得交付。`alpha_accepted: true` 只可由明确肯定选项得出。
- 新任务生成 `.output/output_manifest.json`,记录模式、实际生效路线、形式、入口、回退与 `design.requested` / `design.effective`。两条路线都必须真实实现用户选定的布局与主题,`effective` 必须等于用户最终同意的 `requested`(变更须先更新 `requested` 再验收);不得预设 VitePress 的 effective 为默认主题值。`design.custom_theme` 仅在实际实现 VitePress 自定义主题并有源码与浏览器证据时为 `true`;`design.differences` 只记录用户明确同意变更后的实际差异,不得用作默认主题降格或未实现设计的挡箭牌。请求与生效不同且无用户明确同意时不得交付。兼容旧顶层 `layout`/`theme` 只视为请求值,不代表已实现。可按 references/validation_examples.md 的验收思路自行编写校验并保存校验记录。
- **交付体系独立:** 人类可读交付只有 `md/` 整棵目录与每个选中的 `html/<形式>/` 目录;每个体系各自独立成立、互不相通、互不指向。不得引用 `.output` 的任何内部文件(`chat_stats.json`、`normalized/`、`README.ai.md`、`output_manifest.json`、`validation.json`、`scripts/` 等)或外部数据来源;HTML 只能依赖本形式目录内静态文件,验收时只复制该体系目录到空目录并挂 nginx 任意子路径。`.whole` 只是独立可选形式:页面在 `html/.whole/chat.html`,须单独生成、单独入口、单独部署;任何形式(含 `.full`/`.pure`)都不得放指向 `.whole` 或其他形式的按钮、导航、占位链接或资源引用。
- 两条路线的合格形式目录都可直接放到 nginx 根路径或任意子路径,例如 `/chat-analysis/reports/full/`;页面、CSS、JS、字体、媒体与分页链接全部按当前页面位置解析,不要求 `base` 与部署路径一致。每个形式目录各自是独立部署单元,互不依赖、互不指向。完整契约见 [references/output_structure.md](references/output_structure.md);路线细节见 [references/html_output_routes.md](references/html_output_routes.md)。
- **人类向展示层与全页主题:** md/HTML 先建展示视图,默认不显示 `message_id`、派生 ID、原始时间戳、流水线键或内部路径;聊天片段用 `.time-group`,组首一次本地时间,默认 5 分钟同组、跨本地日期新组;每形式全页共用同一设计源、同一页面壳与亮暗成对主题(`static` 检查同一份 `.assets/style.css` 与 `.assets/theme.js`;`vitepress` 检查同一自定义主题入口、Layout 与共享构建资产,允许哈希文件名),逐页解析资源并验证,含 `more/`、敏感内容大赏与长页。详见 [references/presentation_guide.md](references/presentation_guide.md)。

## 可选玩法: 事件时间线

- 默认关闭;仅 Phase 0.3 用户选择后启用,私聊与群聊均可。启用时生成 `.output/event_timeline/events.json`、`.output/md/event-timeline.md` 与 `html/<形式>/more/event-timeline/` 页面及 events.json 副本,并在 `output_manifest.json` 增加可选 `event_timeline` 块。events.json 副本必须位于该形式目录内并由页内相对引用,不得链到 `.output/event_timeline/`。
- 双轴: 时间轴记录事件首尾、持续、重叠与空档;事件轴记录同一事件的多个活跃区间。每个 confirmed 事件含稳定 event_id、中性标题、证据简述、完整未截断片段、参与者、证据角色、置信度与不确定性。
- 完整规范见 [references/event_timeline.md](references/event_timeline.md),数据结构见 [references/event-timeline.v1.schema.json](references/event-timeline.v1.schema.json),合成示例见 [examples/event_timeline.example.json](examples/event_timeline.example.json)。

## 可选玩法: 纯文本玩法(人物名片、聊天数据海报、名言提取)

- 默认关闭;仅 Phase 0.3 用户选择后启用;仅使用 `kind: text` 的合格人类文本,不依赖图片、头像、媒体或 OCR,无交互控件。
- 人物名片: `.output/md/person-cards.md` 与 `html/<形式>/more/person-cards/index.html`;由口头禅名片扩展,每张须带规范声明。
- 聊天数据海报: `.output/md/chat-poster.md` 与 `html/<形式>/more/chat-poster/index.html`;复用既有统计,未达门槛为简版数据卡。
- 名言提取: `.output/maxims/maxims.json`、`.output/md/maxims.md` 与 `html/<形式>/more/maxims/index.html` + maxims.json 副本;每条有发言人、逐字原话与 AI 生成释义声明。maxims.json 副本必须位于该形式目录内并由页内相对引用,不得链到 `.output/maxims/`。
- 完整规范见 [references/text_plays.md](references/text_plays.md);统计口径见 P12-P14。

## 可选玩法: 敏感内容大赏(仅用户主动要求时开启)

- 默认关闭,不主动引导;仅用户主动明确要求后开启,并必须追问展示深度 `sensitive_award_detail`,取值严格为 `full_details`(完整内容) 或 `categories_only`(分类概览,只分类不给细节),由用户明确选择,不得代选或默认。
- 这是给使用者本人查看、核对、回看的展示玩法,不是默认面向公众的“安全分享包”;不得为所谓公开安全擅自降级为只分类摘要。`full_details` 的 `.sensitive/` 展示敏感原文、链接文本与上下文等真实细节;`categories_only` 仅在用户明确选择后只给类别、计数与位置,并显著标注“按用户选择,仅分类概览”。
- 开启后生成 `html/.sensitive/` 与 `html/.parts/`;`.parts` 的敏感分块跟随所选深度。`output_manifest.json` 记录 `sensitive_award: {enabled, detail_mode, pages}`。安全渲染(转义、不执行原始 HTML/脚本、外部链接只作文本、details 独立折叠)与身份显示(别名或用户授权真实身份)是独立要求。
- 完整规范见 [references/sensitive_content.md](references/sensitive_content.md),页面设计见 [references/frontend_spec.md](references/frontend_spec.md) 4.12。

## 开发校验(仅仓库开发)

仓库根 `scripts/` 是开发期脚本目录,仅供 SKILL 维护者与开发测试使用,不属于 SKILL 本体;使用 SKILL 的 Agent 不应假定这些脚本存在。Agent 应按 [references/validation_examples.md](references/validation_examples.md) 的样例与验收思路,结合实际数据自行编写校验。

- 仓库开发校验命令与说明见仓库根 `scripts/README.md`(仓库内文档,不随独立技能包分发)。
- 评测资产与夹具见 [evals/README.md](evals/README.md)。

自动校验不能替代语义复核;浏览器水合、Vue 模板注入与 JS 搜索索引仍需人工检查。验收时按 [references/validation_examples.md](references/validation_examples.md) 的交付体系隔离验收执行: 对 `md/` 整棵目录与每个选中的 `html/<形式>/` 分别只复制到全新空目录并挂 nginx 任意子路径,确认全部页面、相对链接、CSS/JS/字体/媒体、数据文件与下载项可解析,无悬空引用、无外部请求、无对 `.output` 其余文件或构建环境的依赖。扫描全部交付文件: 无 `chat_stats.json`、`normalized.jsonl`、`conversion_report.json`、`deep_analysis.json`、`README.ai.md`、`output_manifest.json`、`validation.json`、`scripts/`、`.cache/` 等内部产物名或外部数据来源标注;无 `../` 越界、根绝对路径、`file://` 或跨形式链接;不得有任何外部链接(含 http(s) 与 `mailto:` 等),外部链接不得作为数据来源。两条路线按同一套设计系统、组件、可访问性与离线阅读验收;VitePress 的自定义主题必须真实实现 frontend_spec 全套设计,不得按未实现设计验收。
