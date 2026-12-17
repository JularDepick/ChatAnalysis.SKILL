# 前端设计规范

> 本文档定义 HTML 输出的完整设计系统。Agent 在 Phase 3 渲染时参照本规范生成 CSS 和页面结构。
> 与 `SKILL.md`(流程定义)、`script_writing_guide.md`(脚本模式)配合使用。

---

## 1. 技术约束

本节设计系统用于 **手写静态路线(默认)**。VitePress 路线的源布局、构建、`base` 与主题/布局限制见 [html_output_routes.md](html_output_routes.md);两条路线共用安全、可访问性与脱敏要求。

- **技术栈：** 手写静态路线为纯 HTML + CSS + JS,零外部依赖(无框架、无 CDN、无字体服务);VitePress 路线在构建期使用 Node.js 与 VitePress,产物仍是静态文件。
- **独立部署：** 每个 `.xxx/` 形式目录完全自包含(手写静态为 `.assets/` + `resources/` + 页面;VitePress 为 `assets/` + `resources/` + 页面),可单独部署到任意静态服务器。
- **相对路径：** 手写静态路线的所有链接、引用使用相对路径,禁止绝对路径、`file://` 协议、硬编码域名;VitePress 路线仅允许由 `base` 配置生成的站点根相对资源路径或 `base: './'` 的相对路径。
- **浏览器存储：** 允许使用 `localStorage` 持久化用户偏好(主题切换);手写静态路线使用 `theme` 键,VitePress 使用自带的 `vitepress-theme-appearance` 键。
- **路线边界:** VitePress 路线不能自动获得本规范的五套主题色板、四套布局、排行榜与面包屑组件;需要自定义 Vue 主题或组件才能近似实现。若要求完全一致,选择手写静态路线。

---

## 2. 设计系统

### 2.1 CSS 变量体系

通过 CSS 变量实现主题切换。所有颜色、间距、圆角均通过变量引用,禁止硬编码色值。

```css
:root {
    /* 布局 */
    --max-width: 880px;          /* 由布局决定 */
    --content-padding: 24px;

    /* 圆角 */
    --radius-sm: 6px;
    --radius-md: 10px;
    --radius-lg: 16px;
    --radius-pill: 999px;

    /* 间距 */
    --space-xs: 4px;
    --space-sm: 8px;
    --space-md: 16px;
    --space-lg: 24px;
    --space-xl: 40px;

    /* 排版 */
    --font-body: 15px;
    --font-small: 13px;
    --font-caption: 12px;
    --line-height: 1.75;
    --heading-weight: 700;
}
```

### 2.2 字体栈

```css
body {
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display",
                 "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    font-size: var(--font-body);
    line-height: var(--line-height);
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
}

code, pre {
    font-family: "SF Mono", "Fira Code", "JetBrains Mono",
                 "Cascadia Code", Consolas, monospace;
}
```

### 2.3 主题色值

5 种预设主题,每种含 light/dark 变体。用户在 Phase 0.3 选择主题,Agent 在运行时生成对应 CSS。

#### Apple(默认)

```python
APPLE_LIGHT = {
    "bg": "#ffffff", "surface": "#f5f5f7", "surface2": "#e8e8ed",
    "text": "#1d1d1f", "text-muted": "#86868b",
    "accent": "#007aff", "accent-hover": "#0056b3",
    "link": "#007aff", "link-hover": "#0056b3",
    "border": "rgba(0,0,0,0.08)", "border-strong": "rgba(0,0,0,0.15)",
    "code-bg": "#f5f5f7", "code-color": "#c0392b", "pre-color": "#6c5ce7",
    "table-header-bg": "#f5f5f7",
    "hover-bg": "rgba(0,0,0,0.03)",
    "shadow": "0 1px 3px rgba(0,0,0,0.06)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.08)",
    "blockquote-bg": "rgba(0,122,255,0.04)", "blockquote-border": "#007aff",
    "success": "#34c759", "warning": "#ff9500", "danger": "#ff3b30",
}

APPLE_DARK = {
    "bg": "#000000", "surface": "#1c1c1e", "surface2": "#2c2c2e",
    "text": "#f5f5f7", "text-muted": "#98989f",
    "accent": "#0a84ff", "accent-hover": "#409cff",
    "link": "#0a84ff", "link-hover": "#409cff",
    "border": "rgba(255,255,255,0.1)", "border-strong": "rgba(255,255,255,0.2)",
    "code-bg": "#1c1c1e", "code-color": "#f48fb1", "pre-color": "#ce93d8",
    "table-header-bg": "#1c1c1e",
    "hover-bg": "rgba(255,255,255,0.04)",
    "shadow": "0 1px 3px rgba(0,0,0,0.3)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.4)",
    "blockquote-bg": "rgba(10,132,255,0.08)", "blockquote-border": "#0a84ff",
    "success": "#30d158", "warning": "#ff9f0a", "danger": "#ff453a",
}
```

#### Nord

```python
NORD_LIGHT = {
    "bg": "#eceff4", "surface": "#e5e9f0", "surface2": "#d8dee9",
    "text": "#2e3440", "text-muted": "#4c566a",
    "accent": "#5e81ac", "accent-hover": "#4c6d94",
    "link": "#5e81ac", "link-hover": "#4c6d94",
    "border": "rgba(46,52,64,0.1)", "border-strong": "rgba(46,52,64,0.2)",
    "code-bg": "#e5e9f0", "code-color": "#bf616a", "pre-color": "#b48ead",
    "table-header-bg": "#d8dee9",
    "hover-bg": "rgba(46,52,64,0.04)",
    "shadow": "0 1px 3px rgba(46,52,64,0.08)",
    "shadow-lg": "0 4px 12px rgba(46,52,64,0.12)",
    "blockquote-bg": "rgba(94,129,172,0.06)", "blockquote-border": "#5e81ac",
    "success": "#a3be8c", "warning": "#ebcb8b", "danger": "#bf616a",
}

NORD_DARK = {
    "bg": "#2e3440", "surface": "#3b4252", "surface2": "#434c5e",
    "text": "#eceff4", "text-muted": "#d8dee9",
    "accent": "#88c0d0", "accent-hover": "#8fbcbb",
    "link": "#88c0d0", "link-hover": "#8fbcbb",
    "border": "rgba(236,239,244,0.08)", "border-strong": "rgba(236,239,244,0.15)",
    "code-bg": "#3b4252", "code-color": "#bf616a", "pre-color": "#b48ead",
    "table-header-bg": "#3b4252",
    "hover-bg": "rgba(236,239,244,0.03)",
    "shadow": "0 1px 3px rgba(0,0,0,0.2)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.3)",
    "blockquote-bg": "rgba(136,192,208,0.06)", "blockquote-border": "#88c0d0",
    "success": "#a3be8c", "warning": "#ebcb8b", "danger": "#bf616a",
}
```

#### Dracula

```python
DRACULA_LIGHT = {
    "bg": "#f8f8f2", "surface": "#f0efe8", "surface2": "#e6e5de",
    "text": "#282a36", "text-muted": "#6272a4",
    "accent": "#9b59b6", "accent-hover": "#8e44ad",
    "link": "#6272a4", "link-hover": "#44475a",
    "border": "rgba(40,42,54,0.1)", "border-strong": "rgba(40,42,54,0.2)",
    "code-bg": "#f0efe8", "code-color": "#ff5555", "pre-color": "#9b59b6",
    "table-header-bg": "#e6e5de",
    "hover-bg": "rgba(40,42,54,0.04)",
    "shadow": "0 1px 3px rgba(40,42,54,0.06)",
    "shadow-lg": "0 4px 12px rgba(40,42,54,0.1)",
    "blockquote-bg": "rgba(155,89,182,0.06)", "blockquote-border": "#9b59b6",
    "success": "#50fa7b", "warning": "#f1fa8c", "danger": "#ff5555",
}

DRACULA_DARK = {
    "bg": "#282a36", "surface": "#343746", "surface2": "#3e4155",
    "text": "#f8f8f2", "text-muted": "#6272a4",
    "accent": "#bd93f9", "accent-hover": "#a87de8",
    "link": "#8be9fd", "link-hover": "#6ed0e8",
    "border": "rgba(248,248,242,0.06)", "border-strong": "rgba(248,248,242,0.12)",
    "code-bg": "#343746", "code-color": "#ff5555", "pre-color": "#bd93f9",
    "table-header-bg": "#343746",
    "hover-bg": "rgba(248,248,242,0.03)",
    "shadow": "0 1px 3px rgba(0,0,0,0.3)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.4)",
    "blockquote-bg": "rgba(189,147,249,0.06)", "blockquote-border": "#bd93f9",
    "success": "#50fa7b", "warning": "#f1fa8c", "danger": "#ff5555",
}
```

#### Gruvbox

```python
GRUVBOX_LIGHT = {
    "bg": "#fbf1c7", "surface": "#f2e5bc", "surface2": "#ebdbb2",
    "text": "#3c3836", "text-muted": "#665c54",
    "accent": "#b57614", "accent-hover": "#9a6412",
    "link": "#076678", "link-hover": "#458588",
    "border": "rgba(60,56,54,0.1)", "border-strong": "rgba(60,56,54,0.2)",
    "code-bg": "#f2e5bc", "code-color": "#cc241d", "pre-color": "#8f3f71",
    "table-header-bg": "#ebdbb2",
    "hover-bg": "rgba(60,56,54,0.04)",
    "shadow": "0 1px 3px rgba(60,56,54,0.08)",
    "shadow-lg": "0 4px 12px rgba(60,56,54,0.12)",
    "blockquote-bg": "rgba(181,118,20,0.06)", "blockquote-border": "#b57614",
    "success": "#98971a", "warning": "#d79921", "danger": "#cc241d",
}

GRUVBOX_DARK = {
    "bg": "#282828", "surface": "#3c3836", "surface2": "#504945",
    "text": "#ebdbb2", "text-muted": "#a89984",
    "accent": "#d79921", "accent-hover": "#fabd2f",
    "link": "#83a598", "link-hover": "#458588",
    "border": "rgba(235,219,178,0.08)", "border-strong": "rgba(235,219,178,0.15)",
    "code-bg": "#3c3836", "code-color": "#fb4934", "pre-color": "#d3869b",
    "table-header-bg": "#3c3836",
    "hover-bg": "rgba(235,219,178,0.03)",
    "shadow": "0 1px 3px rgba(0,0,0,0.3)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.4)",
    "blockquote-bg": "rgba(215,153,33,0.06)", "blockquote-border": "#d79921",
    "success": "#b8bb26", "warning": "#fabd2f", "danger": "#fb4934",
}
```

#### Solarized

```python
SOLARIZED_LIGHT = {
    "bg": "#fdf6e3", "surface": "#eee8d5", "surface2": "#ddd6c1",
    "text": "#657b83", "text-muted": "#93a1a1",
    "accent": "#268bd2", "accent-hover": "#1a6da0",
    "link": "#268bd2", "link-hover": "#1a6da0",
    "border": "rgba(101,124,131,0.1)", "border-strong": "rgba(101,124,131,0.2)",
    "code-bg": "#eee8d5", "code-color": "#dc322f", "pre-color": "#6c71c4",
    "table-header-bg": "#ddd6c1",
    "hover-bg": "rgba(101,124,131,0.04)",
    "shadow": "0 1px 3px rgba(101,124,131,0.08)",
    "shadow-lg": "0 4px 12px rgba(101,124,131,0.12)",
    "blockquote-bg": "rgba(38,139,210,0.06)", "blockquote-border": "#268bd2",
    "success": "#859900", "warning": "#b58900", "danger": "#dc322f",
}

SOLARIZED_DARK = {
    "bg": "#002b36", "surface": "#073642", "surface2": "#094856",
    "text": "#839496", "text-muted": "#586e75",
    "accent": "#268bd2", "accent-hover": "#4aa3e0",
    "link": "#2aa198", "link-hover": "#44b0a7",
    "border": "rgba(131,148,150,0.08)", "border-strong": "rgba(131,148,150,0.15)",
    "code-bg": "#073642", "code-color": "#dc322f", "pre-color": "#6c71c4",
    "table-header-bg": "#073642",
    "hover-bg": "rgba(131,148,150,0.03)",
    "shadow": "0 1px 3px rgba(0,0,0,0.3)",
    "shadow-lg": "0 4px 12px rgba(0,0,0,0.4)",
    "blockquote-bg": "rgba(42,161,152,0.06)", "blockquote-border": "#2aa198",
    "success": "#859900", "warning": "#b58900", "danger": "#dc322f",
}
```

**Python → CSS 注入：** Agent 在运行时根据用户选择的主题,调用 `build_css(theme_name)` 生成完整 CSS 字符串,写入 `.assets/style.css`。主题变量通过 `:root` 和 `[data-theme="dark"]` 选择器注入。

### 2.4 主题切换

以下实现用于手写静态路线。VitePress 路线使用默认主题的 `appearance` 与 `.dark` 类,不得把 `data-theme`/`theme` 脚本直接注入 VitePress 页面;配色映射见 [html_output_routes.md](html_output_routes.md) 3.7 节。

手写静态路线的每个页面必须包含无闪烁的主题初始化和切换按钮。

**Head 中(可见内容之前)：**
```html
<script>
(function() {
    var t;
    try { t = localStorage.getItem('theme'); } catch (e) {}
    if (!t) t = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', t);
})();
</script>
```

**切换按钮(固定右上角)：**
```html
<button class="theme-toggle" id="themeToggle" type="button">暗色</button>
```

```css
.theme-toggle {
    position: fixed; top: 16px; right: 16px; z-index: 1000;
    padding: 8px 14px; border: 1px solid var(--border);
    border-radius: var(--radius-pill); background: var(--surface);
    color: var(--text); font-size: var(--font-small); cursor: pointer;
    transition: background 0.2s, border-color 0.2s;
    box-shadow: var(--shadow);
}
.theme-toggle:hover { background: var(--hover-bg); border-color: var(--border-strong); }
```

**切换脚本(`</body>` 之前)：**
```javascript
(function() {
    var btn = document.getElementById('themeToggle');
    if (!btn) return;
    var root = document.documentElement;
    function apply(t) {
        root.setAttribute('data-theme', t);
        root.style.colorScheme = t;
        btn.textContent = t === 'dark' ? '浅色' : '暗色';
        btn.setAttribute('aria-label', t === 'dark' ? '切换为浅色主题' : '切换为暗色主题');
        btn.setAttribute('aria-pressed', String(t === 'dark'));
    }
    function readTheme() {
        try { return localStorage.getItem('theme'); } catch (e) { return null; }
    }
    apply(readTheme() || (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
    btn.addEventListener('click', function() {
        var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
        try { localStorage.setItem('theme', next); } catch (e) {}
        apply(next);
    });
})();
```

---

## 3. 布局系统

### 3.1 预设布局

| 布局 | `--max-width` | 导航方式 | 适用场景 |
|:---:|:---:|:---:|:---:|
| **Standard**(默认) | 880px | 面包屑 | 大多数场景,单栏居中 |
| **Wide** | 1200px | 右侧悬浮 TOC | 长文报告,宽屏浏览 |
| **Magazine** | 880px | 面包屑 | 首页双栏卡片网格,内页标准单栏 |
| **Compact** | 880px | 面包屑 | 大量内容快速浏览,更小间距 |

**布局选择机制：** 用户在 Phase 0.3 选择布局后,Agent 在 `:root` 中注入对应的 CSS 变量覆盖。Standard 为默认值无需额外覆盖;Wide/Magazine/Compact 通过 `data-layout` 属性选择：

```css
body[data-layout="wide"] { --max-width: 1200px; }
body[data-layout="compact"] { --space-lg: 16px; --space-xl: 24px; }
```

### 3.2 页面骨架

```css
body {
    margin: 0; padding: 0;
    background: var(--bg); color: var(--text);
}
.container {
    max-width: var(--max-width);
    margin: 0 auto;
    padding: var(--space-xl) var(--content-padding);
}
```

### 3.3 响应式断点

```css
/* 移动端适配 */
@media (max-width: 768px) {
    .container { padding: var(--space-md) var(--space-md); }
    .theme-toggle { top: 8px; right: 8px; padding: 6px 10px; font-size: 12px; }
    table { display: block; overflow-x: auto; -webkit-overflow-scrolling: touch; }
    .leaderboard-bar { display: none; }  /* 隐藏排行榜柱状图 */
    .magazine-grid { grid-template-columns: 1fr; }  /* Magazine 布局单列 */
    .danger-block { padding: 12px 14px; }
    blockquote { padding: 10px 12px; }
    footer { margin-top: var(--space-lg); }
    .toc-sidebar { display: none; }  /* 移动端隐藏 TOC 侧栏 */
}
```

### 3.4 Wide 布局 TOC 侧栏

Wide 布局使用右侧悬浮 TOC 替代面包屑导航：

```html
<body data-layout="wide">
<div class="wide-layout">
    <div class="content"><!-- 页面内容 --></div>
    <aside class="toc-sidebar">
        <nav><!-- JS 从 h2/h3 生成 TOC --></nav>
    </aside>
</div>
</body>
```

```css
body[data-layout="wide"] .wide-layout {
    display: flex; gap: var(--space-lg);
    max-width: var(--max-width); margin: 0 auto;
    padding: var(--space-xl) var(--content-padding);
}
body[data-layout="wide"] .content { flex: 1; min-width: 0; }
.toc-sidebar {
    position: sticky; top: var(--space-lg);
    flex: 0 0 240px; max-height: calc(100vh - var(--space-xl));
    overflow-y: auto; font-size: var(--font-small);
    padding: var(--space-md); background: var(--surface);
    border-radius: var(--radius-md); align-self: flex-start;
}
.toc-sidebar a { color: var(--text-muted); text-decoration: none; display: block; padding: 4px 0; }
.toc-sidebar a:hover { color: var(--link); }
```

---

## 4. 组件模式

### 4.1 面包屑导航

每个子页面顶部显示位置路径：

```html
<nav class="breadcrumb">
    <a href="../index.html">首页</a>
    <span class="sep">›</span>
    <a href="index.html">统计分析</a>
    <span class="sep">›</span>
    <span>消息概览</span>
</nav>
```

```css
.breadcrumb {
    padding: var(--space-sm) 0; margin-bottom: var(--space-lg);
    font-size: var(--font-small); color: var(--text-muted);
}
.breadcrumb a { color: var(--text-muted); text-decoration: none; }
.breadcrumb a:hover { color: var(--link); }
.breadcrumb .sep { margin: 0 8px; opacity: 0.5; }
```

### 4.2 排行榜(群聊首页)

```html
<a class="leaderboard-item" href="personality/用户名.html">
    <span class="leaderboard-rank top3">#1</span>
    <span class="leaderboard-name">用户名</span>
    <span class="leaderboard-count">2638 条</span>
    <div class="leaderboard-bar">
        <div class="leaderboard-bar-fill" style="width:100%"></div>
    </div>
</a>
```

```css
.leaderboard-item {
    display: grid; grid-template-columns: 40px 1fr auto 120px;
    align-items: center; gap: var(--space-sm);
    padding: 12px 16px; margin: 4px 0;
    border-radius: var(--radius-md); text-decoration: none; color: var(--text);
    transition: background 0.15s;
}
.leaderboard-item:hover { background: var(--hover-bg); }
.leaderboard-rank {
    font-weight: 700; font-size: 1.1em; color: var(--text-muted); text-align: center;
}
.leaderboard-rank.top3 { color: var(--accent); }
.leaderboard-name { font-weight: 600; }
.leaderboard-count { font-size: var(--font-small); color: var(--text-muted); }
.leaderboard-bar {
    height: 6px; background: var(--surface2); border-radius: var(--radius-pill); overflow: hidden;
}
.leaderboard-bar-fill {
    height: 100%; background: var(--accent); border-radius: var(--radius-pill);
    transition: width 0.6s ease;
}

@media (max-width: 768px) {
    .leaderboard-item { grid-template-columns: 32px 1fr auto; }
    .leaderboard-bar { display: none; }
}
```

### 4.3 危险/警告区块(高风险内容)

```html
<div class="danger-block">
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
.danger-block::before {
    content: "高危提醒";
    display: block; font-weight: 700; color: var(--danger);
    margin-bottom: 8px; font-size: 0.9em;
}
```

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
    color: var(--text-muted); font-size: 0.95em;
}
```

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
.collapsed-links { margin: var(--space-sm) 0; }
.collapsed-links summary {
    cursor: pointer; font-weight: 600; padding: 8px 0;
    color: var(--text-muted); font-size: var(--font-small);
}
.collapsed-links summary:hover { color: var(--link); }
```

### 4.6 时间分组(聊天记录长页)

```html
<div class="time-group">
    <div class="time-header">2026-03-17 22:30</div>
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

### 4.7 完整聊天记录入口按钮

```html
<a class="btn-whole-page" href=".whole/chat.html">查看完整聊天记录</a>
```

```css
.btn-whole-page {
    display: inline-block; padding: 10px 22px; margin: var(--space-md) 0;
    background: var(--accent); color: #fff; border-radius: var(--radius-md);
    text-decoration: none; font-size: var(--font-small); font-weight: 500;
    transition: opacity 0.15s;
}
.btn-whole-page:hover { background: var(--accent-hover); }
```

### 4.8 事件时间线(可选)

仅当用户启用“事件时间线”玩法时使用,页面位于 `more/event-timeline/index.html`,包含时间轴与事件轴两个视图;数据契约与完整模板见 [event_timeline.md](event_timeline.md)。沿用既有主题、布局、面包屑与安全渲染规则,不新增依赖。

**时间轴(事件首尾)**: 使用有序列表或表格,每条显示标题、`<time datetime>` 起止、持续、与上一事件空档、重叠;可选用数值型 CSS 自定义属性画比例条,并给出文字等价物。禁止用条长暗示重要性。

**事件轴(多段区间)**: 每个事件一个 `<article>`,内部 `<ol class="event-intervals">` 列出各 interval 的起止、与上一段间隔、消息数与片段链接;多段条必须有文字列表等价物,不得只用颜色区分。

**完整片段**: 放在 `<details>` 或可见 `<pre>` 中,保留原始换行与全部文本,不得截断;每条消息显示 message_id、本地时间与发送者别名。片段必须 HTML 转义,不得作为原始 HTML 注入。

**可访问性**: 时间用 `<time datetime="UTC ISO">` 并附本地可读文本;折叠摘要说明条数与时间段;打印时展开 details;重叠/空档信息不得只靠图形。

**敏感内容**: 沿用 4.3 与 4.4 的警告块;`.pure` 不生成敏感事件节点或数据副本。

### 4.9 纯文本玩法页面(人物名片、聊天数据海报、名言提取)

仅当用户启用对应玩法时生成: `more/person-cards/index.html`、`more/chat-poster/index.html`、`more/maxims/index.html`。三个页面均为静态、非交互输出,沿用既有主题、面包屑与安全渲染规则;完整口径见 [text_plays.md](text_plays.md)。

- **人物名片**: 每张名片对应一个被选中生成的发送者(默认焦点用户;用户可要求全部合格人类发送者),使用 `<article class="person-card">`,顶部首先原样显示 [text_plays.md](text_plays.md) 2.1 的完整规范声明,不得省略或改写。区块为参与概况、语言表达、口头禅候选、交流方式、话题参与、代表片段、边界与缺口。不得使用头像、照片、贴图或外部图片;文本与表格为主。
- **聊天数据海报**: 一张可打印的静态信息页,采用总览数字卡、表格、CSS 柱状或 SVG 热力矩阵;每个图形必须有文字等价的表格或列表;颜色不是唯一区分;不新增玩法交互控件(按钮、输入框、滑块、投票等);既有主题切换按钮与 theme.js 除外;不依赖 JS 展示核心数据。
- **名言提取**: 每条名言一个 `<article>`,依次呈现原话(逐字,`<blockquote>` 或 `<pre>`)、发言人别名、时间、message_id、语境、“AI 生成释义”独立块、确定性与边界。原话与释义必须视觉上明确分开;释义块要带可见的“AI 生成”标签与规范声明,不得伪装成原意。
- 三个页面均只用文本字段,不嵌入媒体资源;禁用 `v-html` 与原始聊天 HTML;动态值必须转义。打印时保持可读。首页入口仅启用时出现,指向对应相对路径。

---

## 5. 排版规范

### 5.1 标题层级

```css
h1 { font-size: 1.8em; font-weight: var(--heading-weight); margin: 0 0 var(--space-lg); line-height: 1.3; }
h2 { font-size: 1.4em; font-weight: var(--heading-weight); margin: var(--space-xl) 0 var(--space-md); line-height: 1.35; }
h3 { font-size: 1.15em; font-weight: 600; margin: var(--space-lg) 0 var(--space-sm); line-height: 1.4; }
h4 { font-size: 1em; font-weight: 600; margin: var(--space-md) 0 var(--space-xs); }
```

### 5.2 表格

```css
table {
    width: 100%; border-collapse: collapse; margin: var(--space-md) 0;
    font-size: var(--font-small);
}
th, td {
    padding: 10px 14px; text-align: left;
    border-bottom: 1px solid var(--border);
}
th {
    background: var(--table-header-bg); font-weight: 600;
    position: sticky; top: 0;
}
tr:hover td { background: var(--hover-bg); }
```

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
    padding: 2px 6px; border-radius: 4px; font-size: 0.9em;
}
pre code { background: none; padding: 0; color: inherit; }
```

### 5.4 链接

```css
a { color: var(--link); text-decoration: none; }
a:hover { color: var(--link-hover); text-decoration: underline; }
```

---

## 6. 媒体嵌入

报告中引用媒体文件时,必须使用 HTML 标签(`<img>`、`<audio>`、`<video>`),不能用纯文本占位符。固定一个维度到 `min(360px, 50vw)`,另一维度 `auto` 保持比例。所有媒体引用使用相对路径。

**纯文本玩法例外:** 上述媒体嵌入规则只适用于既有报告与页面;[text_plays.md](text_plays.md) 规定的三个纯文本玩法(人物名片、聊天数据海报、名言提取)不读取、不嵌入媒体、头像或图片。

**图片：**
```html
<img src="resources/images/photo.jpg" alt="描述"
     style="max-width: min(360px, 50vw); height: auto; border-radius: var(--radius-md);">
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

**善用原始媒体：** 报告引用聊天原文时,如果原始消息包含图片/音频/视频,应主动将对应媒体嵌入报告(三个纯文本玩法除外)。图文并茂的报告比纯文字更有质感。

**选择性迁移：** 只有实际被报告引用的媒体文件才从 `data/` 迁移到对应 `.xxx/` 形式目录的 `resources/` 下。各 `.xxx/` 各自独立迁移,不共享 `resources/`。

---

## 7. 页面生成模式

本节用于手写静态路线;VitePress 路线使用 `.output/vitepress/sites/<name>/` 源与 VitePress 构建,不调用以下 Python 转换脚本。

### 7.1 Markdown → HTML 转换

使用 `markdown` Python 库,配合扩展：

```python
EXTENSIONS = ["tables", "fenced_code", "toc", "nl2br", "sane_lists", "smarty"]
```

将 Markdown 引用块转换为危险区块：
```python
html = re.sub(
    r'<blockquote>\s*<p>\s*<strong>高危提醒</strong>(.*?)</blockquote>',
    r'<div class="danger-block">\1</div>',
    html, flags=re.DOTALL
)
```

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

### 7.3 页脚链接

通过 CLI 参数 `--footer-link`(布尔标志,无额外值)控制。用户在 Phase 0.3 允许时注入页脚：

```html
<footer>
    <a href="https://github.com/JularDepick/ChatAnalysis.SKILL" target="_blank" rel="noopener noreferrer">
        SKILL技术支持·ChatAnalysis
    </a>
</footer>
```

```css
footer {
    margin-top: var(--space-xl); padding: var(--space-md) 0;
    border-top: 1px solid var(--border);
    text-align: center; font-size: var(--font-caption); color: var(--text-muted);
}
footer a { color: var(--text-muted); }
footer a:hover { color: var(--link); }
```

---

## 8. 首页设计

### 8.1 私聊首页

大标题显示双方昵称(如"张三 & 李四 的聊天分析"),下方展示统计概览和报告分类链接。

### 8.2 群聊首页

大标题显示群聊名称,下方展示：
- **TOP N 排行榜** — 柱状图可视化(纯 CSS),前三名高亮强调色,点击跳转沟通行为画像;排序须按 `N_H` 并处理并列与覆盖率
- **报告分类链接** — analyse/、report/、topic/、personality/ 等入口
- **more/ 链接(按需)** — 仅展示 Phase 0 用户选择的 more/ 页面
- **事件时间线入口(按需)** — 仅用户启用事件时间线时显示,指向 `more/event-timeline/index.html`;私聊首页同样增加该入口。

### 8.3 Magazine 布局首页

```css
.magazine-grid {
    display: grid; grid-template-columns: 1fr 1fr;
    gap: var(--space-md); margin: var(--space-lg) 0;
}
.magazine-card {
    background: var(--surface); border-radius: var(--radius-md);
    padding: var(--space-lg); box-shadow: var(--shadow);
    transition: box-shadow 0.2s, transform 0.2s;
}
.magazine-card:hover {
    box-shadow: var(--shadow-lg); transform: translateY(-2px);
}

@media (max-width: 768px) {
    .magazine-grid { grid-template-columns: 1fr; }
}
```

---

## 9. 样式文件组织

手写静态路线的每个 `.xxx/` 形式目录(`.full/`、`.pure/`、`.parts/`、`.whole/`、`.sensitive/`)下的 `.assets/` 包含：

```
.assets/
├── style.css    ← 主样式（变量 + 布局 + 组件 + 响应式 + 排版）
└── theme.js     ← 主题切换脚本（可内联到各页面 <head>）
```

**推荐做法：** 将主题初始化与切换脚本放入 `.assets/theme.js`,在 `<head>` 中引用,`style.css` 通过 `<link>` 引用。同级目录页面引用 `".assets/style.css"`,子目录页面引用 `"../.assets/style.css"`。若必须内联脚本,须在安全策略中说明限制。

---

## 10. 可访问性与稳健性基线

- 每个页面以 `<!doctype html>` 开始,`<html lang="zh-CN">` 使用实际语言,包含 `<meta charset="utf-8">` 与 viewport。
- 使用语义化地标 `<header>`、`<nav>`、`<main>`、`<footer>`;提供跳转到主内容的链接;标题层级连续,不要跳过级别。
- 主题切换按钮使用 `<button type="button">`;可见文字为“暗色”或“浅色”,`aria-label` 包含对应可见文字(如“切换为浅色主题”),并用 `aria-pressed` 表示当前状态。
- 主题初始化与切换脚本必须用 `try/catch` 包裹 `localStorage` 读写;无已保存偏好时读取 `prefers-color-scheme`。本地 `file://` 下各页面的 `localStorage` 可能彼此隔离,跨页持久化只能尽力而为,不得把它当作必然行为。
- 为键盘焦点提供明显的 `:focus-visible` 样式;在 `prefers-reduced-motion: reduce` 下关闭过渡与位移动画。
- 表格使用 `<caption>`、`<th scope="col">` 或 `scope="row"`;移动端横向滚动容器使用 `overflow-x:auto` 并提供可聚焦区域或替代展示,不要仅用 `display:block` 破坏表格语义。
- 图片提供有意义的 `alt`(装饰图用空 `alt=""`),使用 `loading="lazy"` 与 `decoding="async"`;音视频提供控制条与文字说明。
- 普通文本、链接、按钮与页脚文字的颜色对比度至少 4.5:1,大号文字至少 3:1。规范中的部分主题色值(例如 Apple light 链接、Solarized light 正文、Dracula dark text-muted)需按 WCAG 相对亮度公式复核,未达标时替换为更深或更浅的色值。
- 内容警告应使用真实文本节点与可读的 `summary`,不要只依赖 CSS `::before` 的装饰文字。
- 提供 `@media print` 规则：隐藏主题按钮与导航,展开重要链接,避免表格与代码块被截断。
- 对长页可使用 `content-visibility:auto` 与懒加载减少初始渲染成本,但不得隐藏或跳过必要内容。

更完整的不可信输入、转义、路径与隐私要求见 [security.md](security.md)。

---

## 11. VitePress 路线的设计映射

- **主题:** 使用 VitePress 默认主题的 `appearance`(自动/浅色/暗色),通过 `.vitepress/theme/custom.css` 覆盖 `--vp-c-brand-1`、`--vp-c-brand-2` 等变量近似所选色板;不直接复用 `frontend_spec.md` 2.3 节的 `--accent` 等变量。
- **布局:** `Standard` 可近似默认文档布局;`Wide`、`Magazine`、`Compact` 需要自定义主题或布局,默认不保证等价。
- **导航:** `themeConfig.nav` 与 `themeConfig.sidebar` 配置;面包屑、排行榜、`more/` 入口等组件需要自写 Vue 组件或使用 Markdown 结构实现。
- **搜索:** 仅可默认使用 `themeConfig.search.provider = 'local'`(浏览器内 MiniSearch);本地索引包含页面内容,敏感页面应排除。外部 Algolia 或社区插件须经用户知情同意。
- **交互:** 2.x alpha 的 `base: './'` 在 `file://` 下无水合,搜索与主题切换不可用;需在 HTTP(S) 下验证。
- **事件时间线:** 手写静态的 `more/event-timeline/index.html` 与双轴组件在 VitePress 中需以 Markdown 表格/列表或自定义 Vue 组件实现;不得把聊天原文写入模板,`events.json` 放 `public/more/event-timeline/`。
- **安全:** 不得把聊天原文直接作为 Vue 模板/原始 HTML;禁止 `v-html`。详见 [security.md](security.md) 与 [html_output_routes.md](html_output_routes.md)。
