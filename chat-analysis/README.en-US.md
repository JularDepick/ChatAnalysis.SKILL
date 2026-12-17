# chat-analysis Developer Notes

This directory is the SKILL package of ChatAnalysis.SKILL. See the repository [README](../README.md) for user-facing installation and feature documentation.

## Directory Structure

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

## Development Checks

- Package structure and frontmatter: `python chat-analysis/scripts/validate_skill.py`
- Runtime output: `python chat-analysis/scripts/validate_run.py --output .output --stage all`
- Evaluation assets and fixtures: see [evals/README.md](evals/README.md).

The scripts use only the Python standard library. Run `validate_run.py` after Phase 1 and before delivery.
