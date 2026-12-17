# chat-analysis 开发说明

本目录是 ChatAnalysis.SKILL 的 SKILL 本体。面向使用者的安装与功能说明见仓库根 [README](../README.md)。

## 目录结构

```text
chat-analysis/
├── SKILL.md
├── README.md
├── README.en-US.md
├── examples/
│   └── sample_chat.md
├── evals/
│   ├── README.md
│   ├── evals.json
│   ├── trigger_queries.json
│   └── files/
│       ├── group_sample.jsonl
│       └── injection_chat.md
├── references/
│   ├── data_adapters.md
│   ├── frontend_spec.md
│   ├── handbook.md
│   ├── methodology.md
│   ├── output_structure.md
│   ├── personality_guide.md
│   ├── script_writing_guide.md
│   ├── security.md
│   ├── sensitive_content.md
│   └── topic_patterns.md
└── scripts/
    ├── validate_skill.py
    └── validate_run.py
```

## 开发校验

- 技能包结构与 frontmatter: `python chat-analysis/scripts/validate_skill.py`
- 运行时输出: `python chat-analysis/scripts/validate_run.py --output .output --stage all`
- 评测资产与夹具见 [evals/README.md](evals/README.md)。

脚本只依赖 Python 标准库;`validate_run.py` 应在 Phase 1 后与交付前运行。
