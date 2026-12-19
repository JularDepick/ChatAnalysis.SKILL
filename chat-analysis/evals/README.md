# 评测资产

本目录用于按需评测 skill 的触发与输出质量,运行时不会自动加载。

- [evals.json](evals.json): 端到端用例与确定性断言;可用于 with-skill / without-skill 对照。
- [trigger_queries.json](trigger_queries.json): 20 条触发查询(10 条应触发、10 条不应触发),用于描述与触发率评测。
- `files/`: 合成夹具,不含真实用户数据;[context_gate_chat.md](files/context_gate_chat.md) 用于语境依赖与展示去重的通用回归;[group_sample.jsonl](files/group_sample.jsonl) 为群聊样例;[injection_chat.md](files/injection_chat.md) 为不可信输入样例。

当前版本只提供评测定义与夹具,尚未在本机执行完整模型评测。运行评测时请记录模型、工具版本、尝试次数、用量与原始评分证据。
