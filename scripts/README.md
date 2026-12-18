# 开发期脚本

本目录是仓库级开发与维护工具,面向 SKILL 维护者与交付前测试。它们**不属于 SKILL 本体**,不随 `chat-analysis/` 分发,也不是使用 SKILL 的 Agent 的运行时依赖。

使用 SKILL 的 Agent 应按 `chat-analysis/references/validation_examples.md` 的验收思路,结合实际字段与环境自行编写校验;不要假定本目录存在。

| 脚本 | 用途 |
|:---:|:---:|
| `validate_skill.py` | 校验 SKILL 包结构: frontmatter 字段、name 与目录一致、metadata 类型、相对链接、emoji 与正文长度提示 |
| `validate_input.py` | 校验 `chat-analysis.input.v1` 规范化 JSONL: 字段、计数、唯一性、引用、排序与质量标记 |
| `validate_run.py` | 校验输出目录: `chat_stats.json` 不变量、Markdown 敏感标记与体系隔离、output_manifest 及可选玩法 manifest 块、HTML URL 引用与跨体系引用、VitePress 发布副本等 |
| `validate_event_timeline.py` | 校验事件时间线账本: event_id、证据引用、区间、片段逐字文本、views 与 coverage |
| `validate_text_plays.py` | 校验人物名片、聊天数据海报与名言提取的可选块与文件: 规范声明、AI 声明、名言的逐字原话、maxims.json 副本等 |

脚本只依赖 Python 标准库。在仓库根运行:

```text
python -B scripts/validate_skill.py
python -B scripts/validate_input.py .output/normalized/normalized.jsonl
python -B scripts/validate_run.py --output .output --stage all --report .output/validation.json
python -B scripts/validate_event_timeline.py .output/event_timeline/events.json --normalized .output/normalized/normalized.jsonl
python -B scripts/validate_text_plays.py --output .output --normalized .output/normalized/normalized.jsonl
```

以上命令以某次分析已经生成 `.output/` 为前提;仓库本身不附带 `.output/`。全新检出时,请把命令中的 `.output` 换成实际输出目录,或指向 `temp/` 下的合成夹具(该目录被 Git 忽略,不随仓库分发)。`validate_event_timeline.py` 与 `validate_text_plays.py` 需要读取规范化的 `normalized.jsonl` 做交叉校验;如果文件不在默认位置,请用 `--normalized` 显式指定,否则对应校验可能被跳过或降级。

`validate_skill.py` 默认检查仓库根下的 `chat-analysis/`,可用 `--skill-dir` 指定其他路径。`validate_run.py`、`validate_event_timeline.py` 与 `validate_text_plays.py` 也可用于检查合成夹具或样例;它们不替代语义复核与浏览器验证。

`validate_run.py` 默认要求新任务存在 `output_manifest.json`,缺失会报错;只有检查旧布局时才显式加 `--allow-legacy`(给出告警并按旧路径继续)。`--stage all` 还会核对事件时间线启用时每个选中形式目录的 `more/event-timeline/events.json` 自包含副本。`validate_event_timeline.py` 会检查 method、coverage、views 与片段消息的必填字段。

`validate_run.py` 会检查 output_manifest 的 `event_timeline`、`person_cards`、`chat_poster`、`maxims` 可选块的路径和文件存在性;`validate_text_plays.py` 进一步检查纯文本玩法的规范声明、名言 `quote_text` 非空且逐字子串、原话回链、HTML 副本一致性等。纯文本玩法校验只在对应块 `enabled: true` 时检查;未启用时跳过。

使用 `--report .output/validation.json` 时,校验先执行、结果后写入。如果 manifest 的 `validation` 已指向尚不存在的文件,首次会报缺失;可先把 `validation` 写为 `null`,运行一次生成 `validation.json`,回填 `validation: "validation.json"` 后再跑一次确认。

### validate_run.py 规则补充

本节说明 `validate_run.py` 的验收规则,不替代 `chat-analysis/` 中的 SKILL 文档。


- `chat_stats.json` 的 `top_users` 接受文档对象列表,例如 `[{"alias": "用户A","messages": 60,"share_pct": 60.0}]`。逐项校验 `alias` 为非空字符串且属于 `user_stats`,`messages` 为非负整数,`share_pct` 为 0 到 100 的有限数值,并检查 `alias` 不重复;旧字符串列表只保留兼容告警,不再触发 `TypeError`。
- 取消 `.whole` 跨形式导航例外: 任何本地 `href`/`src` 解析后落在当前形式目录之外一律报错,包括 `.full`/`.pure` 指向 `html/.whole/chat.html` 的导航;各形式目录独立成交付体系,不设其他形式互链或资源引用例外。渲染 URL 的检查除 `href`/`src` 外还覆盖 `srcset`、`imagesrcset`、`poster`、`data`、`action`、`formaction`、`cite`、`background`、`longdesc`、`usemap`、`manifest`、`xlink:href` 等属性、`meta refresh` 以及 CSS `url()`/`@import`;本地目标必须在当前形式目录内且存在。
- 产物 HTML 硬门槛: 所有本地 URL 引用必须是相对路径,不得根绝对路径,才能在 nginx 任意子路径直接访问。根绝对路径(含 `/`、Windows 盘符或反斜杠)报错,VitePress 的 `map_base_path` 例外已取消。`http`/`https`/`mailto` 等协议外链一律报错,不设白名单;`#` 锚点跳过,页面 URL 属性中的 `data`/`javascript`/`file`/`blob` 等危险协议报错,CSS 内联 `data:` 资源因不产生外部依赖而放行。所有本地引用解析后必须位于当前形式目录内,目标不存在按断链报错。构建期哈希不触发路径错误,但引用带哈希的文件而产物缺失仍按断链报错。
- VitePress 的 `vitepress.base` 仅接受 `'./'`,`relocatable` 必须为 true。`base` 为 `'/'` 或 `'/xxx/'` 等旧构建会报明确错误,指出根绝对路径产物不符合相对路径硬门槛,并提示改用 `base: './'` 或取消哈希/后处理。
- Markdown 体系校验: 对 `.output/md/` 下所有 `.md` 校验 Markdown 行内链接、图片、引用定义、自动链接及内嵌 HTML 的 `href`/`src`/`srcset`/`poster`/`data` 等 URL 引用。本地目标解析后必须位于 `md/` 目录树内且存在;越界、根绝对路径、盘符、`file:` 与 `data:` 等危险协议报错。`http`/`https` 等外部链接(含自动链接)报错,不设白名单;代码块与行内代码中的示例不按链接解析;正文中不在代码或引用块内的裸 `http(s)://` URL 也报错,防止 Markdown 渲染器自动转成外链。`#` 锚点允许。
- 交付文本的内部来源检查: Markdown 正文与 HTML 可见文本中,出现 `chat_stats.json`、`normalized.jsonl`、`conversion_report.json`、`deep_analysis.json`、`README.ai.md`、`output_manifest.json`、`validation.json` 或 `scripts/*.py` 等内部产物名,且前后 80 字符内邻近 `数据来源`、`统计来源`、`完整数据见`、`详见`、`参见` 等标注词时报错;未邻近上述标注词时,单独的内部文件名只告警,但 `.output/`、`md/`、`scripts/`、`normalized/` 等内部路径、`../` 父目录路径、`file://` 或盘符绝对路径立即报错。`数据来源:` 后紧跟带扩展名的文件路径(例如 `../raw/input.json`)或外部 URL 也报错。HTML 的 `blockquote`、`pre`、`hidden` 与常见聊天原文类名节点,以及 Markdown 的 `>` 引用块、围栏代码块、行内代码不参与来源文本判定,以免误伤聊天原文;链接与 URL 属性仍全部检查。HTML 本地引用若指向 `md/`、`chat_stats`、`scripts/` 等内部产物路径也报错。
- 独立副本模拟: `--stage all` 时分别将 `.output/md/` 与每个 HTML 形式目录单独复制到临时目录的嵌套子路径,只在该副本内重新解析本地 URL 目标,验证仅保留该体系时链接仍闭合。`report.info.delivery_isolation` 输出 `systems_checked`、`isolated_copy_ok` 与 `failed_systems`;外链、绝对路径、越界或断链会使对应体系不通过。来源文本错误不影响该布尔值,但会进入总 `errors`。
- 体系隔离回归测试位于 `temp/isolation-fix/validator-tests/test_delivery_isolation.py`,覆盖 Markdown 链接闭环、外链与内部来源标注、HTML 多类 URL 属性、取消 `.whole` 导航、可见文本来源判定与独立副本摘要,可运行 `python -B -m unittest discover -s temp/isolation-fix/validator-tests -p "test_*.py" -v`。旧用例中曾断言 `.whole` 导航与外链告警的条目已改为断言错误。
- 内容不变量: `.full` 中 `md` 的受控 `sensitive-start` 标记必须转成独立敏感 `<details>` 且不得残留标记注释; `.pure` 不得保留敏感 `<details>`。同路径 `.full`/`.pure` 正文页中,不在 `details` 内的普通 `blockquote` 全量归零报错,部分减少告警,提示可能误删证据引文或范围声明。启用 `event_timeline`、`maxims`、`person_cards`、`chat_poster` 时还检查关键结构或内容未被清空。
- 手写静态路线的严格检查(存在 `output_manifest.json` 且 `html_route=static`)覆盖每页 `skip-link` 与 `main#main-content`/`tabindex`,`theme.js` 在 `head` 同步加载且包含主题与打印钩子,`style.css` 链接,`:focus-visible` 与 `prefers-reduced-motion`,表格 `caption`/`th scope`/`.table-scroll` 的可访问名称与 `tabindex`,以及 `.danger-block` 的真实可见警告文字。VitePress 路线禁止注入 `data-theme`/`theme.js`;页面级 UI 缺项在 VitePress 路线按告警报告,设计契约违规按硬错误处理(见下条)。
- `design.requested`/`design.effective` 契约: `html`/`all` 任务中 `requested.layout` 与 `requested.theme` 必须非空,空串、`null` 或缺少 `design` 均报错;`effective.layout`/`effective.theme` 必须为非空字符串且与 `requested` 完全一致。不一致直接报错,`design.differences` 不能为未实现的设计开脱;用户明确同意变更后应把 `requested` 改写为已同意的值,再在 `differences` 逐项记录差异并在 `README.ai.md` 与交付说明中披露。`static` 路线可省略 `design.custom_theme`;`vitepress` 路线必须 `design.custom_theme=true`,并具备真实自定义主题证据:主题入口接入本地 Layout/组件且存在真实 Vue 模板或组件实现,仅默认主题入口、仅变量 CSS 或只有大段自定义 CSS 不算自定义主题。所选布局还须有对应实现证据(`data-layout` 或布局类名等),主题须能在主题源码或样式中找到色板或主题命名变量证据,找不到色板或变量证据时给出明确告警并说明期待的色值或变量名。`effective` 为 `vitepress-default-docs`、`vitepress-default` 或其它默认文档站标记时直接报错,提示必须用自定义主题实现选定设计系统,默认主题只算构建骨架。
- 兼容说明: 旧 `temp/validate-fixture/.output` 没有 `output_manifest.json`,且缺少新增 UI 标记与敏感 `details`。使用 `--allow-legacy` 时这些新增项按告警输出,旧正例仍返回 0;新任务存在清单时同样问题按错误处理。合成正反例位于 `temp/fix-playbook/validator-tests/test_validate_run.py`,路线平权设计契约用例位于 `temp/startup-refactor/validator-tests/test_validator_parity.py`,可分别运行 `python -B -m unittest discover -s temp/fix-playbook/validator-tests -p "test_*.py" -v` 与 `python -B -m unittest discover -s temp/startup-refactor/validator-tests -p "test_*.py" -v`。
- 相对路径回归测试位于 `temp/relpath-fix/validator-tests/test_validate_relpath.py`,覆盖根绝对路径被拒、`base: './'` 通过、相对资源在 nginx 子路径模拟目录下仍可解析,可运行 `python -B -m unittest discover -s temp/relpath-fix/validator-tests -p test_validate_relpath.py`。
