# HTML 输出实现路线

> 本文定义 `html` / `all` 模式下两种可选的 HTML 实现路线: 零依赖手写静态包(`static`)与 VitePress 文档站构建(`vitepress`)。路线必须由用户明确选择,不存在默认路线。产物 HTML 内所有本地 `href` / `src` 与页面跳转必须使用相对路径,这是交付硬门槛。目录与文件契约见 [output_structure.md](output_structure.md),设计系统见 [frontend_spec.md](frontend_spec.md),安全边界见 [security.md](security.md)。

---

## 1. 路线选择

Phase 0.3 在输出模式为 `html` 或 `all` 时询问 **HTML 输出实现路线**。用户必须在 `static` 与 `vitepress` 中明确选择一条;不存在默认路线,默认建议不是用户决定。配置卡超时、遗漏路线字段、用户只回答其他配置或未选中任何路线时,路线保持待定,并在 Phase 1.6 或进入 Phase 3 生成 HTML 前重新询问;得到明确选择前不得生成 HTML,也不得安装任一路线的依赖。`md` 模式不询问、不生成 HTML。

### 1.1 先采集交付约束,再给条件化推荐

推荐路线前先询问并记录以下约束:

- 是否必须用 `file://` 双击直开,以及是否接受 HTTP(S) 静态托管。
- 是否必须报告专用视觉,包括与 [frontend_spec.md](frontend_spec.md) 一致的五套主题、四套布局、报告组件、证据边注与离线完整交互。
- 是否接受 VitePress 默认文档站外观,即默认主题的文档式导航、侧栏、搜索与默认外观。
- 是否接受 alpha 版本。只有提问卡返回明确的肯定选项才可记为接受;自由反问、未选任何选项或仅表达别的偏好不算接受。

推荐口径如下,但推荐不是默认值,必须由用户确认:

- 用户要求报告专用视觉、完整 Apple/五主题设计、Magazine/Wide/Compact 手写布局或离线完整交互时,明确推荐 `static`。
- 用户接受默认文档站且可通过 HTTP(S) 托管时,可推荐稳定的 `vitepress` 1.x。
- 用户必须 `file://` 且接受默认文档站与 alpha 时,先说明 `vitepress` 2.x alpha 的无水合限制,再由用户决定;必须 `file://`、不接受 alpha 或需要完整交互时,推荐 `static`。
- 用户不接受默认文档站或要求报告专用视觉时,不得把 VitePress 的布局/主题当作可选交付物;应推荐 `static`。

### 1.2 路线对比

| 取值 | 名称 | 能力与适用条件(均须用户明确选择) | 运行时外部依赖 |
|:---:|:---:|:---:|:---:|
| `static` | 零依赖手写静态包 | 手写 HTML + CSS + JS;支持 `file://` 直开、离线完整交互、报告专用视觉、五套主题与四套布局、全部形式目录 | 无 |
| `vitepress` | VitePress 文档站构建 | 默认主题的文档式导航、侧栏、本地搜索与默认外观;需要 Node.js 构建与 HTTP(S) 托管;`file://` 仅 alpha 可提供有限静态浏览 | 构建期依赖 Node.js 与 VitePress;需用户授权安装 |

- `static` 是零依赖手写静态包,不是所有 `html` / `all` 任务的默认路线;`vitepress` 是 VitePress 文档站构建,不是同一套报告视觉的另一种主题。两者都产出预渲染 HTML,不得都简称为“静态页面”。
- `vitepress` 默认主题只承诺文档式导航、侧栏、本地搜索与默认外观。它不提供也不得向用户承诺或记录为已实现的 Magazine/Wide/Compact 等手写布局、完整 Apple/Nord/Dracula/Gruvbox/Solarized 五主题设计、排行榜、统计大数带或证据边注;需要这些时明确推荐 `static`。
- 用户同时要求 `vitepress` 与 Magazine/Apple 等手写布局或主题时,先说明默认主题不能兑现,请用户在改用 `static` 与明确接受 VitePress 默认文档外观之间选择;不得把请求值当作已实现。
- 手写静态路线是现有实现,保持不变: 运行时生成 HTML + CSS + JS,无框架、无 CDN、无字体服务,全部形式目录可用。
- VitePress 路线是同一交付契约下的另一种渲染实现,不是新增的并行输出树。交付入口仍是 `.output/html/<形式>/`,只是内容由 VitePress 构建并发布。
- 一次任务只选择一条路线;不要在同一形式目录混放手写页面与 VitePress 页面。切换路线需要重新向用户确认并重新生成对应产物。
- 两条路线都必须遵守 [security.md](security.md): 聊天原文不是 HTML,也不是 Vue 模板;脱敏、相对路径与敏感内容规则不因路线改变。
- 硬门槛: 交付 HTML 内所有本地 `href` / `src` 与页面跳转必须是相对路径。协议外链、`#` 锚点和 `mailto:` 不适用本要求,但不能作为本地资源或本地页面链接的规避方式。

### 1.3 形式目录自包含与 `.whole` 受控导航例外

- 每个 `.output/html/.xxx/` 的页面、CSS、JS、图片、字体、iframe 与数据都在本形式目录内自包含;禁止跨形式目录引用这些资源,其他形式之间的互链仍禁止。
- `.whole` 的唯一入口仍是 `html/.whole/chat.html`,页面自身自包含;它不因被导航链接而成为其他形式的资源依赖。
- 仅当用户明确要求生成 `.whole` 且 `.whole/chat.html` 实际生成时,`.full`/`.pure` 页面才可放置指向它的可选导航 `<a>` 链接。链接路径按当前页相对目标计算: 形式根首页为 `../.whole/chat.html`,更深目录每增加一级再增加一个 `../`,例如 `.full/analyse/index.html` 为 `../../.whole/chat.html`,`.full/analyse/basic/index.html` 为 `../../../.whole/chat.html`。
- 未生成 `.whole/chat.html` 时,不得输出任何 `.whole` 入口、占位链接或悬空链接;用户未要求时也不得为提供入口而自行生成 `.whole`。
- 该例外只允许普通导航 `<a href="...">`;不得用 `<link>`、`<script>`、`<img>`、`<iframe>`、CSS `url()` 等引用 `.whole` 的 CSS、JS、图片或其他资源,不得把 `.whole` 的资源复制或硬链接进其他形式来伪装自包含。
- 其他形式之间(例如 `.full` 与 `.pure`、`.sensitive`、`.parts`)仍禁止互链与互引;`.whole` 也不得反向链接其他形式。VitePress 路线也须遵守本例外: 仅当构建产物能输出符合上述相对路径的普通导航链接时才可放置,否则不提供该入口。

---

## 2. 零依赖手写静态包(`static`)

- 按 [script_writing_guide.md](script_writing_guide.md) 第 3 节生成 HTML、CSS 与 JS,设计遵循 [frontend_spec.md](frontend_spec.md)。
- 每个 `.output/html/.xxx/` 自包含 `.assets/`、`resources/` 与页面,可直接从 `file://` 打开,也可上传到任意静态服务器;形式间仅允许 1.3 的 `.whole` 可选导航链接。
- 支持 `.full`、`.pure`、`.whole`、`.sensitive`、`.parts` 全部形式目录,派生关系见 [sensitive_content.md](sensitive_content.md)。
- 不引入构建工具或第三方运行时库;这是需要报告专用视觉、离线完整交互或 Node 不可用时的优先推荐路线。推荐不是已选路线,回退与切换均须用户确认。
- 启用事件时间线时,在选中形式目录生成 `more/event-timeline/index.html` 与同目录 `events.json`;`.pure` 的页面与数据副本都必须从过滤敏感事件后的数据重新生成。
- 启用人物名片、聊天数据海报或名言提取时,在选中形式目录生成 `more/person-cards/index.html`、`more/chat-poster/index.html`、`more/maxims/index.html`(及同目录 `maxims.json` 副本);三者均为纯文本、非交互的静态页面,规则见 [text_plays.md](text_plays.md)。

---

## 3. VitePress 路线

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
2. 经用户确认切换为零依赖手写静态包(`static`,无需 Node;需要报告专用视觉或离线完整交互时优先推荐)。
3. 不生成 HTML,只交付 `md/`。

安装 VitePress 依赖前必须单独取得用户确认;若拟安装 alpha,还须先满足 3.1 的明确肯定选项,未确认不得安装 alpha。告知用户: 将执行 npm 安装,写入 `.output/vitepress/node_modules/`(以及锁文件),需要网络,安装脚本可能执行第三方代码。未获确认时不得安装。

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
│   │   │   │   └── theme/
│   │   │   │       ├── index.ts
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
│       │   ├── assets/               ← JS/CSS/字体等,可带哈希但引用必须相对
│       │   └── resources/
│       └── pure/
└── html/
    ├── .full/                        ← 发布副本,与 dist/full 内容一致
    └── .pure/
```

- `sites/<name>` 使用不带点的名称;`<name>` 与形式目录一一对应: `full` → `.full`,`pure` → `.pure`,`whole` → `.whole`,`sensitive` → `.sensitive`,`parts` → `.parts`。
- VitePress 使用文件路由: `index.md` → `index.html`,`analyse/index.md` → `analyse/index.html`,`analyse/foo.md` → `analyse/foo.html`。
- 首页与分类索引页由 Agent 生成 `index.md`;普通报告页的相对路径与 `md/` 保持一致。
- 媒体只复制报告实际引用的文件到 `sites/<name>/public/resources/`,使用安全数字名;VitePress 会原样复制到 `dist/<name>/resources/`。Markdown 中使用可解析为相对路径的媒体引用,不得在产物中留下根绝对 `/resources/<安全名>`。
- 每个被选中的形式目录独立建站、独立构建。`.pure` 必须从移除敏感块后的独立源构建,不能从 `.full` 的 HTML 或 JS 产物上删除节点得到。
- `.whole` 的入口仍为 `html/.whole/chat.html`;对应源为 `sites/whole/chat.md`。`.parts`、`.sensitive` 也按各自独立站点构建,不使用 `.full` 的资源。其他形式指向 `.whole` 的可选导航仅按 1.3 例外执行,不得引入跨形式资源。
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

### 3.5 相对路径硬门槛与 base 策略

**硬门槛:**

- 所有交付 HTML 中的本地 `href` / `src` 与页面跳转必须以相对路径表示,`dist/` 与发布副本都要检查。协议外链、`#` 锚点、`mailto:` 等不适用本要求。
- 根绝对路径是失败状态,不是受控例外。若构建产物出现 `/assets/...`、`/foo.html`、`/resources/...` 等以 `/` 开头的本地引用,不得交付,必须改构建配置、重建或后处理全部引用。
- 验收必须确认: 所有引用不以 `/` 开头,所有本地目标在形式目录内解析存在,同一构建部署到任意子路径后的资源与分页链接可解析。

**VitePress 2.x alpha 优先路线:**

- 只有提问卡返回明确肯定选项并据此记录 `vitepress.alpha_accepted: true` 后,才可使用 `vitepress@2.0.0-alpha.21` 或经确认的更新 alpha,并要求 Node.js 22 或更高。自由反问、未选任何选项或助手自行推断不算接受。
- 使用 `base: './'` 生成相对路径;每个页面按自身位置引用资源与页面,同一构建可放在任意子路径下而无需重建。
- 相对构建保持 `cleanUrls: false`(默认),链接以 `.html` 结尾;`head` 中不要写 `/favicon.ico` 一类根绝对路径;Markdown 中的原始 `<a>` 不会被改写,应使用 Markdown 链接;`createContentLoader` 生成的链接需后处理为相对路径;`404.html` 只保证根深度。

**稳定 1.x 的限制与补救:**

- 1.x 的 `base` 默认 `/`,历史用法是部署到子路径时写 `/<子路径>/`,产物中的资源与页面链接会带该前缀。该方式要求实际部署路径与 `base` 一致,且产物根绝对引用不满足本契约,不得作为最终交付。
- 不要把 1.x 的 `base` 写成 `./`;该写法在 1.x 不受支持。若未接受 alpha 但已选 VitePress,只能保留 1.x 构建作为中间产物,随后取消资源文件名哈希或后处理全部引用,把根绝对链接改成相对链接并重建验收。
- 若工具无法稳定输出相对路径,不得交付该 VitePress 产物;经用户确认改用 `static` 或只交付 `md/`。

**通用:**

- 所有源码内链接与媒体引用使用可解析为相对路径的形式;不得写 `file://`、`javascript:`、`data:` 或硬编码域名。
- 发布副本自包含;除 1.3 的 `.whole` 可选导航链接外,不得跨形式目录引用资源或互链。

### 3.6 部署要求

- 合格交付物是预渲染静态 HTML,可部署到 nginx 或任意静态 HTTP(S) 服务器的根路径或任意子路径。
- 把 `.output/html/<形式>/` 原样部署到 `/chat-analysis/reports/full/` 这类子路径后,页面、CSS、JS、字体、媒体与分页链接都必须可用;不要依赖 `base` 与部署路径一致,也不要为不同子路径重复构建。部署到域名根同样允许,但不是唯一方式。
- 不要启用 `cleanUrls`,除非托管平台能无重定向地把 `/foo` 映射到 `/foo.html`;本契约默认关闭以保持相对链接可移植。
- 部署对象是 `.output/html/<形式>/`,不是 `.output/vitepress/`、不是整个 `.output/`,也不是 `node_modules/`。
- 对外分享仍优先 `.pure/`;它只移除敏感块,不等于已匿名化。`.full/`、`.whole/` 的敏感内容可能存在于 HTML、JS、搜索索引与预取数据中,`<details>` 不是保密机制。

### 3.7 导航、主题与搜索限制

- VitePress 路线的视觉承诺仅限默认主题的文档式导航(`themeConfig.nav`)、侧栏(`themeConfig.sidebar`)、本地搜索与默认外观,可从报告目录生成文档结构。它不提供,也不得向用户承诺或记录为已实现手写静态路线的报告专用视觉: Standard/Wide/Magazine/Compact 四布局、完整 Apple/Nord/Dracula/Gruvbox/Solarized 五主题、面包屑、排行榜、统计大数带与证据边注。需要这些时选择 `static`。
- 选择 `vitepress` 后,最低要求是: 设置 `lang: 'zh-CN'`、站点标题与描述、报告导航、侧栏与可用的默认主题外观。不得以 Magazine/Apple 等名义交付或验收默认主题;用户先前请求的主题/布局只能记录在 `design.requested`,`design.effective` 必须按 3.9 写默认文档外观,并在 `README.ai.md` 与交付说明中逐项披露差异。
- VitePress 自带浅色/暗色切换(`appearance: true`),使用 `.dark` 类与 `vitepress-theme-appearance` 存储键,不是手写路线的 `data-theme` / `theme` 键。可在 `.vitepress/theme/custom.css` 调整 `--vp-c-brand-1`、`--vp-c-brand-2` 等品牌色变量,但这只是默认主题的品牌色微调,不等同于 Apple/Nord 等五主题设计,也不能直接套用 `frontend_spec.md` 的 `--accent` 等变量。
- 本地搜索设置 `themeConfig.search.provider = 'local'`,使用浏览器内 MiniSearch 索引,不依赖外部搜索服务。索引包含页面内容,`.full/` 的敏感内容也会进入索引;可用 frontmatter `search: false` 或自定义 `_render` 排除页面。
- 在 2.x alpha 的 `base: './'` 且通过 `file://` 打开时没有水合,搜索不可用;主题切换等交互也不可用。需要交互时使用 HTTP(S) 预览,但相对路径仍要在 `file://` 下可解析。
- Algolia 或社区搜索插件会把内容或查询发到外部服务。未经用户明确知情同意,不得启用任何外部搜索、统计、字体或 CDN。默认不配置第三方服务。
- VitePress 将 Markdown 编译为 Vue 单文件组件: 原始 HTML 与 `{{ }}` 插值会被当作模板/代码处理。不得把聊天原文、昵称、标题或文件名直接插入模板源;必须先做 HTML/Vue 转义,或通过固定组件以文本插值渲染。禁止 `v-html`;禁止把不可信文本拼成 `<script setup>`、指令或组件名。

### 3.8 与现有形式目录的映射

| 项目 | 零依赖手写静态包 | VitePress 文档站构建 |
|:---:|:---:|:---:|
| 交付根 | `.output/html/<形式>/` | 同为 `.output/html/<形式>/` |
| 页面生成 | 运行时渲染脚本直接写入 | 源 `.output/vitepress/sites/<name>/` 构建到 `dist/<name>/` 后发布 |
| 页面与索引命名 | `index.html`、分类子目录 | 相同入口;页面由文件路由生成 |
| 样式脚本 | `.assets/style.css`、`.assets/theme.js` | `assets/` 下可带哈希的构建资源,引用必须相对 |
| 媒体 | `resources/` | `public/resources/` → `dist/<name>/resources/` → 发布后的 `resources/` |
| `.pure` 派生 | 从 `.full` 移除敏感块 | 从净化后的独立源单独构建 |
| 形式间引用 | 仅 1.3 的 `.whole` 可选导航 `<a>` 例外,其余禁止 | 同左;仅实际生成且能输出规定相对路径时可用 |
| 事件时间线(可选) | 渲染到 `html/<形式>/more/event-timeline/index.html`,events.json 放同目录 | 源 `sites/<name>/more/event-timeline/index.md`,数据 `public/more/event-timeline/events.json` |
| 人物名片 / 聊天数据海报 / 名言提取(可选) | 纯文本、非交互静态页面,分别位于 `more/person-cards/`、`more/chat-poster/`、`more/maxims/` | 源 `sites/<name>/more/<name>/index.md`;名言数据 `public/more/maxims/maxims.json` |

结论: VitePress 路线 **替代手写渲染实现,保留形式目录路径与入口语义**;它不是 `.full/` 之外的第二种交付位置。`.output/html/.full/index.html` 仍是常用入口。

### 3.9 输出清单示例

```json
{
  "schema_version": 1,
  "skill": "chat-analysis",
  "output_mode": "html",
  "html_route": "vitepress",
  "design": {
    "requested": {"layout": "Magazine", "theme": "Apple"},
    "effective": {"layout": "vitepress-default-docs", "theme": "vitepress-default"},
    "custom_theme": false,
    "differences": [
      "请求的 Magazine 布局未实现,实际为 VitePress 默认文档布局。",
      "请求的 Apple 主题未实现,实际为 VitePress 默认外观,仅可做品牌色微调。"
    ]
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
- `design.requested` 与 `design.effective` 都含 `layout` 与 `theme`。`requested` 只记录用户明确请求,未提出或该路线不适用时为 `null`,不得把默认建议写成请求;`effective` 必须始终为具体非空值。`static` 路线的 `effective` 可与 `requested` 相同;`vitepress` 路线无真正自定义主题时,`effective.layout` 固定写 `vitepress-default-docs`,`effective.theme` 固定写 `vitepress-default`,用户原选 Magazine/Apple 等只能留在 `requested`。
- 可选 `design.custom_theme` 为布尔值,仅在实际实现自定义主题并能以源码与浏览器证据证明时写 `true`;无证据不得写 `true`,也不得据此把未实现的手写布局或五主题写成 `effective`。
- 可选 `design.differences` 为字符串数组。`requested` 非 `null` 且与 `effective` 不同,或实现仅部分满足请求时必须非空并逐项描述差异;VitePress 默认文档站即使 `requested` 为 `null`,也须在 `README.ai.md` 披露默认外观与路线限制。禁止把 `requested` 的 Magazine/Apple 复制到 `effective` 或写成已实现。
- 兼容旧清单时,顶层 `layout`/`theme` 只按 `requested` 回退读取,不代表已实现,不得继续用作完成声明;新清单统一写 `design`。
- `vitepress.alpha_accepted` 只有在提问卡返回明确肯定选项且实际使用 alpha 时才为 `true`;自由反问、未选任何选项或仅助手推断必须为 `false`,未确认不得安装 alpha。
- 使用 2.x alpha 时记录实际版本,并把 `base` 设为 `./`、`relocatable` 设为 `true`、`clean_urls` 设为 `false`。使用 1.x 后处理时记录 `base` 为 `/`,`relocatable` 必须为 `false`,且只有满足相对路径硬门槛才可交付。
- 构建期混淆指 VitePress 默认 `assets/` 文件名哈希;哈希本身不违反本契约,问题在于引用是否为根绝对。若哈希文件名可保留,只改写引用为相对路径;若工具无法稳定输出相对路径,则取消哈希或对全部引用做可重复后处理,并在 `dist` 与发布副本同步验证。
- 发生回退时,`html_route` 记录实际生效的 `static`,`fallback` 记录 `from`、`to`、`reason`。

### 3.10 校验范围

- 按 `.output/output_manifest.json` 自行编写校验: 识别 `html_route`、选中的形式目录、`design.requested` / `design.effective` 与 `design.differences`、`vitepress.alpha_accepted`、VitePress 的 `base` 与 `vitepress.sites` 映射。
- 手写静态路线继续检查形式目录、相对链接、危险协议、越界路径与缺失目标。
- VitePress 路线检查生成器标记、选中形式的入口、`dist` 与发布副本的文件集合及大小一致;扫描全部 HTML 的 `href` / `src`,排除协议外链、`#` 锚点和 `mailto:` 后,任何本地引用不得以 `/` 开头,且所有本地目标在形式目录内解析存在。用静态路径检查或无头浏览器把形式目录挂到不同子路径,确认 CSS、JS、字体、媒体与分页链接全部可解析;发现根绝对引用即判失败,不得交付。
- 自动校验不能证明浏览器水合、交互、可访问性、搜索索引内容或 Vue 模板注入安全;这些仍需按 `security.md` 做源码审查与浏览器检查。`<details>` 与 JS 包中的敏感内容不在静态检查的保密范围内。

---

## 4. 失败与回退

- 以下任一情况都不得静默切换路线: Node 缺失或版本不足、用户拒绝安装依赖、安装失败、构建失败、产物含根绝对链接、构建产物缺失或发布失败。
- 立即停止 VitePress 构建,向用户说明失败阶段、错误摘要与影响;不要发布半成品,不要把失败的 `dist` 复制到 `html/`。已存在的旧形式目录应保留原状或明确标记为无效,不得冒充新产物。
- 给出预设选项: 用户修复 Node/网络后重试;或经用户确认切换手写静态路线;或只交付 `md/`。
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
- [VitePress: Search](https://vitepress.dev/reference/default-theme-search) — 本地 MiniSearch、Algolia 与内容索引。
- [VitePress: Extending the Default Theme](https://vitepress.dev/guide/extending-default-theme) — 主题 CSS 变量与自定义主题。
- [VitePress: Using Vue in Markdown](https://vitepress.dev/guide/using-vue) — Markdown 编译为 Vue 组件、插值与原始 HTML。
- [VitePress: Markdown Extensions](https://vitepress.dev/guide/markdown) — `::: details` 等自定义容器。
- [npm registry: vitepress latest](https://registry.npmjs.org/vitepress/latest) 与 [dist-tags](https://registry.npmjs.org/-/package/vitepress/dist-tags) — `latest` 为 1.6.4,`next` 为 2.0.0-alpha.21。
