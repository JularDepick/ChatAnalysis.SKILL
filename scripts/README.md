# 开发期脚本

本目录是仓库级开发与维护工具,面向 SKILL 维护者与交付前测试。它们**不属于 SKILL 本体**,不随 `chat-analysis/` 分发,也不是使用 SKILL 的 Agent 的运行时依赖。

使用 SKILL 的 Agent 应按 `chat-analysis/references/validation_examples.md` 的验收思路,结合实际字段与环境自行编写校验;不要假定本目录存在。

| 脚本 | 用途 |
|:---:|:---:|
| `validate_skill.py` | 校验 SKILL 包结构: frontmatter 字段、name 与目录一致、metadata 类型、行内与引用式链接、解析后包含性与本地锚点、符号链接与越界、emoji 与正文长度提示 |
| `validate_input.py` | 校验 `chat-analysis.input.v1` 规范化 JSONL: 字段、计数、唯一性、引用、排序与质量标记 |
| `validate_run.py` | 校验输出目录: `chat_stats.json` 不变量、Markdown 敏感标记与体系隔离、output_manifest 及可选玩法 manifest 块、入口与路径安全、HTML URL 引用与跨体系引用、人类向展示字段与跨页主题一致性、VitePress 发布副本等;`--report` 会合并已有 validation.json 的 `ui_checks` 等分节 |
| `validate_event_timeline.py` | 校验事件时间线账本: event_id、证据引用、区间、片段逐字文本、views 与 coverage |
| `validate_text_plays.py` | 校验人物名片、聊天数据海报与名言提取的可选块与文件: 规范声明、AI 声明、名言的逐字原话、maxims.json 副本等;缺失 manifest 或 normalized 直接报错 |
| `validate_information_architecture.py` | 校验 `.output/information_architecture.json` 与各选中形式实际 HTML: 唯一 h1、限定标题唯一、语言、面包屑、首页链接、标签、正反向可达、注册表一致性与预算;旧布局可显式 `--allow-legacy` 跳过缺失注册表 |

脚本只依赖 Python 标准库。在仓库根运行:

```text
python -B scripts/validate_skill.py
python -B scripts/validate_input.py .output/normalized/normalized.jsonl
python -B scripts/validate_run.py --output .output --stage all --report .output/validation.json
python -B scripts/validate_event_timeline.py .output/event_timeline/events.json --normalized .output/normalized/normalized.jsonl
python -B scripts/validate_text_plays.py --output .output --normalized .output/normalized/normalized.jsonl
python -B scripts/validate_information_architecture.py --output .output
python -B -m unittest discover -s tests -p "test_*.py" -v
```

以上命令以某次分析已经生成 `.output/` 为前提;仓库本身不附带 `.output/`。全新检出时,请把命令中的 `.output` 换成实际输出目录,或指向 `temp/` 下的合成夹具(该目录被 Git 忽略,不随仓库分发)。`validate_event_timeline.py` 与 `validate_text_plays.py` 需要读取规范化的 `normalized.jsonl` 做交叉校验;如果文件不在默认位置,请用 `--normalized` 显式指定。`validate_text_plays.py` 找不到 manifest 或 normalized 现在直接报 error 并非零退出,不再只告警后打印 OK。`validate_input.py` 的时区检查依赖 IANA 时区数据库;只安装 Python 标准库而缺少 tzdata 时会明确报 `no timezone database is available` 类错误而非静默跳过。

`validate_skill.py` 默认检查仓库根下的 `chat-analysis/`,可用 `--skill-dir` 指定其他路径。`validate_run.py`、`validate_event_timeline.py` 与 `validate_text_plays.py` 也可用于检查合成夹具或样例;它们不替代语义复核与浏览器验证。

`validate_run.py` 默认要求新任务存在 `output_manifest.json`,缺失会报错;只有检查旧布局时才显式加 `--allow-legacy`(给出告警并按旧路径继续)。`--stage all` 还会核对事件时间线启用时每个选中形式目录的 `more/event-timeline/events.json` 自包含副本。`validate_event_timeline.py` 会检查 method、coverage、views 与片段消息的必填字段。

`validate_run.py` 会检查 output_manifest 的 `event_timeline`、`person_cards`、`chat_poster`、`maxims` 可选块的路径和文件存在性;`validate_text_plays.py` 进一步检查纯文本玩法的规范声明、名言 `quote_text` 非空且逐字子串、原话回链、HTML 副本一致性等。纯文本玩法校验只在对应块 `enabled: true` 时检查;未启用时跳过。`sensitive_award` 块只在用户主动开启敏感内容大赏时出现,其展示深度与 `pages` 映射规则见下节。

使用 `--report .output/validation.json` 时,校验先执行,再合并该路径已有的 JSON 对象:保留 `ui_checks` 等未知分节并合并 `info`,更新 `stage`/`errors`/`warnings`。顶层 `ok` 只有在本次机器检查无错、已有 `ui_checks` 非空且每项 `status` 为 `pass`、已有记录没有未解释的 `ok:false` 时才为 true;否则写入 `validation record incomplete:` 错误并返回 1。首次没有已有记录时也会写出带该错误的 `ok:false` 记录,补齐 `ui_checks` 后可重跑。已有 `errors`/`warnings` 会保留并去重,已解决的旧项需先从记录中移除。已有记录不是合法 JSON 或不是对象、或父路径无法写入时打印 `ERROR:` 并非零退出且不覆盖原文件。如果 manifest 的 `validation` 指向尚不存在的文件,校验阶段仍会报缺失;可先把 `validation` 写为 `null`,完成记录后再回填 `validation: "validation.json"` 并复跑确认。

### validate_run.py 规则补充

本节说明 `validate_run.py` 的验收规则,不替代 `chat-analysis/` 中的 SKILL 文档。


- `chat_stats.json` 的 `top_users` 接受文档对象列表,例如 `[{"alias": "用户A","messages": 60,"share_pct": 60.0}]`。逐项校验 `alias` 为非空字符串且属于 `user_stats`,`messages` 为非负整数,`share_pct` 为 0 到 100 的有限数值,并检查 `alias` 不重复;旧字符串列表只保留兼容告警,不再触发 `TypeError`。
- 取消 `.whole` 跨形式导航例外: 任何本地 `href`/`src` 解析后落在当前形式目录之外一律报错,包括 `.full`/`.pure` 指向 `html/.whole/chat.html` 的导航;各形式目录独立成交付体系,不设其他形式互链或资源引用例外。渲染 URL 的检查除 `href`/`src` 外还覆盖 `srcset`、`imagesrcset`、`poster`、`data`、`action`、`formaction`、`cite`、`background`、`longdesc`、`usemap`、`manifest`、`xlink:href` 等属性、`meta refresh` 以及 CSS `url()`/`@import`;本地目标必须在当前形式目录内且存在。
- 产物 HTML 硬门槛: 所有本地 URL 引用必须是相对路径,不得根绝对路径,才能在 nginx 任意子路径直接访问。根绝对路径(含 `/`、Windows 盘符或反斜杠)报错,VitePress 的 `map_base_path` 例外已取消。`http`/`https`/`mailto` 等协议外链一律报错,不设白名单;`#` 锚点跳过,页面 URL 属性中的 `data`/`javascript`/`file`/`blob` 等危险协议报错,CSS 内联 `data:` 资源因不产生外部依赖而放行。所有本地引用解析后必须位于当前形式目录内,目标不存在按断链报错。构建期哈希不触发路径错误,但引用带哈希的文件而产物缺失仍按断链报错。
- VitePress 的 `vitepress.base` 仅接受 `'./'`,`relocatable` 必须为 true。`base` 为 `'/'` 或 `'/xxx/'` 等旧构建会报明确错误,指出根绝对路径产物不符合相对路径硬门槛,并提示改用 `base: './'` 或取消哈希/后处理。
- Markdown 体系校验: 对 `.output/md/` 下所有 `.md` 校验 Markdown 行内链接、图片、引用定义、自动链接及内嵌 HTML 的 `href`/`src`/`srcset`/`poster`/`data` 等 URL 引用。本地目标解析后必须位于 `md/` 目录树内且存在;越界、根绝对路径、盘符、`file:` 与 `data:` 等危险协议报错。`http`/`https` 等外部链接(含自动链接)报错,不设白名单;代码块与行内代码中的示例不按链接解析;正文中不在代码或引用块内的裸 `http(s)://` URL 也报错,防止 Markdown 渲染器自动转成外链。`#` 锚点允许。
- 交付文本的内部来源检查: Markdown 正文与 HTML 可见文本中,出现 `chat_stats.json`、`normalized.jsonl`、`conversion_report.json`、`deep_analysis.json`、`README.ai.md`、`output_manifest.json`、`validation.json` 或 `scripts/*.py` 等内部产物名,且前后 80 字符内邻近 `数据来源`、`统计来源`、`完整数据见`、`详见`、`参见` 等标注词时报错;未邻近上述标注词时,单独的内部文件名只告警,但 `.output/`、`md/`、`scripts/`、`normalized/` 等内部路径、`../` 父目录路径、`file://` 或盘符绝对路径立即报错。`数据来源:` 后紧跟带扩展名的文件路径(例如 `../raw/input.json`)或外部 URL 也报错。HTML 的 `blockquote`、`pre`、`hidden` 与常见聊天原文类名节点,以及 Markdown 的 `>` 引用块、围栏代码块、行内代码不参与来源文本判定,以免误伤聊天原文;链接与 URL 属性仍全部检查。HTML 本地引用若指向 `md/`、`chat_stats`、`scripts/` 等内部产物路径也报错。
- 独立副本模拟: `--stage all` 时分别将 `.output/md/` 与每个 HTML 形式目录单独复制到临时目录的嵌套子路径,只在该副本内重新解析本地 URL 目标,验证仅保留该体系时链接仍闭合。`report.info.delivery_isolation` 输出 `systems_checked`、`isolated_copy_ok` 与 `failed_systems`;外链、绝对路径、越界或断链会使对应体系不通过。来源文本错误不影响该布尔值,但会进入总 `errors`。
- 体系隔离回归测试位于 `tests/test_delivery_isolation.py`,覆盖 Markdown 链接闭环、外链与内部来源标注、HTML 多类 URL 属性、取消 `.whole` 导航、可见文本来源判定与独立副本摘要。六组 validator 回归已迁入受追踪的 `tests/`,统一运行 `python -B -m unittest discover -s tests -p "test_*.py" -v`。旧用例中曾断言 `.whole` 导航与外链告警的条目已改为断言错误。
- 内容不变量: `.full` 中 `md` 的受控 `sensitive-start` 标记必须转成独立敏感 `<details>` 且不得残留标记注释; `.pure` 不得保留敏感 `<details>`。同路径 `.full`/`.pure` 正文页中,不在 `details` 内的普通 `blockquote` 全量归零报错,部分减少告警,提示可能误删证据引文或范围声明。启用 `event_timeline`、`maxims`、`person_cards`、`chat_poster` 时还检查关键结构或内容未被清空。
- 手写静态路线的严格检查(存在 `output_manifest.json` 且 `html_route=static`)覆盖每页 `skip-link` 与 `main#main-content`/`tabindex`,`theme.js` 在 `head` 同步加载且包含主题与打印钩子,`style.css` 链接,`:focus-visible` 与 `prefers-reduced-motion`,表格 `caption`/`th scope`/`.table-scroll` 的可访问名称与 `tabindex`,以及 `.danger-block` 的真实可见警告文字。VitePress 路线禁止注入 `data-theme`/`theme.js`;页面级 UI 缺项在 VitePress 路线按告警报告,设计契约违规按硬错误处理(见下条)。
- `design.requested`/`design.effective` 契约: `html`/`all` 任务中 `requested.layout` 与 `requested.theme` 必须非空,空串、`null` 或缺少 `design` 均报错;`effective.layout`/`effective.theme` 必须为非空字符串且与 `requested` 完全一致。不一致直接报错,`design.differences` 不能为未实现的设计开脱;用户明确同意变更后应把 `requested` 改写为已同意的值,再在 `differences` 逐项记录差异并在 `README.ai.md` 与交付说明中披露。`static` 路线可省略 `design.custom_theme`;`vitepress` 路线必须 `design.custom_theme=true`,并具备真实自定义主题证据:主题入口接入本地 Layout/组件且存在真实 Vue 模板或组件实现,仅默认主题入口、仅变量 CSS 或只有大段自定义 CSS 不算自定义主题。所选布局还须有对应实现证据(`data-layout` 或布局类名等),主题须能在主题源码或样式中找到色板或主题命名变量证据,找不到色板或变量证据时给出明确告警并说明期待的色值或变量名。`effective` 为 `vitepress-default-docs`、`vitepress-default` 或其它默认文档站标记时直接报错,提示必须用自定义主题实现选定设计系统,默认主题只算构建骨架。
- 兼容说明: 旧 `temp/validate-fixture/.output` 没有 `output_manifest.json`,且缺少新增 UI 标记与敏感 `details`。使用 `--allow-legacy` 时这些新增项按告警输出,旧正例仍返回 0;新任务存在清单时同样问题按错误处理。合成正反例位于 `tests/test_validate_run.py`,路线平权设计契约用例位于 `tests/test_validator_parity.py`,用统一 `unittest discover -s tests` 命令运行。
- 相对路径回归测试位于 `tests/test_validate_relpath.py`,覆盖根绝对路径被拒、`base: './'` 通过、相对资源在 nginx 子路径模拟目录下仍可解析,用统一 `unittest discover -s tests` 命令运行。
- `sensitive_award` 契约: `sensitive_award_detail` 只能由用户明确选择,取 `full_details` 或 `categories_only`,产物在 `output_manifest.json` 记录 `sensitive_award: {"enabled": true, "detail_mode": "full_details" 或 "categories_only", "pages": {".sensitive": "html/.sensitive/index.html", ".parts": "html/.parts/index.html"}}`。若 `forms` 含 `.sensitive` 或 `.parts`,或 `sensitive_award.enabled` 为 true,必须存在该对象且 `enabled` 为 true、`detail_mode` 为两个合法值之一;缺块、缺字段或非法值报 error,错误提示说明必须由用户明确选择 `sensitive_award_detail`。未启用且 forms 不含这两个形式时无需该块;`enabled: false` 却仍列出 `.sensitive`/`.parts` 报 error。`--allow-legacy` 仅把旧输出缺少该块降级为 warning,与新任务 error 区分;显式 `enabled: false` 与 forms 的冲突不因旧布局豁免。`pages` 为可选对象,键只允许 `.sensitive`/`.parts`,值须为安全的相对路径且指向存在的 HTML 文件;映射键不在 forms 中或目标落在对应 `html/<form>/` 之外的映射给出 warning。解析出的 `detail_mode` 记录在 `report.info.sensitive_award.detail_mode`,并同时写入 `report.info.sensitive_award_detail_mode`。
- `sensitive_award.detail_mode` 启发式 warning(不参与失败): `full_details` 时读取映射的 `.sensitive` 页面,无映射时取 `html/.sensitive/index.html`;若页面既没有带可见文字的 `<details>`(去空白后至少 20 字符)或 `.danger-block`,也没有至少 60 个去空白字符的 `<pre>`/`<blockquote>` 摘录,且正文可见文字去空白后不足 400 字符,则告警可能只是类别摘要,提示人工验收完整详情是否真的展示。启用且 `detail_mode` 为 `categories_only` 时给出 warning,提示人工确认 `.sensitive` 与 `.parts` 只展示类别、没有敏感原文。启发式只基于 HTML 可见结构与文本长度,不能替代语义复核,也不会改变 `ok` 或退出码。
- 敏感内容大赏选择回归测试位于 `tests/test_sensitive_award_choice.py`,覆盖 `full_details`/`categories_only` 通过、缺块、缺或非法 `detail_mode`、`enabled: false` 与 forms 冲突、`pages` 目标缺失或非法、非启用任务无需块、`--allow-legacy` 仅告警以及两类启发式提示,用统一 `unittest discover -s tests` 命令运行。
- 人类向展示静态检查: `validate_run.py` 扫描 HTML 可见文本,出现 `message_id`、`event_id`、`interval_id`、`fragment_id`、`quote_id`、`timestamp_ms`、`timestamp_utc`、`stats_path`,或 `derived:` 后接至少 4 位十六进制 ID,或 `N_all`/`N_V`/`N_H`/`N_T`/`N_E`、`review_method`、`candidate_shortlist`、`stratum=`、`seed=`、`coverage:` 等内部字段或 pipeline 键值时报 error 并指到页面。敏感内容大赏也适用同一规则: `.sensitive`/`.parts` 的 `full_details` 展示敏感原文与上下文,但不允许把这些内部字段/派生 ID 作为可见文字;仅可在不显示的 data-* 等非可视属性中保留回查标识。`blockquote`、`pre`、`code`、`kbd`、`samp`、`template`、`hidden`/`aria-hidden="true"` 节点及 `msg`、`message-text`、`chat-message` 等常见聊天原文类名不参与正文扫描,聊天原文里出现这些词不误报;表头(`th`、`thead` 内 `td`、`role="columnheader"`)单独扫描,即使在引文内出现 `message_id` 表头也报 error;同一套规则也检查 `aria-label`、`title`、`alt` 这些读者会接触的无障碍名称或提示文字,节点处于引文、代码、hidden 上下文时同样跳过;`data-*`、`id`、`class`、`script` 与注释不按可见文本检查。同一 `.time-group` 内有多条 `.msg` 且多个 `<time>` 时报 warning,提示保留一个组级 `<time>`;未使用 `.time-group`/`.msg` 标准类名时不推断、不告警。`report.info.human_presentation` 给出 `ok`、`pages_checked`、`error_count`、`warning_count` 及 `visible_text_issues`、`table_header_issues`、`attribute_issues`、`time_group_warnings` 摘要。
- 跨页主题一致性: `static` 路线每个形式内所有 HTML 的样式链接按解析后的目标必须指向同一份 `.assets/style.css`,`theme.js` 必须指向同一份 `.assets/theme.js`;允许子目录页面使用不同深度的相对前缀,但解析目标必须一致;校验逐页核对是否真的引用该共享资源,任何一页缺共享样式、缺主题脚本或链接目标断链都报 error 并指到该页(例如二级页写死 `assets/style.css` 而非 `../.assets/style.css`),不同样式 href 或不同主题脚本同样报 error(旧布局无清单时降级 warning)。`.assets/style.css` 必须能识别出亮色定义(`:root`/`html` 默认变量、`data-theme="light"`、`prefers-color-scheme: light` 或 `color-scheme` 中的 light)与暗色定义(`data-theme="dark"`、`prefers-color-scheme: dark`、`.dark` 或 `color-scheme` 中的 dark),两者缺一报 error。两条路线都检查页面私有颜色覆盖: 页面内 `<style>` 出现硬编码颜色、覆盖颜色属性或重定义主题颜色变量,以及内联 `style` 属性含 hex/rgb/rgba/hsl/hsla 等颜色字面量时报 error;仅用 `var(--...)`、`inherit`、`currentColor`、`transparent` 等主题变量或继承值的私有样式不报。共享 `.assets/style.css` 中的主题色不受此限。`vitepress` 路线不要求 `.assets/style.css`/`theme.js`,也不按样式文件名做跨页一致性检查,只保留同形式的页面级颜色覆盖检查。`report.info.theme_consistency` 给出 `route`、`ok` 与 `forms` 摘要,每形式含 `pages`、`ok`、`stylesheets`、`theme_scripts`、`theme_definitions`、`page_private_style_overrides`、`inline_style_color_overrides`、`pages_missing_shared_stylesheet`、`pages_missing_shared_theme_script`、`missing_stylesheet_pages`、`missing_theme_script_pages` 及对应问题列表。
- 人类向展示与主题一致性回归测试位于 `tests/test_human_presentation.py`,覆盖可见 `message_id` 表头/derived ID/各 pipeline 键报错、引文与代码不误报、时间分组单组时间通过与每消息独立时间告警、多页同 CSS/theme.js 通过、不同 CSS/私有颜色/内联颜色报错、无硬编码色通过、亮暗主题定义缺失与 VitePress 不强制 theme.js 等,用统一 `unittest discover -s tests` 命令运行。旧 `fix-playbook` 的名言正例里原先可见的 `message_id` 字样已改为“证据编号”;其余旧静态夹具的 `style.css` 常量补了亮暗主题变量,以适配新规则。

### validate_information_architecture.py 规则补充

`validate_information_architecture.py` 读取 `.output/information_architecture.json`、`output_manifest.json` 与每个选中形式 `html/<form>/` 下的实际 `.html`(含发布 404)。它要求注册表符合 `chat-analysis/references/information_architecture.schema.json`,选中 form 与 manifest 一致,`confirmed` 为 true 且 `confirmation_ref` 非空;缺注册表默认报 error,只有显式 `--allow-legacy` 才跳过旧输出并给出 warning。

静态检查以 `html.parser` 的 DOM 近似判断可见性,排除 `script`、`style`、`template`、`hidden` 与 `aria-hidden="true"`;不执行 JavaScript、不计算 CSS 布局,浏览器渲染、对比度、键盘焦点与真实视口仍需人工验收。检查包括每页唯一可见 h1 且文本等于注册表 title、按祖先标题路径限定的 h1 至 h4 唯一性、`html lang`、面包屑当前项与祖先链、全部“首页”链接解析到当前形式入口、同一导航区标签匹配目标注册标题且目标不重复、正反向链接可达性(单页形式平凡可达)、注册表与实际 HTML 一一对应。页数达到 6 且正反向可达时检查默认预算: 首页 5 至 8 个直达入口、最大点击深度 2、分类/索引页至少 3 个不同子目标、不连续两层索引页;超预算必须有 form 的 `exceptions` 非空,否则报 error。

`validate_run.py --report` 的合并会原样保留 `ui_checks` 与信息架构相关的其他顶层分节;顶层 `ok` 只有机器检查通过、`ui_checks` 非空且全部为 pass、已有记录没有未解释的 `ok:false` 时才可能为 true。信息架构结果可写入 validation.json 的独立分节;本脚本不自行改写 validation.json。
