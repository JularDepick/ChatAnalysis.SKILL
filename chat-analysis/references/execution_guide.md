# ChatAnalysis.SKILL 执行细则

> 本文由 SKILL.md 的 Phase 0 至 Phase 3、质量检查与自迭代规则迁入,保留原章节编号与完整内容。先读 [SKILL.md](../SKILL.md) 的硬规则、门禁摘要与工作流概览,再按本文对应章节执行。工作区私有目录 `.agent/`、`.agents/`、`temp/` 只按 [agent_workspace.md](agent_workspace.md) 使用,不进入交付。

---

## Phase 0: 只读预检、启动确认与配置

### 0.1 输入检测

只读预检,不写工作区。不做格式限制,默认接受任何可读的聊天导出;用户不需要预先转换。Agent 探测容器与结构并规范化为唯一标准格式 `chat-analysis.input.v1`;只要含时间、人物、对话三要素即可分析,缺失时按质量标记或询问用户,不得仅因格式未知拒收。先识别容器,再识别结构:

| 容器 | 典型特征 | 检测入口 |
|:---:|:---:|:---:|
| 文本 | 日期头、发送者前缀或 QCE v6 多行 TXT | 多模式正则评分 |
| JSON | QCE 单文件 JSON、Telegram Desktop JSON、AI 对话导出 | 顶层键与消息结构指纹 |
| JSONL | 通用 JSONL 或 QCE manifest + chunks | 首行键、目录清单与 manifest |
| 目录或归档 | Slack 导出目录、Discord 数据包、分块导出 | 目录布局或 ZIP 目录 |

QCE v6 含单文件 JSON、manifest+chunks 与多行 TXT;检测须带置信度与命中证据,低置信度时让用户在前 2-3 个候选中确认。格式见 [data_adapters.md](data_adapters.md);转换见 [JSON](input_conversion_json.md)、[Excel/CSV](input_conversion_excel.md)、[纯文本](input_conversion_text.md)。

### 0.2 聊天模式检测

统计前 500 条规范化消息中的不同发送者数: 大于 2 为群聊,等于 2 为私聊,等于 1 时提示用户确认。用户可手动覆盖。

### 0.3 启动确认与一次配置卡

先发启动确认卡(TOKEN+AI 声明),取得明确答复后再发配置卡。字段与问题卡模板见 [startup_flow.md](startup_flow.md)。

- **通用字段** — 平台、模式、输出目录与输出模式(`md`/`html`/`all`)、时区、身份脱敏、并行子代理上限、叙述人称、敏感内容范围,以及时间线、纯文本玩法是否启用;敏感内容大赏仅用户主动要求时开启,开启必问 `sensitive_award_detail`。
- **仅 html/all** — HTML 路线(明确选 `static`/`vitepress`,不得代选,等价见 [html_output_routes.md](html_output_routes.md))、`theme` 与 `layout`(可先看 [UI 预览](../ui/preview.html) 再选)、完整长页、头像嵌入。
- **仅群聊** — TOP N(默认 10,最大 20);more/ 精彩、神人发言逐项确认;群聊历险记。后二者不设固定条数或最低条数,按 [play_statistics.md](play_statistics.md) P5、P7、P8、P10 与证据决定;历险记至少 3 个有证据事件。
- **焦点用户(可选)** — 默认客观双向(私聊)或全体分析(群聊);仅用户要第一人称或指定焦点分析时询问,不得设为必答;第一人称才需指定“我”对应哪个账号。
- **时区** — 优先用导出元数据时区;缺失时必须询问用户确认,不得假定或使用运行机器时区;确认结果写入 header 的 `report_timezone` 与 `source_timezone`,如实记录状态。
- **显示身份与脱敏** — 默认别名/代号;可用用户指定昵称(不含账号/UID),昵称本身即脱敏;真实身份须用户明确授权。
- **设计生效记录** — `design.requested/effective {layout,theme}` 区分请求与实际;`effective` 必须等于用户最终同意的 `requested`,不得预设;变更须经同意并更新 `requested`,差异写 `README.ai.md`。

**目录初始化:** 只有启动确认、配置确认与 Phase 1 授权齐备后,才可初始化目录、创建 `.output/`、复制/迁移数据或运行脚本。标准结构为 `workdir/data/` 与 `workdir/.output/`;原始数据在根目录时须在配置卡说明迁移方案并取得同意,再创建 `data/` 并移入。授权后复制 `ui/` 到 `.output/ui-preview/`,用户要求预览时告知查看其中 `preview.html`,非交付体系。

### 0.4 媒体资源选择(仅既有报告,纯文本玩法不涉及媒体与头像)

规范化后按 `media[]` 与 `data/` 扫描媒体,缺失须告知;使用范围(全部/选择性/不使用)优先并入配置卡,无法预检时 Phase 1 后只补问,未明确答复不得默认使用。尺寸、路径与安全映射见 [frontend_spec.md](frontend_spec.md) 与 [security.md](security.md#安全渲染);各 `.xxx/` 独立迁移 `resources/`,大文件默认过滤 10MB。

## Phase 1: 规范化、解析与统计

仅在启动确认、配置确认与 Phase 1 授权齐备后执行。先把原始数据规范化为唯一标准输入,再基于标准输入提取多维统计,输出 `.output/chat_stats.json`。

### 1.1 规范化与适配器生成

本 SKILL 不提供固定平台解析器。运行时按数据格式编写适配器,输出 `.output/normalized/normalized.jsonl` 与 `conversion_report.json`;下游只读标准文件。按 [data_adapters.md](data_adapters.md) 容器优先规则选择适配器,按 [input_format.md](input_format.md) 映射字段。

流程: 读取实际数据 20-50 行 → 输出带置信度的检测报告 → 改写参考适配器并写入 `.output/scripts/` → 生成标准文件与转换报告 → 按 [校验样例](validation_examples.md) 自行编写并运行标准输入校验 → 迭代修正 → 统计。

### 1.2 唯一标准输入

所有原始格式统一为 `chat-analysis.input.v1`: UTF-8 无 BOM 的 JSONL,首行 header,之后为 message;字段、缺失、重复、排序规则见 [input_format.md](input_format.md)。时间用 UTC 毫秒并保留源偏移;发送者稳定 ID 优先于显示名。统计脚本不得重新读取平台原始结构。

### 1.3 统计输出

输出 `chat_stats.json`,结构见 [script_writing_guide.md](script_writing_guide.md) 第 6 节。至少包含: `meta`、`basic`、`time`、`content`、`interaction`、`media`、`keywords`、`keywords_by_sender`、`user_stats`、`top_users`。

### 1.4 发送者消息量分层(原“活动断层”)

按消息量降序对合格人类做累计覆盖分层:累计首次达 50% 为 Tier A、80% 为 Tier B,其余 Tier C;并列不拆,分母 `N_H`,排除 Bot/系统/撤回;`N_H < 100` 或少于 5 人不分层。这是横截面消息量分层,不是时间趋势;诊断与敏感性见 [play_statistics.md](play_statistics.md) P6。

### 1.5 数据完整性验证

先按 [校验样例](validation_examples.md) 自行编写并运行标准输入校验: 必填字段、计数、唯一性、引用与排序;未通过不得进入统计。再验证: 总消息数、有效消息数、日期范围、发送者区分、焦点用户(如指定)存在、消息类型分布、时间序列求和、媒体汇总与用户统计的一致性;未通过不得进入 Phase 2。

### 1.6 Phase 1 完成确认

Phase 1 完成后向用户报告数据扫描结果与校验结论,并请其明确确认 Phase 1 完成并同意进入 Phase 2;仅 html/all 同卡确认输出形式:

> - **完整版 + 纯净版(推荐)** — `.full/` + `.pure/`
> - **仅纯净版** — 只生成 `.pure/`
> - **仅完整版** — 只生成 `.full/`
> - **含敏感内容大赏** — 完整版 + `.sensitive/` + `.parts/`

未得到明确确认停在“待 Phase 1 完成确认”,不得进入 Phase 2。路线须已在 0.3 明确选定,否则停在“待配置确认”只补问路线;路线专属前置约束按 [html_output_routes.md](html_output_routes.md) 确认,不得代选。无敏感内容时直接告知用户。md 模式无需选择形式。

## Phase 2: 深度分析报告

仅在取得 Phase 1 完成确认后开始。平台支持子代理时须用;每篇先理解玩法意义与趣味,不得凑数;先读 [play_guide.md](play_guide.md)、[subagent_guide.md](subagent_guide.md)、[展示规范](presentation_guide.md) 1.1 与 [统计规范](play_statistics.md) 2.2.1。

### 2.1 输出结构

目录结构见 [output_structure.md](output_structure.md)。关键约定: `md/` 与每个选中的 `html/<形式>/` 各自独立、互不指向;`html/` 生成期从 `md/` 渲染,交付后不依赖 `md/`;临时文件写 `.cache/`,清单为内部 `.output/output_manifest.json`。

### 2.2 子代理调度策略

平台支持子代理时必须使用(可后台并行则并行),仅不支持时顺序执行或主对话完成。每个子代理任务包须自包含: 目标、所服务玩法的意义与趣味要求(先读 [play_guide.md](play_guide.md) 并写明对玩法的理解)、输入切片、独占输出文件、验收条件、回传格式;不得只交模板或空壳。分派与验收见 [subagent_guide.md](subagent_guide.md)。子代理只能读分配数据,不得改写其他代理文件或共享统计。

**私聊模式(2 人):**

| 子代理 | 职责 |
|:---:|:---:|
| analyse-agent | 5 篇统计分析 |
| report-agent | 4 篇综合报告(含关系动态) |
| topic-agent | N 篇话题专题 |
| personality-agent | 2 篇画像(并排对比) |

私聊默认并行上限 3,超出时分批执行。

**群聊模式(多人):**

| 子代理 | 职责 |
|:---:|:---:|
| analyse-agent | 5 篇统计分析(含交叉分析) |
| report-agent | 4 篇综合报告 |
| topic-agent | N 篇话题专题(篇数由 P3 证据门槛决定) |
| personality-batch-A/B/C | 分批生成用户画像 |
| brilliant-agent | 精彩发言(Phase 0 选择后) |
| legendary-agent | 神人发言(Phase 0 选择后) |
| adventures-agent | 群聊历险记(Phase 0 选择后) |

**调度规则:** 并行数不超过 Phase 0 上限(私聊默认 3,群聊默认 5,最大 9),超出时分批;同批可同时启动;brilliant/legendary/adventures 仅在 Phase 0 选择后调度;每个子代理上下文自包含。每个子代理只写自己的输出文件,索引与共享文件由主对话合并。

### 2.3 写作规范

每篇报告应基于证据、限定性语言,关键主张附可回查引文与统计,说明范围与局限,遵循叙述视角。数字由脚本重算并给出分母、门槛与不确定性;篇幅以信息密度为准,不灌水。证据标准见 [methodology.md](methodology.md) 3.6。

**禁止:** 无证据论断、推测私人生活或心理健康、包含敏感个人信息、空洞总结、把相关当因果。

### 2.4 话题检测

四阶段见 [topic_patterns.md](topic_patterns.md): 发现(抽样种子) → 分类(对话段多标签,关键词仅候选) → 深潜(引文/反例/分母) → 交叉(话题×时间/发送者/情绪)。报告给覆盖、未归类与门槛;分诊线非显著性,见 P3。

### 2.5 沟通行为画像(人格画像)

**私聊:** 聚焦关系动态、沟通模式、情感交流,双方并排对比,包含关系演变。分析主动性差异、回复延迟/相邻发言切换间隔、情感支持模式。

**群聊:** 聚焦个人沟通风格、社交角色、互动模式。分析 Bot 互动、回复目标、角色假设(话题驱动者、回应者、潜水者、Bot 用户、梗传播者等)。角色原型是可多选、可随时间变化的假设,不是对人的定性。

通用: 观察须有证据与反例、限定性语言与局限性声明;指情境沟通行为,非心理测评或稳定人格;仅合格人类,低于 30 条 `N_H` 或 3 个活跃日只作低证据观察。口径见 [play_statistics.md](play_statistics.md) P4 与 [personality_guide.md](personality_guide.md)。

### 2.6 精彩发言 / 神人发言(群聊,可选)

仅 Phase 0 选择后生成。精彩/神人发言不设固定条数,候选须来自合格人类文本、可回链、去重并按 rubric 评分;双评与防灌水见 [play_statistics.md](play_statistics.md) P7、P8。

**推荐扩展(非默认):** 梗速查表、内容集锦、深度点评、时间线大事记、社交网络图。前三项统计条件与后两项见 [play_statistics.md](play_statistics.md) P9;不主动引导敏感内容大赏。

### 2.7 群聊历险记(可选)

以不同用户第一人称写基于真实事件的创意叙事;不设固定行数,至少 3 个可回查事件,开头嵌 AI 声明,事实句回链事件账本。见 [play_statistics.md](play_statistics.md) P10。

### 2.8 高风险内容处理

一般敏感内容 — 添加视觉警告。严重违法/色情 — 按 [sensitive_content.md](sensitive_content.md) 执行。任务结束后向用户报告处理情况。

### 2.9 子代理拒绝恢复

尊重模型的拒绝。先检查是否触及隐私或安全边界;仅在去除敏感内容、缩小范围、改为合规转述后重试。不得通过改写提示词规避拒绝;仍拒绝则记录限制并交由主对话说明。

### 2.10 Phase 2 完成确认

Phase 2 完成后向用户报告生成的报告数量、覆盖范围、各模块实际分母、未达门槛项和未报区间理由,并请求用户明确确认报告完整性与是否进入 Phase 3。未得到明确确认则停在“待 Phase 2 完成确认”,不得进入 Phase 3。

HTML 的每个选中形式在进入 Phase 3 前还须按 [information_architecture.md](information_architecture.md) 准备页面注册表和纯文本页面安排预览,作为 Phase 2 完成确认的一部分取得用户明确确认。报告确认不等于页面结构确认;用户要求调整时先更新方案与注册表再重新确认。默认扁平预算、标题注册表、标题/面包屑/首页链接与正反向可达要求见该规范与 [startup_flow.md](startup_flow.md)。

### 2.11 事件时间线(可选)

用户选择后生成,默认关闭;见 [event_timeline.md](event_timeline.md)。

### 2.12 纯文本玩法(可选)

仅用户选择后生成,默认关闭;只用合格人类 `kind: text`,无媒体依赖与交互控件。名片顶部按 text_plays.md 2.1 声明一次;海报按门槛降级;名言须有逐字原话、message_id、语境字段、先原语境后独立释义与 AI 声明。

## Phase 3: 输出渲染与清理

### 3.1 输出模式

所有模式均生成 `chat_stats.json`(Phase 1 产物)和 `md/`(Phase 2 核心输出)。

| 模式 | 描述 | md/ 行为 | html/ 行为 |
|:---:|:---:|:---:|:---:|
| `md` | 仅核心输出 | 保留 | 不生成 |
| `html`(推荐) | 核心 + 渲染 | 保留,可被后续重渲染覆盖 | 从 md/ 渲染生成 |
| `all` | 核心 + 渲染 + 保留 md | 受保护,不被重渲染覆盖或自动清理 | 从 md/ 渲染生成 |

### 3.2 HTML 渲染

两路线共用同一设计、玩法与验收标准,详见 [html_output_routes.md](html_output_routes.md);均按 [安全渲染](security.md#安全渲染) 做输出编码、白名单与路径校验,设计系统见 [frontend_spec.md](frontend_spec.md)。

**static:** 按 [script_writing_guide.md](script_writing_guide.md) 第 3 节渲染;敏感标记转 `<details>`;页面、数据与资源仅在本形式目录内自包含,不跨形式。

**vitepress:** 按 [html_output_routes.md](html_output_routes.md) 构建并发布;`.pure` 从独立净化源构建,聊天原文禁入 Vue 模板/原始 HTML/`{{ }}`。

**事件时间线(可选):** 仅启用时按 [event_timeline.md](event_timeline.md) 生成页面与数据副本;`.pure` 从过滤后数据重建。

**纯文本玩法(可选):** 仅启用时按 [text_plays.md](text_plays.md) 生成 `more/person-cards/`、`more/chat-poster/`、`more/maxims/` 页面;`.pure` 从过滤后数据重建。

### 3.3 可移植性

所有 HTML 本地 `href` / `src` 与页面链接必须相对且可解析,部署到 nginx 任意子路径均可用;禁止根绝对路径、硬编码域名、`../` 越界与任何跨形式或外部数据引用。详见 [output_structure.md](output_structure.md)。

### 3.4 验证

按 [校验样例](validation_examples.md) 第 8、9、10、11 节与 [html_output_routes.md](html_output_routes.md) 自行校验: Markdown、媒体、统计、敏感标记与链接完整;两路线按同一标准检查导航、主题持久化、排行、响应式与发布副本;仅复制各体系到空目录并挂 nginx 子路径,扫描全部链接(含 CSS `url()`/`@import`),确认无悬空、越界、外部请求、内部产物名或外部来源。HTML 另按 [information_architecture.md](information_architecture.md) 逐页检查最终 DOM: 每页恰一个 h1、标题注册表一致、兄弟标题限定唯一、面包屑祖先正确、首页链接回到入口、标签目标一致、全站正反向可达与层级预算。自动校验不替代浏览器复核;不通过不得交付。

### 3.5 文件清理与输出清单

临时文件写 `.output/.cache/`;VitePress 缓存写入 `.output/vitepress/cache/`,任务后清理,`node_modules/` 不交付。Phase 3 顺序: 质检 → 隐私扫描 → 清缓存 → README.ai.md → output_manifest.json → 校验并保存 validation.json → 交付。

### 3.6 README.ai.md

`.output/README.ai.md` 写概况、架构、目录、来源、统计字段、焦点用户与复用指南;按路线文档写构建、发布、`design.requested/effective`、路径验收与 ui-preview 复制状态;不得含绝对路径或未脱敏标识。

## 质量检查

- **数据完整性:** 标准输入校验通过、统计一致、日期范围准确、发送者正确区分、时间序列与媒体汇总可重算。
- **报告质量:** 每个重要论断有可回查证据、覆盖范围明确、画像含局限性声明、无敏感个人数据泄露、无最低行数凑数。
- **分析深度:** 至少一个本数据支持的发现,按 [play_guide.md](play_guide.md) 的深度阶梯核对事实、模式、解释与边界;只交表格或通用评语不算合格。
- **信息架构与标题:** HTML 的页面安排已按 [information_architecture.md](information_architecture.md) 确认;每页恰一个可见 h1,面包屑指到真实父级,首页链接回到入口,标签与目标一致,全站正反向可达,层级与标题唯一性符合已确认预算;校验记录含结构断言而非只查链接存在。
- **统计口径:** 每个量化结论有分子/分母、排除规则、不确定性、门槛与敏感性;排名并列与覆盖率清楚;不设固定条数、固定引文数或证据配额;阈值未写成统计显著性。
- **评分与复核:** 编辑评分有 rubric;双评一致;未人工复核时如实披露;关键引文与数值可重算、可回链。
- **输出质量:** md 完整、媒体路径有效;HTML 路线按统一标准核对渲染、主题、排行、响应式与发布副本一致性,缓存已清理;各交付体系独立自足、互不指向,引用相对且子路径可解析;不得以路线为由降低标准。
- **安全与隐私:** 动态内容已转义、无危险协议或越界路径、已按授权脱敏、无原始身份与绝对路径泄露;交付无外部数据来源、内部产物名或 `stats_path`;VitePress 源无未转义原文进入 Vue 模板,无未授权外部搜索或 CDN,`.pure` 为独立构建。
- **纯文本玩法(启用时):** 只用文本字段;人物名片含规范声明;名言有逐字原话与 AI 生成释义声明;无媒体依赖或玩法交互控件。
- **敏感内容大赏(启用时):** 按所选 `sensitive_award_detail` 展示,`full_details` 含原文细节与语境,`categories_only` 显著标注且不含原文;manifest 的 `detail_mode` 一致,不得擅自只分类。
- **文件组织:** 目录结构正确、`chat_stats.json` 有效、`output_manifest.json` 与实际一致、`README.ai.md` 存在、`.cache/` 已清理、无孤立文件、校验记录已保存。

## 自迭代规则

默认不迭代;仅用户明确要求时写入。用户的想法与建议是对话内容,不是规则。迭代时禁止写入任务数据、敏感内容或迭代日志,保持 SKILL 纯净与引用通用,编码模式而非实例,提供预设选项(2-4 个)。任务中迭代用子代理并行处理,互不阻塞。
