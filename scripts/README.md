# 开发期脚本

本目录是仓库级开发与维护工具,面向 SKILL 维护者与交付前测试。它们**不属于 SKILL 本体**,不随 `chat-analysis/` 分发,也不是使用 SKILL 的 Agent 的运行时依赖。

使用 SKILL 的 Agent 应按 `chat-analysis/references/validation_examples.md` 的验收思路,结合实际字段与环境自行编写校验;不要假定本目录存在。

| 脚本 | 用途 |
|:---:|:---:|
| `validate_skill.py` | 校验 SKILL 包结构: frontmatter 字段、name 与目录一致、metadata 类型、相对链接、emoji 与正文长度提示 |
| `validate_input.py` | 校验 `chat-analysis.input.v1` 规范化 JSONL: 字段、计数、唯一性、引用、排序与质量标记 |
| `validate_run.py` | 校验输出目录: `chat_stats.json` 不变量、Markdown 敏感标记、output_manifest 及可选玩法 manifest 块、静态 HTML 路径与 VitePress 发布副本等 |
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
