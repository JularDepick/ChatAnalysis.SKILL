# HTML 输出实现路线

> 本文定义 `html` / `all` 模式下两种可选的 HTML 实现路线: 手写静态(默认)与 VitePress。目录与文件契约见 [output_structure.md](output_structure.md),设计系统见 [frontend_spec.md](frontend_spec.md),安全边界见 [security.md](security.md)。

---

## 1. 路线选择

Phase 0.3 在输出模式为 `html` 或 `all` 时询问 **HTML 输出实现路线**。未明确选择时取默认值 `static`。`md` 模式不询问、不生成 HTML。

| 取值 | 名称 | 默认 | 适用条件 | 运行时外部依赖 |
|:---:|:---:|:---:|:---:|:---:|
| `static` | 手写静态 | 是 | 需要 `file://` 直开、离线浏览、零外部依赖、完整 5 种主题与 4 种布局、全部形式目录 | 无 |
| `vitepress` | VitePress 静态站点 | 否 | 用户接受 Node.js 构建与 HTTP(S) 静态托管;需要文档式导航、侧栏、本地搜索或可维护的 Markdown 源 | 构建期依赖 Node.js 与 VitePress;需用户授权安装 |

- 手写静态路线是现有实现,保持不变: 运行时生成 HTML + CSS + JS,无框架、无 CDN、无字体服务,全部形式目录可用。
- VitePress 路线是同一交付契约下的另一种渲染实现,不是新增的并行输出树。交付入口仍是 `.output/html/<形式>/`,只是内容由 VitePress 构建并发布。
- 一次任务只选择一条路线;不要在同一形式目录混放手写页面与 VitePress 页面。切换路线需要重新向用户确认并重新生成对应产物。
- 两条路线都必须遵守 [security.md](security.md): 聊天原文不是 HTML,也不是 Vue 模板;脱敏、相对路径与敏感内容规则不因路线改变。

---

## 2. 手写静态路线

- 按 [script_writing_guide.md](script_writing_guide.md) 第 3 节生成 HTML、CSS 与 JS,设计遵循 [frontend_spec.md](frontend_spec.md)。
- 每个 `.output/html/.xxx/` 自包含 `.assets/`、`resources/` 与页面,可直接从 `file://` 打开,也可上传到任意静态服务器。
- 支持 `.full`、`.pure`、`.whole`、`.sensitive`、`.parts` 全部形式目录,派生关系见 [sensitive_content.md](sensitive_content.md)。
- 不引入构建工具或第三方运行时库;这是默认路线,也是 VitePress 不可用时的回退路线。
- 启用事件时间线时,在选中形式目录生成 `more/event-timeline/index.html` 与同目录 `events.json`;`.pure` 的页面与数据副本都必须从过滤敏感事件后的数据重新生成。
- 启用人物名片、聊天数据海报或名言提取时,在选中形式目录生成 `more/person-cards/index.html`、`more/chat-poster/index.html`、`more/maxims/index.html`(及同目录 `maxims.json` 副本);三者均为纯文本、非交互的静态页面,规则见 [text_plays.md](text_plays.md)。

---

## 3. VitePress 路线

### 3.1 版本与 Node 依赖

- 截至 2026-12-17,npm 注册表 `latest` 为 `vitepress@1.6.4`,`next` 为 `2.0.0-alpha.21`。稳定默认使用 1.x 的精确版本 `1.6.4`,不使用浮动范围。
- VitePress 1.x 官方文档要求 Node.js 18 或更高;当前官网默认文档对应 2.x alpha,要求 Node.js 22 或更高。
- 2.x alpha 才提供 `base: './'` 的可迁移相对构建;1.x 的 `base` 必须是 `/` 或 `/<路径>/`。除非用户明确接受 alpha 风险,否则使用 1.x。
- 验证环境为 Node v24.21.0、npm 11.19.0,满足 1.x 与 2.x alpha 的版本要求;实际任务以现场探测为准,不得假设版本。本文档编写期间未安装 VitePress 或任何 npm 依赖。
- 先在命令行直接运行 `node --version` 与 `npm --version` 检查 PATH。不得下载 Node、修改 PATH 或代替用户安装运行时。

### 3.2 Node 缺失或依赖未授权时的处置

发现 Node 缺失、版本过低或 npm 不可用时,必须告知用户: 缺失了什么、它用于构建什么、缺失会导致什么影响、安装会改动哪个位置。给出预设选项并等待决策:

1. 用户自行安装 Node.js 后重试 VitePress 路线。
2. 切换为手写静态路线(默认推荐,无需 Node)。
3. 不生成 HTML,只交付 `md/`。

安装 VitePress 依赖前必须单独取得用户确认。告知用户: 将执行 npm 安装,写入 `.output/vitepress/node_modules/`(以及锁文件),需要网络,安装脚本可能执行第三方代码。未获确认时不得安装。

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
│       │   ├── assets/               ← 带哈希的 JS/CSS/字体等
│       │   └── resources/
│       └── pure/
└── html/
    ├── .full/                        ← 发布副本,与 dist/full 内容一致
    └── .pure/
```

- `sites/<name>` 使用不带点的名称;`<name>` 与形式目录一一对应: `full` → `.full`,`pure` → `.pure`,`whole` → `.whole`,`sensitive` → `.sensitive`,`parts` → `.parts`。
- VitePress 使用文件路由: `index.md` → `index.html`,`analyse/index.md` → `analyse/index.html`,`analyse/foo.md` → `analyse/foo.html`。
- 首页与分类索引页由 Agent 生成 `index.md`;普通报告页的相对路径与 `md/` 保持一致。
- 媒体只复制报告实际引用的文件到 `sites/<name>/public/resources/`,使用安全数字名;VitePress 会原样复制到 `dist/<name>/resources/`。在 Markdown 中引用 `/resources/<安全名>` 时,`base` 会自动加到资源地址前。
- 每个被选中的形式目录独立建站、独立构建。`.pure` 必须从移除敏感块后的独立源构建,不能从 `.full` 的 HTML 或 JS 产物上删除节点得到。
- `.whole` 的入口仍为 `html/.whole/chat.html`;对应源为 `sites/whole/chat.md`。`.parts`、`.sensitive` 也按各自独立站点构建,不使用 `.full` 的资源。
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
- 发布完成后不要手工修改 `dist` 或 `html/<形式>` 中的 HTML、JS、CSS;下次构建会覆盖。

### 3.5 base、相对路径与 file:// 限制

**稳定 1.x:**

- `base` 默认 `/`;部署到子路径时设为 `/<子路径>/`,必须以 `/` 开头并以 `/` 结尾。例如 GitHub Pages 的 `https://user.github.io/repo/` 使用 `/repo/`。
- 构建产物中的资源与页面链接会带 `base` 前缀,是根绝对路径;`file://` 无法按站点根解析,因此 1.x 产物必须通过 HTTP(S) 静态服务器访问,且实际部署路径与 `base` 一致。改动部署路径后需要重新构建。
- 不要把 1.x 的 `base` 写成 `./`;该写法在 1.x 不受支持。

**2.x alpha 的可迁移相对构建:**

- 只有用户明确接受 alpha 时才使用 `vitepress@2.0.0-alpha.21` 或经确认的更新 alpha,并要求 Node.js 22 或更高。
- 设置 `base: './'` 后,每个页面按自身位置引用资源与页面,同一构建可放在任意子路径下而无需重建。
- 官方文档说明: 在 `file://` 下可直接打开为带样式的可导航静态站点;浏览器会阻止 `file://` 上的 JavaScript 模块,因此不会水合,本地搜索等交互不可用,但预渲染内容与链接仍可用。
- 相对构建应保持 `cleanUrls: false`(默认),链接以 `.html` 结尾;`head` 中不要写 `/favicon.ico` 一类根绝对路径;Markdown 中的原始 `<a>` 不会被改写,应使用 Markdown 链接;`createContentLoader` 生成的链接仍是站点绝对路径;`404.html` 只保证根深度。
- 预览仍用 `npx vitepress preview sites/full`;需要验证 `file://` 时直接打开 `.output/html/.full/index.html`,并接受交互功能不可用。

**通用:**

- 所有源码内链接与媒体引用使用相对路径或 VitePress 的公开目录引用;不得写 `file://`、`javascript:`、`data:` 或硬编码域名。
- 发布副本 `.output/html/<形式>/` 自包含;不得跨形式目录引用。

### 3.6 部署要求

- VitePress 产物是预渲染静态 HTML,可部署到任意能提供静态文件的 HTTP(S) 服务器。
- 稳定 1.x 按 `base` 部署到域名根或对应子路径;不要把带 `/repo/` 前缀的构建放在域名根而不改 `base`。
- 不要启用 `cleanUrls`,除非托管平台能无重定向地把 `/foo` 映射到 `/foo.html`;本契约默认关闭以保持可移植与 `file://` 可用。
- 部署对象是 `.output/html/<形式>/`,不是 `.output/vitepress/`、不是整个 `.output/`,也不是 `node_modules/`。
- 对外分享仍优先 `.pure/`;它只移除敏感块,不等于已匿名化。`.full/`、`.whole/` 的敏感内容可能存在于 HTML、JS、搜索索引与预取数据中,`<details>` 不是保密机制。

### 3.7 导航、主题与搜索限制

- VitePress 默认主题面向文档站: 顶部导航用 `themeConfig.nav`,侧栏用 `themeConfig.sidebar`,可从报告目录生成。手写路线中的面包屑、排行榜、布局切换、五套主题色板与四套布局不是 VitePress 内置能力;需要自写 Vue 组件或自定义主题才能近似实现。
- 若用户要求与 `frontend_spec.md` 完全一致的主题、布局、组件和离线行为,应选择手写静态路线。VitePress 路线的最低要求是: 设置 `lang: 'zh-CN'`、站点标题与描述、报告导航、可用主题;其余差异须在交付说明中写明。
- VitePress 自带浅色/暗色切换(`appearance: true`),使用 `.dark` 类与 `vitepress-theme-appearance` 存储键,不是手写路线的 `data-theme` / `theme` 键。可在 `.vitepress/theme/custom.css` 覆盖 `--vp-c-brand-1`、`--vp-c-brand-2` 等变量来近似所选主题色,但不能直接套用 `frontend_spec.md` 的 `--accent` 等变量。
- 本地搜索设置 `themeConfig.search.provider = 'local'`,使用浏览器内 MiniSearch 索引,不依赖外部搜索服务。索引包含页面内容,`.full/` 的敏感内容也会进入索引;可用 frontmatter `search: false` 或自定义 `_render` 排除页面。
- 在 2.x alpha 的 `base: './'` 且通过 `file://` 打开时没有水合,搜索不可用;主题切换等交互也不可用。需要交互时使用 HTTP(S) 预览。
- Algolia 或社区搜索插件会把内容或查询发到外部服务。未经用户明确知情同意,不得启用任何外部搜索、统计、字体或 CDN。默认不配置第三方服务。
- VitePress 将 Markdown 编译为 Vue 单文件组件: 原始 HTML 与 `{{ }}` 插值会被当作模板/代码处理。不得把聊天原文、昵称、标题或文件名直接插入模板源;必须先做 HTML/Vue 转义,或通过固定组件以文本插值渲染。禁止 `v-html`;禁止把不可信文本拼成 `<script setup>`、指令或组件名。

### 3.8 与现有形式目录的映射

| 项目 | 手写静态 | VitePress |
|:---:|:---:|:---:|
| 交付根 | `.output/html/<形式>/` | 同为 `.output/html/<形式>/` |
| 页面生成 | 运行时渲染脚本直接写入 | 源 `.output/vitepress/sites/<name>/` 构建到 `dist/<name>/` 后发布 |
| 页面与索引命名 | `index.html`、分类子目录 | 相同入口;页面由文件路由生成 |
| 样式脚本 | `.assets/style.css`、`.assets/theme.js` | `assets/` 下带哈希的构建资源 |
| 媒体 | `resources/` | `public/resources/` → `dist/<name>/resources/` → 发布后的 `resources/` |
| `.pure` 派生 | 从 `.full` 移除敏感块 | 从净化后的独立源单独构建 |
| 形式间引用 | 禁止 | 禁止 |
| 事件时间线(可选) | 渲染到 `html/<形式>/more/event-timeline/index.html`,events.json 放同目录 | 源 `sites/<name>/more/event-timeline/index.md`,数据 `public/more/event-timeline/events.json` |
| 人物名片 / 聊天数据海报 / 名言提取(可选) | 纯文本、非交互静态页面,分别位于 `more/person-cards/`、`more/chat-poster/`、`more/maxims/` | 源 `sites/<name>/more/<name>/index.md`;名言数据 `public/more/maxims/maxims.json` |

结论: VitePress 路线 **替代手写渲染实现,保留形式目录路径与入口语义**;它不是 `.full/` 之外的第二种交付位置。`.output/html/.full/index.html` 仍是默认入口。

### 3.9 输出清单示例

```json
{
  "schema_version": 1,
  "skill": "chat-analysis",
  "output_mode": "html",
  "html_route": "vitepress",
  "md_layout": "grouped",
  "md_protected": false,
  "forms": [".full", ".pure"],
  "entry": "html/.full/index.html",
  "vitepress": {
    "version": "1.6.4",
    "base": "/",
    "relocatable": false,
    "clean_urls": false,
    "install_authorized": true,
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
- 使用 2.x alpha 时记录实际版本,并把 `base` 设为 `./`、`relocatable` 设为 `true`、`clean_urls` 设为 `false`。
- 发生回退时,`html_route` 记录实际生效的 `static`,`fallback` 记录 `from`、`to`、`reason`。

### 3.10 校验范围

- 按 `.output/output_manifest.json` 自行编写校验: 识别 `html_route`、选中的形式目录、VitePress 的 `base` 与 `vitepress.sites` 映射。
- 手写静态路线继续检查形式目录、相对链接、危险协议、越界路径与缺失目标。
- VitePress 路线检查生成器标记、选中形式的入口、`dist` 与发布副本的文件集合及大小一致,并按 `base` 把根绝对链接映射回形式目录后检查目标存在性。
- 自动校验不能证明浏览器水合、交互、可访问性、搜索索引内容或 Vue 模板注入安全;这些仍需按 `security.md` 做源码审查与浏览器检查。`<details>` 与 JS 包中的敏感内容不在静态检查的保密范围内。

---

## 4. 失败与回退

- 以下任一情况都不得静默切换路线: Node 缺失或版本不足、用户拒绝安装依赖、安装失败、构建失败、构建产物缺失或发布失败。
- 立即停止 VitePress 构建,向用户说明失败阶段、错误摘要与影响;不要发布半成品,不要把失败的 `dist` 复制到 `html/`。已存在的旧形式目录应保留原状或明确标记为无效,不得冒充新产物。
- 给出预设选项: 用户修复 Node/网络后重试;或经用户确认切换手写静态路线;或只交付 `md/`。
- 经确认切换后,重新按手写静态路线生成 HTML,并确保没有残留的 VitePress 文件混入形式目录。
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
