# 前端设计规范

> 本文档定义 HTML 输出的完整设计系统。Agent 在 Phase 3 渲染时参照本规范生成 CSS 和页面结构。
> 与 `SKILL.md`(流程定义)、`script_writing_guide.md`(脚本模式)配合使用。
>
> 开发期 UI 样式参考位于 [ui/README.md](../ui/README.md):[body.html](../ui/body.html) 是 Agent 的语义骨架,不含 CSS/JS 引用;base.css、五个 themes/*.css 与四个 layouts/*.css 是可调整参考。人类可打开 [preview.html](../ui/preview.html) 切换主题、布局与亮暗;preview.html 仅供人类预览,Agent 不以它为模板。它们是参考,不是报告交付模板,实际报告不得引用这些文件。
> 本文是视觉、排版与可访问性要求的唯一事实源;`script_writing_guide.md` 第 3 节只保留脚本流程与模板,不重复视觉数值。本文设计系统同时适用于 `static` 与 `vitepress`: 两条路线交付同一套报告型静态网站,写作与验收处处等价;两者的源文件与构建方式见 [html_output_routes.md](html_output_routes.md)。人类向展示内容、聊天式时间分组与跨页亮暗一致性硬约束见 [presentation_guide.md](presentation_guide.md),本文只补充其视觉与组件要求。

---

## 设计方向: 边注卷宗

报告不是营销落地页,也不是通用数据看板。方向是「有边注的研究卷宗」:正文回答“发现了什么”,旁边的短注交代 n、时间窗、口径或限制。读者先扫到结论、范围与分母,再顺着证据读回原文。需要取舍时,优先级为: 数据正确与可读 > 结构、导航与可访问性 > 主题与布局一致 > 装饰效果。

- **用途与读者处境:** 中文长文阅读、表格核对、排行榜浏览、原文回查与打印留存;桌面宽屏为主,窄屏可无障碍阅读与横向浏览宽表。每页只有一个有明确主题的 h1,开头先交代范围与摘要。
- **气质:** 冷静、克制、有好奇心,像研究编辑的校样;不是娱乐化排行榜,不做情绪审判,不虚构品牌名、口号或行动按钮。
- **一致而非每页不同:** 五套主题、四种布局共用同一组件语义与排版节奏,主题只改变颜色人格,布局只改变容器与导航。
- **记忆点: 证据边注。** 桌面端可在主要章节左侧放 1-3 行真实短注(该节实际存在的 n、时间窗、口径或限制),移动端收在标题上方。每节最多一条;没有可验证信息就省略,不得写空话。边注必须是真实文本节点,格式见 4.11。
- **约束内的个性:** 两条路线都不得引入在线字体、图标库或 CDN;`static` 运行时不依赖第三方库,`vitepress` 的第三方依赖只用于构建期,产物页面不依赖外部运行时。字体个性由本机字体栈内“显示用衬线、阅读用无衬线、机器语汇用等宽”的角色分工,以及字号、字重、行高、留白与等宽数字承担;不使用 emoji 充当功能图标,不做全页渐变、玻璃拟态、纸纹噪点、假印章、手写体或首字下沉。Dracula 的既有紫色仍可用,禁的是霓虹光晕与渐变铺底。
- **动效:** 阅读动作优先。只保留本规范明确列出的量值条 `scaleX` 与折叠箭头旋转,以及颜色过渡;不做入场逐项显现、滚动触发、视差、数字滚动、悬停上移或 JS 动画库。`prefers-reduced-motion: reduce` 下全部关闭。
- **禁止:** 以颜色作为唯一信息载体;以 `::before` 代替可读警告文字;以条形长度暗示非数值含义;用仅 hover 才出现的内容承载数据;为了美观隐藏口径、分母、范围或原话。

**五主题人格(共用同一排版与布局):**

| 主题 | 人格 | 强调方式 |
|:---:|:---|:---|
| Apple | 明亮、精密、克制,像打磨干净的年度简报 | 蓝色只用于链接、焦点、关键线和小面积数据;以留白和标题层级取胜 |
| Nord | 冷雾、安静、低饱和,像冬季阅览室的纸面 | 冰蓝只点在线头、链接和少数关键点;结构靠字重、细线和 `--surface` 分区 |
| Dracula | 夜班编辑台;高对比暗色是主场,紫与玫红是锐利的小标记 | 暗色下用紫色边注线、链接或小面积短标记;浅色下仍是墨在纸上 |
| Gruvbox | 暖旧纸、灯下校样;赭黄和暗红有温度 | 用 `--surface` 的暖层次和赭黄强调线划重点,色块少而准 |
| Solarized | 青灰阅览室,精确、清醒、不冰冷 | 用 `--surface2` 分带、青蓝链接或短刻度建立节奏 |

> 五主题都只提供设计语气,不得拿“主题本来如此”豁免对比度、可读性或语义要求。不要做仿旧道具或霓虹特效。

---

## 1. 技术约束

本节设计系统同时适用于 **`static` 与 `vitepress` 两条路线**,是同一份报告型静态网站的同一套验收标准: 五套主题色板、四套布局、排行榜、统计大数带、证据边注、全部玩法组件、可访问性、打印、响应式、离线阅读与相对路径对两条路线同样成立。`vitepress` 必须用自定义 Vue 主题、组件或等价扩展实现本节全部内容;VitePress 默认主题只是可用的构建骨架,仅启用它、只调品牌色或只改导航与侧栏都不是合格交付。若无法实现到同等标准,应告知用户并重新选择路线或经用户确认回退,不得降格验收。两条路线的源布局、构建、`base` 与实现映射见 [html_output_routes.md](html_output_routes.md);安全、可访问性与脱敏要求为两条路线共用。

- **技术栈：** `static` 为纯 HTML + CSS + JS,运行时零外部依赖(无框架、无 CDN、无字体服务);`vitepress` 在构建期使用 Node.js、VitePress 与自定义 Vue 主题/组件,产物同样是预渲染静态文件,不得引入外部运行时服务。
- **交付体系独立：** 本设计系统产出的是独立静态体系: 每个选中的 `.xxx/` 形式目录各自是一个可单独部署的站点,页面、CSS、JS、字体、图片、音频、视频、数据文件与下载项都在该形式目录内;所有数据、数字、引文与文字等价表都必须在同一体系内取得或渲染。不同形式之间不得互链、互引或共享资源;`.whole` 同样是独立体系,不设跨形式入口或反向链接。不得在页面、数据文件或页脚标注外部数据来源或内部产物路径(如 `.output/chat_stats.json`、`normalized.jsonl`、`README.ai.md`、`output_manifest.json`、`validation.json`、`scripts/`);指标需写清定义、分子、分母、样本量与门槛,证据用发言人别名、时间与逐字引文;`message_id` 等内部 ID 只可作非可视回查属性,不得进入可见文字,按 [presentation_guide.md](presentation_guide.md) 展示。
- **无外部资源：** 仅使用本形式目录内的相对资源。无 CDN、无在线字体、无 `@import`、无第三方脚本、无外部数据请求;不得有任何外部链接(含 http(s) 与 `mailto:` 等),外部链接也不得作为数据来源。`href`、`src`、`srcset`、`poster`、`<link>`、`<script>`、`<img>`、`<audio>`、`<video>`、`<iframe>` 与 CSS `url()` 等均不得以外部 URL 或体系外路径为运行依赖。
- **相对路径硬门槛:** 两条路线产出的 HTML 内所有本地 `href` / `src` 与页面链接必须使用相对路径,目标是脱离构建路径与部署路径后仍可解析,且不得以 `../` 越出形式根。禁止根绝对路径、`file://` 协议、盘符、UNC 与硬编码域名;VitePress 优先用 `base: './'`,根绝对产物必须重建或后处理,不得交付。`#` 锚点不属于本地资源引用。
- **浏览器存储：** 允许使用 `localStorage` 持久化用户偏好(主题切换)。`static` 使用 `theme` 键;`vitepress` 自定义主题使用自身状态与存储键(可为 `vitepress-theme-appearance` 或自定义键),但两者都须实现同一主题切换语义、首次绘制前避免明暗闪烁,并对存储读写做 `try/catch`。
- **路线与设计记录:** 两条路线使用同一张 Phase 0.3 设计配置与同一取值范围,主题与布局选择不随路线降级。`design.requested` 记录用户最终明确选定的布局与主题,`design.effective` 必须等于请求;若用户明确同意变更,先更新 `requested` 为变更后值;真正未实现即不合格,应修复或经用户同意换路线,不得用 `design.differences` 为默认主题、缺少主题或未实现组件开脱。`vitepress` 须有真实自定义主题源码与浏览器证据,`design.custom_theme` 才可为 `true`。清单字段按 [html_output_routes.md](html_output_routes.md) 3.9 统一记录。

---

## 2. 设计系统

### 2.1 CSS 变量体系

通过 CSS 变量实现主题切换。颜色、圆角、动效与层级必须使用主题字典或本节 token;布局级间距、容器宽度与点击热区使用 token。组件内部 padding 允许 4px 网格字面值,同一组件保持一致;禁止在组件中硬编码主题色、字体族、圆角或 z-index。

```css
:root {
    /* 布局与阅读 */
    --max-width: 880px;          /* 由布局决定 */
    --content-padding: 24px;
    --measure: 40em;
    --rail-width: 8rem;

    /* 圆角 */
    --radius-xs: 4px;
    --radius-sm: 6px;
    --radius-md: 10px;
    --radius-lg: 16px;
    --radius-pill: 999px;

    /* 间距: 4 / 8 / 16 / 24 / 48 / 64 */
    --space-xs: 4px;
    --space-sm: 8px;
    --space-md: 16px;
    --space-lg: 24px;
    --space-xl: 48px;
    --space-2xl: 64px;
    --section-gap: clamp(2.75rem, 2rem + 2vw, 4rem);

    /* 字族: 只用本机字体,不联网、不加载字体文件 */
    --font-family-display: "Iowan Old Style", "Palatino Linotype", "Book Antiqua",
        "Noto Serif CJK SC", "Source Han Serif SC", "Songti SC", "STSong", "SimSun", serif;
    --font-family-body: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
        "Hiragino Sans GB", "Microsoft YaHei UI", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
    --font-family-mono: "SFMono-Regular", "Cascadia Mono", "Cascadia Code", Consolas,
        "Liberation Mono", "SF Mono", "Fira Code", "JetBrains Mono", monospace;

    /* 字号: rem 随浏览器默认字号缩放;--font-body 沿用旧名,语义是字号 */
    --font-body: 1.0625rem;
    --font-small: 0.875rem;
    --font-caption: 0.8125rem;
    --line-height: 1.75;
    --heading-weight: 700;
    --text-cover: clamp(2.25rem, 1.75rem + 2.2vw, 4rem);
    --text-h1: clamp(1.9rem, 1.6rem + 1.5vw, 2.75rem);
    --text-h2: clamp(1.55rem, 1.3rem + 0.8vw, 2rem);
    --text-h3: 1.25rem;
    --text-lede: clamp(1.125rem, 1rem + 0.4vw, 1.3125rem);
    --text-stat: clamp(2rem, 1.5rem + 1.8vw, 3.25rem);
    --tracking-display: -0.015em;

    /* 交互、层级与动效 */
    --tap-min: 44px;
    --focus-ring: var(--link);
    --z-sticky: 100;
    --z-skip-link: 1000;
    --motion-fast: 160ms;
    --motion-measure: 240ms;
    --ease-out: cubic-bezier(0.2, 0.7, 0.2, 1);
    --on-accent: #ffffff;        /* 生成主题变量时按主题字典覆盖 */
}
```

> 断点值不能放进 CSS 自定义属性供 `@media` 使用;按 3.3 的固定宽度书写。`--heading-weight` 只用于强调级标题;显示标题用 600 字重,避免整页过粗。

### 2.2 字体栈

字体策略: **显示用本地衬线,阅读用无衬线,机器语汇用等宽**。只列本机可能存在的字体,不写 `@import`、远程 URL 或网络来源的 `@font-face`;缺失时用通用 `serif` / `sans-serif` / `monospace` 兜底。正文、表格与界面标签用无衬线,封面标题、页标题与 H2 用衬线;不要整篇中文用衬线、中文斜体或 300 字重。

```css
body {
    font-family: var(--font-family-body);
    font-size: var(--font-body);
    line-height: var(--line-height);
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
}

code, pre {
    font-family: var(--font-family-mono);
}

h1, h2 {
    font-family: var(--font-family-display);
    font-weight: 600;
    line-height: 1.25;
    letter-spacing: var(--tracking-display);
    text-wrap: balance;
}
```

- 正文 17px(1.0625rem × 浏览器默认字号)、1.75 行高;`--font-small` 为 14px,`--font-caption` 为 13px. 小字与图注不得缩到 12px 以下,正文不得小于 16px。
- 中文正文以 `--measure: 40em` 约 40 个全宽字符一行(17px 时约 680px),段落、列表、引文限制行宽;表格、图表与首页封面可用完整容器宽。正文左对齐,不两端对齐。
- 大号显示标题才用轻微负字距;中文正文、表格、导航字距为 0;不要给所有标题加大字重或给中文正文加英文式大写宽字距。
- 统计大数、排行榜数量、数字表格列、时间与边注使用 `font-variant-numeric: tabular-nums lining-nums;`;正文普通数字保持比例宽度。不要为数字增加滚动计数动画。
- 金额、百分比与单位沿用原统计口径与舍入;不要为了排版改动数值、分母或时间窗。

### 2.3 主题色值

5 种预设主题,每种含 light/dark 变体。用户在 Phase 0.3 选择主题,Agent 在生成期(`static`)或构建期(`vitepress` 自定义主题)写入对应 CSS。

#### Apple(可推荐,须用户明确选择)

```python
APPLE_LIGHT = {
    "bg": "#ffffff", "surface": "#f5f5f7", "surface2": "#e8e8ed",
    "text": "#1d1d1f", "text-muted": "#68686d",
    "accent": "#0065d3", "accent-hover": "#0056b3",
    "on-accent": "#ffffff",
    "link": "#0065d3", "link-hover": "#0056b3",
    "border": "rgba(0,0,0,0.08)", "border-strong": "rgba(0,0,0,0.15)",
    "code-bg": "#f5f5f7", "code-color": "#c0392b", "pre-color": "#6b5be7",
    "table-header-bg": "#f5f5f7",
    "hover-bg": "rgba(0,0,0,0.03)",
    "shadow": "0 1px 3px rgba(0,0,0,0.06)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.08)",
    "blockquote-bg": "rgba(0,101,211,0.04)", "blockquote-border": "#0065d3",
    "success": "#1f7836", "warning": "#995900", "danger": "#d30b00",
}

APPLE_DARK = {
    "bg": "#000000", "surface": "#1c1c1e", "surface2": "#2c2c2e",
    "text": "#f5f5f7", "text-muted": "#98989f",
    "accent": "#2b94ff", "accent-hover": "#409cff",
    "on-accent": "#111111",
    "link": "#2b94ff", "link-hover": "#409cff",
    "border": "rgba(255,255,255,0.1)", "border-strong": "rgba(255,255,255,0.2)",
    "code-bg": "#1c1c1e", "code-color": "#f48fb1", "pre-color": "#ce93d8",
    "table-header-bg": "#1c1c1e",
    "hover-bg": "rgba(255,255,255,0.04)",
    "shadow": "0 1px 3px rgba(0,0,0,0.3)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.4)",
    "blockquote-bg": "rgba(43,148,255,0.08)", "blockquote-border": "#2b94ff",
    "success": "#30d158", "warning": "#ff9f0a", "danger": "#ff594f",
}
```

#### Nord

```python
NORD_LIGHT = {
    "bg": "#eceff4", "surface": "#e5e9f0", "surface2": "#d8dee9",
    "text": "#2e3440", "text-muted": "#4c566a",
    "accent": "#466488", "accent-hover": "#4c6d94",
    "on-accent": "#ffffff",
    "link": "#466488", "link-hover": "#466488",
    "border": "rgba(46,52,64,0.1)", "border-strong": "rgba(46,52,64,0.2)",
    "code-bg": "#e5e9f0", "code-color": "#ae4751", "pre-color": "#885a7f",
    "table-header-bg": "#d8dee9",
    "hover-bg": "rgba(46,52,64,0.04)",
    "shadow": "0 1px 3px rgba(46,52,64,0.08)",
    "shadow-lg": "0 4px 12px rgba(46,52,64,0.12)",
    "blockquote-bg": "rgba(70,100,136,0.06)", "blockquote-border": "#466488",
    "success": "#51693b", "warning": "#7f5c16", "danger": "#a3424b",
}

NORD_DARK = {
    "bg": "#2e3440", "surface": "#3b4252", "surface2": "#434c5e",
    "text": "#eceff4", "text-muted": "#d8dee9",
    "accent": "#8fc4d3", "accent-hover": "#8fbcbb",
    "on-accent": "#111111",
    "link": "#8fc4d3", "link-hover": "#9ac3c2",
    "border": "rgba(236,239,244,0.08)", "border-strong": "rgba(236,239,244,0.15)",
    "code-bg": "#3b4252", "code-color": "#d89fa4", "pre-color": "#c3a5bd",
    "table-header-bg": "#3b4252",
    "hover-bg": "rgba(236,239,244,0.03)",
    "shadow": "0 1px 3px rgba(0,0,0,0.2)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.3)",
    "blockquote-bg": "rgba(143,196,211,0.06)", "blockquote-border": "#8fc4d3",
    "success": "#abc496", "warning": "#ebcb8b", "danger": "#dfb0b5",
}
```

#### Dracula

```python
DRACULA_LIGHT = {
    "bg": "#f8f8f2", "surface": "#f0efe8", "surface2": "#e6e5de",
    "text": "#282a36", "text-muted": "#566594",
    "accent": "#8d4aa8", "accent-hover": "#8e44ad",
    "on-accent": "#ffffff",
    "link": "#566594", "link-hover": "#44475a",
    "border": "rgba(40,42,54,0.1)", "border-strong": "rgba(40,42,54,0.2)",
    "code-bg": "#f0efe8", "code-color": "#dc0000", "pre-color": "#954fb2",
    "table-header-bg": "#e6e5de",
    "hover-bg": "rgba(40,42,54,0.04)",
    "shadow": "0 1px 3px rgba(40,42,54,0.06)",
    "shadow-lg": "0 4px 12px rgba(40,42,54,0.1)",
    "blockquote-bg": "rgba(141,74,168,0.06)", "blockquote-border": "#8d4aa8",
    "success": "#037721", "warning": "#636c05", "danger": "#cc0000",
}

DRACULA_DARK = {
    "bg": "#282a36", "surface": "#343746", "surface2": "#3e4155",
    "text": "#f8f8f2", "text-muted": "#a5aecb",
    "accent": "#c29cf9", "accent-hover": "#a87de8",
    "on-accent": "#111111",
    "link": "#8be9fd", "link-hover": "#6ed0e8",
    "border": "rgba(248,248,242,0.06)", "border-strong": "rgba(248,248,242,0.12)",
    "code-bg": "#343746", "code-color": "#ff7575", "pre-color": "#bd93f9",
    "table-header-bg": "#343746",
    "hover-bg": "rgba(248,248,242,0.03)",
    "shadow": "0 1px 3px rgba(0,0,0,0.3)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.4)",
    "blockquote-bg": "rgba(194,156,249,0.06)", "blockquote-border": "#c29cf9",
    "success": "#50fa7b", "warning": "#f1fa8c", "danger": "#ff8d8d",
}
```

#### Gruvbox

```python
GRUVBOX_LIGHT = {
    "bg": "#fbf1c7", "surface": "#f2e5bc", "surface2": "#ebdbb2",
    "text": "#3c3836", "text-muted": "#665c54",
    "accent": "#86570f", "accent-hover": "#9a6412",
    "on-accent": "#ffffff",
    "link": "#076678", "link-hover": "#37696c",
    "border": "rgba(60,56,54,0.1)", "border-strong": "rgba(60,56,54,0.2)",
    "code-bg": "#f2e5bc", "code-color": "#c8231c", "pre-color": "#8f3f71",
    "table-header-bg": "#ebdbb2",
    "hover-bg": "rgba(60,56,54,0.04)",
    "shadow": "0 1px 3px rgba(60,56,54,0.08)",
    "shadow-lg": "0 4px 12px rgba(60,56,54,0.12)",
    "blockquote-bg": "rgba(134,87,15,0.06)", "blockquote-border": "#86570f",
    "success": "#656411", "warning": "#7f5a13", "danger": "#b91f19",
}

GRUVBOX_DARK = {
    "bg": "#282828", "surface": "#3c3836", "surface2": "#504945",
    "text": "#ebdbb2", "text-muted": "#c2b8a9",
    "accent": "#e4b250", "accent-hover": "#fabd2f",
    "on-accent": "#111111",
    "link": "#a6bfb5", "link-hover": "#8dc3c5",
    "border": "rgba(235,219,178,0.08)", "border-strong": "rgba(235,219,178,0.15)",
    "code-bg": "#3c3836", "code-color": "#fc7b6c", "pre-color": "#d58da1",
    "table-header-bg": "#3c3836",
    "hover-bg": "rgba(235,219,178,0.03)",
    "shadow": "0 1px 3px rgba(0,0,0,0.3)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.4)",
    "blockquote-bg": "rgba(228,178,80,0.06)", "blockquote-border": "#e4b250",
    "success": "#bdc027", "warning": "#fabd2f", "danger": "#fda196",
}
```

#### Solarized

```python
SOLARIZED_LIGHT = {
    "bg": "#fdf6e3", "surface": "#eee8d5", "surface2": "#ddd6c1",
    "text": "#4f6066", "text-muted": "#535f5f",
    "accent": "#1b6193", "accent-hover": "#1a6da0",
    "on-accent": "#ffffff",
    "link": "#1b6193", "link-hover": "#176290",
    "border": "rgba(101,124,131,0.1)", "border-strong": "rgba(101,124,131,0.2)",
    "code-bg": "#eee8d5", "code-color": "#ca2522", "pre-color": "#5a5fbd",
    "table-header-bg": "#ddd6c1",
    "hover-bg": "rgba(101,124,131,0.04)",
    "shadow": "0 1px 3px rgba(101,124,131,0.08)",
    "shadow-lg": "0 4px 12px rgba(101,124,131,0.12)",
    "blockquote-bg": "rgba(27,97,147,0.06)", "blockquote-border": "#1b6193",
    "success": "#566300", "warning": "#765900", "danger": "#b5211f",
}

SOLARIZED_DARK = {
    "bg": "#002b36", "surface": "#073642", "surface2": "#094856",
    "text": "#a3b0b1", "text-muted": "#9eb0b6",
    "accent": "#6fb4e5", "accent-hover": "#4aa3e0",
    "on-accent": "#111111",
    "link": "#32c0b5", "link-hover": "#55bdb5",
    "border": "rgba(131,148,150,0.08)", "border-strong": "rgba(131,148,150,0.15)",
    "code-bg": "#073642", "code-color": "#e87674", "pre-color": "#8f93d2",
    "table-header-bg": "#073642",
    "hover-bg": "rgba(131,148,150,0.03)",
    "shadow": "0 1px 3px rgba(0,0,0,0.3)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.4)",
    "blockquote-bg": "rgba(111,180,229,0.06)", "blockquote-border": "#6fb4e5",
    "success": "#a0b800", "warning": "#daa500", "danger": "#ed9694",
}
```

**Python → CSS 注入(`static` 路线)：** Agent 在生成期根据用户选择的主题调用 `build_css(theme_name)` 一次,生成一份同时包含浅色 `:root` 与 `[data-theme="dark"]` 变量的完整 CSS,写入 `.assets/style.css`。每个主题字典都有 `on-accent`(亮色 `#ffffff`、暗色 `#111111`),accent 填充的文字必须使用 `var(--on-accent)`;`--focus-ring` 取 `var(--link)`。运行时切换只改 `data-theme`,不在浏览器中重新调用 Python 或重建 CSS。`vitepress` 路线在自定义主题中用等价 CSS 变量与样式实现同一主题字典和明暗切换,不要求 `.assets/style.css` 文件名,也不得只覆写默认主题的品牌色。

**对比度门槛：** 以上 10 套色板已按 WCAG 相对亮度公式对文字色与其背景配对(含 `text`、`text-muted`、`link`、`link-hover`、`accent`、`on-accent`、`danger`、`success`、`warning`、`code-color`、`pre-color`)复核,均达到 4.5:1。修改任何主题色后必须重算这些配对;`border` / `border-strong` 只作低权重装饰,不得充当焦点环或唯一控件边界。焦点轮廓与数据图形等非文字元素至少 3:1。

### 2.4 主题切换

以下为 `static` 路线的参考实现。`vitepress` 路线必须用自定义 Vue 主题、组件与 CSS 实现同一主题色板、切换语义、降级与打印钩子(见 [html_output_routes.md](html_output_routes.md) 3.7 节),不要求逐字复用 `theme.js`,也不得只依赖默认主题的 `appearance` 与品牌色微调。

`static` 路线的每个页面共用同一份 `.assets/theme.js`,在 `<head>` 中**同步**加载(不写 `defer`/`async`)。脚本开头立即给文档设置 `data-theme` 防闪烁;此时按钮可能尚未解析,按钮绑定放到 `DOMContentLoaded` 后。主题按钮位于 `.page-header` 文档流中(见 3.2),不要用 `position: fixed` 覆盖标题。`vitepress` 路线在自定义主题中实现等价行为(首绘前应用主题、按钮与存储语义、打印展开与恢复),文件与类名可不同,视觉与交互验收须一致。

**主题按钮：**
```html
<button class="theme-toggle" id="themeToggle" type="button" aria-label="切换为暗色主题">暗色</button>
```

```css
.theme-toggle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: var(--tap-min);
    min-height: var(--tap-min);
    padding: 10px 16px;
    border: 1px solid var(--link);
    border-radius: var(--radius-pill);
    background: var(--surface);
    color: var(--text);
    font-size: var(--font-small);
    font-family: inherit;
    line-height: 1.25;
    cursor: pointer;
    touch-action: manipulation;
    box-shadow: var(--shadow);
    transition: background-color var(--motion-fast) var(--ease-out),
                border-color var(--motion-fast) var(--ease-out);
}
.theme-toggle:hover,
.theme-toggle:active { background: var(--surface2); }
```

**主题脚本 `.assets/theme.js`(整份)：**
```javascript
(function () {
    var root = document.documentElement;
    var btn = null;
    var opened = [];

    function readTheme() {
        try { return localStorage.getItem('theme'); } catch (e) { return null; }
    }
    function systemTheme() {
        return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }
    function apply(t) {
        root.setAttribute('data-theme', t);
        root.style.colorScheme = t;
        if (btn) {
            btn.textContent = t === 'dark' ? '浅色' : '暗色';
            btn.setAttribute('aria-label', t === 'dark' ? '切换为浅色主题' : '切换为暗色主题');
        }
    }
    apply(readTheme() || systemTheme());

    document.addEventListener('DOMContentLoaded', function () {
        btn = document.getElementById('themeToggle');
        if (!btn) return;
        apply(root.getAttribute('data-theme'));
        btn.addEventListener('click', function () {
            var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
            try { localStorage.setItem('theme', next); } catch (e) {}
            apply(next);
        });
    });

    window.addEventListener('beforeprint', function () {
        opened = [];
        var list = document.querySelectorAll('details:not([open])');
        for (var i = 0; i < list.length; i++) { list[i].open = true; opened.push(list[i]); }
    });
    window.addEventListener('afterprint', function () {
        for (var i = 0; i < opened.length; i++) opened[i].open = false;
        opened = [];
    });
})();
```

**语义与降级：**

- 本规范采用**动作名**方案:按钮的可见文字与 `aria-label` 一起描述“点下去会发生什么”(“暗色”/“浅色”与“切换为暗色主题”/“切换为浅色主题”),不设置 `aria-pressed`。若改用固定名称的开关,则不要改可见文字,并用 `aria-pressed` 表示暗色是否启用;两种方案不能混用。
- `localStorage` 读写必须用 `try/catch`;无已保存偏好时读取 `prefers-color-scheme`。同一形式所有页面读写同一存储键;同源 HTTP 的同一浏览器上下文下切换后必须跨页与刷新保持;以 `file://` 打开时各页面的 `localStorage` 可能彼此隔离,跨页持久化只能尽力而为,不得写成必然。全页一致性硬约束见 2.5。存储不可用时页面仍应可读。
- 每页主题初始化都要在首次绘制前设置主题状态与 `color-scheme`(`static` 用 `data-theme`,`vitepress` 用等价状态属性),避免明暗闪烁。没有 JavaScript 时保持默认浅色可读。
- 脚本在主题切换之外,负责 `beforeprint` 时展开关闭的 `<details>` 并在 `afterprint` 后恢复(见 10 节);`vitepress` 自定义主题须实现同样的打印展开与恢复。

### 2.5 全站主题与亮暗一致性(硬约束)

本节是全形式、全页面的硬约束,不只要求单个页面能切换;与 [presentation_guide.md](presentation_guide.md) 第 3 节同时成立。首页、分类索引、全部报告、`more/` 的每个玩法、`.sensitive/`、`.whole/` 长页与任何分块页都不得例外。

- **每形式一个共享设计源。** `static` 由同一 token 源调用 `build_css` 一次,生成唯一 `.assets/style.css` 与唯一 `.assets/theme.js`;该形式所有页面共用同一页面壳、组件样式、字体栈与布局,不得逐页生成不同样式。禁止页面级额外配色、内联 style 颜色、第二份 CSS、逐页 token 覆写或第二套主题。`vitepress` 只有一个自定义 Vue 主题源(主题入口、Layout、组件与 CSS),所有页面共用同一配置与组件;不能只给首页或个别报告页实现,不得退回默认主题。硬编码颜色只允许出现在共享主题 token 字典内。
- **首绘前统一初始化。** 每页在 `<head>` 中同步加载同一主题脚本(不写 `defer`/`async`),首次绘制前设置同一主题状态与 `color-scheme`;`static` 用根元素 `data-theme`,`vitepress` 用自定义主题的等价状态。每页所选主题的亮暗 token 必须完整成对,不得只有 `:root` 浅色而漏掉暗色;`more/` 玩法页、敏感内容大赏与长页也不能例外。
- **同一键、跨页保持。** 同一形式所有页面读写同一 `localStorage` 键(`static` 为 `theme`)。同源 HTTP 的同一浏览器上下文中,任一页切换后导航到同形式其他页与刷新都必须保持;`file://` 下的跨页保持只能尽力,不得声称必然。无脚本时默认浅色且正文、表格、导航可读。
- **逐页路径按深度计算。** 资源与返回链接必须从当前页面位置解析: 形式根页用 `.assets/style.css`、`.assets/theme.js` 与 `index.html`,一级子目录用 `../.assets/style.css`、`../.assets/theme.js` 与 `../index.html`,其余按深度类推;用统一 helper 生成,不得把根页字面路径照抄到子目录。逐页解析全部本地 `href`/`src`,目标都必须在形式内存在,0 条悬空;子页加载不到共享 CSS 会退回浏览器默认浅色,这是跨页风格漂移的常见原因。
- **共享 CSS 覆盖全部壳与消息组件。** `.time-group`、`.time-header`、`.msg`、`.sender`、`header`、面包屑、表格与页脚都有可见选择器;完整长页也走同一页面壳和共享样式,不得只剩裸 `.msg` 流。共享 CSS 花括号配平、无未闭合 `@media`,打印用完整 token 覆盖。
- **全页验收。** 对每个形式遍历全部 HTML 页面: 每页的样式与主题脚本解析到同一份文件(内容哈希相同;相对路径前缀可随深度不同),无页面级硬编码色;同一浏览器上下文、同源 HTTP 下逐页以实际加载后的计算样式核对浅色与暗色的背景色、正文色、链接色一致(根页暗色而内页浏览器默认浅色即失败);任一页切换后导航与 reload 仍保持。不得只检查首页或抽样页就写全站通过,未测项写“未验证”;清单见第 12 节与 [validation_examples.md](validation_examples.md) 第 9 节。

---

## 3. 布局系统

### 3.1 预设布局

| 布局 | `--max-width` | 导航方式 | 适配的浏览器设备端与场景 |
|:---:|:---:|:---:|:---:|
| **Standard**(推荐) | 880px | 面包屑 | 桌面、笔记本的常规单栏阅读;手机端自适应 |
| **Wide** | 1200px | ≥1024px 右侧 TOC;窄屏用 `.toc-mobile` + 面包屑 | 宽屏桌面与大显示器;长文报告 |
| **Magazine** | 880px | 面包屑 | 桌面、平板的首页双栏分类入口;手机单列,内页标准单栏 |
| **Compact** | 880px | 面包屑 | 桌面、小屏的高密度快速浏览;大量内容,只缩间距,不缩小字号 |

**布局选择机制：** 用户在 Phase 0.3 明确选择布局后,`static` 在生成期、`vitepress` 在自定义主题构建期写入对应 CSS 变量。Standard 的基础 CSS 只是未设 `data-layout` 时的样式,不是无需用户选择的默认布局;用户未选择时不得交付,可建议 Standard 但须确认。Standard 无需额外覆盖;Wide/Magazine/Compact 通过 `data-layout` 属性选择(`vitepress` 可用等价属性或类,四个取值与效果须一致)：

```css
body[data-layout="wide"] { --max-width: 1200px; }
body[data-layout="compact"] { --space-lg: 16px; --space-xl: 24px; --section-gap: 2rem; }
```

所有布局共用同一套字号角色、行宽上限、组件语义与动效;布局只改容器宽度、导航与间距。Standard 与 Wide 的正文段落仍不超过 `--measure`;Wide 的 TOC 不挤占正文的阅读行宽。

### 3.2 页面骨架

所有页面(首页、分类页、`more/` 页面、索引页、长页与发布的 404)共用同一页面外壳;不在各页自行拼 `head`、地标或 skip link。`<html lang>` 用实际语言;每页恰有一个**可见** `h1` 和 `<main id="main-content">`;`<title>` 不是可见 h1,面包屑当前项不是第二个 h1。Markdown 正文提供 `#` 时,自定义 VitePress Layout 不得再输出 `<h1>`;若内容没有 h1,只能由页面壳按 [information_architecture.md](information_architecture.md) 的标题注册表输出一次。禁止 “Layout h1 + Markdown h1” 双重标题。所有动态文本先按 [security.md](security.md) 转义。相对资源路径按页面深度调整:形式根下用 `.assets/...`,子目录用 `../.assets/...`。以下为 `static` 的手写模板与类名;`vitepress` 路线须由自定义 Layout 与组件输出等价 DOM 语义、地标、标题层级与主题控件,资源链接由 VitePress 构建解析为相对路径。VitePress 可沿用这些类名与样式,也可用等价类名;验收看可访问性结构与计算样式,不要求逐字复制模板。

```html
<!doctype html>
<html lang="zh-CN">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>页面标题</title>
    <link rel="stylesheet" href=".assets/style.css">
    <script src=".assets/theme.js"></script>
</head>
<body>
    <a class="skip-link" href="#main-content">跳到正文</a>
    <header class="page-header">
        <nav class="breadcrumb" aria-label="面包屑">...</nav>
        <button class="theme-toggle" id="themeToggle" type="button" aria-label="切换为暗色主题">暗色</button>
    </header>
    <main id="main-content" class="container" tabindex="-1">
        <!-- h1 与正文 -->
    </main>
    <footer class="container">...</footer>
</body>
</html>
```

```css
*, *::before, *::after { box-sizing: border-box; }
body { margin: 0; padding: 0; background: var(--bg); color: var(--text); }
.container {
    max-width: var(--max-width);
    margin: 0 auto;
    padding: var(--space-md);
}
.page-header {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: var(--space-sm) var(--space-md);
    max-width: var(--max-width); margin: 0 auto;
    padding: var(--space-md) var(--space-md) 0;
}
.page-header .breadcrumb { margin-bottom: 0; }
#main-content:focus { outline: none; }
.skip-link {
    position: absolute; top: var(--space-sm); left: var(--space-md);
    z-index: var(--z-skip-link); padding: 8px 16px;
    background: var(--surface); color: var(--link);
    border: 1px solid var(--focus-ring); border-radius: var(--radius-sm);
    text-decoration: underline; transform: translateY(-200%);
}
.skip-link:focus { transform: none; }
```

- `skip-link` 必须是 body 的第一个可聚焦元素;`<main id="main-content" tabindex="-1">` 让跳转后焦点与阅读顺序落入正文。页面标题与各级小节标题须从 [information_architecture.md](information_architecture.md) 的标题注册表来;同一父标题下的同级标题不能重名(不同父级下允许同名小节),`h1` 不受同名豁免。
- 首页可省略面包屑,但保留 `.page-header` 与主题按钮;子页面有面包屑时必须使用 `<nav class="breadcrumb" aria-label="面包屑">`。标题文本、`<title>` 与面包屑末项来自转义后的数据,不得用图片、背景图或 CSS 生成文字替代。
- 主题按钮在 `.page-header` 文档流中,不要用固定定位覆盖标题或正文;同页 `id` 唯一。
- 没有 JavaScript 时,正文、链接、表格与导航仍应可读;页面的标题层级从 h1 连续,不按视觉大小选级别。

### 3.3 响应式断点

在约 375、768、1024、1440px 四档宽度检查。断点值写死在 `@media` 中,不能放进 CSS 自定义属性供 `@media` 代入。页面本身不得横向滚动;宽表只在 `.table-scroll` 内滚动(5.2);主要导航在任何宽度都可达。

```css
/* 窄屏默认: 组件在各自小节补充窄屏变化 */
@media (max-width: 767px) {
    .danger-block { padding: 12px 14px; }
    blockquote { padding: 10px 12px; }
    footer { margin-top: var(--space-lg); }
}
@media (min-width: 768px) {
    .container { padding: var(--space-xl) var(--content-padding); }
    .page-header { padding: var(--space-lg) var(--content-padding) 0; }
}
```

- 正文不得小于 16px(本规范 17px);不因窄屏缩小正文、表格文字或隐藏数量/分母。长标题与长别名用 `overflow-wrap:anywhere` 换行,不用截断隐藏唯一信息。
- 主断点 768px;Wide 布局在 `min-width:1024px` 才显示右侧 TOC,窄于 1024px 时用同源的 `.toc-mobile` 折叠目录与面包屑(3.4)。
- Compact 只缩间距与单元格内边距,不缩字号、行高或行宽;Magazine 首页在窄屏变单列。
- 栅格子项使用 `minmax(0,1fr)` 或 `min-width:0`,避免长单词、URL 或中文串把页面撑破;表格放在 `.table-scroll` 内。

### 3.4 Wide 布局 TOC 侧栏

Wide 布局使用右侧 TOC 与移动端同源折叠目录。`static` 由 Python 渲染期从 h2/h3 生成目录;`vitepress` 由自定义主题组件从 Markdown 标题生成等价目录(标题 id 唯一)。都不得用 `innerHTML` 拼装不可信文本;空目录时省略整个 TOC。≥1024px 显示侧栏并隐藏 `.toc-mobile`;更窄时隐藏侧栏,显示 `.toc-mobile` 与面包屑。

```html
<body data-layout="wide">
<details class="toc-mobile">
    <summary>本页目录</summary>
    <nav aria-label="本页目录"><ul><li><a href="#section-1">...</a></li></ul></nav>
</details>
<div class="wide-layout">
    <div class="content"><!-- 页面内容 --></div>
    <aside class="toc-sidebar">
        <nav aria-label="本页目录"><ul><li><a href="#section-1">...</a></li></ul></nav>
    </aside>
</div>
</body>
```

```css
body[data-layout="wide"] .wide-layout {
    display: flex; gap: var(--space-lg); max-width: var(--max-width);
    margin: 0 auto; padding: var(--space-xl) var(--content-padding);
}
body[data-layout="wide"] .content { flex: 1; min-width: 0; }
.toc-sidebar {
    position: sticky; top: var(--space-lg); flex: 0 0 240px;
    max-height: calc(100vh - var(--space-xl)); max-height: calc(100dvh - var(--space-xl));
    overflow-y: auto; font-size: var(--font-small); align-self: flex-start;
    padding-left: var(--space-md); border-inline-start: 1px solid var(--border);
}
.toc-sidebar a, .toc-mobile a {
    display: flex; align-items: center; min-height: var(--tap-min);
    color: var(--text-muted); text-decoration: none;
}
.toc-sidebar a:hover, .toc-mobile a:hover { color: var(--link); text-decoration: underline; }
.toc-mobile { margin: var(--space-md) 0; font-size: var(--font-small); }
@media (max-width: 1023px) {
    body[data-layout="wide"] .wide-layout { display: block; padding: var(--space-md); }
    .toc-sidebar { display: none; }
}
@media (min-width: 1024px) { .toc-mobile { display: none; } }
```

---

## 4. 组件模式

### 4.1 面包屑导航

每个子页面顶部显示位置路径。`<nav>` 必须有可读名称,分隔符对辅助技术隐藏,当前页不是链接并带 `aria-current="page"`。面包屑必须按页面注册表列真实祖先链(例如“首页 > 分类页 > 当前页”),不能一律压成“首页 + 当前标题”;祖先链接的目标必须是该注册父级;“首页”链接必须解析到本形式入口,子目录页不能写死 `./index.html` 指到分类或自己。完整标题/导航规则与断言见 [information_architecture.md](information_architecture.md)。

```html
<nav class="breadcrumb" aria-label="面包屑">
    <a href="../index.html">首页</a>
    <span class="sep" aria-hidden="true">›</span>
    <a href="index.html">统计分析</a>
    <span class="sep" aria-hidden="true">›</span>
    <span aria-current="page">消息概览</span>
</nav>
```

```css
.breadcrumb {
    display: flex; flex-wrap: wrap; align-items: center;
    padding: var(--space-sm) 0; margin-bottom: var(--space-lg);
    font-size: var(--font-small); color: var(--text-muted);
}
.breadcrumb a {
    display: inline-flex; align-items: center; justify-content: center;
    min-width: var(--tap-min); min-height: var(--tap-min); padding-inline: var(--space-xs);
    color: var(--text-muted); text-decoration: underline; text-underline-offset: 0.18em;
}
.breadcrumb a:hover { color: var(--link); }
.breadcrumb [aria-current="page"] { color: var(--text); font-weight: 600; }
.breadcrumb .sep { margin: 0 8px; opacity: 1; }
```

### 4.2 排行榜(群聊首页)

> 排序按 `N_H` 并处理并列与覆盖率(见 [play_statistics.md](play_statistics.md));视觉不得隐藏文字数量。前三名只用字重与少量 `--accent` 强调,不做奖牌、皇冠、金银铜或领奖台。

```html
<a class="leaderboard-item" href="personality/用户A.html">
    <span class="leaderboard-rank top3">#1</span>
    <span class="leaderboard-name">用户A</span>
    <span class="leaderboard-count">2638 条</span>
    <div class="leaderboard-bar" aria-hidden="true">
        <div class="leaderboard-bar-fill" style="--bar-scale:1"></div>
    </div>
</a>
```

```css
.leaderboard-item {
    display: grid; grid-template-columns: 40px minmax(0, 1fr) auto 120px;
    align-items: center; gap: var(--space-sm);
    min-height: var(--tap-min);
    padding: 12px 16px; margin-block: var(--space-sm);
    border-radius: var(--radius-md); text-decoration: none; color: var(--text);
    transition: background-color var(--motion-fast) var(--ease-out);
}
.leaderboard-item:hover { background: var(--hover-bg); }
.leaderboard-rank {
    font-weight: 700; font-size: 1.1em; color: var(--text-muted); text-align: center;
    font-variant-numeric: tabular-nums;
}
.leaderboard-rank.top3 { color: var(--accent); }
.leaderboard-name { font-weight: 600; overflow-wrap: anywhere; }
.leaderboard-count { font-size: var(--font-small); color: var(--text-muted); font-variant-numeric: tabular-nums; }
.leaderboard-bar {
    height: 6px; background: var(--surface2); border-radius: var(--radius-xs); overflow: hidden;
}
.leaderboard-bar-fill {
    height: 100%; width: 100%; background: var(--accent); border-radius: var(--radius-xs);
    transform-origin: left center; transform: scaleX(var(--bar-scale, 1));
    animation: measure-in var(--motion-measure) var(--ease-out) both;
}
@keyframes measure-in {
    from { transform: scaleX(0); }
    to { transform: scaleX(var(--bar-scale, 1)); }
}

@media (max-width: 767px) {
    .leaderboard-item { grid-template-columns: 32px minmax(0, 1fr) auto; }
    .leaderboard-bar { grid-column: 1 / -1; }
}
@media (prefers-reduced-motion: reduce) {
    .leaderboard-bar-fill { animation: none; }
}
```

- 条形的长度只表示原统计量: 在服务端输出 0 到 1 的数值型 `--bar-scale`(如 `0.42`),不得把别名、标题或原文拼进 `style`。条形是相邻文字的重复信息,加 `aria-hidden="true"`;旁边的条数文本仍是可读的数值来源。移动端把条形置于第二行,不用 `display:none` 隐藏量级。

### 4.3 危险/警告区块(高风险内容)

警告文字必须是 DOM 中的真实文本节点,不能由 CSS `::before` 的 `content` 生成。页面/片段没有其他可见标题时,危险块必须以真实标题开头。

```html
<div class="danger-block" role="note">
    <p><strong class="danger-title">高危提醒</strong></p>
    <p>原始聊天内容在这里...</p>
</div>
```

```css
.danger-block {
    border-left: 4px solid var(--danger);
    background: color-mix(in srgb, var(--danger) 6%, transparent);
    padding: 14px 18px; margin: var(--space-md) 0;
    border-radius: 0 var(--radius-md) var(--radius-md) 0;
}
.danger-title {
    display: block;
    margin: 0 0 8px;
    font-size: 0.9em;
    font-weight: 700;
    color: var(--danger);
}
```

- `.danger-block` 内已有可见 `summary`(例如 `<details><summary>高危提醒</summary>`)时,不得再重复叠一个 `.danger-title`。一般敏感提示用 4.4 的引用块;严重内容才用本区块。
- Markdown 转换为危险块时只处理生成器自己产生的受控标记,不能把聊天原文或任意 `<blockquote>` 当作危险 HTML;正则不是净化器。转换写法见 7.1。

### 4.4 引用块(一般敏感内容警告)

```html
<blockquote>
    <p>此消息包含敏感内容，已自动标记。</p>
</blockquote>
```

```css
blockquote {
    border-left: 3px solid var(--blockquote-border);
    background: var(--blockquote-bg);
    padding: 12px 16px; margin: var(--space-md) 0;
    border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
    color: var(--text); font-size: 0.95em;
}
```

一般敏感内容的警告必须包含可见文字,不得只靠颜色或边框;普通对话摘录不要套用此警告样式。

### 4.5 折叠块(同类链接收起)

当某个分类下链接超过 5 个时,使用 `<details>` 收起：

```html
<details class="collapsed-links">
    <summary>话题专题（12 篇）</summary>
    <ul>
        <li><a href="topic/xxx.html">话题1</a></li>
        <!-- ... -->
    </ul>
</details>
```

```css
summary { cursor: pointer; min-height: var(--tap-min); padding-block: 12px; }
.collapsed-links { margin: var(--space-sm) 0; }
.collapsed-links summary {
    cursor: pointer; font-weight: 600; padding: 12px 0;
    min-height: var(--tap-min); display: flex; align-items: center;
    color: var(--text-muted); font-size: var(--font-small);
}
.collapsed-links summary:hover { color: var(--link); }
```

上面的通用 `summary` 规则适用于全站所有 `<details>`(含 `.toc-mobile`、事件时间线片段与敏感内容 details),不只此类折叠块;不要在其他规则中把 `min-height` 或上下 padding 清掉。

### 4.6 时间分组(所有聊天片段)

**所有逐条聊天统一使用 `.time-group`。** 不只长页: 报告中的连续引文、事件时间线片段、人物名片代表片段、名言上下文、敏感原文上下文都用同一结构。按时间升序,同一本地日期内相邻消息间隔不超过 5 分钟(默认 300 秒,可按数据调整并说明)归入同一组;超过阈值或跨本地日期开新组。每组只在组首显示一个本地 `YYYY-MM-DD HH:mm`,组内每条只显示发送者别名与正文,不再显示时间、`message_id` 或派生 ID。非连续片段各自独立,只标开始时间;时间分布、事件起止等分析所需时间保留合理粒度。详见 [presentation_guide.md](presentation_guide.md) 第 2 节。

```html
<div class="time-group">
    <time class="time-header" datetime="2026-03-17T22:30:00+08:00">2026-03-17 22:30</time>
    <div class="msg"><span class="sender">用户A：</span>消息内容</div>
    <div class="msg"><span class="sender">用户B：</span>回复内容</div>
</div>
```

```css
.time-group { margin-bottom: var(--space-md); }
.time-header {
    text-align: center; font-size: var(--font-caption); color: var(--text-muted);
    margin: var(--space-md) 0 var(--space-sm);
    padding: 4px 14px; background: var(--surface2);
    border-radius: var(--radius-pill); display: inline-block;
}
.msg { padding: 3px 0; line-height: 1.7; }
.msg .sender { font-weight: 600; color: var(--accent); }
.msg.system { color: var(--text-muted); font-size: var(--font-small); text-align: center; }
.msg .card { color: var(--text-muted); font-style: italic; }
```

渲染时不要给每条 `.msg` 再包裹 `<time>` 或加可见 ID;需要回查时只在容器上放非可视 `data-message-id`。每个 `<time>`(含 `.time-header`)都必须带含时区的 `datetime`(UTC ISO 或带偏移 ISO),可见文字只写本地 `YYYY-MM-DD HH:mm`。分组按 `report_timezone` 的本地日历日计算,不得按 UTC 日期;组标题日期必须等于组内每条消息的本地日期,全页共用同一时间格式化器。引用表不加 `message_id` 列,组内不重复时间。

### 4.7 不跨体系提供入口

每个形式目录各自是独立静态体系,互不相通、互不指向。任何形式页面(包括 `.full`/`.pure`)都不得放置指向 `.whole` 或其他形式的按钮、导航、占位链接、iframe 或资源引用,也不得输出“查看完整聊天记录”入口;`.whole` 也不得反向链接其他形式。用户要完整长页时按需生成 `.whole/` 作为独立可选形式,单独部署、使用它自身的入口;不得为提供跨形式入口自行生成 `.whole`。

### 4.8 事件时间线(可选)

仅当用户启用“事件时间线”玩法时使用,页面位于 `more/event-timeline/index.html`,包含时间轴与事件轴两个视图;数据契约与完整模板见 [event_timeline.md](event_timeline.md)。沿用既有主题、布局、面包屑与安全渲染规则,不新增依赖。

**时间轴(事件首尾)**: 使用有序列表或表格,每条显示标题、`<time datetime>` 起止、持续、与上一事件空档、重叠;可选用数值型 CSS 自定义属性画比例条,并给出文字等价物。禁止用条长暗示重要性。

**事件轴(多段区间)**: 每个事件一个 `<article>`,内部 `<ol class="event-intervals">` 列出各 interval 的起止、与上一段间隔、消息数与片段链接;多段条必须有文字列表等价物,不得只用颜色区分。

**完整片段**: 放在 `<details>` 或可见 `<pre>` 中,保留原始换行与全部文本,不得截断;按 4.6 的 `.time-group` 聊天式分组,组首只显示一个本地时间,组内每条只显示发送者别名与原文,不显示 `message_id` 或派生 ID。数据契约中的 `message_id`、`timestamp_*` 字段仍保留在 `events.json` 与内部记录;页面回查属性和锚点可保留但不可见。片段必须 HTML 转义,不得作为原始 HTML 注入。

**可访问性**: 时间用 `<time datetime="UTC ISO">` 并附本地可读文本;事件起止保留到分钟或日期即可,不显示毫秒;逐条消息不重复时间或 ID。折叠摘要说明条数与时间段;打印时展开 details;重叠/空档信息不得只靠图形。

**敏感内容**: 沿用 4.3 与 4.4 的警告块;`.pure` 不生成敏感事件节点或数据副本。

**数据自足**: 页面所需的 `events.json` 副本必须位于同目录 `more/event-timeline/events.json`,由页内相对引用;不得指向 `.output/event_timeline/` 等内部原文件或其他形式。

### 4.9 纯文本玩法页面(人物名片、聊天数据海报、名言提取)

仅当用户启用对应玩法时生成: `more/person-cards/index.html`、`more/chat-poster/index.html`、`more/maxims/index.html`。三个页面均为静态、非交互输出,沿用既有主题、面包屑与安全渲染规则;完整口径见 [text_plays.md](text_plays.md)。

- **人物名片**: 每张名片对应一个被选中生成的发送者(默认全体合格人类发送者;用户指定焦点或范围时按指定范围生成),使用 `<article class="person-card">`,顶部只原样显示一次 [text_plays.md](text_plays.md) 2.1 的完整规范声明,不得省略、改写或在边界区块重复全文。区块为参与概况、语言表达、口头禅候选、交流方式、话题参与、代表片段、边界与缺口。代表片段按 4.6 的 `.time-group` 聊天式呈现,组内不显示时间或 ID;不得使用头像、照片、贴图或外部图片;文本与表格为主。
- **聊天数据海报**: 一张可打印的静态信息页,采用总览数字卡、表格、CSS 柱状或 SVG 热力矩阵;每个图形必须有文字等价的表格或列表;颜色不是唯一区分;不新增玩法交互控件(按钮、输入框、滑块、投票等);既有主题切换按钮与 theme.js 除外;不依赖 JS 展示核心数据。
- **名言提取**: 每条名言一个 `<article>`,依次呈现原话(逐字,`<blockquote>` 或 `<pre>`)、发言人别名、按需的人类可读时间(日期或到分钟,不显示秒级时间与时区后缀)、语境、“AI 生成释义”独立块、确定性与边界。页面不显示 `message_id`、`quote_id` 等内部 ID;`message_id`、`quote_id`、`time_local` 等数据字段仍保留在 JSON 与内部记录以便回查。原话与释义必须视觉上明确分开;释义块要带可见的“AI 生成”标签与规范声明,不得伪装成原意。
- 三个页面均只用文本字段,不嵌入媒体资源;禁用 `v-html` 与原始聊天 HTML;动态值必须转义。打印时保持可读。首页入口仅启用时出现,指向对应相对路径。
- **数据副本**: 名言页的 `maxims.json` 副本必须位于同目录 `more/maxims/` 并由页内相对引用;三个页面不得引用内部产物或外部数据源。

### 4.10 数据可视化与文字等价物

适用于排行条、统计图、事件与时间轴比例条、CSS 柱状、SVG 热力矩阵及一切用图形表达数据的部件;具体玩法的口径与模板以 [play_statistics.md](play_statistics.md)、[event_timeline.md](event_timeline.md)、[text_plays.md](text_plays.md) 为准。本节只规定视觉与可读性。

- **图以载数。** 图只表达已有统计,不产生新结论;优先用表格,只有长度或位置比较确能帮助理解时才配图。排名与比较用同一基线和同一长度尺度;时间趋势标注粒度;份额类别不超过 5 类时才考虑环图,否则用条形。不得以条长、面积或颜色强度暗示重要性、情绪或人格判断。
- **文字等价物必需。** 每张图配数据表或紧邻的文字列表,含指标名、单位、分母/口径与时间窗;`figcaption` 只作标题与摘要,不得代替数据表或数值列表;没有表时也要在紧邻的列表或 `<details>` 中逐项列出数值、单位与口径。SVG 用 `title`/`desc`,或 `role="img"` 加 `aria-labelledby` 指向可见标题与摘要;纯装饰元素加 `aria-hidden="true"`。不得只给无角色的普通 `div` 加 `aria-label` 充当名称,更不得用 `aria-label` 代替可见数值。
- **静态可读,不依赖交互。** 数值直接标注或由文字表格给出;不得让 hover/focus 才出现的 tooltip、可切换图例或 JS 才能展开的图形承载唯一数据;不为图表引入图表库、CDN、在线字体或玩法控件;核心图表与数值不依赖 JS 生成。
- **颜色不是唯一编码。** 系列除颜色外还要有直接标签、位置、线型或纹理;语义色(`success`、`warning`、`danger`)同时配文字。数据图形与背景至少 3:1,数据标签文字至少 4.5:1,明暗主题分别验证(2.3)。
- **标注与刻度。** 轴、单位、刻度清楚且不拥挤;小数据集直接标值;数字、日期、百分比格式一致;柱形从零基线开始,不得截断尺度夸大差异;跨图比较使用同一尺度或明示差异。排行按 `N_H` 排序、并列与覆盖率属于内容契约,视觉不得隐藏。
- **空与不足。** 无数据、未达门槛或分母为 0 时用纯文本说明原因与影响范围;不画空坐标轴、空图例或 0 值条形,不把缺失或失败画成 0。长中文标签用横向条形,不要旋转 90 度。
- **响应式与打印。** 窄屏可改为纵向排列或在可聚焦的滚动容器内呈现,不裁掉轴标签与直接值;移动端隐藏装饰条时保留全部文字数据。打印保留图、图注与数据表,避免关键标注被分页切开。
- **动效。** 图表不设入场动画;数据首次绘制即完整可读。若保留量值条的 `scaleX` 动效,时长取 `--motion-measure` 并遵守 `prefers-reduced-motion`。

### 4.11 证据边注(可选)

“边注卷宗”的记忆点,只在有真实口径、样本量、时间窗或主要限制时使用;每节最多一条、1-3 行,没有可靠信息就省略。边注是真实文本节点,不用 `::before` 生成,也不写“本节很重要”之类的空话。正文颜色用 `--text`,不用 `--text-muted`。

```html
<section class="dossier-section">
    <aside class="margin-note"><span class="margin-note__label">口径</span>n=… / 时间窗 …</aside>
    <div class="section-body"><h2>…</h2><p>…</p></div>
</section>
```

```css
.dossier-section {
    display: grid; grid-template-columns: var(--rail-width) minmax(0, var(--measure));
    column-gap: var(--space-md); align-items: start;
}
.dossier-section > .section-body > :first-child { margin-block-start: 0; }
.margin-note {
    padding-inline-start: var(--space-md); border-inline-start: 1px solid var(--border-strong);
    color: var(--text); font-size: var(--font-small); line-height: 1.6;
    font-variant-numeric: tabular-nums lining-nums;
}
.margin-note__label { display: block; margin-block-end: var(--space-xs); font-weight: 650; }
@media (max-width: 1023px) {
    .dossier-section { display: block; }
    .margin-note { margin-block-end: var(--space-sm); padding-inline-start: 0; border-inline-start: 0; }
}
```

无法稳定产出 `.dossier-section` 包裹层时,宁可在 H2 前放普通小段说明或省略边注,不要用绝对定位或伪元素伪造。

### 4.12 敏感内容大赏

仅在用户主动要求开启敏感内容大赏时生成 `html/.sensitive/` 与 `html/.parts/`。展示深度由启动字段 `sensitive_award_detail` 决定,页面与 `output_manifest.json` 的 `sensitive_award.detail_mode` 必须等于用户明确选择;两模式不得混淆,也不得默认只分类。这是给使用者本人查看、核对、回看的展示玩法,不是默认公开的“安全分享包”。沿用既有主题、布局、面包屑、响应式与安全渲染规范,不增加外部依赖、CDN、在线字体或外链按钮。

- **`full_details`(完整内容):** `.sensitive/` 按用户所选敏感范围逐条展示实际敏感原文、链接文本、上下文等真实细节(内部 ID 只可存 data-* 等非可视属性),不得用类别、数量或 AI 概括替代原文,也不做内容去细节式脱敏。每条敏感内容使用独立 `<details class="sensitive-block" data-sensitive="true">` 与可见 `summary` 警告(危险块样式见 4.3);原文必须 HTML 转义,不执行原始 HTML/脚本,外部链接只显示为文本、不渲染为可点击的 `<a>`。回链只用本形式目录内相对链接或裸 `#id`,不指向其他形式或 `.output` 内部文件。身份显示仍按 `display_identity`(默认别名或用户授权的真实身份),与内容深度是两个独立维度。`.parts/` 的敏感分块同样含原文细节。
- **`categories_only`(分类概览):** 仅在用户明确选择后生成,只列类别、计数、位置等索引,不展示敏感原文细节;页面显著位置标注“按用户选择,仅分类概览”。`.parts/` 的敏感分块同样不含敏感原文。不得把只分类写成默认或“合规要求”。
- **共同要求:** 敏感块逐条独立折叠,不联动;警告文字是真实文本节点,颜色不是唯一线索;不得把 `<details>` 当作保密机制。首页入口仅在启用时出现,指向本形式的相对路径。

---

## 5. 排版规范

### 5.1 标题层级

字号取自 2.1 的 token。每页只有一个 `h1`,标题级别按结构决定,不按视觉大小选级别;`h1`、`h2` 用显示衬线,`h3`、`h4` 用正文无衬线。

```css
h1 { font-size: var(--text-h1); font-weight: 600; margin: 0 0 var(--space-lg); line-height: 1.25; }
h2 { font-size: var(--text-h2); font-weight: 600; margin: var(--section-gap) 0 var(--space-md); padding-block-start: var(--space-md); border-block-start: 1px solid var(--border-strong); line-height: 1.3; }
h3 { font-size: var(--text-h3); font-weight: 600; margin: var(--space-lg) 0 var(--space-sm); line-height: 1.4; }
h4 { font-size: 1em; font-weight: 600; margin: var(--space-md) 0 var(--space-xs); }
.stat-band dd { font-family: var(--font-family-display); font-size: var(--text-stat); font-weight: 600; line-height: 1; letter-spacing: var(--tracking-display); }
.report-cover h1 { max-inline-size: 16em; font-size: var(--text-cover); line-height: 1.12; }
.lede { max-inline-size: var(--measure); font-size: var(--text-lede); line-height: 1.65; color: var(--text); }
main :where(p, li) { max-inline-size: var(--measure); }
:where(h1, h2, h3, h4) { text-wrap: balance; scroll-margin-block-start: var(--space-lg); }
:where(h1, h2, h3, h4, p, li, th, td, summary, .breadcrumb, .leaderboard-name) { overflow-wrap: anywhere; }
:where(time, td.num, th.num, .leaderboard-count, .margin-note) { font-variant-numeric: tabular-nums lining-nums; }
```

- 封面标题上限约 64px、内页 H1 上限约 44px,与 17px 正文形成级差;H3 约 20px 只作小一级结构标题;正文、表格与图注不用超大字重对比。
- `--measure: 40em` 只限制段落、列表与引文;表格、图表与首页封面可用完整容器宽。正文左对齐,不两端对齐;不给中文正文加宽字距。
- 统计大数可用 `.stat-band dd`(显示衬线 + `--text-stat`),数字与单位之间保留原文口径;不要为排版改动原值、分母或时间窗。

### 5.2 表格

表格必须是原生 `<table>`;每张表配 `caption` 与 `th scope`。可能溢出的表外包 `.table-scroll`,给它可读名称并允许键盘聚焦;不得对 `table` 设置 `display:block`,也不要用 `display:block` 假装响应式。

```html
<div class="table-scroll" role="region" aria-label="成员消息量统计" tabindex="0">
    <table>
        <caption>成员消息量统计(前 10 名;分母 N_H=...)</caption>
        <thead>
            <tr><th scope="col">排名</th><th scope="col">成员</th><th scope="col" class="num">消息数</th></tr>
        </thead>
        <tbody>
            <tr><th scope="row">1</th><td>用户A</td><td class="num">2638</td></tr>
        </tbody>
    </table>
</div>
```

```css
.table-scroll {
    max-width: 100%; overflow-x: auto; overscroll-behavior-x: contain;
    margin: var(--space-md) 0; -webkit-overflow-scrolling: touch;
}
.table-scroll:focus-visible { outline: 2px solid var(--focus-ring); outline-offset: 2px; }
.table-scroll table { margin: 0; }
table { width: 100%; border-collapse: collapse; font-size: var(--font-small); }
th, td { padding: 10px 14px; text-align: left; border-bottom: 1px solid var(--border); }
th { background: var(--table-header-bg); font-weight: 600; position: sticky; top: 0; z-index: var(--z-sticky); }
tr:hover td { background: var(--hover-bg); }
```

- `caption` 放表格上方,说明指标、单位与必要分母;动态文本与 `aria-label` 来自固定模板或已转义文本。
- 数字列加 `class="num"`(或 `data-numeric`)接收 `tabular-nums`;不要用 `white-space:nowrap` 把超长数值或别名撑出页面,优先换行、横向滚动,不隐藏列或把字缩到 14px 以下。

### 5.3 代码块

```css
pre {
    background: var(--code-bg); color: var(--pre-color);
    padding: 16px 20px; border-radius: var(--radius-md);
    overflow-x: auto; font-size: 0.88em; line-height: 1.6;
    margin: var(--space-md) 0;
}
code {
    background: var(--code-bg); color: var(--code-color);
    padding: 2px 6px; border-radius: var(--radius-xs); font-size: 0.9em;
}
pre code { background: none; padding: 0; color: inherit; }
```

### 5.4 链接与焦点

正文链接默认必须有下划线,不能只靠颜色区分;悬停用更容易辨认的线宽,而不是显示或隐藏下划线。卡片、按钮与目录等本身可辨认的链接可在各自规则里显式去下划线。

```css
a { color: var(--link); text-decoration: underline; text-decoration-thickness: 0.06em; text-underline-offset: 0.18em; }
a:hover { color: var(--link-hover); text-decoration-thickness: 0.12em; }
:where(a, button, summary, [tabindex]):focus-visible {
    outline: 2px solid var(--focus-ring);
    outline-offset: 2px;
}
```

焦点轮廓不得被 `outline:none` 吞掉;焦点环不能藏在固定栏或被裁切的容器外;`--focus-ring` 对背景至少 3:1(本规范取 `--link`)。

---

## 6. 媒体嵌入

报告中引用媒体文件时,必须使用 HTML 标签(`<img>`、`<audio>`、`<video>`),不能用纯文本占位符。固定一个维度到 `min(360px, 50vw)`,另一维度 `auto` 保持比例;有真实宽高时写 `width`/`height` 属性或 `aspect-ratio` 预留空间。所有媒体引用使用相对路径。

报告正文与分类页内嵌媒体;`html/.whole/chat.html` 的逐条消息清单用安全链接而不是嵌入是显式例外(避免单页过大)。

**纯文本玩法例外:** 上述媒体嵌入规则只适用于既有报告与页面;[text_plays.md](text_plays.md) 规定的三个纯文本玩法(人物名片、聊天数据海报、名言提取)不读取、不嵌入媒体、头像或图片。

**图片：**
```html
<img src="resources/images/photo.jpg" alt="描述"
     style="max-width: min(360px, 50vw); height: auto; border-radius: var(--radius-md);">

<!-- 竖图或长图: 限制高度,宽度 auto -->
<img src="resources/images/tall.jpg" alt="描述"
     style="max-height: min(360px, 50vw); width: auto; border-radius: var(--radius-md);">
```

**音频：**
```html
<audio controls style="max-width: min(360px, 50vw); width: 100%;">
    <source src="resources/audio/voice.mp3" type="audio/mpeg">
</audio>
```

**视频：**
```html
<video controls style="max-width: min(360px, 50vw); border-radius: var(--radius-md);">
    <source src="resources/video/clip.mp4" type="video/mp4">
</video>
```

**Markdown 中的写法：** 在 md 文件中直接写 HTML 标签,不用 `![alt](url)` 语法(无法控制尺寸)。

**善用原始媒体：** 报告正文引用聊天原文时,如果原始消息包含图片/音频/视频,应主动将对应媒体嵌入(三个纯文本玩法与 `.whole/chat.html` 的消息清单除外)。纯文本玩法页面不得嵌入任何媒体。

**选择性迁移：** 只有实际被报告引用的媒体文件才从 `data/` 迁移到对应 `.xxx/` 形式目录的 `resources/` 下。各 `.xxx/` 各自独立迁移,不共享 `resources/`。

---

## 7. 页面生成模式

本节是 `static` 路线的生成模式;`vitepress` 路线使用 `.output/vitepress/sites/<name>/` 源与 VitePress 构建,以 Markdown 管线加自定义 Vue 组件实现同样的页面与组件语义,不调用以下 Python 转换脚本。

### 7.1 Markdown → HTML 转换

使用 `markdown` Python 库,配合扩展：

```python
EXTENSIONS = ["tables", "fenced_code", "toc", "nl2br", "sane_lists", "smarty"]
```

在单次替换中保留原有 `<p>` 与 `<strong>` 的配对,只包住受控引用块的外层;不要用替换串新开 `<p>`:
```python
html = re.sub(
    r'<blockquote>\s*(<p>\s*)<strong>高危提醒</strong>(.*?)</blockquote>',
    r'<div class="danger-block" role="note">\1<strong class="danger-title">高危提醒</strong>\2</div>',
    html, flags=re.DOTALL,
)
```

此替换只处理生成器自己的受控 Markdown,不是 HTML 净化器,不得拿聊天原文匹配后赋予危险样式;普通引用块不得被它误伤。

### 7.2 分类名自动检测

```python
DEFAULT_CAT_NAMES = {
    "analyse": "统计分析",
    "report": "综合报告",
    "topic": "话题专题",
    "personality": "沟通行为画像",
}
```

运行时扫描目录,未知分类名直接用目录名。

### 7.3 页脚

页脚只使用体系内文本或体系内相对链接,不得配置任何外部链接(含 http(s)、`mailto:` 等),也不得提供外部链接开关或默认外部链接。页脚不得指向其他形式目录、`.output` 内部产物或外部数据来源,也不得写 `stats_path` 或数据来源标注。

```html
<footer>
    <p>报告说明文本,或指向本体系页面的相对链接。</p>
</footer>
```

页脚沿用普通正文链接的样式与 44px 目标要求;无链接时仅使用可见文本。不得在页脚用 URL 文本、自动链接或二维码暗示外部地址。

---

## 8. 首页设计

### 8.1 私聊首页

大标题显示双方昵称(如“张三 & 李四 的聊天分析”)。页首按顺序为: 可省略的真实导语(`.lede`)、3-5 个带单位与必要分母的统计摘要、报告分类链接。不要 `min-height: 100vh` 的营销首屏、口号或新增 CTA。

### 8.2 群聊首页

大标题显示群聊名称。页首按顺序为: 可省略的真实导语、3-5 个带单位与必要分母的统计摘要、TOP N 排行榜、报告目录。

- **TOP N 排行榜** — 细线平表 + 纯 CSS 量值条(4.2),前三名只用字重与少量 `--accent`,点击跳转沟通行为画像;排序须按 `N_H` 并处理并列与覆盖率
- **报告分类链接** — analyse/、report/、topic/、personality/ 等入口,用真实文字条目与细线分组
- **more/ 链接(按需)** — 仅展示 Phase 0 用户选择的 more/ 页面
- **事件时间线入口(按需)** — 仅用户启用事件时间线时显示,指向 `more/event-timeline/index.html`;私聊首页同样增加该入口。

### 8.3 Magazine 布局首页

Magazine 首页双栏只用于互相独立的分类入口;每项用上方一条细线、较大的衬线标题和真实说明,不要 `box-shadow` 或悬停上移。内页仍回到与 Standard 相同的单栏阅读网格。

```css
.magazine-grid {
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--space-lg); margin: var(--space-lg) 0;
}
.magazine-card {
    display: block; padding: var(--space-md) 0 var(--space-lg);
    border-block-start: 1px solid var(--border-strong);
    text-decoration: none; color: var(--text);
}
.magazine-card:hover { border-block-start-color: var(--accent); }
.magazine-card h2 { margin-block-start: var(--space-sm); }

@media (max-width: 767px) {
    .magazine-grid { grid-template-columns: 1fr; }
}
```

---

## 9. 样式文件组织

`static` 路线的每个 `.xxx/` 形式目录(`.full/`、`.pure/`、`.parts/`、`.whole/`、`.sensitive/`)下的 `.assets/` 包含：

```
.assets/
├── style.css    ← 主样式（变量 + 布局 + 组件 + 响应式 + 排版）
└── theme.js     ← 主题初始化、切换与 beforeprint/afterprint 处理
```

**默认做法：** `.assets/theme.js` 在 `<head>` 中**同步**引用,`style.css` 通过 `<link>` 引用,两者都从当前形式目录的 `.assets/` 取。同级目录页面引用 `".assets/style.css"`,子目录页面引用 `"../.assets/style.css"`,按页面深度调整相对路径。所有页面共用同一份 `theme.js`,不再为每页内联复制;只有在宿主不能引用独立资源文件时才允许内联,且必须使用同一段代码、同一初始化次序与同一按钮语义,并在交付说明写明限制。

多个页面生成时,把 `style.css` 与 `theme.js` 复制到每个选中的形式目录各自的 `.assets/` 下;不要把资源跨形式目录硬链接或使用绝对路径。

资源 URL 必须由页面深度计算(统一 helper 或 `asset_prefix`),不得把根页的字面路径复制到每个页面。子目录页照抄根页的 `.assets/style.css` 或 `index.html` 时,目标会解析到不存在的子目录资源,该页退回浏览器默认浅色并出现悬空引用;必须逐页解析全部 `href`/`src`,0 条悬空。返回首页与分类索引的相对链接同理。共享 `style.css` 还必须包含 `.msg`、`.sender`、`.time-group`、`.time-header` 及页面壳、表格等选择器,完整长页也复用同一页面壳;不得只给根页样式而长页缺选择器。

`vitepress` 路线的组件与样式源码位于 `.output/vitepress/sites/<name>/.vitepress/theme/`,包含自定义主题入口、Layout、报告组件与 CSS;构建后发布到 `.output/html/<形式>/assets/`,可带哈希但引用必须相对。其主题变量、布局、组件样式、打印规则与降级行为必须与上述 `static` 的 `.assets/style.css` 加 `.assets/theme.js` 达成同一套视觉与交互验收,不要求同文件名或同实现方式。

---

## 10. 可访问性与稳健性基线

以下为必须项,完整适用于 `static` 与 `vitepress` 两条路线,不是 `static` 的加分项。实现片段见 3.2、4.x 与 5.x。`vitepress` 默认主题已内建的部分也要按本规范验证;不足、不符或缺失之处必须由自定义主题与组件补齐,不能仅在交付说明中写明差异或省略(实现方式见 [html_output_routes.md](html_output_routes.md) 3.7 节)。

### 页面、语义与键盘

- 每个页面以 `<!doctype html>` 开始,`<html lang="zh-CN">` 使用实际语言,head 含 `<meta charset="utf-8">` 与 `<meta name="viewport" content="width=device-width, initial-scale=1">`,不得禁止缩放。
- 两条路线的每个页面都使用 3.2 的同一页面外壳语义: body 的第一个可聚焦元素是 `skip-link`,链接到 `<main id="main-content" tabindex="-1">`;使用 `<header>`、`<nav aria-label="...">`、`<main>`、`<footer>` 地标;每页恰有一个 `h1`,标题层级连续不跳级,不能按视觉大小选标题级别。`static` 用手写模板,`vitepress` 由自定义 Layout 与组件输出等价的 DOM 结构与地标,不得沿用默认主题缺少这些要素的外壳。
- 键盘焦点必须可见: 全局 `:focus-visible` 使用 2px `--focus-ring` 外框与 2px 偏移(5.4);不得只写 `outline:none`。Tab 顺序与视觉顺序一致,链接、`button`、`summary` 用原生元素,Enter/Space 可用,不要使用正数 `tabindex`。
- 独立交互目标(主题按钮、按钮、`summary`、TOC 链接、面包屑链接、页脚链接、排行榜条目等)至少 44×44 CSS px,相邻控件间距至少 8px;窄屏不得缩小热区。正文行内链接不强制 44px,但必须有下划线、可聚焦、可点击。
- 主题按钮与脚本采用 2.4 的动作名方案: `<button type="button">` 的可见文字为“暗色”/“浅色”,`aria-label` 随文字变为“切换为暗色主题”/“切换为浅色主题”,**不**使用 `aria-pressed`;若改用固定名称开关则必须固定可见文字并用 `aria-pressed` 表示状态,两种方案不能混用。
- 主题初始化与切换(或 VitePress 自定义主题的等价实现)用 `try/catch` 包裹 `localStorage` 读写;无已保存偏好时读取 `prefers-color-scheme`;`file://` 下各页面 `localStorage` 可能彼此隔离,跨页持久化只能尽力而为。没有 JavaScript 时保持默认浅色且正文、链接、表格与导航仍可读。
- 面包屑使用 `<nav class="breadcrumb" aria-label="面包屑">`;当前页带 `aria-current="page"`,分隔符 `aria-hidden="true"`。移动端用 `.toc-mobile` 保留 Wide 目录入口(3.4),不能只靠隐藏的 TOC。

### 颜色、文字与图形

- 普通正文、链接、按钮与页脚文字相对其背景至少 4.5:1;大号文字至少 3:1;焦点轮廓、数据图形等非文字元素至少 3:1。浅色与暗色主题必须在各自背景上分别复核。本规范 2.3 的色板已按下表口径通过,改色后必须重算并记录;不得以“主题本来如此”豁免。
- 颜色不是唯一编码: 链接除颜色外还要有下划线;系列、状态与警告同时给文字、位置、线型或纹理。正文链接不得用 `a { text-decoration: none }` 去掉唯一线索;卡片、按钮、目录等可辨认入口在其规则中显式去下划线。
- 内容警告使用真实文本节点与可读 `summary`,不得用 CSS `::before` 的 `content` 代替。危险块首部使用 `.danger-title`(4.3);`<details>` 的 `summary` 已是可见警告文案时不要重复叠字。危险块仅用于严重内容,一般敏感内容使用 4.4 的引用块。
- 表格使用原生 `<table>`、`<caption>` 与 `<th scope="col">`/`scope="row"`;宽表放入 5.2 的 `.table-scroll`(可聚焦、有名称、内部横向滚动),不要对 `table` 设 `display:block`。数字列用 `tabular-nums`。
- 图片提供有意义的 `alt`(装饰图用空 `alt=""`),使用 `loading="lazy"`、`decoding="async"`,有真实宽高时写 `width`/`height` 或 `aspect-ratio` 防布局跳动;音视频提供 `controls` 与文字说明;缺失媒体用文本说明。三个纯文本玩法不嵌入任何媒体。
- 图表按 4.10: 有可见标题与文字等价物、直接标注、零基线、颜色非唯一、空数据有原因;不得让 hover 才可见的 tooltip 承载唯一数值。
- 长页可用 `content-visibility:auto` 与懒加载减少初始渲染成本,但不得隐藏或跳过必要内容,不得让打印、查找或锚点目标丢内容。

### 动效、打印与降级

只有 4.2 的量值条与 4.10 允许的 `scaleX` 动效以及颜色过渡可以存在;不要过渡 `width`、`height`、`top`、`left` 等布局属性,也不需要入场、视差或滚动触发动画。至少提供:

```css
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
    }
}
```

- 必须提供 `@media print` 规则: 打印是白底深墨的纸面校样,不是第六套主题;暗色主题打印时也要覆盖为浅色。隐藏主题按钮、skip link、面包屑、主题导航与 TOC;正文、表格与代码用可用宽度;表头跨页重复;避免 `tr`、`pre`、`blockquote`、`figure` 在关键位置被分页拆开。
- 仅靠 CSS 不能保证关闭的 `<details>` 被打印展开;`static` 2.4 的完整 `theme.js` 已包含 `beforeprint` 临时设置 `open = true` 并记录、`afterprint` 后恢复的代码,不要删去或另写成第二份;`vitepress` 自定义主题须用组件或打印事件实现同样的展开与恢复。

```css
@media print {
    :root, [data-theme="dark"] {
        color-scheme: light !important;
        --bg: #fff; --surface: #fff; --surface2: #f2f2f2;
        --text: #000; --text-muted: #333; --link: #000; --link-hover: #000;
        --accent: #000; --on-accent: #fff; --danger: #000; --success: #000; --warning: #000;
        --border: #999; --border-strong: #666; --table-header-bg: #f2f2f2;
        --code-bg: #f5f5f5; --code-color: #000; --pre-color: #000;
        --blockquote-bg: transparent; --blockquote-border: #666; --focus-ring: #000;
    }
    .page-header, .theme-toggle, .skip-link, .breadcrumb, .toc-sidebar, .toc-mobile { display: none !important; }
    .container, body[data-layout="wide"] .wide-layout { display: block; max-width: none; padding: 0; }
    main :where(p, li) { max-inline-size: none; }
    a { color: #000 !important; text-decoration: underline; }
    a[href^="http"]::after { content: " (" attr(href) ")"; font-size: 0.85em; word-break: break-all; }
    .table-scroll { overflow: visible !important; }
    table { width: 100%; }
    thead { display: table-header-group; }
    tr, pre, blockquote, figure { break-inside: avoid; }
    h1, h2, h3 { break-after: avoid; }
    pre { white-space: pre-wrap; overflow-wrap: anywhere; }
    .dossier-section { display: block; }
    .margin-note { padding-inline-start: 0; border-inline-start: 0; }
}
@page { margin: 16mm; }
```

以上是 `static` 的参考打印规则;`vitepress` 自定义主题必须在自身样式中实现等价规则,类名可不同,打印结果与上述行为一致。

- 不新增玩法交互控件;加载骨架、toast、模态框与多步流程不适用于静态报告。空数据、不适用或未达门槛时用可见文本说明原因与影响范围,不要只留空白图或 0。
- 更完整的不可信输入、转义、路径与隐私要求见 [security.md](security.md)。交付前按第 12 节逐项检查;未检查项写明“未验证”及原因。

---


## 11. VitePress 路线的 Vue 实现

VitePress 路线与 `static` 交付同一份报告型静态网站,完整共用第 1-10 节设计系统与第 12 节验收清单;不存在较低的 VitePress 视觉标准。VitePress 默认主题只是可用的构建骨架: 仅启用默认主题、只覆写品牌色、只配置导航或侧栏都不合格。必须用自定义 Vue 主题、组件或等价扩展实现五主题、四布局、页面外壳、全部报告组件、证据边注、玩法、打印、可访问性与离线阅读。路线、源码与构建契约见 [html_output_routes.md](html_output_routes.md) 第 3 节。

- **主题:** 在 `.vitepress/theme/` 的自定义主题中实现 2.3 的 5×2 色板与 2.4 的切换语义。CSS 变量名可沿用或映射,但最终颜色、对比度与状态必须与所选主题一致;不以默认主题的 `appearance` 或 `--vp-c-brand-*` 品牌色微调代替五主题。
- **布局:** Standard、Wide、Magazine、Compact 全部由自定义 Layout、组件与 CSS 实现,容器宽度、TOC、首页双栏与间距变化须与 3.1 一致;不得用默认文档式布局代替 Standard 或省略其他布局。
- **页面外壳与导航:** 用自定义 Layout 输出 3.2 的语义外壳、skip link、地标与主题控件;`themeConfig.nav`/`sidebar` 可使用,但面包屑、页内 TOC、排行榜、统计大数带、证据边注、`more/` 入口等必须用自定义 Vue 组件或等价安全 Markdown 结构实现。
- **交互与离线:** 2.x alpha 的 `base: './'` 在 `file://` 下不水合,搜索、主题切换等 Vue 交互需在 HTTP(S) 托管验证;离线阅读与相对导航仍须在 `file://` 下满足。若要求 `file://` 下完整交互,必须由自定义主题提供真实可用且经验证的实现,否则按 [html_output_routes.md](html_output_routes.md) 第 4 节处理,不得降格验收。
- **搜索:** 本地搜索不是两条路线的共同必选项;若启用,只能使用浏览器内索引(`themeConfig.search.provider = 'local'` 或等价实现),排除敏感页面或按 `.full/` 同级敏感处理。Algolia 或社区插件须经用户明确知情同意,两条路线都不得引入外部字体、CDN 或第三方脚本。
- **玩法与媒体:** 事件时间线、人物名片、聊天数据海报、名言提取以及媒体嵌入均按 4.x、[event_timeline.md](event_timeline.md) 与 [text_plays.md](text_plays.md) 实现同样结构与声明;VitePress 用 Markdown 表格或固定 Vue 组件渲染,数据文件放 `public/` 并以文本插值读取,不新增交互控件。
- **打印与降级:** 自定义主题须实现 10 节的 `@media print`、`prefers-reduced-motion`、打印前展开 `<details>` 并在打印后恢复、无 JavaScript 时正文与导航仍可读;组件生命周期与打印事件可替代 `theme.js`,但行为验收一致。
- **安全:** VitePress 把 Markdown 编译为 Vue 单文件组件,原始 HTML 与 `{{ }}` 插值会被当作模板或代码处理。不得把聊天原文、昵称、标题或文件名写入模板源;必须转义或以固定组件文本插值渲染;禁止 `v-html`;禁止把不可信文本拼成 `<script setup>`、指令或组件名。详见 [security.md](security.md) 与 [html_output_routes.md](html_output_routes.md) 3.7 节。
- **请求与生效:** 清单按 [html_output_routes.md](html_output_routes.md) 3.9 的 `design.requested` / `design.effective` 记录请求值与实际生效值,不得另造字段。两条路线都必须真实实现用户选定的布局与主题,`design.effective` 必须等于 `design.requested`;用户明确同意变更后,`requested` 须更新为变更后的当前值;不得把 VitePress 的 effective 预设为默认主题值。`design.custom_theme` 仅在有真实自定义主题源码与浏览器证据时为 `true`;`design.differences` 只记录用户明确同意后的实际差异,不能为未实现设计开脱。

---

## 12. 交付前 UI 验收清单

逐项自查并记录能否通过;任一必须项不通过,不得把 HTML 标为合格。自动校验与浏览器人工检查分开记录,未检查项写明“未验证”及原因。本清单不替代 [security.md](security.md) 的安全与隐私检查;人类向展示文本与跨页主题一致性的验收同时按 [presentation_guide.md](presentation_guide.md) 第 4.2 节与 [validation_examples.md](validation_examples.md) 第 9 节执行。

### 路线、文件与依赖

- [ ] 路线与用户所选一致且不存在默认路线: `static` 不依赖 Node,手写全部产物;选择 `vitepress` 时按 [html_output_routes.md](html_output_routes.md) 完成源、自定义主题、构建与发布。
- [ ] 两条路线抽样页面都没有外部请求: 无 CDN、无在线字体、无 `@import`、无第三方脚本、无外部数据请求;CSS、JS 与媒体都在当前形式目录内使用相对路径,不跨形式目录引用;无绝对路径、`../` 越界与 `file://` 字符串。页面、数据文件、页脚与说明块不出现内部产物名或外部数据来源标注;`stats_path` 不在交付正文。
- [ ] 入口与资源齐全: `static` 含 `.assets/style.css`、`.assets/theme.js` 与 `resources/`;`vitepress` 含自定义主题生成并生效的 `assets/` 与 `resources/`;已启用的 `more/` 页面齐全并可从首页到达;只为已启用玩法生成入口;纯文本玩法页没有媒体、头像、图片或 OCR。
- [ ] 仅复制该形式目录到全新空目录(无 `.output` 其余文件、无 `data/`、无依赖、无网络、无构建产物),再挂到 nginx 任意子路径,逐页核对全部 `href`/`src`/`srcset`/`poster`、`<link>`/`<script>`/`<img>`/`<audio>`/`<video>`/`<iframe>` 与 CSS `url()`/`@import` 的目标均在形式根内且存在;无悬空引用、无外部请求;所有数据、数字、引文与文字等价表来自同一体系。
- [ ] 生成后对体系目录 grep 并解析检查: `chat_stats.json`、`normalized.jsonl`、`conversion_report.json`、`deep_analysis.json`、`README.ai.md`、`output_manifest.json`、`validation.json`、`scripts/`、`.cache/` 等内部产物名零命中;`../` 候选逐个 resolve 后不得越出体系根;`../` 在子目录内回指根是允许的,越界才是失败。
- [ ] 没有任何外部链接(含 http(s) 与 `mailto:` 等,含页脚);`.full`、`.pure`、`.whole` 等任何形式之间没有链接、按钮、占位或资源引用。
- [ ] 每页共用 3.2 的页面外壳: `<!doctype html>`、实际 `lang`、`meta charset`、viewport、唯一 `h1`、`header`/`main#main-content`/`footer`;skip link 是首个可聚焦元素且聚焦时可见。
- [ ] 面包屑是 `<nav class="breadcrumb" aria-label="面包屑">`;当前页带 `aria-current="page"`;分隔符 `aria-hidden="true"`;页面内 id 唯一,TOC 目标全部存在。

### 可访问性、键盘与状态

- [ ] 所有链接、按钮、`summary` 可用 Tab 到达,顺序与视觉一致,Enter/Space 有效;每个可聚焦元素有可见的 2px `--focus-ring` 轮廓,没有被 `outline:none` 吞掉。
- [ ] 主题按钮采用 2.4 的动作名方案: 可见文字与 `aria-label` 一致,无 `aria-pressed`;若采用固定名称开关则固定可见文字并用 `aria-pressed` 表示暗色启用,两种方案未混用。
- [ ] 主题在首次绘制前生效且无明暗闪烁: `static` 的 `theme.js` 在 `<head>` 同步加载;`vitepress` 由自定义主题实现等价的首绘前主题设置、持久化与降级;两条路线 `localStorage` 抛错不影响页面,无已保存偏好时跟随 `prefers-color-scheme`,无 JavaScript 时正文、表格、链接与导航仍可读。
- [ ] 主题按钮、主按钮、`summary`、TOC/面包屑/页脚链接、排行榜条目等独立目标实测至少 44×44 CSS px(375px 与 1440px 都是),相邻间距至少 8px;行内正文链接有下划线。
- [ ] 内容警告的“高危提醒”是真实文本节点(如 `.danger-title`)而非 `::before`;`details` 的 `summary` 写明条数或时段;颜色不是链接或状态的唯一线索。
- [ ] 无数据、未达门槛或不适用时有可见文字原因与影响范围,不是空白图、空图例或 0;没有新增筛选、排序按钮、滑块、悬停图例等玩法控件。

### 颜色、图表与对比度

- [ ] 浅色与暗色主题都在各自背景上实际检查;正文、链接、按钮、页脚文字至少 4.5:1,大号文字至少 3:1,焦点轮廓与数据图形至少 3:1;修改主题色后按 2.3 重算,未用“主题本来如此”豁免。
- [ ] 所有颜色来自主题字典或 CSS 变量,没有游离的 `#fff` 或硬编码主题色;accent 填充按钮文字使用 `var(--on-accent)`;媒体与圆角使用 token。
- [ ] 每个图有标题、可见摘要与 table/列表文字等价物(含单位、分母、时间窗);柱形从零基线,直接标注数值,轴与单位清楚;颜色不是唯一编码;不依赖 hover tooltip;装饰性图形 `aria-hidden="true"`,有信息图形有 `role="img"` 与可见标签。

### 布局、排版与响应式

- [ ] 所选布局生效并符合 3.1: Standard 880px;Wide 1200px 且 ≥1024px 才显示右侧 TOC,更窄时 `.toc-mobile` 或面包屑可导航;Magazine 首页窄屏单列;Compact 只缩间距不缩字号。
- [ ] 在约 1440、1024、768、375px 宽度检查: 页面本身无横向滚动条;宽表只在可聚焦的 `.table-scroll` 内滚动,`table` 仍为原生表格;长标题、长别名与 URL 换行不溢出,主题按钮不遮标题。
- [ ] 浏览器缩放至 200% 时内容不丢失,标题、TOC、表格仍可到达;正文计算字号不小于 16px(本规范 17px),`--measure: 40em` 生效,表格、图与代码可用容器全宽。
- [ ] 标题层级连续且用 5.1 的 token;数字列、时间、排行榜数量与边注使用 `tabular-nums`;没有把正文降到 `--text-muted`、浅灰正文、300 字重或小于 12px 的正文。
- [ ] 页面只使用“边注卷宗”方向内的装饰: 无渐变大字、玻璃卡、全页纸纹或假印章,无卡片套卡片,无奖牌/皇冠,无为了留白隐藏统计数量或分母;边注只有真实口径时才出现。

### 动效与打印

- [ ] 只有 4.2/4.10 允许的量值条 `scaleX` 与颜色过渡,时长使用 `--motion-fast`/`--motion-measure`;不存在 `width`/`height` 过渡、入场 stagger、视差、数字滚动或卡片悬停上移。
- [ ] `prefers-reduced-motion: reduce` 下过渡与动画关闭,量值条与折叠状态仍以最终样式立即可见。
- [ ] 浏览器打印预览: 隐藏主题按钮、skip link、面包屑、TOC;为白底深墨(暗色主题也一样);表格与代码不横向裁切,`thead` 跨页重复,行/引文/图表不裂开;页脚仅体系内文本或相对链接,无外部 URL。
- [ ] 打印前 `details` 被展开,打印后恢复;不依赖 JS 的核心正文与数据在无脚本时仍可读。

### 人类向展示与跨页主题一致性

- [ ] 可见文本、表格列、图注、`summary`、`aria-label`、`title` 与 `alt` 中没有 `message_id`、`event_id`、`interval_id`、`fragment_id`、`quote_id`、`derived:xxxx`、`timestamp_ms`、`timestamp_utc`、`stats_path`、`review_method`、`stratum`、`seed`、`candidate_shortlist` 等内部字段或路径,也没有裸 `N_all`/`N_V`/`N_H`/`N_T`/`N_E`;内部 ID 只在 `data-*` 等非可视属性或锚点中。
- [ ] 引用表没有 `message_id` 列;数字、列名与统计句为人类语言,首次出现解释口径与分母;统一使用“有效消息 35,255 条(占全部记录 99.35%)”这类写法,不是 `N_T=...` 或键值日志。
- [ ] 所有逐条聊天(长页、报告引文、事件片段、人物名片代表片段、名言上下文、敏感上下文)按 4.6 的 `.time-group`: 默认 5 分钟阈值,跨本地日期新组;组首只显示一个本地 `YYYY-MM-DD HH:mm`,组内不重复时间或 ID;不连续片段各自只标开始时间;分析必需的时间保留合理粒度。
- [ ] 逐字引文、原话、AI 生成声明、口径、限制与证据均保留;展示清洗没有改写原文;Markdown 与 HTML 均按 [presentation_guide.md](presentation_guide.md) 第 1、2 节执行。
- [ ] 同一形式全部 HTML 页(含 `more/` 每个玩法、`.sensitive/`、`.whole/` 与长页)共用同一设计源与页面壳、组件、字体和布局;`static` 解析到同一份 `style.css` 与 `theme.js`(内容哈希相同),`vitepress` 解析到同一自定义主题入口、Layout 与共享构建资产(可带哈希);无页面级额外配色、内联颜色、硬编码色或第二套主题。
- [ ] 逐页按页面深度解析全部本地 `href`/`src`,每一条目标都在形式内存在(0 条悬空);子目录页使用 `../.assets/style.css`、`../.assets/theme.js` 与按深度计算的返回链接,未照抄根页字面路径。
- [ ] 共享 CSS 覆盖 `.time-group`、`.time-header`、`.msg`、`.sender`、页面壳、表格等选择器,花括号配平、无未闭合 `@media`;完整长页也使用同一页面壳而不是裸消息流。
- [ ] 每个 `<time>` 都有带时区的 `datetime`;日期组按 `report_timezone` 的本地日历日生成且与组内消息本地日期一致,不按 UTC 日期;全形式共用同一时间格式化器。
- [ ] 页面标题、导航与表头来自人类标签而非目录名(如 `root`、`analyse`);Markdown 表格渲染为真实 `<table>`,渲染后的可见文字没有 `|---`、`|:---:`、管道假表或未展开的 Markdown;`.pure` 与 `.full` 用同一清理规则。
- [ ] `vitepress` 全页使用同一个自定义 Vue 主题源与 Layout,不是只给首页或个别页实现,也没有逐页第二主题或默认主题外观。
- [ ] 每页首绘前同步设置同一主题状态并含 `color-scheme`;每页亮暗 token 完整成对,`more/`、敏感大赏、事件时间线与长页都可切换。
- [ ] 同一浏览器上下文、同源 HTTP 下逐页核对浅色与暗色: 背景色、正文色、链接色等计算值在各页一致;任一页切换后导航到其他页与 reload 仍保持同一主题;同一形式使用同一 `localStorage` 键;无脚本默认浅色可读。`file://` 下跨页保持只作尽力,不得写成必然。
- [ ] 全页验收逐页记录,不可只检查首页或抽样页就写全站通过;未测项写“未验证”。

### 信息架构、标题与导航

- [ ] HTML 的每个选中形式已有用户确认的页面安排预览与页面/标题注册表;默认预算与例外记录见 [information_architecture.md](information_architecture.md)。
- [ ] 逐页最终 DOM 中可见 `h1` 恰好 1 个(含 404、长页与玩法页);VitePress Layout 没有额外输出第二个 h1;`<title>` 含注册表标题但不充当 h1。
- [ ] 经祖先标题路径限定后 h1 至 h4 不重名,同一父标题下的直接子标题唯一;不同父级下的同名小节允许存在。
- [ ] 每页面包屑包含真实祖先链且祖先链接指向正确父级;`aria-current` 只在当前项。
- [ ] 每个“首页”链接的解析目标都是本形式入口,子目录页没有把 `./index.html` 错当首页;首页自身不自指。导航标签与目标注册标题一致,同一导航区的同一目标只出现一次。
- [ ] 从入口沿站内链接能到全部可导航页,且从每个可导航页能回到入口;入口有正常入链。仅目标存在、没有 404 不等于导航正确。
- [ ] 上述结构断言逐页/逐形式写入 `validation.json`(计数、失败页、未验证项);只查链接存在、内部名或禁词不能代替。

### 路线实现与交付说明

- [ ] 若选择 `vitepress`: HTTP(S) 预览中自定义主题实现所选主题、布局与 4.x 报告组件(非默认主题外观,非仅品牌色);检查首绘前主题、打印、可访问性与离线阅读;未用 `v-html`,未授权时无外部搜索、CDN 或第三方脚本;`.pure` 从独立净化源构建;`design.effective` 等于请求(或已有用户明确同意的变更记录)。
- [ ] 失败项与未验证项如实列入交付说明;未把自动校验通过写成人工或屏幕阅读器已验收。

验证方式提示: 静态文件、链接、属性与无障碍标记可用脚本检查;主题、键盘、焦点顺序、打印、缩放、reduced-motion 与读屏语义必须在真实浏览器中人工复核。
