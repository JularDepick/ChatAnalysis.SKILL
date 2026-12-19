# UI 样式参考与人类预览

本目录是 ChatAnalysis.SKILL 的开发期 UI 样式参考,不是报告交付体系。

## 目录

```text
ui/
├── body.html
├── base.css
├── themes/
│   ├── apple.css
│   ├── nord.css
│   ├── dracula.css
│   ├── gruvbox.css
│   └── solarized.css
├── layouts/
│   ├── standard.css
│   ├── wide.css
│   ├── magazine.css
│   └── compact.css
├── preview.html
├── preview.js
└── README.md
```

## 给使用 SKILL 的 Agent

- `body.html` 是语义骨架与自然示例文案,不含任何 CSS/JS 引用。需要时组合加载 `base.css`、一个 `themes/<主题>.css` 和一个 `layouts/<布局>.css`,并在根元素设置 `data-theme` 为 `light` 或 `dark`,在 `body` 设置 `data-layout` 为 `standard`、`wide`、`magazine` 或 `compact`。
- `base.css` 定义字体、字号、间距、页面外壳与常见组件;主题文件只定义浅色与暗色 token;布局文件只定义容器宽度、导航和间距差异。
- 这些 CSS 与 `body.html` 是参考实现,可以直接使用,也可以按实际数据、报告结构或实现路线调整,不是只能逐字复制的硬模板。调整后仍须满足 `../references/frontend_spec.md` 的设计系统、可访问性、打印与 `../references/presentation_guide.md` 的展示与全页主题一致性。
- 主题 token 以 `../references/frontend_spec.md` 第 2.3 节为准;组件与排版以第 3 至 5 节为准。规范更新后同步检查本目录。
- 报告产物只能引用自身形式目录内的资源,不得引用 `ui/` 或 `.output/ui-preview/`。不要把预览页的工具栏样式或脚本带入报告。

## 给人类预览

直接打开 `preview.html`。它硬编码复刻 `body.html` 的结构,并提供工具栏切换五个主题、四种布局与浅色/暗色;主题与布局通过切换 CSS 链接生效,脚本只用于预览交互。

在设置主题与版式前,Agent 可以告知用户只读打开技能包内的这一页;不需要先取得 Phase 1 授权,也不会写入工作区。Phase 1 授权后可直接打开 `.output/ui-preview/preview.html`。看过预览仍要用户明确回答选项,不能把“给我看看”当成已作答。版式以适用设备端说明为主,预览里的版式切换是可选试看。

`preview.html` 与 `preview.js` 仅供人类预览,Agent 不以它们为生成参考。四个布局为:

| 布局 | 适配的浏览器设备端与用途 |
|:---:|:---|
| Standard | 桌面与笔记本的常规单栏阅读;手机端自适应 |
| Wide | 宽屏桌面与大显示器;1024px 以上显示右侧目录,窄屏改为折叠目录 |
| Magazine | 桌面与平板的首页双栏分类入口;手机单列,内页单栏 |
| Compact | 桌面与小屏的高密度快速浏览;只压缩间距,不缩小字号 |

全部资源为相对路径;普通内联或外链脚本可用于 `file://` 离线预览,不使用 ES 模块、`fetch()` 或网络资源。

## 复制到输出目录

Agent 在 Phase 1 获得授权后,把整个 `ui/` 原样复制到工作目录的 `.output/ui-preview/`,保持内部相对路径不变。用户要求预览时,告知用户可打开 `.output/ui-preview/preview.html`。

`.output/ui-preview/` 是预览辅助目录,不属于 `md/` 或任一 `html/<形式>/` 交付体系,不得被报告、manifest 的交付入口或数据文件引用,不纳入交付体系的复制部署验收。它不含真实聊天数据;仍须检查预览自身资源完整、主题/布局/亮暗可切换且没有被任何报告引用。启动确认前不得为了复制预览而提前创建 `.output/`。
