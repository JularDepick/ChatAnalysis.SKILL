# 输出目录结构

> 本文定义统一的输出契约、目录职责与文件命名。`SKILL.md` 仅保留流程概览;HTML 实现路线的细节见 [html_output_routes.md](html_output_routes.md),设计系统见 [frontend_spec.md](frontend_spec.md)。

## 交付体系隔离与静态自足(硬约束)

> 本节是输出契约的最高优先级硬约束;与后文或其他文档的旧陈述冲突时以本节为准。

**交付体系定义。** 人类可读交付只有两种体系,各自独立成立、互不相通、互不指向:

- **Markdown 体系**: `.output/md/` 整棵目录,含用户要求的子目录与其中被引用的媒体副本。
- **HTML 静态体系**: 每个选中的形式目录 `.output/html/<形式>/`(如 `.full/`、`.pure/`、`.whole/`、`.sensitive/`、`.parts/`)各自是一个独立可部署站点。一个任务选中的每个形式都是各自的体系,不是同一体系的多个分区。

每个体系必须单独成立,不得链接、引用或标注另一个体系的内容。任何形式之间不得互链或互引,`.whole` 也不得反向链接。用户要完整长页时生成 `.whole/` 作为独立可选体系,单独部署、单独入口;其他形式不得放“查看完整聊天记录”按钮、占位链接或类似入口。

**数据层与展示层分开。** 内部清单、验证记录、`output_manifest.json`、`README.ai.md`、`validation.json` 与统计/分析记录可以含 ID、时间戳、路径与 pipeline 字段,但必须标为内部,不随交付;给人读的 md/HTML 是单独的展示层,模板只消费展示视图,不得把内部记录字段、路径或枚举值直接输出。完整规则(含禁止可见的字段、聊天式时间分组与跨页主题一致性)见 [presentation_guide.md](presentation_guide.md)。

**内部产物(不属于任何交付体系)。** `.output/chat_stats.json`、`.output/normalized/`(含 `normalized.jsonl` 与 `conversion_report.json`)、`deep_analysis.json`、`.output/scripts/`、`.output/README.ai.md`、`.output/output_manifest.json`、`.output/validation.json`、`.output/.cache/`、`.output/vitepress/`(源、`dist`、`node_modules` 与缓存)、`data/` 都是内部产物;`.output/event_timeline/`、`.output/maxims/` 的原始账本同样只作内部数据源。它们不是交付体系的一部分,不得随任一体系部署,不得被任一体系正文、页面、数据文件或页脚引用、链接或标注为数据来源。`.output/README.ai.md` 明确是内部维护说明,不是交付体系,不得被 MD 或 HTML 引用。

**单体系自足验收。** 只把该体系目录复制到一个全新空目录(不含 `.output` 其余文件、`data/`、依赖、网络或构建产物),再挂到 nginx 任意子路径。体系内所有页面、相对链接、CSS/JS/字体/图片/音频/视频、数据文件与下载项都必须解析成功;无悬空引用、无外部请求、无对体系外内容的依赖。HTML 既不得依赖 `.output` 的统计、源文档或脚本,也不得依赖构建环境;Markdown 体系内所有文档链接与媒体引用也必须落在 `md/` 内。

**禁止指向体系外。** 页面与文档不得出现越出体系根的相对路径(`../` 越界)、根绝对路径、盘符、UNC 路径或 `file://`;不得用 `href`、`src`、`link`、`script`、`img`、`audio`、`video`、`iframe`、`poster`、`srcset`、CSS `url()`、`@import` 等指向体系外或外部 URL 作为运行依赖或数据来源。不得有任何外部链接(含 http(s) 与 `mailto:` 等),外部链接不得作为数据来源。`#` 锚点不属于外部链接。

**不得标注外部数据来源。** 最终 Markdown 报告、HTML 页面、页面数据文件、页脚与说明块不得写“数据来源: chat_stats.json”“详见 ../chat_stats.json”“完整数据见 normalized.jsonl”“原始数据: data/xxx.xlsx”“统计脚本见 scripts/...”“参见 README.ai.md/output_manifest.json/validation.json”,也不得链接或指向另一交付体系或其他形式目录中的报告、页面或数据。同一交付体系内的报告互链、目录、面包屑、返回链接、页内锚点与已启用玩法入口是必需导航,不属于禁止范围。内部复核记录保留 `stats_path`;交付正文不写 `stats_path`,也不写任何内部产物文件名或路径。需要支撑时必须写清指标定义、分子、分母、样本量、门槛与证据片段。展示层按 [presentation_guide.md](presentation_guide.md): 可见页面默认不显示 `message_id`、`event_id`、`interval_id`、`fragment_id`、`quote_id`、`timestamp_ms`、`stats_path`、`review_method`/`stratum`/`seed` 等内部字段或裸 `N_*` 符号;证据用发言人别名、时间与逐字引文,连续聊天按第 2 节在组首只显示一个本地时间。内部 ID 只留在内部记录或非可视 `data-*` 属性;用户主动开启敏感内容大赏并明确选择 `full_details` 的例外按 [sensitive_content.md](sensitive_content.md)。若需随页面携带结构化数据,副本必须放在同一 HTML 形式目录内(例如 `more/event-timeline/events.json`、`more/maxims/maxims.json`)并由页内相对引用;副本可保留数据契约字段,但可见页面仍须经展示视图适配;不得链到 `.output/event_timeline/` 等内部原文件。生成期读取与核对不受此限。

---

## 1. 统一输出契约

### 1.1 输出模式

| 模式 | 描述 | `md/` 行为 | `html/` 行为 |
|:---:|:---:|:---:|:---:|
| `md` | 仅核心输出 | 保留 | 不生成 |
| `html`(推荐) | 核心 + 渲染 | 保留,作为渲染源,可被后续重渲染覆盖 | 从 `md/` 渲染生成 |
| `all` | 核心 + 渲染 + 保留 md | 受保护,不被重渲染覆盖或自动清理 | 从 `md/` 渲染生成 |

所有模式都生成 `.output/chat_stats.json`(Phase 1 产物)与 `.output/md/`(Phase 2 核心输出)。`html` 与 `all` 另生成 `.output/html/`;`md` 不生成 HTML。`chat_stats.json` 等内部产物不属于交付体系,不得被交付正文、页面或数据文件引用;人类可读交付只有 `md/` 整棵目录与每个选中的 `html/<形式>/` 目录。

### 1.2 HTML 输出实现路线

`html` / `all` 模式在 Phase 0.3 选择路线。路线必须由用户明确选择,不存在默认路线;选择约束与流程见 [html_output_routes.md](html_output_routes.md)。

| 取值 | 名称 | 选择 | 交付根与生成方式 |
|:---:|:---:|:---:|:---:|
| `static` | 零依赖手写静态包 | 用户明确选择 | `.output/html/<形式>/`;手写 HTML + CSS + JS,无外部依赖;支持全部形式目录与 `file://` 离线阅读 |
| `vitepress` | VitePress 自定义主题构建 | 用户明确选择 | 仍为 `.output/html/<形式>/`;源在 `.output/vitepress/sites/`,以自定义 Vue 主题/组件构建到 `.output/vitepress/dist/`,再发布到形式目录;支持全部形式目录与 `file://` 离线阅读 |

两条路线都是同一份报告型静态网站的生成方式: 设计、结构、玩法组件、主题与布局、可访问性、打印、响应式、相对路径、nginx 任意子路径与离线阅读执行同一套验收;路线选择只影响生成方式与构建依赖,不影响质量等级或功能范围。`vitepress` 必须用自定义 Vue 主题、组件或等价扩展实现 [frontend_spec.md](frontend_spec.md) 全套设计系统;默认主题只是构建骨架,不是合格交付。详见 [html_output_routes.md](html_output_routes.md)。

### 1.3 必需与可选文件

**交付体系(仅以下两类):**

| 路径 | 必需性 | 说明 |
|:---:|:---:|:---|
| `.output/md/` | `md`/`html`/`all` 必需 | Markdown 交付体系;整棵目录自足,含用户要求的子目录与其中被引用的媒体副本 |
| `.output/html/<形式>/` | `html`/`all` 必需 | 每个选中的形式目录各为一个独立 HTML 静态交付体系;至少一个,默认 `.full/` + `.pure/` |

可选玩法在交付体系内的位置: `md/event-timeline.md`、`md/person-cards.md`、`md/chat-poster.md`、`md/maxims.md` 属于 Markdown 体系;`html/<形式>/more/event-timeline/`(含页面与 `events.json` 副本)、`more/person-cards/`、`more/chat-poster/`、`more/maxims/`(含 `maxims.json` 副本)属于各自形式体系。只在启用且实际生成时存在。

**内部产物(不属于任何交付体系;不得被 MD 或 HTML 正文、页面、数据文件引用或标注为数据来源):**

| 路径 | 必需性 | 说明 |
|:---:|:---:|:---|
| `.output/chat_stats.json` | 必需 | Phase 1 统计;只可生成期读取与内部核对,不得被交付引用;字段见 `script_writing_guide.md` 第 6 节 |
| `.output/normalized/` | 必需 | 标准输入 `normalized.jsonl` 与 `conversion_report.json`;含原始显示名与 ID |
| `.output/deep_analysis.json` | 按需 | 深度分析中间记录;内部产物 |
| `.output/README.ai.md` | 必需 | Phase 3 生成的 Agent 内部维护说明,不是交付体系,不得被 MD/HTML 引用 |
| `.output/output_manifest.json` | 新任务必需 | 机器可读的输出清单与路线记录;仅内部校验与维护使用;校验器默认缺失即报错,仅 `--allow-legacy` 允许旧布局兼容检查 |
| `.output/information_architecture.json` | html/all 必需 | 已确认的页面/标题注册表;内部生成与验收输入,不是交付,不写进交付或 manifest 入口;schema 见 [information_architecture.md](information_architecture.md) |
| `.output/validation.json` | 新任务必需 | Agent 按 validation_examples.md 自行校验后保存的最终校验记录;仅内部使用;含 `ok`、`stage`、`errors`、`warnings`、`info` 与机器可读 `ui_checks` |
| `.output/scripts/` | 正式保留 | 运行时生成的解析、统计、渲染脚本,供增量分析复用;不得被交付引用 |
| `.output/.cache/` | 任务结束应清理 | 临时文件与中间产物 |
| `.output/ui-preview/` | Phase 1 授权后复制 | 技能包 `ui/` 的原样副本;开发期 UI 样式参考与人类预览,不是交付体系,不得被报告引用 |
| `.output/vitepress/` | 仅 VitePress 路线 | 源、依赖、缓存、`dist` 构建产物;不是交付体系,发布目录也不得引用它 |
| `.output/event_timeline/`、`.output/maxims/` | 仅对应玩法启用时 | 原始事件账本或名言数据,只作生成期数据源;HTML 形式内的自包含副本才是交付内容 |
| `data/` | 输入 | 原始数据,只读;不属于任何交付体系 |

### 1.4 命名与路径规则

- 所有交付路径使用相对路径,且不得越出所在体系根;输出内禁止文件系统绝对路径、盘符、UNC 路径、`file://`、`javascript:`、`data:` 与硬编码域名。产物 HTML 的所有本地 `href` / `src` 与页面链接必须以相对路径交付,根绝对路径不存在例外。
- 页面内锚点使用裸 `#id`;体系内跨页面链接使用相对路径。不得有任何外部链接(含 http(s) 与 `mailto:` 等),外部链接不得作为数据来源。
- **禁止任何跨形式引用**: 每个 `.xxx/` 各自是独立体系,任何形式(包括 `.full`/`.pure`)都不得链接、引用或指向 `.whole` 或其他形式;`.whole` 也不得反向链接。不得输出“查看完整聊天记录”按钮、跨形式导航、占位链接或任何跨形式资源,`.whole` 作为独立可选形式单独生成、单独入口、单独部署。
- 形式目录固定为 `.full`、`.pure`、`.whole`、`.sensitive`、`.parts`;不得改名或合并。
- 报告文件名来自报告标题或安全别名,不得直接使用原始昵称、UIN、UID 或原始文件名。
- 入口固定: 首页为 `html/<形式>/index.html`;完整聊天记录长页为 `html/.whole/chat.html`;精彩/神人发言为 `html/<形式>/more/<module>/index.html`;事件时间线为 `html/<形式>/more/event-timeline/index.html`;三个纯文本可选玩法分别为 `more/person-cards/`、`more/chat-poster/`、`more/maxims/`。
- 交付正文、页面、数据文件与页脚不得标注外部数据来源或出现内部产物名;内部复核记录保留 `stats_path`,交付正文不写 `stats_path`。

---

## 2. 标准交付目录(手写静态路线示例)

```text
workdir/                          — 工作目录
├── data/                         ← 原始数据(只读,不做任何修改)
└── .output/                      ← 所有输出(隐藏目录)
    ├── chat_stats.json           ← [内部] Phase 1 统计数据
    ├── normalized/               ← [内部] Phase 1 标准输入(唯一输入契约)
    │   ├── normalized.jsonl      ← chat-analysis.input.v1
    │   └── conversion_report.json← 转换报告与损耗提示
    ├── README.ai.md              ← [内部] Agent 复用指南(不是交付体系)
    ├── output_manifest.json      ← [内部] 输出清单(模式、路线、形式、入口)
    ├── information_architecture.json ← [内部] 已确认页面/标题注册表(结构和标题验收输入)
    ├── validation.json           ← [内部] 最终校验记录(必需)
    ├── scripts/                  ← [内部] 运行时生成的脚本(正式保留)
    ├── .cache/                   ← [内部] 临时文件/中间产物(任务完成后清理)
    ├── ui-preview/               ← [内部] 技能包 ui/ 副本;人类打开 preview.html 预览样式
    ├── md/                       ← Markdown 交付体系(Phase 2 核心输出)
    │   ├── *.md                  ← 扁平模式下所有 .md 直接在此目录
    │   ├── event-timeline.md     ← (可选)事件时间线报告;启用时始终在 md/ 根目录
    │   ├── person-cards.md       ← (可选)人物名片
    │   ├── chat-poster.md        ← (可选)聊天数据海报
    │   ├── maxims.md             ← (可选)名言提取
    │   ├── analyse/              ← (分组模式)5 篇统计分析
    │   ├── report/               ← (分组模式)4 篇综合报告
    │   ├── topic/                ← (分组模式)N 篇话题专题
    │   ├── personality/          ← (分组模式)每用户画像
    │   ├── adventures/           ← (可选)群聊历险日记
    │   │   └── <user>.md
    │   ├── brilliant.md          ← (可选)精彩发言展示页
    │   └── legendary.md          ← (可选)神人发言展示页
    └── html/                     ← HTML 交付体系集合(每个形式目录各自独立)
        ├── .full/                ← 完整版(默认,敏感内容用 <details> 隐藏)
        │   ├── .assets/          ← CSS/JS
        │   ├── resources/        ← 媒体文件
        │   ├── index.html        ← 首页(排行榜)
        │   ├── analyse/
        │   ├── report/
        │   ├── topic/
        │   ├── personality/
        │   ├── adventures/
        │   │   ├── index.html    ← 历险日记入口
        │   │   └── <user>.html
        │   └── more/
        │       ├── brilliant/
        │       │   └── index.html
        │       ├── legendary/
        │       │   └── index.html
        │       ├── event-timeline/   ← (可选)事件时间线页 + events.json
        │       │   ├── index.html
        │       │   └── events.json
        │       ├── person-cards/     ← (可选)人物名片
        │       │   └── index.html
        │       ├── chat-poster/      ← (可选)聊天数据海报
        │       │   └── index.html
        │       └── maxims/           ← (可选)名言提取
        │           ├── index.html
        │           └── maxims.json
        ├── .parts/               ← 分块输出(可选,仅敏感内容大赏开启时;敏感分块随所选深度)
        │   ├── .assets/
        │   ├── resources/
        │   └── parts/            ← 分块页面
        ├── .whole/               ← 独立可选的完整聊天记录长页(默认不生成)
        │   ├── .assets/
        │   ├── resources/
        │   └── chat.html
        ├── .pure/                ← 纯净版(移除敏感块)
        │   ├── .assets/
        │   ├── resources/
        │   ├── index.html
        │   ├── analyse/
        │   ├── report/
        │   ├── topic/
        │   ├── personality/
        │   ├── adventures/
        │   └── more/
        └── .sensitive/           ← 敏感内容大赏(可选,按 sensitive_award_detail 展示)
            ├── .assets/
            └── resources/
```

VitePress 路线的 `.output/vitepress/` 源、`dist` 与 `html/<形式>/` 发布映射见 [html_output_routes.md](html_output_routes.md) 第 3 节。

树中标记 `[内部]` 的条目不属于任何交付体系,不得随 `md/` 或任一 `html/<形式>/` 部署,也不得被交付引用。`md/` 整棵目录与每个选中的 `html/<形式>/` 目录各自是独立交付体系。

---

## 3. 目录职责

### data/ — 原始数据

- 存放用户提供的聊天文件或 JSONL 目录。
- 只读,不做任何修改;Phase 0 目录初始化时确认数据在此目录。

### .output/ — 输出根目录

- 隐藏目录,所有产出均在此下。只有 `md/` 与每个选中的 `html/<形式>/` 属于人类可读交付体系;`chat_stats.json` 等其余条目都是内部产物,只可在生成期读取与内部核对,不得被交付正文、页面或数据文件引用、链接或标注为数据来源。`.output/ui-preview/` 是例外性质的预览辅助,仅供人查看样式,同样不是交付体系,不得被报告引用。
- 原始身份到别名的映射不写入 `.output/`;交付前按 `security.md` 扫描。

### .output/normalized/ — 标准输入与转换报告

- `normalized.jsonl`: Phase 1 规范化产物,唯一标准输入契约 `chat-analysis.input.v1`,定义见 [input_format.md](input_format.md);统计、报告与渲染只读取该文件。
- `conversion_report.json`: 转换报告,记录原始记录数、去重数、排除数、质量标记、假设与损耗提示。
- 该目录含原始显示名与 ID,属于内部中间产物,不得作为交付物随分享包发布;对外脱敏按 [security.md](security.md) 执行。

### .output/md/ — 核心 Markdown 输出

- 整棵 `md/` 是一个独立 Markdown 交付体系: 文档间链接只能指向 `md/` 内目标,被引用的媒体副本必须位于 `md/` 内。不得越出 `md/` 或引用 `.output` 其他目录;生成期可读取内部统计,交付正文不得写其路径或名称。
- Phase 2 的核心清洗输出,所有分析报告首先以 Markdown 形式写入。
- 默认扁平放置;用户可在 Phase 0 要求按分类分子目录。
- 分组模式子目录: `analyse/`、`report/`、`topic/`、`personality/`、`adventures/`。
- `brilliant.md` 与 `legendary.md` 始终在 `md/` 根目录,无论是否启用分组模式。
- 两条路线的报告页映射相同,例如: `md/brilliant.md` → `html/.full/more/brilliant/index.html`。
- 可选事件时间线报告 `md/event-timeline.md` 始终在 `md/` 根目录;对应页面为 `html/<形式>/more/event-timeline/index.html`,仅启用时生成。
- 三个可选纯文本报告 `md/person-cards.md`、`md/chat-poster.md`、`md/maxims.md` 始终在 `md/` 根目录,仅在启用对应玩法时生成。
- `html` 模式下 `md/` 可被后续重渲染覆盖;`all` 模式下 `md/` 受保护;`md` 模式下它是唯一报告产物。

### .output/html/ — HTML 输出

- 在生成期从 `md/` 渲染;`md` 模式不生成。每个选中的 `.xxx/` 形式目录都是各自独立的 HTML 交付体系,不得把整个 `html/` 当作一个站点或让形式之间互链、互引。
- 下含若干 `.xxx/` 形式目录,每个是独立交付单元。
- `static` 路线内部含 `.assets/` 与 `resources/`;`vitepress` 路线内部含 `assets/`(可带哈希)与 `resources/`,不要求 `.assets/`;两者都须包含完整页面与同一套设计系统产物。

### 形式目录(.xxx/)

每个 `.xxx/` 形式目录的页面、数据与资源完全自包含,可独立部署,各形式之间不得互链或互引。`.whole` 同样是独立体系,不设例外。

| 形式目录 | 说明 | 派生方式 |
|:---:|:---:|:---:|
| `.full/` | 完整版(默认),敏感内容用 `<details>` 隐藏 | 基准,直接从 `md/` 渲染 |
| `.pure/` | 纯净版 | 只移除完整敏感块;可从同一 md 源过滤敏感块后渲染,或从 `.full/` 仅删除 `details.sensitive-block`;VitePress 路线须从独立源构建 |
| `.parts/` | 分块输出(仅敏感内容大赏开启时) | 完整内容打碎为分块;纯净分块 + 敏感分块,敏感分块跟随所选 `sensitive_award_detail` 深度 |
| `.whole/` | 完整聊天记录长页 | 可选,默认不生成;入口 `chat.html` |
| `.sensitive/` | 敏感内容大赏(仅用户主动要求时开启) | 按用户选择的 `sensitive_award_detail` 展示: `full_details` 展示敏感原文细节,`categories_only` 只给类别计数位置 |

**敏感内容大赏的展示深度:** `.sensitive/` 与 `.parts/` 的敏感分块按用户明确选择的 `sensitive_award_detail` 生成。`full_details` 展示被折叠的敏感原文、链接文本与上下文等真实细节,不得用类别、数量或 AI 概括替代,也不得做内容去细节式脱敏;`categories_only` 仅在用户明确选择后只展示类别、计数、位置等索引,不展示敏感原文,页面显著标注“按用户选择,仅分类概览”。不得把只分类当默认或以“公开安全”为由擅自降级;`sensitive_award_detail` 由用户选择,未选或含糊时停在待配置确认并只补问。两种模式都须 HTML 转义、禁用原始 HTML/脚本、外部链接只显示为文本、details 独立折叠且警告可见;身份显示仍按 `display_identity` 独立处理。

**集合关系(手写静态路线):**

- `.full = .pure ∪ 隐藏的敏感块`
- `.pure = .full - 敏感块`

**内容不变量(两条路线均适用):**

- 设源 md 中有 `M` 个成对、不嵌套且不重叠的 `<!-- sensitive-start/end -->` 标记。`.full` 必须为每个标记独立生成一个 `<details class="sensitive-block" data-sensitive="true">`,页面内敏感 details 数等于 `M`;不得残留 marker 注释,不得把多个标记塞进同一个 details。
- `.pure` 只移除完整敏感块。对两种形式都生成的对应页面,敏感 details 数、敏感原文与敏感 marker 均为 0;普通引用块的数量与规范化文本序列、标题序列、普通表格数必须与 `.full` 一致。
- 普通证据引文、范围声明、方法限制、名言逐字原话与事件正文必须保留。禁止用 `^>` 正则或任何全局删除引用块的规则生成 `.pure`;敏感块不是按“看起来像引用”判定,只按受控标记或已生成的 `details.sensitive-block` 判定。
- 负例: `.pure` 把所有 `>` 行删光、普通引用数从 `Q` 变成 0、名言只剩释义、事件只剩标题、`.full` 的 marker 变成普通引用或两个敏感块共用一个 details,均判失败。VitePress 在 `.full` 构建产物上删节点得到 `.pure`,也判失败。

**独立部署规则:**

- 每个 `.xxx/` 各自包含资源、页面与数据副本;不跨形式目录引用或链接任何内容。任何形式(含 `.full`/`.pure`)都不得输出指向 `.whole` 或其他形式的导航、按钮或占位链接;`.whole` 也不得反向链接。
- 迁移时以 `.xxx/` 为单位整体迁移,不丢失依赖文件。
- 如用户打算对外分享,可提示 `.pure/` 优先,并说明它只移除敏感块,不等于已匿名化;不得假定产物要公开,更不得据此降低敏感内容大赏的展示深度。

### .output/scripts/ — 运行时脚本

- Phase 1 生成的解析器与统计脚本;Phase 3 生成的渲染或源生成脚本。
- 正式保留,供后续增量分析复用;不记录原始聊天正文或原始身份。

### .output/.cache/ — 临时文件

- 任务过程中所有临时文件和中间产物统一写入此目录。
- Phase 3 完成后清理;VitePress 的构建缓存位于 `.output/vitepress/cache/`,同样在任务结束后清理。

### .output/ui-preview/ — 开发期样式预览

- Agent 在 Phase 1 获得授权后,把技能包 `ui/` 原样复制到 `.output/ui-preview/`;保持 `body.html`、`base.css`、`themes/`、`layouts/`、`preview.html` 与 `preview.js` 的相对结构不变。
- 用户要求预览时,告知用户可打开 `.output/ui-preview/preview.html`;其中结构、主题和布局是开发参考,按钮只供人类预览,不是报告模板。
- 该目录不是 `md/` 或 `html/<形式>/` 的一部分,不得被报告、输出清单或数据文件引用,不纳入交付体系的复制部署验收;仍须检查预览自身资源完整、可切换并确认没有报告引用它。不得复制到任何选中的形式目录内。
- 仅含技能包自带的示例文案与样式资源,不含真实聊天数据。

### .output/event_timeline/ — 可选事件账本

- 该目录是内部数据源,不是交付体系;交付时只能使用 `html/<形式>/more/event-timeline/` 内自包含的副本并由页内相对引用。
- 仅在用户选择“事件时间线”玩法时生成;默认不存在。
- `events.json` 为 `chat-analysis.event-timeline.v1` 数据,含 confirmed / candidate 事件、完整片段、coverage 与派生 views;结构见 [event_timeline.md](event_timeline.md) 第 7 节。
- 含完整聊天文本,敏感级别等同 `.full`;不随 `.pure` 分享包发布。HTML 各形式目录的 `more/event-timeline/events.json` 为自包含副本,`.pure` 必须过滤敏感事件。

### 三个纯文本可选玩法的输出(默认关闭)

- 仅用户选择后生成,未启用时不得生成;只使用 `normalized.jsonl` 中合格人类 `kind: text` 文本,不依赖图片、头像、媒体或 OCR,无交互控件。详见 [text_plays.md](text_plays.md)。
- 人物名片: `.output/md/person-cards.md` 与 `html/<形式>/more/person-cards/index.html`;每张名片顶部须原样出现一次 [text_plays.md](text_plays.md) 2.1 的完整规范声明,不得省略、改写或在边界区块重复全文。
- 聊天数据海报: `.output/md/chat-poster.md` 与 `html/<形式>/more/chat-poster/index.html`;复用既有统计,未达门槛时为简版数据卡。
- 名言提取: `.output/maxims/maxims.json`、`.output/md/maxims.md` 与 `html/<形式>/more/maxims/index.html` + 同目录 `maxims.json` 副本;数据层每条含原话、发言人、message_id 与“AI 生成释义”声明,可见页面按 [presentation_guide.md](presentation_guide.md) 不显示 message_id 或秒级时间。
- 上述 HTML 页面所附 `events.json` 与 `maxims.json` 副本必须位于对应形式目录内,并由页内相对引用;不得链到 `.output/event_timeline/`、`.output/maxims/` 等内部原文件。交付正文不写内部产物名或 `stats_path`。

### .output/output_manifest.json — 输出清单

新任务在 Phase 3 生成,记录实际生效的模式、路线、形式与入口。不得写入原始身份、绝对路径或原始媒体名。示例(手写静态路线):

```json
{
  "schema_version": 1,
  "skill": "chat-analysis",
  "output_mode": "html",
  "html_route": "static",
  "design": {
    "requested": {"layout": "Standard", "theme": "Apple"},
    "effective": {"layout": "Standard", "theme": "Apple"}
  },
  "md_layout": "flat",
  "md_protected": false,
  "forms": [".full", ".pure"],
  "entry": "html/.full/index.html",
  "vitepress": null,
  "fallback": null,
  "validation": "validation.json"
}
```

`design.requested` 与 `design.effective` 都含 `layout` 与 `theme`,字段定义以 [html_output_routes.md](html_output_routes.md) 3.9 节为准。两条路线都必须真实实现用户选定的布局与主题,`design.effective` 必须等于 `design.requested`;不得预设 VitePress 的 `effective` 为默认主题值,也不得只在 `requested` 保留未实现的请求。`design.custom_theme` 仅在实际实现 VitePress 自定义主题并有源码与浏览器证据时为 `true`;仅启用默认主题或只调品牌色不得写 `true`,也不得交付。`design.differences` 仅在用户明确同意变更请求后记录实际差异,不得用作默认主题降格或未实现设计的挡箭牌;经同意的差异须在 `README.ai.md` 逐项披露。旧顶层 `layout`/`theme` 只按 requested 兼容读取,不代表已实现。

VitePress 路线把 `html_route` 设为 `vitepress`,并在 `vitepress` 对象记录 `version`、`base`、`relocatable`、`clean_urls`、`install_authorized` 与 `sites`。每个 `sites` 项含 `form`、`source`、`dist`、`published`、`entry`,路径均为相对 `.output/` 的相对路径。示例见 [html_output_routes.md](html_output_routes.md)。

- `output_mode`: `md` / `html` / `all`。
- `html_route`: `static` / `vitepress`;`md` 模式为 `null`。
- `forms`: 实际生成的形式目录名(带点),按字母序;`md` 模式为空数组。
- `entry`: 默认入口相对路径;`md` 模式为 `null`。
- `fallback`: 发生路线回退时为 `{"from":"vitepress","to":"static","reason":"..."}`;否则 `null`。
- `validation`: 校验记录相对路径;尚未生成时为 `null`。

**可选玩法事件时间线(仅启用时):** 顶层增加 `event_timeline` 对象,不改变 schema_version 与既有字段;未启用时省略。示例:

```json
"event_timeline": {
  "enabled": true,
  "schema_version": "chat-analysis.event-timeline.v1",
  "data": "event_timeline/events.json",
  "md": "md/event-timeline.md",
  "event_count": 2,
  "candidate_count": 1,
  "pages": {".full": "html/.full/more/event-timeline/index.html", ".pure": "html/.pure/more/event-timeline/index.html"}
}
```

- `data`、`md`、`pages` 均为相对 `.output/` 的安全路径;`pages` 只列实际生成的形式目录。运行时校验应忽略未知键,不要求未启用任务提供该块;事件语义校验由 Agent 按 [event_timeline.md](event_timeline.md) 第 12 节与 [validation_examples.md](validation_examples.md) 自行编写。
- 启用人物名片、聊天数据海报或名言提取时,可分别增加可选块 `person_cards`、`chat_poster`、`maxims`,记录 `enabled` 与对应的 `md` / `pages`(名言提取另有 `data`);未启用时省略。

**可选玩法敏感内容大赏(仅用户主动开启时):** 顶层增加 `sensitive_award` 对象,不改变 schema_version 与既有字段;未启用时省略。`detail_mode` 必须等于用户明确选择的 `sensitive_award_detail`;`pages` 只列实际生成的形式目录。示例:

```json
"sensitive_award": {
  "enabled": true,
  "detail_mode": "full_details",
  "pages": {".sensitive": "html/.sensitive/index.html", ".parts": "html/.parts/index.html"}
}
```

- `detail_mode` 只能是 `full_details` 或 `categories_only`;`pages` 为相对 `.output/` 的安全路径。用户未选择、回答含糊或 `detail_mode` 缺失时,不得默认补齐,停在待配置确认并只补问 `sensitive_award_detail`;已生成产物也不得按默认放行。
- `full_details`: `.sensitive` 的入口页须实际含敏感原文、链接文本、上下文等真实细节,不是只有类别计数或 AI 概括;`categories_only`: 仅类别、计数、位置等索引,不含敏感原文,页面显著标注“按用户选择,仅分类概览”。两种深度下 `.parts` 的敏感分块跟随同一 `detail_mode`。

### .output/validation.json — 校验记录

交付前由 Agent 按 [validation_examples.md](validation_examples.md) 的验收思路自行编写并运行校验,将结果保存为 `.output/validation.json`。记录含 `ok`、`stage`、`errors`、`warnings`、`info` 与机器可读 `ui_checks`;只记录路径与校验信息,不得包含原始聊天正文或原始身份。`ok: true` 仅在所有错误为空且所有必需的 UI 检查均为 `pass` 时成立;任何 `ui_checks[].status` 为 `fail` 或 `unverified` 时必须 `ok: false`,不得写成“全部通过”。`ui_checks` 的字段、覆盖矩阵与无浏览器时的写法见 [validation_examples.md](validation_examples.md) 第 7.1 节。存在错误时不得交付为已完成;`ok: false` 的记录必须如实保留并说明未通过项。

生成顺序: `output_manifest.json` 可先写 `validation: null`,运行校验并保存 `.output/validation.json`,再把 manifest 的 `validation` 回填为 `"validation.json"`,最后复跑一次确认。这样避免首次运行就因“引用的 validation.json 尚不存在”而自相矛盾。

### .output/README.ai.md — 复用指南

- 在 `.output/` 根目录生成,包含分析概况、输出架构、目录结构、数据来源、`chat_stats.json` 关键字段、焦点用户、复用指南。
- 该文件是内部维护说明,不是交付体系,不得被 MD 或 HTML 引用、链接或标注为数据来源。
- 说明实际输出模式与 HTML 路线;VitePress 路线写明 Node 版本要求、安装是否获授权、`base`、`dist` 与发布目录、预览命令、自定义主题与设计系统的实现及验收、`design.requested` 与 `design.effective` 的对应,以及 `node_modules/` 不属于交付物。
- 数据来源不得包含绝对路径或未脱敏原始标识。
- 写明 `.output/ui-preview/preview.html` 是否已按流程复制,并注明它只是预览辅助,不是交付体系。

---

## 4. 部署与迁移

### 4.1 部署单个形式目录

Markdown 体系的部署单元是 `.output/md/` 整棵目录,不是单篇 md;被引用的媒体副本随目录一起迁移,目录内所有文档链接与资源必须可解析。HTML 体系两条路线都以任意一个选中的 `.xxx/` 目录为部署单元: 目录内的页面、CSS、JS、媒体、数据、字体与下载项完全自包含,不依赖 `.output` 其余位置或构建环境。验收时只把该目录复制到全新空目录并挂到 nginx 任意子路径,逐页确认无悬空引用、无外部请求;单个形式不含指向 `.whole` 或其他形式的入口。

```text
# 复制 .pure/ 到服务器
cp -r html/.pure/ /var/www/chat-analysis/

# 目录结构(服务器上)
/chat-analysis/
├── .assets/          ← static 的 CSS/JS(自包含)
├── resources/        ← 媒体文件(自包含)
├── index.html        ← 首页
├── analyse/          ← 统计分析页
├── report/           ← 综合报告页
├── topic/            ← 话题专题页
├── personality/      ← 沟通行为画像页(目录名兼容保留)
├── adventures/       ← 历险日记页
└── more/             ← 精彩/神人发言页
```

**相对路径保证:** 目录内所有本地 `href` / `src` 均使用相对路径,迁移后无需修改。页面链接按当前页位置计算;`static` 资源引用使用 `.assets/style.css` 等相对形式,`vitepress` 使用 `assets/` 下构建资源的相对引用。上图为 `static` 样例,`vitepress` 以 `assets/` 取代 `.assets/`。

### 4.2 多形式并存时的部署

每个选中的形式目录都是独立站点。可在同一台服务器上把多个形式分别部署到不同路径,但它们仍是彼此独立的体系: 不得在形式之间创建链接、资源引用或共享 `resources/`;不得把 `html/` 当作一个站点根来依赖形式间路径。部署与验收按每个形式分别进行。

### 4.3 选择性部署

用户可以选择部署任意单个或任意组合的形式目录,例如只部署 `.full/` 与 `.pure/` 到不同路径。每个目录独立运行、互不依赖,也不包含指向 `.whole` 或其他形式的入口;要部署完整长页就单独部署 `.whole/`,入口为它自身的 `html/.whole/chat.html`。

### 4.4 迁移检查清单

- [ ] 目标 `.xxx/` 目录包含其路线所需的资源子目录(`static` 为 `.assets/` 与 `resources/`;`vitepress` 为 `assets/` 与 `resources/`)。
- [ ] 只把检验对象目录复制到全新空目录,挂到 nginx 的任意子路径,在浏览器中遍历首页、全部分页、CSS、JS、字体、媒体、数据文件与主题切换;无悬空引用、无外部请求、无对 `.output` 其他文件或构建环境的依赖。`md/` 整棵目录也单独复制到空目录检查全部链接与媒体。
- [ ] 两条路线产出的全部 HTML 中,本地 `href` / `src` 与页面链接均为相对路径且目标位于该形式根内,无任何以 `/` 开头的本地引用,无 `../` 越界、盘符、UNC 或 `file://`。
- [ ] 页面内锚点使用裸 `#id`;不得有任何外部链接(含 http(s) 与 `mailto:` 等),也不得把外部链接作为数据来源。`poster`、`srcset` 与 CSS `url()`/`@import` 同样只能使用体系内相对路径。
- [ ] 两条路线在 `file://` 下都能离线阅读预渲染正文、样式、媒体与相对导航。VitePress 路线在 HTTP(S) 下测试水合、主题切换与交互;若要求 `file://` 下完整交互,核实自定义主题是否真实提供并验证,否则按路线文档重新选择或经确认调整约束,不得降格。
- [ ] 无文件系统绝对路径、无 `file://` 引用、无越界路径、无未授权外部请求;两条路线的根绝对链接都视为交付失败。
- [ ] 任一形式(含 `.full`/`.pure`/`.whole`/`.sensitive`/`.parts`)均不得出现指向另一形式的链接、按钮、占位或资源引用;`.whole` 独立、不反向链接。
- [ ] 启用敏感内容大赏时: `output_manifest.json` 的 `sensitive_award.enabled` 为 `true`、`detail_mode` 与用户明确选择一致、`pages` 映射实际页面;`full_details` 的 `.sensitive` 含敏感原文细节与语境,`categories_only` 显著标注且不含敏感原文;不得默认代选或擅自只分类。
- [ ] 扫描交付体系全部文件: 不得出现 `chat_stats.json`、`normalized.jsonl`、`conversion_report.json`、`deep_analysis.json`、`README.ai.md`、`output_manifest.json`、`validation.json`、`scripts/`、`.cache/` 等内部产物名或外部数据来源标注;`stats_path` 只留在内部复核记录,交付正文不写。
- [ ] 已按授权脱敏;交付物无原始标识与未清理的媒体元数据。
- [ ] 未把 `node_modules/`、构建缓存、原始数据或整个 `.output/` 上传为公开报告。

### 4.5 VitePress 路线部署要点
- 部署对象是单个 `.output/html/<形式>/`,不是 `.output/vitepress/`,也不是整个 `.output/`;每个形式目录各自一个部署单元。
- 合格产物可直接放到 nginx 根路径或 `/chat-analysis/reports/full/` 这类任意子路径。页面、CSS、JS、字体、媒体与分页链接全部按当前页面位置解析,不要求 `base` 与部署路径一致,也不要求为不同挂载点重复构建。
- 优先使用 2.x alpha 的 `base: './'` 生成相对路径;稳定 1.x 产生根绝对引用时必须取消资源文件名哈希或后处理全部引用并重新验收,否则不得交付。
- 两条路线都能在 `file://` 下离线阅读预渲染正文与相对链接;2.x alpha 的 `base: './'` 在 `file://` 下不水合,搜索、主题切换等交互需在 HTTP(S) 验证。若要求 `file://` 下完整交互,必须由自定义主题真实实现并验证。
- 保持 `cleanUrls: false`;若启用,托管平台必须能把 `/foo` 无重定向映射到 `/foo.html`。
- 详见 [html_output_routes.md](html_output_routes.md) 3.5 与 3.6 节。
- VitePress 路线同样遵守形式隔离: 任一形式都不得链接或引用 `.whole` 或其他形式,也不得输出跨形式入口或资源;发布副本只能依赖本形式目录内的静态文件。自定义主题与 frontend_spec 全套设计系统的验收见 [html_output_routes.md](html_output_routes.md) 3.7 节。


---

## 5. 扁平模式 vs 分组模式

| 模式 | `md/` 目录结构 | 适用场景 |
|:---:|:---:|:---:|
| 扁平(默认) | 所有 .md 直接在 `md/` 下 | 文件数量少,结构简单 |
| 分组 | 按类型分子目录(`analyse/`、`report/` 等) | 文件数量多,需要分类浏览 |

用户可在 Phase 0 选择。扁平模式下,各子代理输出文件名加类型前缀避免冲突:

- personality-agent → `personality-张三.md`
- adventures-agent → `adventures-张三.md`
- analyse-agent → `analyse-overview.md`
- report-agent → `report-overview.md`
- brilliant-agent / legendary-agent → 无需前缀

VitePress 路线沿用同一 `md/` 布局,并在 `sites/<name>/` 中镜像报告结构;首页与分类 `index.md` 由 Agent 生成。

---

## 6. 形式目录列表与默认入口

所有 `.xxx/` 形式目录在 `html/` 下并列,按字母序排列;它们各自是独立交付体系,互不链接、互不引用:

```text
html/
├── .full/          — 完整版(默认)
├── .parts/         — 分块输出(可选)
├── .pure/          — 纯净版
├── .sensitive/     — 敏感内容大赏(可选)
└── .whole/         — 独立可选的完整聊天记录长页(单独入口与部署)
```

默认打开 `html/.full/index.html`。若用户只选择 `.pure/`,入口为 `html/.pure/index.html`;实际入口以 `output_manifest.json` 的 `entry` 为准。每个形式目录独立访问:`.whole/` 的入口是它自身的 `chat.html`,不设从其他形式到它的入口,任何形式间不互链。`.sensitive/` 与 `.parts/` 仅在用户主动要求开启敏感内容大赏时生成,展示深度由用户选择的 `sensitive_award_detail` 决定;不存在默认只分类或默认仅标记的版本。

---

## 7. 交付前检查

- [ ] `chat_stats.json` 与 `md/` 完整,统计一致。
- [ ] 选中的形式目录齐全,入口存在,无孤立文件。
- [ ] `static` 的 `.assets/`、`resources/` 与相对链接完整;`vitepress` 的 `dist` 与 `html/<形式>/` 文件一致,自定义主题与 frontend_spec 设计系统验收通过,全部本地 HTML 引用为相对路径且目标存在。
- [ ] 已逐体系做复制验收: `md/` 整棵目录与每个选中的 `html/<形式>/` 分别只复制到全新空目录,挂 nginx 任意子路径后全部页面、相对链接、CSS/JS/字体/图片/音频/视频、数据文件与下载项可解析;无悬空引用、无外部请求、无对 `.output` 其他文件或构建环境的依赖。
- [ ] 已对每个交付体系 grep 并解析检查: 无 `chat_stats.json`、`normalized.jsonl`、`conversion_report.json`、`deep_analysis.json`、`README.ai.md`、`output_manifest.json`、`validation.json`、`scripts/`、`.cache/` 等内部产物名或外部数据来源标注;无 `stats_path`;无 `../` 越界、根绝对路径、盘符、UNC、`file://`;无跨形式链接、按钮或占位链接;无任何外部链接(含 http(s) 与 `mailto:` 等)。
- [ ] 可见文本、表头、摘要、`aria-label`/`title`/`alt` 无内部 ID、派生 ID、毫秒或秒级时区时间、pipeline 键、内部路径与裸 `N_*`;引用表没有 `message_id` 列;内部 ID 只在 `data-*` 或锚点。敏感内容大赏 `full_details` 同样不显示内部 ID。
- [ ] 所有逐条聊天按 `.time-group`: 默认 5 分钟同组、跨本地日期新组、组首一次本地时间、组内无时间或 ID;每个 `<time>` 有带时区的 `datetime`;标题与表头来自人类标签而非目录名,Markdown 已渲染为真实 `<table>`。
- [ ] 同一形式全部页面共用同一设计源;`static` 引用同一份 `style.css` 与 `theme.js`, `vitepress` 使用同一自定义主题入口、Layout 与共享构建资产(可带哈希)。逐页全部本地 `href`/`src` 按页面深度解析存在(0 条悬空);同一浏览器上下文、同源 HTTP 下逐页测亮暗计算色一致,切换后导航与 reload 保持;无页面级配色或第二套主题。
- [ ] `.full` 的每个敏感标记独立转为 details;`.pure` 只移除敏感块,普通引用、范围声明、名言原话与事件正文未丢失;没有用 `^>` 删除全部引用块。
- [ ] 启用敏感内容大赏时: `output_manifest.json` 的 `sensitive_award.detail_mode` 与用户明确选择一致;`full_details` 的 `.sensitive` 实际含敏感原文细节与语境,`categories_only` 显著标注且不含敏感原文;不存在默认展示深度或擅自只分类。
- [ ] `validation.json` 的 `ui_checks` 覆盖首页、代表正文、已启用可选页与桌面/移动视口;存在 `fail`/`unverified` 时 `ok` 为 `false` 且交付说明未写“全部通过”。
- [ ] `output_manifest.json` 与实际输出一致;`entry`、`pages`、`md`、`data` 的每条路径都是相对安全路径并真实存在;每种形式各自的页面路径与事件/候选计数从该形式的数据重算一致,不得把完整版和纯净版的计数拼在一起。
- [ ] `README.ai.md` 已生成且包含路线、入口与复用说明。
- [ ] `.cache/` 已清理;VitePress 构建缓存已清理;`node_modules/` 未被列为交付物。
- [ ] 最终校验记录已保存;未通过项已如实报告。
- [ ] 已完成隐私脱敏与安全扫描。
- [ ] 启用事件时间线时: `.output/event_timeline/events.json`、`md/event-timeline.md`、选中形式目录的 `more/event-timeline/` 页面与 events.json 副本齐全;`.pure` 已过滤敏感事件;`output_manifest.json` 的 `event_timeline` 块与实际一致。
- [ ] 启用人物名片、聊天数据海报或名言提取时: 对应 md、页面与数据文件齐全;仅使用文本字段;人物名片含规范声明;名言含 AI 生成释义声明与可回查原话;`.pure` 不含敏感内容。
