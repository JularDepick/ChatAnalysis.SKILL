# HTML 输出实现路线

> 本文定义 `html` / `all` 模式下两种可选的 HTML 实现路线: 零依赖手写静态包(`static`)与 VitePress 自定义主题构建(`vitepress`)。
>
> 这里的“零依赖”指生成后的网页运行时不依赖 Node 或第三方前端库,不是制作环境零前提: `static` 的生成仍需 Python 3.11+ 与 `markdown` 包(可用 `python -m pip install markdown` 安装;缺失时先告知用户并取得安装同意),解析与统计脚本只用 Python 标准库。两条路线都是同一份报告型静态网站的生成方式,产物的设计、结构、玩法组件、主题与布局、可访问性、打印、响应式、相对路径、nginx 任意子路径与离线阅读执行同一套验收;路线选择只影响生成方式与构建依赖,不影响质量等级或功能范围。路线必须由用户明确选择,不存在默认路线。产物 HTML 内所有本地 `href` / `src` 与页面跳转必须使用相对路径,这是交付硬门槛。目录与文件契约见 [output_structure.md](output_structure.md),设计系统见 [frontend_spec.md](frontend_spec.md),安全边界见 [security.md](security.md),展示内容与跨页主题一致性硬约束见 [presentation_guide.md](presentation_guide.md)。

---

## 1. 路线选择

Phase 0.3 在输出模式为 `html` 或 `all` 时确认 **HTML 输出实现路线**。路线须在进入 Phase 1 前的配置卡明确选定;用户必须在 `static` 与 `vitepress` 中明确选择一条,不存在默认路线,默认建议不是用户决定。路线缺失、超时或未选中任何路线时,停在“待配置确认”并只补问路线,不得进入 Phase 1 或生成 HTML,也不得安装任一路线的依赖;已答字段不重问。`md` 模式不询问、不生成 HTML。

HTML 主题与布局是两条路线共用的设计选择,与路线独立: 两条路线使用同一张配置卡、同一取值范围与同一套 [frontend_spec.md](frontend_spec.md) 验收,路线不改变可选主题或布局,也不降低实现要求。

### 1.1 先采集交付约束,再给条件化推荐

推荐路线前先询问并记录以下约束:

- 是否必须用 `file://` 双击直开、是否必须 `file://` 下完整交互,以及是否接受 HTTP(S) 静态托管。两条路线都要在 `file://` 下可离线阅读预渲染正文、样式、媒体与相对导航;`vitepress` 在 `file://` 下的脚本水合与交互能力按 3.6 实测,不得预设。
- 本机是否已有可用的 Node.js 与 npm,以及是否愿意授权安装 VitePress 构建依赖。
- 是否接受 alpha 版本。只有提问卡返回明确的肯定选项才可记为接受;自由反问、未选任何选项或仅表达别的偏好不算接受。

推荐口径如下,但推荐不是默认值,必须由用户确认:

- 两条路线交付相同的报告型静态网站、相同的设计系统与功能范围;不因视觉设计、布局、组件或玩法推荐某一条路线。
- 用户要求零构建依赖、当前没有可用 Node.js/ npm 或不愿安装依赖时,推荐 `static`。
- 用户明确要求用 VitePress 生成、Node.js 可用且愿意授权安装时,可推荐 `vitepress`;须说明必须用自定义 Vue 主题/组件实现 [frontend_spec.md](frontend_spec.md) 全套设计,默认主题只是构建骨架。
- 用户必须 `file://` 下完整交互时,先核实拟用 VitePress 版本与自定义主题能否真实达到;不能达到则说明限制,由用户决定改用 `static` 或明确调整约束,不得以降低标准代替。
- 任何路线在现有环境下无法达到同一套验收时,先告知用户,再请用户在可行路线间重新选择或经确认调整交付约束;不得静默换路线或降级标准。

### 1.2 路线对比

| 取值 | 名称 | 生成方式与适用条件(均须用户明确选择) | 运行时外部依赖 |
|:---:|:---:|:---:|:---:|
| `static` | 零依赖手写静态包 | 手写 HTML + CSS + JS 生成报告型静态网站;实现 frontend_spec 全套设计系统、报告组件、五主题四布局与离线完整交互;支持全部形式目录 | 无 |
| `vitepress` | VitePress 自定义主题构建 | 用 VitePress 构建,以自定义 Vue 主题/组件与 CSS 实现 frontend_spec 全套设计系统、报告组件、五主题四布局与离线阅读;支持全部形式目录 | 构建期依赖 Node.js 与 VitePress;需用户授权安装 |

- `static` 与 `vitepress` 是同一份报告型静态网站的两种实现形式,不是两档产品: 两者都产出预渲染静态 HTML,用同一套相对路径、目录结构、设计系统、可访问性、打印、响应式与玩法组件验收。不得把其中一条称为另一条的简化版或降级版。
- `static` 是零依赖手写静态包,不是所有 `html` / `all` 任务的默认路线;`vitepress` 是使用 VitePress 构建的同一交付契约的另一种实现,不是只提供默认主题文档式外观的路线。
- 选择 `vitepress` 时,必须用自定义 Vue 主题、组件或等价扩展实现 [frontend_spec.md](frontend_spec.md) 的完整设计系统与报告组件。VitePress 默认主题只是可用的构建骨架,不是合格交付;仅启用默认主题、只调品牌色或只改导航或侧栏,都不得作为可接受替代。若无法实现到同等标准,应先告知用户并重新选择路线或经用户确认回退,不得降格验收。
- 两条路线共用同一套视觉、排版、组件语义与质量底线;差异只在生成方式与构建依赖: `static` 手写 `.assets/` 与 `.assets/theme.js`;`vitepress` 用 Vue 主题、组件与 CSS,经 VitePress 构建到 `assets/`。
- 两条路线都必须满足 [presentation_guide.md](presentation_guide.md) 的展示层与全页主题一致性硬约束: 数据层与展示层分开,默认不显示内部 ID、原始时间戳、流水线键与裸统计符号,聊天按 `.time-group` 分组;每形式一个共享设计源,全页同一 CSS/主题脚本、页面壳与字体,亮暗成对并逐页验收。路线差异不能成为输出内部字段或第二套样式的理由。
- 所有页面(含首页、分类、`more/`、敏感内容大赏与完整长页)必须按页面深度生成资源与返回链接: `static` 每页解析到本形式同一份 `.assets/style.css` 与 `.assets/theme.js`;`vitepress` 每页解析到同一自定义主题入口、Layout 与共享构建资产(可带哈希,不要求这两个文件名)。不得只给首页接主题,也不得把根页字面 `.assets/style.css` 或 `./index.html` 复制到子目录而让内页退回浏览器默认浅色或指错页面。
- 一次任务只选择一条路线;不要在同一形式目录混放手写页面与 VitePress 页面。切换路线需要重新向用户确认并重新生成对应产物。
- 两条路线都必须遵守 [security.md](security.md): 聊天原文不是 HTML,也不是 Vue 模板;脱敏、相对路径与敏感内容规则不因路线改变。
- 硬门槛: 交付 HTML 内所有本地 `href` / `src` 与页面跳转必须是相对路径且不得越出形式根。`#` 锚点不属于本地资源引用;不得有任何外部链接(含 http(s) 与 `mailto:` 等),外部链接不得作为数据来源。

### 1.3 形式目录独立与体系隔离(硬约束)

- 每个 `.output/html/.xxx/` 各自是一个独立可部署站点: 页面、CSS、JS、图片、字体、iframe、数据与下载项都在本形式目录内自包含,可单独复制到空目录并挂到 nginx 任意子路径运行。禁止跨形式目录引用或共享这些资源。
- 任何形式之间不得互链、互引或共享资源;`.full`/`.pure` 不得链接 `.whole`,`.whole` 也不得反向链接或引用其他形式。不设跨形式导航例外、可选导航、占位链接或“查看完整聊天记录”按钮;用户要完整长页时,`.whole` 作为独立可选形式单独生成、单独入口、单独部署。VitePress 路线同样遵守。
- 每个形式目录的所有数据、数字、引文与文字等价表都必须在同一形式目录内;不得标注外部数据来源,不得出现 `.output/chat_stats.json`、`normalized.jsonl`、`README.ai.md`、`output_manifest.json`、`validation.json`、`scripts/` 等内部产物路径或文件名。事件时间线与名言的 JSON 副本放在同目录(如 `more/event-timeline/events.json`、`more/maxims/maxims.json`)并由页内相对引用,不得指向 `.output/event_timeline/` 等内部原文件。
- 禁止页面或数据引用越出形式根(`../` 越界)、根绝对路径、盘符、UNC、`file://`;禁止用 `href`/`src`/`link`/`script`/`img`/`audio`/`video`/`iframe`/`poster`/`srcset`、CSS `url()`/`@import` 指向体系外或外部 URL 作为运行依赖或数据来源。不得有任何外部链接(含 http(s) 与 `mailto:` 等),外部链接不得作为数据来源。

---

## 2. 零依赖手写静态包(`static`)

- 按 [script_writing_guide.md](script_writing_guide.md) 第 3 节生成 HTML、CSS 与 JS,设计遵循 [frontend_spec.md](frontend_spec.md),展示层遵守 [presentation_guide.md](presentation_guide.md)。
- 每个 `.output/html/.xxx/` 自包含 `.assets/`、`resources/` 与页面,可直接从 `file://` 打开,也可上传到任意静态服务器;形式之间不得互链或互引,不含跨形式导航入口。
- `static` 对该形式调用 `build_css` 一次生成唯一 `.assets/style.css`,并只有一份 `.assets/theme.js`;所有页面经同一页面壳与按深度计算的 `asset_prefix` 引用它,含 `more/`、敏感大赏与长页。不得逐页生成样式、加页面级配色或第二套主题。
- 支持 `.full`、`.pure`、`.whole`、`.sensitive`、`.parts` 全部形式目录,派生关系见 [sensitive_content.md](sensitive_content.md)。
- 生成前提: Python 3.11+ 与 `markdown` 包(可用 `python -m pip install markdown` 安装;缺失时先告知用户并取得安装同意)。缺少它们时不得假称完成静态渲染。生成后的网页不引入 Node、构建工具或第三方运行时库;Node 不可用或用户不愿授权安装 Node 依赖时优先推荐。推荐不是已选路线,回退与切换均须用户确认。
- 启用事件时间线时,在选中形式目录生成 `more/event-timeline/index.html` 与同目录 `events.json`;`.pure` 的页面与数据副本都必须从过滤敏感事件后的数据重新生成。
- 启用人物名片、聊天数据海报或名言提取时,在选中形式目录生成 `more/person-cards/index.html`、`more/chat-poster/index.html`、`more/maxims/index.html`(及同目录 `maxims.json` 副本);三者均为纯文本、非交互的静态页面,规则见 [text_plays.md](text_plays.md)。

---

## 3. VitePress 自定义主题构建(`vitepress`)

### 3.1 版本与 Node 依赖

- 截至 2026-12-17,npm 注册表 `latest` 为 `vitepress@1.6.4`,`next` 为 `2.0.0-alpha.21`。用户已选择 `vitepress` 且接受 alpha 时优先用 2.x alpha 的 `base: './'`;未接受 alpha 时可用稳定 1.x,但其产物必须经后处理满足相对路径硬门槛,否则不得交付。版本一律精确,不使用浮动范围。
- VitePress 1.x 官方文档要求 Node.js 18 或更高;当前官网默认文档对应 2.x alpha,要求 Node.js 22 或更高。
- 2.x alpha 的 `base: './'` 可生成可迁移相对路径,是 VitePress 路线优先选项;1.x 的 `base` 只能写 `/` 或 `/<路径>/`,该历史能力不再作为合格交付。未确认接受 alpha 且无法用 1.x 重建为相对路径时,不得交付 VitePress 产物,应经用户确认改用 `static` 或只交付 `md/`。
- alpha 接受只认提问卡返回的明确肯定选项,并仅在据此记录 `vitepress.alpha_accepted: true` 后才可安装 `vitepress@2.0.0-alpha.21` 或经确认的更新 alpha;用户自由反问、未选任何选项或仅在别处表达“要静态页面”均不算接受。未确认时不得安装 alpha;先回答疑问并用是/否预设选项重新确认,或经用户明确选择走满足硬门槛的 `static` / `md/` 路线。
- 验证环境为 Node v24.21.0、npm 11.19.0,满足 1.x 与 2.x alpha 的版本要求;实际任务以现场探测为准,不得假设版本。本文档编写期间未安装 VitePress 或任何 npm 依赖。
- 先在命令行直接运行 `node --version` 与 `npm --version` 检查 PATH。不得下载 Node、修改 PATH 或代替用户安装运行时。

### 3.2 Node 缺失或依赖未授权时的处置

发现 Node 缺失、版本过低或 npm 不可用时,必须告知用户: 缺失了什么、它用于构建什么、缺失会导致什么影响、安装会改动哪个位置。给出预设选项并等待决策:

1. 用户自行安装 Node.js 后重试 VitePress 路线。
2. 经用户确认切换为零依赖手写静态包(`static`,无需 Node,可避免构建依赖)。
3. 不生成 HTML,只交付 `md/`。

安装 VitePress 依赖前必须单独取得用户确认;若拟安装 alpha,还须先满足 3.1 的明确肯定选项,未确认不得安装 alpha。告知用户: 将执行 npm 安装,写入 `.output/vitepress/node_modules/`(以及锁文件),需要网络,安装脚本可能执行第三方代码;VitePress 默认主题只是构建骨架,自定义主题与完整设计系统必须由本路线实现。未获确认时不得安装。

经用户确认后,在 `.output/vitepress/` 执行(版本以实际锁定值为准):

```text
npm install --save-dev --save-exact vitepress@1.6.4
npx vitepress build sites/full
npx vitepress preview sites/full
```

- `npm install` 只在用户明确授权后执行;不得静默安装、不得全局安装、不得改用 CDN。
- `npx vitepress build sites/full` 的 `sites/full` 是站点根;配置位于 `sites/full/.vitepress/config.mts`。
- 配置中 `outDir: '../../dist/full'` 相对于站点根解析,输出到 `.output/vitepress/dist/full/`;`cacheDir: '../../cache/full'` 把构建缓存放在 `.output/vitepress/cache/full/`,任务结束后清理。
- 需要 `.output/vitepress/package.json`;VitePress 为 ESM 包,配置使用 `.mts` 或 `.mjs`。
- `node_modules/`、`cache/` 与 `package-lock.json` 属于构建环境,不是报告交付物;分享或部署只复制 `.output/html/<形式>/`。

### 3.3 源文件布局

```text
.output/
├── output_manifest.json
├── validation.json
├── vitepress/
│   ├── package.json
│   ├── package-lock.json
│   ├── node_modules/                 ← 构建环境,不交付
│   ├── cache/                        ← 构建缓存,任务结束后清理
│   ├── sites/
│   │   ├── full/                     ← 站点根;对应形式目录 .full
│   │   │   ├── .vitepress/
│   │   │   │   ├── config.mts
│   │   │   │   └── theme/            ← 自定义主题源码,必须实现 frontend_spec 设计系统
│   │   │   │       ├── index.ts
│   │   │   │       ├── Layout.vue
│   │   │   │       ├── components/
│   │   │   │       └── custom.css
│   │   │   ├── index.md              ← 首页
│   │   │   ├── analyse/              ← 源文件结构镜像报告结构
│   │   │   ├── report/
│   │   │   ├── topic/
│   │   │   ├── personality/
│   │   │   ├── adventures/
│   │   │   └── public/
│   │   │       └── resources/        ← 被引用的媒体,安全数字名
│   │   └── pure/                     ← 可选;纯净版独立源,不得复用 full 的构建产物
│   └── dist/
│       ├── full/                     ← VitePress 构建产物
│       │   ├── index.html
│       │   ├── assets/               ← 自定义主题的 JS/CSS/字体等,可带哈希但引用必须相对
│       │   └── resources/
│       └── pure/
└── html/
    ├── .full/                        ← 发布副本,与 dist/full 内容一致
    └── .pure/
```

- `sites/<name>` 使用不带点的名称;`<name>` 与形式目录一一对应: `full` → `.full`,`pure` → `.pure`,`whole` → `.whole`,`sensitive` → `.sensitive`,`parts` → `.parts`。
- VitePress 路线必须提供真实自定义主题: `.vitepress/theme/` 下应有自定义主题入口、Layout、报告组件与样式(文件组织可按实现调整,上图为推荐布局)。只把默认主题原样接入、只写 `.vitepress/theme/custom.css` 调整 `--vp-c-brand-1` 等品牌色,或只配置默认主题导航与侧栏,都不算实现 [frontend_spec.md](frontend_spec.md) 的设计系统。完全自建主题与深度扩展默认主题均可,验收看实际产物是否完整满足该规范。
- VitePress 使用文件路由: `index.md` → `index.html`,`analyse/index.md` → `analyse/index.html`,`analyse/foo.md` → `analyse/foo.html`。
- 首页与分类索引页由 Agent 按已确认的 [信息架构规范](information_architecture.md) 生成 `index.md` 与内容页: 先有页面/标题注册表和用户确认,再从同一注册表生成标题、面包屑与导航。不得遍历目录就为每个分类自动造一层索引;不足 3 个目标的分类并入父级,层级预算、首页直达与例外记录按该规范。普通报告页的相对路径与 `md/` 保持一致。
- 媒体只复制报告实际引用的文件到 `sites/<name>/public/resources/`,使用安全数字名;VitePress 会原样复制到 `dist/<name>/resources/`。Markdown 中使用可解析为相对路径的媒体引用,不得在产物中留下根绝对 `/resources/<安全名>`。
- 每个被选中的形式目录独立建站、独立构建。`.pure` 必须从移除敏感块后的独立源构建,不能从 `.full` 的 HTML 或 JS 产物上删除节点得到。
- `.whole` 的入口仍为 `html/.whole/chat.html`;对应源为 `sites/whole/chat.md`。`.parts`、`.sensitive` 也按各自独立站点构建,不使用 `.full` 的资源。每个形式各自独立建站与部署;任何形式都不链接或引用另一形式,`.whole` 也不得被其他形式链接或反向链接。
- 启用事件时间线时,源为 `sites/<name>/more/event-timeline/index.md`,数据为 `public/more/event-timeline/events.json`;构建后位于 `more/event-timeline/events.json`。页面不得把聊天原文写入 Vue 模板;`.pure` 必须从过滤敏感事件后的独立源构建。详见 [event_timeline.md](event_timeline.md) 第 11 节。
- 三个纯文本可选玩法的 VitePress 源按同一映射生成 `more/person-cards/index.md`、`more/chat-poster/index.md`、`more/maxims/index.md`(maxims 数据放 `public/more/maxims/maxims.json`);应使用 Markdown 表格或固定组件,不得把动态文本作为 Vue 模板;`.pure` 必须从过滤后的独立源构建。

### 3.4 构建与发布

| 步骤 | 命令或动作 | 结果 |
|:---:|:---:|:---:|
| 安装 | `npm install --save-dev --save-exact vitepress@1.6.4` | 依赖写入 `.output/vitepress/node_modules/`,仅用户授权后执行 |
| 构建 | `npx vitepress build sites/full` | `.output/vitepress/dist/full/` |
| 构建纯净版 | `npx vitepress build sites/pure` | `.output/vitepress/dist/pure/` |
| 本地预览 | `npx vitepress preview sites/full` | 官方默认 `http://localhost:4173`;仅用于 HTTP 验证 |
| 发布 | 用 `dist/<name>/` 完整替换 `.output/html/<形式>/` | 交付入口 `.output/html/<形式>/index.html`;`.whole` 为 `chat.html` |

- `dist` 是构建产物,`html/<形式>` 是交付副本;两者文件集合与大小应一致。不要只复制部分文件,也不要保留上一次构建的旧文件。
- `vitepress build` 只在本地执行,不应联网;安装阶段联网。若构建失败,不要发布半成品。
- 发布前只做相对路径后处理并同步写入 `dist` 与 `html/<形式>`;发布后不要手工修改 HTML、JS、CSS,下次构建可能覆盖。
- 构建结果必须体现自定义主题;若发布产物仍是 VitePress 默认主题的文档式外观,说明自定义主题没有生效,不得发布或验收。

### 3.5 相对路径硬门槛与 base 策略

**硬门槛:**

- 所有交付 HTML 中的本地 `href` / `src` 与页面跳转必须以相对路径表示,`dist/` 与发布副本都要检查。`#` 锚点不属于本地资源引用;不得有任何外部链接(含 http(s) 与 `mailto:` 等)。
- 根绝对路径是失败状态,不存在例外。若构建产物出现 `/assets/...`、`/foo.html`、`/resources/...` 等以 `/` 开头的本地引用,不得交付,必须改构建配置、重建或后处理全部引用。
- 验收必须确认: 所有引用不以 `/` 开头,所有本地目标在形式目录内解析存在,同一构建部署到任意子路径后的资源与分页链接可解析。

**VitePress 2.x alpha 优先路线:**

- 只有提问卡返回明确肯定选项并据此记录 `vitepress.alpha_accepted: true` 后,才可使用 `vitepress@2.0.0-alpha.21` 或经确认的更新 alpha,并要求 Node.js 22 或更高。自由反问、未选任何选项或助手自行推断不算接受。
- 使用 `base: './'` 生成相对路径;每个页面按自身位置引用资源与页面,同一构建可放在任意子路径下而无需重建。
- 相对构建保持 `cleanUrls: false`(默认),链接以 `.html` 结尾;`head` 中不要写 `/favicon.ico` 一类根绝对路径;Markdown 中的原始 `<a>` 不会被改写,应使用 Markdown 链接;`createContentLoader` 生成的链接需后处理为相对路径;`404.html` 只保证根深度,不保证其内容符合页面壳: 若发布 404,须提供与其它页相同的实际 `lang`、唯一 h1、页面壳与回入口路径,不得直接发布框架默认空壳;不能做到时不发布该页并说明。

**稳定 1.x 的限制与补救:**

- 1.x 的 `base` 默认 `/`,历史用法是部署到子路径时写 `/<子路径>/`,产物中的资源与页面链接会带该前缀。该方式要求实际部署路径与 `base` 一致,且产物根绝对引用不满足本契约,不得作为最终交付。
- 不要把 1.x 的 `base` 写成 `./`;该写法在 1.x 不受支持。若未接受 alpha 但已选 VitePress,只能保留 1.x 构建作为中间产物,随后取消资源文件名哈希或后处理全部引用,把根绝对链接改成相对链接并重建验收。
- 若工具无法稳定输出相对路径,不得交付该 VitePress 产物;经用户确认改用 `static` 或只交付 `md/`。

**通用:**

- 所有源码内链接与媒体引用使用可解析为相对路径的形式;不得写 `file://`、`javascript:`、`data:` 或硬编码域名。
- 发布副本自包含;任何形式之间不得互链、互引或共享资源,也不得引用 `.output` 其它文件。

### 3.6 部署要求

- 合格交付物是预渲染静态 HTML,可部署到 nginx 或任意静态 HTTP(S) 服务器的根路径或任意子路径。
- 把 `.output/html/<形式>/` 原样部署到 `/chat-analysis/reports/full/` 这类子路径后,页面、CSS、JS、字体、媒体与分页链接都必须可用;不要依赖 `base` 与部署路径一致,也不要为不同子路径重复构建。部署到域名根同样允许,但不是唯一方式。
- 不要启用 `cleanUrls`,除非托管平台能无重定向地把 `/foo` 映射到 `/foo.html`;本契约默认关闭以保持相对链接可移植。
- 部署对象是单个 `.output/html/<形式>/`,不是 `.output/vitepress/`、不是整个 `.output/`,也不是 `node_modules/`。每个形式目录各自一个部署单元。
- 对外分享仍优先 `.pure/`;它只移除敏感块,不等于已匿名化。`.full/`、`.whole/` 的敏感内容可能存在于 HTML、JS、搜索索引与预取数据中,`<details>` 不是保密机制。每个形式目录各自是独立站点根;把多个形式放到同一服务器时仍不得互链。
- 可离线阅读是两条路线的共同验收项: 通过 `file://` 打开预渲染 HTML 时,正文、样式、媒体与相对导航可用;`static` 的主题切换与打印展开也在 `file://` 下可用。
- 已知限制: VitePress 2.x alpha 以 `base: './'` 构建的产物经 `file://` 打开时浏览器不加载模块脚本,搜索、主题切换等 Vue 交互不水合;需要这些交互时用 HTTP(S) 静态托管验证。若任务要求 `file://` 下完整交互,选择 `vitepress` 就必须由自定义主题/组件提供真实可用的离线实现并经验证;做不到时告知用户并重新选择路线或经确认调整约束,不得把无交互产物记为合格交付。

### 3.7 设计系统全部由自定义主题实现

`vitepress` 路线与 `static` 验收同一套 [frontend_spec.md](frontend_spec.md): 五主题(Apple/Nord/Dracula/Gruvbox/Solarized)各含浅色与暗色、四布局(Standard/Wide/Magazine/Compact)、页面外壳、面包屑、TOC、排行榜、统计大数带、证据边注、危险与敏感区块、折叠块、表格与媒体嵌入、事件时间线、三个纯文本玩法、打印、响应式与可访问性基线。VitePress 默认主题只是构建骨架;必须由自定义 Vue 主题/组件或等价扩展实现上述全部内容,不存在较低的 VitePress 视觉标准。

- **全页同一自定义主题:** 同一个主题入口、Layout、组件、CSS 与配置必须作用于该形式的所有页面(首页、分类、每篇报告、`more/` 每个玩法、敏感大赏、长页),不能只在首页包一层主题或只给个别页加组件;禁止对某页另写配色或第二套主题。每个页面必须在首绘前设置同一主题状态,构建后的同一套资源解析后内容哈希一致。
- **标题与导航:** 自定义 Layout 是页面壳,不是第二份文章标题;当 Markdown 正文提供 `#` 标题时,Layout 不得再渲染 `<h1>{{ frontmatter.title }}</h1>` 或等价 h1。`<title>`、frontmatter title、`h1`、面包屑当前项与目录根目标须来自同一页面注册表;每页最终 DOM 恰有一个可见 h1(含 404)。面包屑按注册表列出真实祖先;首页链接、标签与目标映射、全图正反向可达按 [information_architecture.md](information_architecture.md) 的断言验收。
- **主题:** 在自定义主题中实现 2.3 的全套色板与 2.4 的切换语义。可以沿用 2.1 的 CSS 变量体系,也可以映射到自定义变量,但最终颜色、对比度与状态必须与所选主题一致;只调 `--vp-c-brand-1` 等品牌色、只启用 VitePress 自带的浅色或暗色切换不算实现五主题。主题偏好持久化与首次绘制前设置采用自定义主题的实现,并满足 2.4 的无闪烁、`try/catch` 与无脚本降级。
- **布局:** Standard 880px、Wide 1200px 与右侧 TOC、Magazine 首页双栏、Compact 只缩间距,全部由自定义 Layout、组件与 CSS 实现;不得以默认主题的文档式布局代替 Wide、Magazine、Compact 或用户选定的布局。用户选择的布局与主题必须在构建产物中真实生效。
- **导航与组件:** `themeConfig.nav`、`themeConfig.sidebar` 可使用,但报告型导航与组件(面包屑、页内 TOC、排行榜、统计摘要、证据边注、`more/` 入口等)必须由自定义组件或等价 HTML 结构实现,并保持 4.x 的语义、结构与交互。默认主题不带这些组件不构成豁免。
- **搜索:** 本地搜索不是两条路线的共同必选项。若 VitePress 路线启用,只能使用 `themeConfig.search.provider = 'local'` 等浏览器内索引方案,并验证其与自定义主题兼容;索引包含页面内容,`.full/` 的敏感内容也会进入索引,必须排除敏感页面或按与 `.full/` 同等敏感级别处理。Algolia 或社区搜索插件会把内容或查询发到外部服务,未经用户明确知情同意不得启用。两条路线的页面都不得引入外部字体、CDN 或第三方脚本。
- **交互与离线:** 见 3.6 的 `file://` 水合限制;需要这些交互时在 HTTP(S) 静态托管验证。若用户要求 `file://` 下完整交互,自定义主题必须提供真实可用且经验证的离线实现,否则按第 4 节处理,不得降格验收。
- **事件时间线:** 与 `static` 一样实现 `more/event-timeline/index.html` 与自包含 `events.json`;页面用 Markdown 表格、列表或自定义 Vue 组件实现双轴与提示,不得把聊天原文写入模板,`events.json` 放 `public/more/event-timeline/` 并随构建发布到页面同目录。`.pure` 从过滤敏感事件后的独立源与数据构建。
- **纯文本玩法:** 人物名片、聊天数据海报、名言提取按 4.9 与 [text_plays.md](text_plays.md) 实现同样结构与声明;VitePress 以 Markdown 表格或固定 Vue 组件渲染,不新增交互控件,名言数据放 `public/more/maxims/maxims.json`。
- **打印:** 自定义主题必须实现 10 节的全部 `@media print` 行为,包括隐藏主题按钮、TOC 与面包屑,白底深墨、暗色主题打印覆盖、关闭的 `<details>` 在打印前展开并在打印后恢复;Vue 主题用组件生命周期或打印事件实现,不得以“默认主题没有”为豁免。
- **安全:** VitePress 将 Markdown 编译为 Vue 单文件组件: 原始 HTML 与 `{{ }}` 插值会被当作模板或代码处理。不得把聊天原文、昵称、标题或文件名直接插入模板源;必须先做 HTML/Vue 转义,或通过固定组件以文本插值渲染。禁止 `v-html`;禁止把不可信文本拼成 `<script setup>`、指令或组件名。`events.json` 等数据文件只能作为数据读取,读取后再以文本插值渲染。详见 [security.md](security.md)。

### 3.8 与现有形式目录的映射

| 项目 | 零依赖手写静态包 | VitePress 自定义主题构建 |
|:---:|:---:|:---:|
| 交付根 | `.output/html/<形式>/` | 同为 `.output/html/<形式>/` |
| 页面生成 | 运行时渲染脚本直接写入 | 源 `.output/vitepress/sites/<name>/` 构建到 `dist/<name>/` 后发布 |
| 页面与索引命名 | `index.html`、分类子目录 | 相同入口;页面由文件路由生成 |
| 样式脚本 | `.assets/style.css`、`.assets/theme.js` | `.vitepress/theme/` 的自定义 Vue 主题、组件与 CSS 构建为 `assets/` 下可带哈希的资源,引用必须相对 |
| 媒体 | `resources/` | `public/resources/` → `dist/<name>/resources/` → 发布后的 `resources/` |
| `.pure` 派生 | 从 `.full` 移除敏感块 | 从净化后的独立源单独构建 |
| 形式间引用 | 全部禁止;任何形式互不链接或互引 | 同左;每个形式独立部署 |
| 事件时间线(可选) | 渲染到 `html/<形式>/more/event-timeline/index.html`,events.json 放同目录 | 源 `sites/<name>/more/event-timeline/index.md`,数据 `public/more/event-timeline/events.json` |
| 人物名片 / 聊天数据海报 / 名言提取(可选) | 纯文本、非交互静态页面,分别位于 `more/person-cards/`、`more/chat-poster/`、`more/maxims/` | 源 `sites/<name>/more/<name>/index.md`;名言数据 `public/more/maxims/maxims.json` |

结论: 两条路线都交付同一套报告型静态网站并通过同一套验收;VitePress 路线 **替代手写渲染实现,保留形式目录路径与入口语义**,不是 `.full/` 之外的第二种交付位置,也不是较低质量等级。`.output/html/.full/index.html` 仍是常用入口。

### 3.9 输出清单示例

```json
{
  "schema_version": 1,
  "skill": "chat-analysis",
  "output_mode": "html",
  "html_route": "vitepress",
  "design": {
    "requested": {"layout": "Magazine", "theme": "Apple"},
    "effective": {"layout": "Magazine", "theme": "Apple"},
    "custom_theme": true
  },
  "md_layout": "grouped",
  "md_protected": false,
  "forms": [".full", ".pure"],
  "entry": "html/.full/index.html",
  "vitepress": {
    "version": "2.0.0-alpha.21",
    "base": "./",
    "relocatable": true,
    "clean_urls": false,
    "install_authorized": true,
    "alpha_accepted": true,
    "sites": [
      {"form": ".full", "source": "vitepress/sites/full", "dist": "vitepress/dist/full", "published": "html/.full", "entry": "index.html"},
      {"form": ".pure", "source": "vitepress/sites/pure", "dist": "vitepress/dist/pure", "published": "html/.pure", "entry": "index.html"}
    ]
  },
  "fallback": null,
  "validation": "validation.json"
}
```

- `sites[].source`、`dist`、`published` 都是相对 `.output/` 的路径,不得包含绝对路径或 `..`。
- `design.requested` 与 `design.effective` 都含 `layout` 与 `theme`。`requested` 记录用户最终明确选定的布局与主题,不得把默认建议写成请求;`html` / `all` 任务中两者都必须为非空值。`effective` 必须等于 `requested`,两条路线都必须真实实现该选择;若用户明确同意变更选定值,先把 `requested` 更新为变更后的当前值再验收;不得预设 VitePress 的 `effective` 为默认主题值,也不得只在 `requested` 中保留 Magazine、Apple 等请求而不实现。`md` 模式不涉及 HTML 设计,不要求提供该对象。
- `design.custom_theme` 为可选布尔值,用于声明 VitePress 自定义主题。选择 `vitepress` 并交付本规范要求的自定义主题时必须为 `true`,且须有 `.vitepress/theme/` 下的真实主题源码与浏览器验收证据;仅启用默认主题、只改品牌色不得写 `true`,也不得交付。`static` 手写实现可省略该字段。
- `design.differences` 为可选字符串数组,只用于记录用户明确同意变更后与原请求的历史差异,不是未实现设计的豁免。`requested` 始终记录用户最终明确同意的当前设计,`effective` 必须等于 `requested`;不一致或仅部分实现即不得交付,应修复、经用户明确同意更新 `requested` 为变更后当前值并重新验收,或换路线。不得以 `differences` 作为默认主题降格、缺少主题/布局或未实现组件的挡箭牌;变更须在 `README.ai.md` 与交付说明披露。
- 兼容旧清单时,顶层 `layout`/`theme` 只按 `requested` 回退读取,不代表已实现,不得继续用作完成声明;新清单统一写 `design`。
- `vitepress.alpha_accepted` 只有在提问卡返回明确肯定选项且实际使用 alpha 时才为 `true`;自由反问、未选任何选项或仅助手推断必须为 `false`,未确认不得安装 alpha。
- 使用 2.x alpha 时记录实际版本,并把 `base` 设为 `./`、`relocatable` 设为 `true`、`clean_urls` 设为 `false`。使用 1.x 后处理时记录 `base` 为 `/`,`relocatable` 必须为 `false`,且只有满足相对路径硬门槛才可交付。
- 构建期混淆指 VitePress 默认 `assets/` 文件名哈希;哈希本身不违反本契约,问题在于引用是否为根绝对。若哈希文件名可保留,只改写引用为相对路径;若工具无法稳定输出相对路径,则取消哈希或对全部引用做可重复后处理,并在 `dist` 与发布副本同步验证。
- 发生回退时,`html_route` 记录实际生效的 `static`,`fallback` 记录 `from`、`to`、`reason`;回退必须经用户确认。

### 3.10 校验范围

- 按 `.output/output_manifest.json` 自行编写校验: 识别 `html_route`、选中的形式目录、`design.requested` / `design.effective` 与 `design.differences`、`vitepress.alpha_accepted`、VitePress 的 `base` 与 `vitepress.sites` 映射;`design.effective` 必须等于 `design.requested`;用户明确同意变更后 `requested` 须更新为变更后的当前值,VitePress 必须存在真实自定义主题实现。
- 展示与全页一致性: 两条路线都按 [presentation_guide.md](presentation_guide.md) 第 4.2 节、[validation_examples.md](validation_examples.md) 第 9 节与 [frontend_spec.md](frontend_spec.md) 第 12 节验收,遍历每个形式的全部页面而非只查首页: 可见文本不含内部 ID、派生 ID、毫秒或秒级时区时间、pipeline 键与裸统计符号;逐条聊天使用 `.time-group`,每个 `<time>` 有含时区 `datetime`,组按 `report_timezone` 本地日期;逐页解析全部本地 `href`/`src` 均存在(0 悬空),每页解析到同一份 CSS 与主题脚本(内容哈希相同);同一浏览器 context、同源 HTTP 下逐页核对浅色/暗色的计算背景色与文字色一致,切换后导航与 reload 保持;标题与表头不含目录名,Markdown 已渲染为真实 `<table>`。
- 手写静态路线继续检查形式目录、相对链接、危险协议、越界路径与缺失目标。
- VitePress 路线检查选中形式的入口、`dist` 与发布副本的文件集合及大小一致;核查 `.vitepress/theme/` 中的自定义 Layout、组件与样式确实生效,产物实现用户选定的主题、布局、报告组件、证据边注、排行榜与玩法,并与 `static` 按同一份 [frontend_spec.md](frontend_spec.md) 第 12 节验收;仍是默认主题外观或缺少所列内容即判失败。逐页 DOM 另核对每个可导航页恰有一个可见 h1(Layout 没有第二个)、标题注册表一致、面包屑祖先正确、`首页`解析到形式入口、全站正反向可达、标签与目标一致、层级预算及用户确认记录;详见 [information_architecture.md](information_architecture.md) 与 [validation_examples.md](validation_examples.md) 第 11 节。
- 两种路线都要扫描全部 HTML 的 `href` / `src`、`poster`、`srcset`、`<link>`、`<script>`、`<img>`、`<audio>`、`<video>`、`<iframe>` 与 CSS `url()` / `@import`: 每个本地引用不得以 `/` 开头,不得越出形式根,且目标在形式目录内解析存在;不得有任何外部链接(含 http(s) 与 `mailto:` 等),外部链接不得作为数据来源。用静态路径检查或无头浏览器把单个形式目录挂到不同子路径,确认 CSS、JS、字体、媒体与分页链接全部可解析;并对每个交付体系 grep 内部产物名与 `../` 越界。发现根绝对引用或悬空引用即判失败,不得交付。
- 自动校验不能证明浏览器水合、交互、可访问性、搜索索引内容或 Vue 模板注入安全;这些仍需按 [security.md](security.md) 做源码审查与浏览器检查。`<details>` 与 JS 包中的敏感内容不在静态检查的保密范围内。

---

## 4. 失败与回退

- 以下任一情况都不得静默切换路线: Node 缺失或版本不足、用户拒绝安装依赖、安装失败、构建失败、产物含根绝对链接、构建产物缺失或发布失败;选择 `vitepress` 但无法用自定义主题实现 [frontend_spec.md](frontend_spec.md) 同等设计系统、无法输出合格相对路径,或无法满足所承诺的离线阅读/交互验收,也属于当前路线不能交付,不得以默认主题或缺失组件降格。
- 立即停止 VitePress 构建,向用户说明失败阶段、错误摘要与影响;不要发布半成品,不要把失败的 `dist` 复制到 `html/`。已存在的旧形式目录应保留原状或明确标记为无效,不得冒充新产物。
- 给出预设选项: 用户修复 Node/网络后重试;或经用户确认切换手写静态路线;或经用户确认调整交付约束;或只交付 `md/`。
- 经确认切换后,重新按零依赖手写静态包路线生成 HTML,并确保没有残留的 VitePress 文件混入形式目录。不得因推荐而自动回退,也不得把未确认的 alpha 作为回退尝试。
- 在 `.output/output_manifest.json` 记录实际生效的 `html_route` 与 `fallback`(例如 `{"from":"vitepress","to":"static","reason":"node_missing"}`),并在 `README.ai.md` 与交付说明中写明回退原因。
- 不自动重试网络下载,不自动安装 Node 或 npm 包,不自动清理用户已有依赖。

---

## 5. 官方来源

访问日期: 2026-12-17。

- [VitePress: What is VitePress?](https://vitepress.dev/guide/what-is-vitepress) — 静态站点生成器、预渲染与 SPA 水合模型。
- [VitePress: Getting Started](https://vitepress.dev/guide/getting-started) — 当前文档(Node.js 22+)、`.vitepress/config`、源文件、默认 `dist` 与 CLI 脚本。
- [VitePress v1: Getting Started](https://vuejs.github.io/vitepress/v1/guide/getting-started.html) — 1.6.4 文档的 Node.js 18+ 要求与默认输出。
- [VitePress: Command Line Interface](https://vitepress.dev/reference/cli) — `vitepress build [root]`、`--outDir`、`preview`。
- [VitePress: Site Config](https://vitepress.dev/reference/site-config) — `base`、`outDir`、`cacheDir`、`cleanUrls`、`appearance`、`head`。
- [VitePress: Routing](https://vitepress.dev/guide/routing) — 文件路由与 clean URLs 的服务器要求。
- [VitePress: Asset Handling](https://vitepress.dev/guide/asset-handling) — `public` 目录、资源哈希与 `base`。
- [VitePress: Deploy Your Site](https://vitepress.dev/guide/deploy) — 子路径 `base`、可迁移相对构建 `base: './'`、`file://` 无模块水合的限制、预览与静态部署。
- [VitePress: Custom Theme](https://vitepress.dev/guide/custom-theme) — 自定义主题入口、Layout 与组件。
- [VitePress: Extending the Default Theme](https://vitepress.dev/guide/extending-default-theme) — 扩展默认主题;仍须补齐本规范的全部设计系统与报告组件。
- [VitePress: Using Vue in Markdown](https://vitepress.dev/guide/using-vue) — Markdown 编译为 Vue 组件、插值与原始 HTML。
- [VitePress: Markdown Extensions](https://vitepress.dev/guide/markdown) — `::: details` 等自定义容器。
- [VitePress: Search](https://vitepress.dev/reference/default-theme-search) — 默认主题的本地 MiniSearch、Algolia 与内容索引。
- [npm registry: vitepress latest](https://registry.npmjs.org/vitepress/latest) 与 [dist-tags](https://registry.npmjs.org/-/package/vitepress/dist-tags) — `latest` 为 1.6.4,`next` 为 2.0.0-alpha.21。
