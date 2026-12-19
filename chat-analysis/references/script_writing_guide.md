# 聊天分析脚本编写指南

本文档包含运行时编写分析脚本的模式、约定和最佳实践。脚本不是预置的——每次任务根据实际数据格式现场生成。

> 更新说明(2026-12-17): 唯一标准输入契约 `chat-analysis.input.v1` 见 [input_format.md](input_format.md);原始格式探测见 [data_adapters.md](data_adapters.md);三类输入的参考转换程序见 [input_conversion_json.md](input_conversion_json.md)、[input_conversion_excel.md](input_conversion_excel.md)、[input_conversion_text.md](input_conversion_text.md);安全渲染、转义、路径与隐私见 [security.md](security.md);玩法总体、分母、Wilson 与 bootstrap、最低门槛和 P1-P14 口径见 [play_statistics.md](play_statistics.md)。本文所有统计与渲染示例只读取 `normalized.jsonl` 的标准字段;渲染示例中的动态值必须按 security.md 转义,不得直接照抄不安全的 f-string。

## 核心原则

> 每次聊天导出都有细微的格式差异。适配器必须适配数据,而非反过来。
> 先读取实际数据,再编写脚本。原始输入由适配器规范化为 `chat-analysis.input.v1`,统计与渲染脚本只读标准文件。

---

## 1. 标准消息访问与适配器骨架

> 本节替代早期按平台原始结构直接解析消息的示例。统计、报告与渲染只读取 `.output/normalized/normalized.jsonl`;原始输入到标准输入的转换见 [input_format.md](input_format.md) 与三份转换指南。

### 1.1 载入标准文件

```python
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

NORMALIZED = ".output/normalized/normalized.jsonl"

def load_normalized(path=NORMALIZED):
    with open(path, "r", encoding="utf-8") as f:
        lines = [json.loads(line) for line in f if line.strip()]
    header, messages = lines[0], lines[1:]
    assert header["record_type"] == "header"
    assert header["schema_version"] == "chat-analysis.input.v1"
    return header, messages

HEADER, MESSAGES = load_normalized()
REPORT_TZ = ZoneInfo(HEADER["report_timezone"])

# 脱敏别名示例(默认生成 用户A/用户B);也可改用用户选定的聊天昵称或指定昵称,须全链路一致。原始 sender_id 不对外。
def build_alias_map(senders):
    aliases = {}
    for index, sender in enumerate(senders):
        suffix = chr(ord("A") + index) if index < 26 else str(index + 1)
        aliases[sender["id"]] = f"用户{suffix}"
    return aliases

SENDER_ALIASES = build_alias_map(HEADER["senders"])
SENDER_ALIASES[None] = "未知发送者"

def parse_timestamp(message):
    ms = message["timestamp_ms"]
    if ms is None:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).astimezone(REPORT_TZ)

def sender_of(message):
    return SENDER_ALIASES.get(message["sender_id"], "未知发送者")

def sender_alias_for_id(sender_id):
    return SENDER_ALIASES.get(sender_id, "未知发送者")

def classify_message(message):
    return message["kind"]
```

后续示例默认 `MESSAGES` 已载入,`REPORT_TZ` 为 header 的 `report_timezone`。`SENDER_ALIASES` 是由 header 的发送者顺序生成的脱敏别名映射,只存在受控内存;`sender_of()` 返回对外统计与展示共用的别名键(示例中的“用户A”“用户B”是脱敏别名)。若用户明确选择聊天昵称或指定昵称作为别名,应改用该昵称并全链路一致,不得同时输出真实账号/UID。原始 `sender_id` 与未选作别名的 `display_name` 只留在内部 normalized 与受控内存映射中。时间统计使用 `parse_timestamp` 返回的 `REPORT_TZ` 本地时间,不依赖运行机器时区。

### 1.2 字段速查

| 需求 | 标准字段 |
|:---:|:---:|
| 时间 | `timestamp_ms`;展示时用 `timestamp_utc` 或按 `report_timezone` 格式化 |
| 发送者 | 内部关联用 `sender_id`;对外统计键与展示用 `sender_of()` 的一致脱敏别名(匿名代号或用户选定的昵称);未选作别名的 `display_name` 只作内部核对,不进入交付物 |
| 文本 | `text`;富文本展示用可选 `rich_text` |
| 类型 | `kind` 枚举;不要从文本猜测 |
| 媒体 | `media[]`;`availability` 与 `path` |
| 回复 | `reply_to_id` 或 `reply_to_raw` |
| 转发 | `forwarded_from` 非 null |
| 系统/撤回 | `kind: "system"` 或 `kind: "recall"` |
| 质量 | `quality_flags`;无效时间不参与时间统计 |

### 1.3 适配器骨架

```text
原始文件 → 容器/结构探测(带置信度) → 适配器映射函数 → 标准 message 列表
        → 去重、派生 ID、回复解析、排序 → 写 header + messages
        → 自编写的标准输入校验 → chat_stats.json
```

- 适配器只负责原始结构到 [input_format.md](input_format.md) 字段的映射;统计函数不读取平台原始字段。
- 参考程序见 [JSON 转换指南](input_conversion_json.md)、[Excel 与 CSV 转换指南](input_conversion_excel.md)、[纯文本转换指南](input_conversion_text.md)。把参考代码改写为运行时脚本写到 `.output/scripts/`,再按 [validation_examples.md](validation_examples.md) 与 [input_format.md](input_format.md) 自行编写并运行标准输入校验。
- 不在统计阶段重新解析原始文件;不在报告生成阶段重新读取原始文件。

### 1.4 常见错误

- 把 `timestamp_ms` 直接当本地时间或用运行机器时区格式化;必须用 `REPORT_TZ`。
- 用显示名当稳定键或对外键;内部关联用 `sender_id`,对外 `chat_stats`/报告/HTML 统一用一致脱敏别名(匿名代号或用户选定的昵称);原始 `sender_id` 与未选作别名的 `display_name` 只留在内部 normalized 与受控内存映射。
- 把 `[图片]` 等占位符留在 `text` 中参与词频;媒体已入 `media` 时应清空占位符。
- 把回复或转发当作 `kind`;它们是关系字段,`kind` 描述正文类型。
- 把未知类型默认归为 `text`;应写 `unknown` 并在报告说明。
- 不核对 `counts`、`messages_total` 与 `messages_with_valid_time` 就开始统计。

---

## 2. 统计计算模式

> 以下示例中的 `messages` 即 `MESSAGES`(从 `normalized.jsonl` 读取的 message 记录)。先按 [play_statistics.md](play_statistics.md) 第 2.1、2.2 节建立官方总体,再做任何指标。`N_all` = `len(N_ALL_MSGS)`,`N_V` = `len(N_V_MSGS)`,`N_H` = `len(N_H_MSGS)`,`N_T` = `len(N_T_MSGS)`,`N_E` = `len(N_E_MSGS)`。对外计数键和展示名一律用 `sender_of()` 返回的一致脱敏别名(匿名代号或用户选定的昵称)。
>
> `chat_stats.json` 的记账口径: `total_messages` 按 `N_all`;`basic.senders` 与 `user_stats.*.total_messages` 是按人类发送者计的 `N_H` 消息量,不含系统、撤回、已确认 Bot 与未知发送者;`valid_messages` 与 `basic.message_types` 按 `N_V`;`basic.dates`/`active_days` 按至少有可定日期消息的 `N_H`;长度、词频等文本指标按 `N_T`,时间分布与切换间隔按 `N_H`,媒体与文本比的分母是 `N_T`。`system`/`recall` 只计 `total_messages`,不计 `basic.senders`、`valid_messages` 或 `message_types`。

```python
CONFIRMED_BOT_IDS = {s["id"] for s in HEADER["senders"] if s.get("is_bot") is True}
HUMAN_SENDER_IDS = {s["id"] for s in HEADER["senders"] if s["id"] not in CONFIRMED_BOT_IDS}

N_ALL_MSGS = MESSAGES
N_V_MSGS = [m for m in MESSAGES if m["kind"] not in {"system", "recall"}]
N_H_MSGS = [m for m in N_V_MSGS if m["sender_id"] in HUMAN_SENDER_IDS]
N_T_MSGS = [m for m in N_H_MSGS
            if m["kind"] == "text"
            and m.get("forwarded_from") is None
            and m["text"].strip()]

MESSAGE_BY_ID = {m["message_id"]: m for m in MESSAGES}

def is_human_sender(sender_id):
    return sender_id in HUMAN_SENDER_IDS

def is_valid_explicit_reply(m):
    target = MESSAGE_BY_ID.get(m.get("reply_to_id"))
    return (m.get("forwarded_from") is None
            and target is not None
            and is_human_sender(target.get("sender_id")))

N_E_MSGS = [m for m in N_H_MSGS if is_valid_explicit_reply(m)]
```

### 2.1 基础统计

```python
def compute_basic_stats(messages, valid_msgs, human_msgs):
    """total_messages=N_all; senders=N_H; valid/message_types=N_V; dates/active_days=N_H。"""
    dates = sorted({
        parse_timestamp(m).strftime("%Y-%m-%d")
        for m in human_msgs if parse_timestamp(m)
    })
    senders = Counter(sender_of(m) for m in human_msgs)
    msg_types = Counter(classify_message(m) for m in valid_msgs)
    sender_names = {alias: alias for alias in senders}
    sender_stability = {
        sender_alias_for_id(s["id"]): s.get("identity_stability", "unknown")
        for s in HEADER["senders"] if sender_alias_for_id(s["id"]) in senders
    }

    return {
        "total_messages": len(messages),
        "valid_messages": len(valid_msgs),
        "date_range": {"start": dates[0], "end": dates[-1]} if dates else None,
        "active_days": len(dates),
        "total_days": (
            (datetime.strptime(dates[-1], "%Y-%m-%d")
             - datetime.strptime(dates[0], "%Y-%m-%d")).days + 1
            if dates else 0
        ),
        "senders": dict(senders.most_common()),
        "sender_names": sender_names,
        "sender_identity_stability": sender_stability,
        "message_types": dict(msg_types),
        "dates": dates,
    }
```

### 2.2 时间分布

```python
def compute_time_stats(human_msgs):
    """按 N_H 中有本地时间的消息聚合;不得传入 N_all/N_V。"""
    hourly = defaultdict(int)
    weekday = defaultdict(int)
    monthly = defaultdict(int)
    daily = defaultdict(int)
    daily_per_sender = defaultdict(lambda: defaultdict(int))
    hourly_per_sender = defaultdict(lambda: defaultdict(int))

    for m in human_msgs:
        ts = parse_timestamp(m)
        sender = sender_of(m)
        if ts:
            hourly[ts.hour] += 1
            weekday[ts.strftime("%A")] += 1
            monthly[ts.strftime("%Y-%m")] += 1
            day = ts.strftime("%Y-%m-%d")
            daily[day] += 1
            daily_per_sender[day][sender] += 1
            hourly_per_sender[sender][ts.hour] += 1

    return {
        "hourly": dict(sorted(hourly.items())),
        "weekday": dict(weekday),
        "monthly": dict(sorted(monthly.items())),
        "daily": dict(sorted(daily.items())),
        "daily_per_sender": {k: dict(sorted(v.items())) for k, v in daily_per_sender.items()},
        "hourly_per_sender": {k: dict(sorted(v.items())) for k, v in hourly_per_sender.items()},
    }
```

### 2.3 中文词提取(不依赖 jieba)

```python
CHINESE_STOP_WORDS = set(
    "的了是在我你他她它们这那就也都有不人一个上来到大为和与对中说会要"
    "能把可以还会没有很什么被让把给到从用得着过下去出来已经"
    "吧吗呢啊哦嗯呀哈哇唉嘛喂"
    "一二三四五六七八九十百千万亿"
    "那这个么什怎哪几多"
    "就是不是这个那个还是而且但是因为所以如果虽然"
)

def extract_chinese_words(text, min_len=2, max_len=4):
    """Simple Chinese word extraction by character n-grams.
    No external dependencies (jieba-free).
    """
    chinese = re.findall(r"[一-鿿]+", text)
    words = []
    for segment in chinese:
        for n in range(min_len, max_len + 1):
            for i in range(len(segment) - n + 1):
                word = segment[i:i + n]
                if word not in CHINESE_STOP_WORDS:
                    words.append(word)
    return words
```

### 2.4 英文词提取

```python
def extract_english_words(text):
    """Extract English words (2+ chars), lowercased."""
    return [w.lower() for w in re.findall(r"[a-zA-Z]{2,}", text) if len(w) >= 2]
```

与中文词提取配合使用,合并为完整的词频统计。按用户分组统计可生成个人兴趣画像。

### 2.5 消息长度分布

只在 `N_T` 上按消息长度分段统计(每条自有文本的 Unicode 码点数),用于分析用户发言风格;不要把 Bot、转发或非文本消息混入:

```python
msg_lengths = defaultdict(list)
for m in N_T_MSGS:
    msg_lengths[sender_of(m)].append(len(m["text"]))

length_dist = {
    s: {
        "1-5": sum(1 for l in lens if 1 <= l <= 5),
        "6-20": sum(1 for l in lens if 6 <= l <= 20),
        "21-50": sum(1 for l in lens if 21 <= l <= 50),
        "51-100": sum(1 for l in lens if 51 <= l <= 100),
        "100+": sum(1 for l in lens if l > 100),
    }
    for s, lens in msg_lengths.items()
}
```

**分段含义：** 1-5(表情/语气词)、6-20(短句)、21-50(正常消息)、51-100(长消息)、100+(长文/转发说明)。

### 2.6 逐用户词频

只在 `N_T` 上逐用户统计词频,用于沟通行为画像的兴趣候选分析;词频与 n-gram 只是词面候选,不是兴趣强度：

```python
chinese_words_by_sender = defaultdict(list)
english_words_by_sender = defaultdict(list)

for m in N_T_MSGS:
    chinese_words_by_sender[sender_of(m)].extend(extract_chinese_words(m["text"]))
    english_words_by_sender[sender_of(m)].extend(extract_english_words(m["text"]))

# 输出每个用户的 Top 50 高频词
sender_word_freq = {
    s: dict(Counter(w).most_common(50))
    for s, w in chinese_words_by_sender.items()
}
```

### 2.7 对话轮次检测

```python
def detect_rounds(sorted_msgs, gap_seconds=1800):
    """Split messages into conversation rounds.
    A new round starts when there's a gap > gap_seconds (default 30 min).
    """
    rounds = []
    current_round = []
    prev_ts = None

    for m in sorted_msgs:
        ts = parse_timestamp(m)
        if prev_ts and (ts - prev_ts).total_seconds() > gap_seconds:
            if current_round:
                rounds.append(current_round)
            current_round = []
        current_round.append(m)
        prev_ts = ts
    if current_round:
        rounds.append(current_round)

    return rounds
```

### 2.8 相邻发言切换间隔(历史名: 回复速度)

> 有显式 `reply_to_id` 时,优先按回复目标计算“回复延迟”并报告覆盖率 `N_E/N_H`;没有回复目标时,以下函数只能报告“相邻不同发送者的发言切换间隔”,不得称为回复速度。主指标使用中位数与四分位距,均值仅作补充;输入须为已排除 Bot、系统、撤回的 `N_H`,再剔除转发。不得默认截断在 1 小时后仍称完整分布,截断只作敏感性分析。

```python
def compute_adjacent_turn_gaps(sorted_msgs):
    """相邻不同发送者的切换间隔,不是回复延迟。

    输入已排除 Bot、系统、撤回;再剔除转发。返回每个发送者的 n、
    中位数、Q1、Q3、均值与尾部比例;n < 20 时不报区间。
    """
    gaps = defaultdict(list)
    human = [m for m in sorted_msgs if m.get("forwarded_from") is None]
    for i in range(1, len(human)):
        curr, prev = human[i], human[i - 1]
        curr_alias = sender_of(curr)
        prev_alias = sender_of(prev)
        if curr_alias != prev_alias:
            curr_ts = parse_timestamp(curr)
            prev_ts = parse_timestamp(prev)
            if curr_ts and prev_ts:
                delta = (curr_ts - prev_ts).total_seconds()
                if delta >= 0:
                    gaps[curr_alias].append(delta)
    return {alias: summarize_continuous(values) for alias, values in gaps.items()}
```

### 2.9 媒体分析统计

媒体计数取 `N_H`,文本分母 `total_text` 取 `N_T`;调用 `compute_media_stats(N_H_MSGS, N_T_MSGS)`:

```python
def compute_media_stats(human_msgs, text_msgs):
    """媒体统计取 N_H;image_text_ratio 的文本分母取 N_T(text_msgs)。"""
    images_by_sender = defaultdict(int)
    images_by_date = defaultdict(int)
    total_images = 0
    total_text = len(text_msgs)
    total_forwards = 0
    total_replies = 0

    for m in human_msgs:
        kind = classify_message(m)
        ts = parse_timestamp(m)
        sender = sender_of(m)

        if kind == "image":
            total_images += 1
            images_by_sender[sender] += 1
            if ts:
                images_by_date[ts.strftime("%Y-%m-%d")] += 1
        if m.get("forwarded_from") is not None:
            total_forwards += 1
        if is_valid_explicit_reply(m):
            total_replies += 1

    image_text_ratio = round(total_images / total_text, 4) if total_text > 0 else None

    return {
        "total_images": total_images,
        "total_text": total_text,
        "total_forwards": total_forwards,
        "total_replies": total_replies,
        "image_text_ratio": image_text_ratio,
        "images_by_sender": dict(images_by_sender),
        "images_by_date": dict(sorted(images_by_date.items())),
    }
```

### 2.10 发送者消息量分层(历史名: 活动断层,群聊)

> 主口径已改为累计覆盖分层,不再以相邻降幅百分比作为主分层。以下函数只处理横截面的 `N_H` 消息量排序,不是时间序列活动骤降,也不发现潜在类别。50%/80% 是运营阈值,不是自然断点或统计显著性;并列组不得拆开。完整门槛与敏感性见 [play_statistics.md](play_statistics.md) P6。

```python
import math


def assign_volume_tiers(senders_sorted, shares=(0.50, 0.80)):
    """按 N_H 消息量降序做累计覆盖分层;并列组不拆开。

    senders_sorted: [(sender_alias, count), ...],已排除 Bot/系统/撤回,count > 0。
    返回 (rank, sender_alias, count, share, cumulative_share, tier) 列表;不足门槛返回 []。
    """
    total = sum(c for _, c in senders_sorted)
    if total < 100 or len(senders_sorted) < 5:
        return []

    groups = []
    i = 0
    while i < len(senders_sorted):
        j = i
        while (j + 1 < len(senders_sorted)
               and senders_sorted[j + 1][1] == senders_sorted[i][1]):
            j += 1
        groups.append((i + 1, senders_sorted[i:j + 1]))
        i = j + 1

    rows = []
    cumulative = 0
    for rank, group in groups:
        if cumulative < shares[0] * total:
            tier = "A"
        elif cumulative < shares[1] * total:
            tier = "B"
        else:
            tier = "C"
        group_count = sum(c for _, c in group)
        cumulative += group_count
        for sender_alias, count in group:
            rows.append((rank, sender_alias, count, count / total,
                         cumulative / total, tier))
    return rows


def volume_gap_candidates(senders_sorted):
    """可选诊断: 报告全部相邻 log 计数比,不用于主分层或显著性。"""
    return [
        (i + 1, math.log((senders_sorted[i][1] + 0.5)
                         / (senders_sorted[i + 1][1] + 0.5)))
        for i in range(len(senders_sorted) - 1)
    ]
```

### 2.11 不确定性区间与可复现抽样

> 仅在 [play_statistics.md](play_statistics.md) 第 2.4、2.5 节条件满足时报告区间。比例分母 `n >= 30`;连续量 `n >= 20`;按日块 bootstrap 至少需要 20 个不同日期。种子写入 `meta.analysis.random_seed`,不得依赖全局随机状态。

```python
from collections import defaultdict
import math
import random


def wilson_interval(k, n, z=1.959963984540054):
    """二项比例的 Wilson 95% 区间;n <= 0 返回 None。"""
    if n <= 0:
        return None
    p = k / n
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, center - half), min(1.0, center + half))


def summarize_continuous(values):
    """中位数、Q1、Q3 与尾部比例;线性插值分位数。"""
    s = sorted(values)
    n = len(s)
    if n == 0:
        return None

    def q(p):
        pos = (n - 1) * p
        lo = int(pos)
        hi = min(lo + 1, n - 1)
        return s[lo] + (s[hi] - s[lo]) * (pos - lo)

    return {
        "n": n, "median": q(0.5), "q1": q(0.25), "q3": q(0.75),
        "mean": sum(s) / n,
        "gt_1h": sum(v > 3600 for v in s) / n,
        "gt_24h": sum(v > 86400 for v in s) / n,
    }


def cluster_bootstrap_ci(rows, stat_fn, unit_key, B=2000, seed=20261217):
    """按 unit_key 整块重抽样的 percentile 95% 区间;少于 20 块返回 None。

    stat_fn(sample_rows) 必须返回一个数值,并在每次重抽样内重算分子分母。
    """
    units = sorted({r[unit_key] for r in rows})
    if len(units) < 20:
        return None
    rng = random.Random(seed)
    by_unit = defaultdict(list)
    for r in rows:
        by_unit[r[unit_key]].append(r)
    stats = []
    for _ in range(B):
        sample = []
        for _ in units:
            sample.extend(by_unit[rng.choice(units)])
        stats.append(stat_fn(sample))
    stats.sort()

    def q(p):
        pos = (len(stats) - 1) * p
        lo = int(pos)
        hi = min(lo + 1, len(stats) - 1)
        return stats[lo] + (stats[hi] - stats[lo]) * (pos - lo)

    return (q(0.025), q(0.975))
```

---

## 3. HTML 渲染模式

> 本节的手写模板与代码以 `static` 零依赖手写静态包为例;两条路线是同一份报告型静态网站的两种实现形式,共用设计系统、玩法与验收标准,没有默认路线,由用户在配置卡明确选择。`vitepress` 路线使用 `.output/vitepress/sites/<name>/` 源与 VitePress 自定义主题构建,源生成、构建、`base`、`dist` 与发布见 [html_output_routes.md](html_output_routes.md);两条路线都必须遵守 [security.md](security.md) 的安全渲染规则。

### 3.1 CSS 设计系统

设计 token、字体、色板、布局、组件、可访问性与界面验收以 [frontend_spec.md](frontend_spec.md) 为唯一事实源。本节只保留脚本流程与模板,不复制视觉数值、完整 CSS 或 aria 文案;发现不一致时按规范实现并回写本节。

- 按选定主题调用 `build_css(theme_name, theme_tables, base_css)` **一次**,生成一份同时包含浅色 `:root` 与 `[data-theme="dark"]` 变量的完整 `style.css`;运行时只切换 `data-theme`,不在浏览器中重新调用 Python 或重建 CSS。
- 把同一份 `style.css` 与 `theme.js` 写入每个选中的 `.xxx/.assets/`;每个形式目录自包含,不跨目录引用。
- 页面结构统一取 `frontend_spec.md` 3.2 的页面外壳;`theme.js` 在 `<head>` 中同步加载(不要 `defer`/`async`),由它处理主题初始化、按钮绑定与打印前后的 `details` 展开。
- 不在脚本中另造主题色、字族、字号、圆角、断点或 aria 文案;数值与规则从规范引用。
- **全页同源(硬约束):** 同一形式的所有页面,包括首页、分类页、正文、`more/` 的每个玩法、敏感内容大赏、长页与任何分块页,必须引用同一份 `style.css` 与 `theme.js`,使用同一页面壳、组件样式、字体栈与布局。`build_css` 对该形式只调用一次;不得逐页生成或覆写样式,不得出现页面级配色、内联颜色、硬编码色或第二套主题。完整规则见 [presentation_guide.md](presentation_guide.md) 第 3 节与 [frontend_spec.md](frontend_spec.md) 2.5。
- **同一入口生成:** 所有页面都经同一个 `make_page`/共享页面壳创建,不要在某个玩法页手写另一份 `<head>` 或另挂主题脚本;每页在首绘前设置同一主题状态。生成结束后按 3.18 遍历该形式全部页面自检,不得只查首页。

`.assets/` 资源必须在各形式目录内自包含;任何形式之间不得互链、互引或共享资源,不得放置指向 `.whole` 或其他形式的按钮、导航、占位链接或 iframe。页面、数据与文字等价表只能依赖本形式目录内的静态文件;不得引用 `.output` 内部产物或外部数据来源。

### 3.2 字体栈

字体策略与字族、字号 token 见 [frontend_spec.md](frontend_spec.md) 2.1、2.2 与 5.1。本指南不复写字体栈;不得引入在线字体、`@import` 或网络来源的 `@font-face`。

### 3.3 主题切换(localStorage)

实现以 [frontend_spec.md](frontend_spec.md) 2.4 为准: `theme.js` 在 `<head>` 立即设置 `data-theme` 与 `color-scheme`,在 `DOMContentLoaded` 后绑定主题按钮。按钮采用规范的动作名方案: 可见文字与 `aria-label` 随明暗切换并包含可见文字,不设 `aria-pressed`;若用固定名称开关则必须同时改为 `aria-pressed` 方案,不得混用。

`localStorage` 读写只在同源下尽力保持,`file://` 下可能按页面隔离;须用 `try/catch` 兜底,无已保存偏好时跟随 `prefers-color-scheme`。不要另写第二套按钮文案、存储键或内联脚本。

### 3.4 排行榜组件(群聊)

排行榜的数据口径、排序、并列与覆盖率见 [play_statistics.md](play_statistics.md)。条目 class、量值条 `--bar-scale`、`aria-hidden`、44px 目标与窄屏第二行布局见 [frontend_spec.md](frontend_spec.md) 4.2 与 4.10;本文不再复制 HTML。

脚本只负责按 `N_H` 计算排序,并以服务端确定的 0 到 1 数值填充 `style="--bar-scale:…"`;不得把别名、标题或原文写进 `style`。文字数量必须原样可读,量值条只是重复信息。

### 3.5 危险/警告区块(高风险内容)

DOM 结构、真实标题节点 `.danger-title` 与样式见 [frontend_spec.md](frontend_spec.md) 4.3;一般敏感内容用 4.4 的引用块。生成器必须输出真实的高危提醒文本节点,不得用 `::before` 生成警告文字;不得根据聊天原文匹配后赋予危险样式。`<details>` 的 `summary` 已提供可见警告文案时不重复叠标题。

### 3.6 Markdown 扩展

使用 `markdown` Python 库,配合以下扩展：

```python
EXTENSIONS = ["tables", "fenced_code", "toc", "nl2br", "sane_lists", "smarty"]
```

将生成器自己产生的“高危提醒”引用块转换为危险区块,并保留原有 `<p>` 与真实标题节点的配对:
```python
html = re.sub(
    r'<blockquote>\s*(<p>\s*)<strong>高危提醒</strong>(.*?)</blockquote>',
    r'<div class="danger-block" role="note">\1<strong class="danger-title">高危提醒</strong>\2</div>',
    html, flags=re.DOTALL
)
```

该替换只处理受控的内部 Markdown 约定,不是 HTML 净化器。所有动态文本仍须按 [security.md](security.md#安全渲染) 转义。

**敏感块与纯净版内容不变量:**

- `.full` 的每个 `<!-- sensitive-start: ... -->` 与 `<!-- sensitive-end -->` 对都必须独立转为一个 `<details class="sensitive-block" data-sensitive="true">`;`M` 个标记对对应 `M` 个 details,不得把多个标记合并,也不得把标记留作注释或普通引用块。
- `.pure` 只能移除完整敏感块;普通证据引文、范围声明、方法限制、名言逐字原话与事件正文必须保留。不得用 `^>` 正则或任何全局删除引用块的规则生成 `.pure`。
- 可检查不变量: 对两种形式都生成的对应页面,`.pure` 的敏感 details 与敏感原文为 0;普通引用块的数量与规范化文本序列、标题序列、普通表格数均与 `.full` 一致。负例包括普通引用数从 `Q` 变成 0、名言只剩释义、事件只剩标题、`.full` 把 marker 留成普通引用,以及 VitePress 在 `.full` 构建产物上删节点得到 `.pure`。
- 参考实现 `md_to_html` 使用下一节的 `split_sensitive_blocks` 先切分受控标记,再只渲染非敏感段或为每个敏感段独立包 `<details>`;`.full` 调用 `include_sensitive=True`, `.pure` 调用 `include_sensitive=False`。详细定义见 [sensitive_content.md](sensitive_content.md)。
- 敏感内容大赏的 `.sensitive` 页面与 `.parts` 敏感分块按用户选择的 `sensitive_award_detail` 生成:`full_details` 按 [sensitive_content.md](sensitive_content.md) 展示真实敏感原文、链接文本与上下文等细节,不得只给类别计数;页面不显示 message_id 等内部 ID(可存 data-* 等非可视属性),其他呈现规则同 [presentation_guide.md](presentation_guide.md);`categories_only` 仅在用户明确选择后只给类别、计数与位置索引,不含敏感原文,并显著标注“按用户选择,仅分类概览”。两模式均须转义、禁用原始 HTML/脚本、details 独立折叠且警告可见。

**表格源约定:** Markdown 表格前必须紧邻一行受控指令 `<!-- table-caption: 成员消息量统计(前 10 名;分母 N_H=...) -->`。`md_to_html` 在 Python-Markdown 渲染后按该指令给每张表加 `caption`、给 `thead` 的 `th` 加 `scope="col"`、给 `tbody` 的 `th` 加 `scope="row"`,并用可聚焦且有可读名称的 `.table-scroll` 包裹整张表。缺少 caption 指令或残留未处理的 `<table>` 时直接报错,不得生成无 caption 的表。

### 3.7 媒体嵌入

报告正文引用媒体时,**必须使用 HTML 标签**(`<img>`、`<audio>`、`<video>`),不能用 Markdown 图片语法或纯文本占位符。使用相对路径与资源白名单;具体尺寸、圆角 token、横图/竖图、音频/视频与纯文本玩法例外的完整规则和示例见 [frontend_spec.md](frontend_spec.md) 6 节(本指南不复制数值)。

- 如引用聊天中的媒体: 仅在报告正文按规范嵌入;`.whole/chat.html` 的逐条消息用安全链接是显式例外,三个纯文本玩法不嵌入任何媒体。
- 只有实际被报告引用的媒体文件才从 `data/` 迁移到对应 `.xxx/` 形式目录的 `resources/` 下,不共享、不全量复制。

### 3.8 CSS 主题系统(Python Dict → CSS 变量)

完整的 5 种预设主题(Apple、Nord、Dracula、Gruvbox、Solarized)的 Python 字典(含 `on-accent`)见 [frontend_spec.md](frontend_spec.md) 2.3 节。

**实现责任与接口:** `build_css(theme_name, theme_tables, base_css)` 只负责把选定主题的浅色与暗色 token 序列化并拼到完整基础 CSS 前,不会替代 Agent 按 [frontend_spec.md](frontend_spec.md) 编写其余设计系统。`theme_tables` 必须包含规范 2.3 的五套主题,每套有 `light` 与 `dark` 两个字典且含全部 `THEME_KEYS`;`base_css` 必须包含规范 2.1 至第 10 节的 token、排版、布局、组件、响应式与打印规则。二者由运行时 Agent 在渲染脚本中提供,不新增第三方依赖。最小可运行定义如下:

```python
THEME_KEYS = (
    "bg", "surface", "surface2", "text", "text-muted", "accent", "accent-hover",
    "on-accent", "link", "link-hover", "border", "border-strong", "code-bg",
    "code-color", "pre-color", "table-header-bg", "hover-bg", "shadow", "shadow-lg",
    "blockquote-bg", "blockquote-border", "success", "warning", "danger",
)

def build_css(theme_name, theme_tables, base_css):
    """Return complete style.css text for one selected theme.
    theme_tables: {name: {"light": {...}, "dark": {...}}}; values come from frontend_spec 2.3.
    base_css: complete static CSS assembled by the Agent from frontend_spec 2.1-10.
    """
    pair = theme_tables.get(theme_name)
    if not isinstance(pair, dict) or not isinstance(pair.get("light"), dict) or not isinstance(pair.get("dark"), dict):
        raise ValueError(f"unknown or incomplete theme: {theme_name}")
    if not isinstance(base_css, str) or not base_css.strip():
        raise ValueError("base_css must contain the complete static design system")

    def block(selector, tokens):
        missing = [key for key in THEME_KEYS if key not in tokens]
        if missing:
            raise ValueError(f"missing theme token(s): {missing}")
        lines = [selector + " {"]
        for key in THEME_KEYS:
            value = str(tokens[key])
            if any(ch in value for ch in "{};<>") or "\n" in value:
                raise ValueError(f"unsafe CSS value for {key}")
            lines.append(f"    --{key}: {value};")
        lines.append("}")
        return "\n".join(lines)

    return block(":root", pair["light"]) + "\n" + block('[data-theme="dark"]', pair["dark"]) + "\n" + base_css.strip() + "\n"
```

- 用 Python 字典定义主题色值;`build_css(theme_name, theme_tables, base_css)` 在生成期一次输出浅色 `:root` 与 `[data-theme="dark"]` 两套变量,写入 `.assets/style.css`。
- 每个主题含浅色/暗色两个变体字典与 `on-accent`;accent 填充上的文字用 `var(--on-accent)`,不要写死 `#fff`。
- 所有组件规则引用 token(如 `var(--accent)`、`var(--radius-md)`),禁止在组件中硬编码主题色或圆角;修改主题色后按规范 2.3 重算对比度。
- 运行时主题切换只改 `data-theme`,不重新生成 CSS、不修改 HTML 结构。

### 3.9 分类名自动检测

从 md 目录结构自动发现分类,映射为中文显示名：

```python
DEFAULT_CAT_NAMES = {
    "analyse": "统计分析",
    "report": "综合报告",
    "topic": "话题专题",
    "personality": "沟通行为画像",
}

# 运行时扫描目录，未知分类名直接用目录名
cat_names = dict(DEFAULT_CAT_NAMES)
for d in os.listdir(md_dir):
    if os.path.isdir(os.path.join(md_dir, d)) and d not in cat_names:
        cat_names[d] = d
```

### 3.10 公共渲染函数与页面生成模式

每个 md 文件 → 一个 html 页面,包含面包屑导航。以下代码模板适用于分组模式(md/ 下有子目录);扁平模式下(md/ 下所有 .md 直接在同一目录),Agent 需自行适配遍历逻辑(直接遍历 md/ 下的 .md 文件,不进入子目录)。所有动态文本必须以 `html.escape(str(value), quote=True)` 转义后进入 HTML 文本节点与带引号的属性值,不得直接拼接未转义的标题、别名或链接。`make_page(title, nav, body, footer="", *, asset_prefix=".", lang)` 接收纯文本 `title`、已确认的 `lang` 并自行转义后写入 `<title>`;`nav`、`body` 与 `footer` 必须是已经安全组装/转义的 HTML。文件名与目录名须来自受控的安全别名,不得直接使用原始聊天标题或原始文件名。

**标题、表头与渲染结果用人类标签。** 页面标题、导航、二级标题和表头来自人类向标签表或标题注册表,不得把 `analyse`、`more`、`personality`、`report`、`root`、`topic` 等目录名或文件名直接作 h1 至 h4。Markdown 表格必须经渲染器变为真正的 `<table>`(含 `thead`/`tbody`);若可见文字仍含 `|---`、`|:---:` 分隔行、整行竖线或用 `<br>` 拼的假表,判为渲染失败。交付前检查渲染后的日期、数字、标题与表头,不要只检查 Markdown 源。

**先确认信息架构,再生成页面。** HTML 页面生成前按 [information_architecture.md](information_architecture.md) 建立页面/标题注册表与层级预算,并取得用户确认。每页只能有一个可见 `h1`:正文提供 `#` 时,模板或 VitePress Layout 不得再输出第二个 h1;`<title>`、frontmatter title、h1、面包屑当前项与目录根目标必须同源。面包屑与“首页”链接按注册表父级和真实形式入口生成;不得把根页的 `./index.html` 字面路径复制到子目录。禁止遍历目录就自动生成分类索引层;默认预算、同父级标题唯一与 DOM 断言见该规范。

**资源与返回链接按页深计算。** `asset_prefix` 从页面到形式根的相对前缀得出(根页 `"."`,一级子目录 `".."`,再深一层 `"../.."`);`make_page` 已用它生成样式与主题脚本的地址,面包屑、返回首页和分类索引的 href 也必须用同一前缀,不能照抄根页字面的 `index.html` 或 `.assets/style.css`。生成后用 3.18 逐页解析全部 `href`/`src`,0 条悬空。

**体系内链接约束:** 所有由 `make_page`、索引页与各组件模板生成的链接只能指向当前形式目录内的相对目标;不得生成指向 `chat_stats`、`normalized`、`README.ai.md`、`output_manifest`、`validation`、另一形式或 `md/` 的链接,也不得在页脚或说明块写外部数据来源标注。`footer` 只可包含体系内文本或体系内相对链接;不得有外部链接、跨形式链接或数据来源标注。

以下函数是本节模板的最小可运行依赖。`get_title`、`split_sensitive_blocks`、`md_to_html` 与 `make_page` 均使用 Python 标准库与既有的 `markdown` 库,不新增运行时依赖;动态文本的安全转义仍须由调用方按 [security.md](security.md) 完成,这些函数不是 HTML 净化器。`asset_prefix` 是当前页面目录到所在形式根目录的相对前缀: 形式根页面用 `.`,下一层用 `..`,再深一层用 `../..`,以此类推。

```python
import html
import re
from pathlib import Path

import markdown

EXTENSIONS = ["tables", "fenced_code", "toc", "nl2br", "sane_lists", "smarty"]
_SENSITIVE_START = re.compile(r'^<!--\s*sensitive-start(?::\s*(.*?))?\s*-->\s*$')
_SENSITIVE_END = re.compile(r'^<!--\s*sensitive-end\s*-->\s*$')
_DANGER = re.compile(r'<blockquote>\s*(<p>\s*)<strong>高危提醒</strong>(.*?)</blockquote>', re.S)
_TABLE = re.compile(
    r'(?P<comment><!--\s*table-caption:\s*(?P<caption>.*?)\s*-->\s*)?'
    r'<table>(?P<inner>.*?)</table>', re.S,
)


def get_title(md_content, registered_title):
    """Return the single ATX H1 outside fenced code, or the registered title."""
    found = []
    in_fence = False
    for line in md_content.splitlines():
        if line.lstrip().startswith(chr(96) * 3):
            in_fence = not in_fence
            continue
        if not in_fence:
            match = re.match(r'^#\s+(.+?)\s*#*\s*$', line)
            if match:
                title = re.sub(r'\s+', ' ', match.group(1)).strip()
                if title:
                    found.append(title)
    if len(found) > 1:
        raise ValueError("multiple H1 headings in Markdown")
    title = found[0] if found else str(registered_title or "").strip()
    if not title:
        raise ValueError("missing H1 and no registered title")
    return title
    title = Path(filename).stem.strip()
    if not title:
        raise ValueError("title is empty")
    return title


def split_sensitive_blocks(md_content):
    """Split into (kind, text, label); only whole-line controlled markers count."""
    parts = []
    buf = []
    label = None
    for line in md_content.splitlines(keepends=True):
        bare = line.rstrip("\r\n")
        if label is None:
            start = _SENSITIVE_START.match(bare)
            if start:
                text = "".join(buf)
                buf = []
                if text.strip():
                    parts.append(("normal", text, None))
                label = (start.group(1) or "已标记").strip()
                continue
            if _SENSITIVE_END.match(bare):
                raise ValueError("unmatched sensitive-end")
            buf.append(line)
        else:
            if _SENSITIVE_START.match(bare):
                raise ValueError("nested sensitive-start")
            if _SENSITIVE_END.match(bare):
                parts.append(("sensitive", "".join(buf), label))
                buf = []
                label = None
            else:
                buf.append(line)
    if label is not None:
        raise ValueError("unclosed sensitive-start")
    tail = "".join(buf)
    if tail.strip():
        parts.append(("normal", tail, None))
    return parts


def _add_scope(fragment, scope):
    def repl(match):
        tag = match.group(0)
        if re.search(r'\bscope\s*=', tag, re.I):
            return tag
        return tag[:-1] + f' scope="{scope}">'
    return re.sub(r'<th\b[^>]*>', repl, fragment, flags=re.I)


def _postprocess_tables(html_text):
    """Require a caption directive and add caption, th scope and .table-scroll."""
    seen = 0

    def replace(match):
        nonlocal seen
        seen += 1
        caption = (match.group("caption") or "").strip()
        if not caption:
            raise ValueError("table needs a preceding table-caption directive")
        inner = match.group("inner")
        parsed = re.fullmatch(
            r'\s*<thead>(?P<head>.*?)</thead>\s*<tbody>(?P<body>.*?)</tbody>\s*',
            inner, re.S,
        )
        if not parsed:
            raise ValueError("expected a Python-Markdown table with thead then tbody")
        thead = _add_scope(parsed.group("head"), "col")
        tbody = _add_scope(parsed.group("body"), "row")
        caption_html = html.escape(caption, quote=True)
        return (
            f'<div class="table-scroll" role="region" aria-label="{caption_html}" tabindex="0">'
            f'<table><caption>{caption_html}</caption><thead>{thead}</thead>'
            f'<tbody>{tbody}</tbody></table></div>'
        )

    result = _TABLE.sub(replace, html_text)
    total = len(re.findall(r'<table(?:\s|>)', html_text, flags=re.I))
    if seen != total:
        raise ValueError("unprocessed table markup; use Markdown tables with caption directives")
    return result


def _render_markdown(md_text):
    rendered = markdown.markdown(md_text, extensions=EXTENSIONS, output_format="html5")
    rendered = _DANGER.sub(
        r'<div class="danger-block" role="note">\1<strong class="danger-title">高危提醒</strong>\2</div>',
        rendered,
    )
    return _postprocess_tables(rendered)


def md_to_html(md_content, include_sensitive=True):
    """Convert controlled Markdown. This is not an HTML sanitizer."""
    output = []
    for kind, text, label in split_sensitive_blocks(md_content):
        if kind == "normal":
            output.append(_render_markdown(text))
        elif include_sensitive:
            inner = _render_markdown(text)
            label_html = html.escape(label, quote=True)
            output.append(
                '<details class="sensitive-block" data-sensitive="true">'
                f'<summary>敏感内容({label_html}) — 点击展开</summary>'
                f'<div class="danger-block">{inner}</div></details>'
            )
    return "\n".join(output)


def make_page(title, nav, body, footer="", *, asset_prefix=".", lang):
    """Return a complete page shell. nav, body and footer are trusted, escaped HTML.
    All links must stay inside this form directory; no internal artifact references or
    data-source annotations. footer may contain only text or relative links inside this system.
    asset_prefix is "." at form root or "../" repeated once per directory depth.
    """
    if not isinstance(lang, str) or not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", lang):
        raise ValueError("lang must be the confirmed report language tag, e.g. zh-CN")
    if asset_prefix != "." and any(part != ".." for part in asset_prefix.rstrip("/").split("/")):
        raise ValueError("asset_prefix must be '.' or one or more '../'")
    prefix = "" if asset_prefix == "." else asset_prefix.rstrip("/") + "/"
    safe_title = html.escape(str(title), quote=True)
    return (
        f'<!doctype html>\n<html lang="{html.escape(lang, quote=True)}">\n<head>\n'
        '    <meta charset="utf-8">\n'
        '    <meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'    <title>{safe_title}</title>\n'
        f'    <link rel="stylesheet" href="{prefix}.assets/style.css">\n'
        f'    <script src="{prefix}.assets/theme.js"></script>\n'
        '</head>\n<body>\n'
        '    <a class="skip-link" href="#main-content">跳到正文</a>\n'
        '    <header class="page-header">\n'
        f'        {nav}\n'
        '        <button class="theme-toggle" id="themeToggle" type="button" aria-label="切换为暗色主题">暗色</button>\n'
        '    </header>\n'
        '    <main id="main-content" class="container" tabindex="-1">\n'
        f'{body}\n'
        '    </main>\n'
        f'    <footer class="container">{footer}</footer>\n'
        '</body>\n</html>\n'
    )
```

**页面模板(调用上面的公共函数):**

```python
def convert_file(md_path, html_path, category, filename, cat_names, lang, registered_title, footer="", asset_prefix="..", include_sensitive=True):
    with open(md_path, "r", encoding="utf-8") as f:
        md_content = f.read()

    title = get_title(md_content, registered_title)
    cat_name = cat_names.get(category, category)

    nav = (
        f'<nav class="breadcrumb" aria-label="面包屑">'
        f'<a href="../index.html">首页</a>'
        f'<span class="sep" aria-hidden="true">›</span>'
        f'<a href="index.html">{html.escape(cat_name, quote=True)}</a>'
        f'<span class="sep" aria-hidden="true">›</span>'
        f'<span aria-current="page">{html.escape(title, quote=True)}</span></nav>\n'
    )

    body = md_to_html(md_content, include_sensitive=include_sensitive)
    if not re.search(r"<h1\b", body, re.I):
        body = f'<h1>{html.escape(title, quote=True)}</h1>\n' + body
    page = make_page(title, nav, body, footer, asset_prefix=asset_prefix, lang=lang)

    os.makedirs(os.path.dirname(html_path), exist_ok=True)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(page)
    return title
```

**面包屑路径规律：** 子页面用按页深计算的前缀到形式入口(例如一级子目录的 `../index.html`),不是把根页字面路径照抄;当前分类项链接到该分类注册索引,祖先链按页面注册表输出。分组模板的文章页与分类索引位于形式根下一层,故 `asset_prefix=".."`;形式根首页用 `.`;再深一层用 `../..`。`.full` 调用 `include_sensitive=True`, `.pure` 调用 `include_sensitive=False`;两者只在是否渲染敏感块上不同,普通引用、标题与表格必须一致。

### 3.11 索引页生成

**索引页不是默认层级。** 只有已确认的信息架构包含索引时才生成;分类索引至少 3 个不同子目标,不足 3 个并入父级或不单独建索引;不得连续两层都是纯索引页。首页要有直接内容入口(内容少时直接列内容),不能只给分类索引;同一导航区同一目标只出现一次。生成后检查每个页面的唯一 h1、面包屑祖先与“首页”解析到入口。下面两类索引页只作已批准分组方案的代码起点,不是自动遍历目录的任务:

```python
def generate_index(category, files_info, cat_names, footer="", asset_prefix="..", *, lang):
    """分类索引页：列出该分类下所有文章链接。"""
    cat_name = cat_names.get(category, category)
    safe_cat = html.escape(str(cat_name), quote=True)
    items = "".join(
        f'<li><a href="{html.escape(str(fname), quote=True)}">{html.escape(str(title), quote=True)}</a></li>\n'
        for fname, title in sorted(files_info)
    )
    nav = (f'<nav class="breadcrumb" aria-label="面包屑">'
           f'<a href="../index.html">首页</a><span class="sep" aria-hidden="true">›</span>'
           f'<span aria-current="page">{safe_cat}</span></nav>')
    body = f"<h1>{safe_cat}</h1>\n<ul>\n{items}\n</ul>"
    return make_page(cat_name, nav, body, footer, asset_prefix=asset_prefix, lang=lang)

def generate_main_index(all_files, cat_names, footer="", asset_prefix=".", *, lang):
    """主页索引页：列出所有分类及文章。"""
    items = ""
    for category in sorted(all_files.keys()):
        cat_name = cat_names.get(category, category)
        files = all_files[category]
        safe_category = html.escape(str(category), quote=True)
        safe_cat = html.escape(str(cat_name), quote=True)
        items += f'<h2><a href="{safe_category}/index.html">{safe_cat}</a> ({len(files)}篇)</h2>\n<ul>\n'
        for fname, title in sorted(files):
            items += f'<li><a href="{safe_category}/{html.escape(str(fname), quote=True)}">{html.escape(str(title), quote=True)}</a></li>\n'
        items += '</ul>\n'
    body = f"<h1>聊天记录深度分析</h1>\n<hr>\n{items}"
    return make_page("聊天记录深度分析", "", body, footer, asset_prefix=asset_prefix, lang=lang)
```

### 3.12 同类链接收起(<details> 折叠)

当某个页面中同类链接超过 5 个时,使用 `<details>` 标签收起,默认折叠,用户点击展开。适用于所有包含链接列表的页面(首页、子索引页等)。

```html
<details class="collapsed-links">
  <summary>话题专题（N 篇）</summary>
  <ul>
    <li><a href="topic/xxx.html">话题1</a></li>
    <!-- ... -->
  </ul>
</details>
```

**判断逻辑：** 在索引页生成时,如果某个分类下的链接数 > 5,则将该分类的链接列表包裹在 `<details>` 中。链接数 ≤ 5 时直接展示。

### 3.13 文件树遍历

渲染整个 md 目录树为 html 的流程：

```python
def main():
    # 1. 解析参数：md_dir, html_dir, theme, footer, page_registry
    # 2. 构建 CSS 和分类名映射;report_language 来自已确认注册表,不硬编码
    # 3. 遍历 md 目录
    report_language = page_registry["language"]
    all_files = {}
    for category in sorted(os.listdir(md_dir)):
        cat_dir = os.path.join(md_dir, category)
        if not os.path.isdir(cat_dir):
            continue
        files_info = []
        for filename in os.listdir(cat_dir):
            if not filename.endswith(".md"):
                continue
            md_path = os.path.join(cat_dir, filename)
            html_name = os.path.splitext(filename)[0] + ".html"
            html_path = os.path.join(html_dir, category, html_name)
            registered_title = page_registry["pages"][f"{category}/{html_name}"]["title"]
            title = convert_file(md_path, html_path, category, filename, cat_names, report_language, registered_title, footer)
            files_info.append((html_name, title))
        all_files[category] = files_info
        # 4. 生成分类索引
        index_html = generate_index(category, files_info, cat_names, footer, lang=report_language)
        # ... 写入 index.html
    # 5. 生成主页索引
    main_index = generate_main_index(all_files, cat_names, footer, lang=report_language)
    # ... 写入 index.html
```

### 3.14 页脚约束

页脚只使用体系内文本或体系内相对链接;不得注入外部链接(含 http(s)、`mailto:` 等),不得提供外部链接开关或默认外部链接,不得写内部产物名、`stats_path` 或数据来源标注。完整约定见 `frontend_spec.md` 7.3 节。

所有 `make_page`、`convert_file`、`generate_index`、`generate_main_index` 都接受 `footer=""` 参数透传。

### 3.15 时间合并显示

所有逐条展示聊天原文的界面都用本节规则,不只长页: 报告里的连续引文、人物名片代表片段、名言上下文与事件时间线片段同样适用。按时间升序,同一本地日期内相邻消息间隔不超过 5 分钟(默认 300 秒)归入同一 `.time-group`;间隔超过阈值或跨本地日期就开新组。每组只在组首显示一个本地 `YYYY-MM-DD HH:mm`,组内不再显示时间、`message_id` 或派生 ID;非连续片段各自独立调用,只标开始时间。原始数据与 JSON 仍保留每条消息的完整时间与 `message_id`,只在渲染层分组。详见 [presentation_guide.md](presentation_guide.md) 第 2 节。

```python
def merge_time_display(messages, gap_seconds=300):
    """返回 [(本地时间标签, [msgs]), ...];只对一个连续片段调用。
    同一 report 时区本地日期内,相邻间隔 <= gap_seconds 才同组;
    跨本地日期或超过阈值都开新组。gap_seconds 默认 300(5 分钟),
    可按数据调整并在方法中说明。
    """
    if not messages:
        return []
    groups = []
    current_group = [messages[0]]
    for i in range(1, len(messages)):
        prev_ts = parse_timestamp(messages[i - 1])
        curr_ts = parse_timestamp(messages[i])
        if prev_ts and curr_ts:
            new_day = curr_ts.date() != prev_ts.date()
            too_long = (curr_ts - prev_ts).total_seconds() > gap_seconds
            if new_day or too_long:
                groups.append(current_group)
                current_group = []
        current_group.append(messages[i])
    if current_group:
        groups.append(current_group)

    # 取组内第一条有可解析时间的消息作为显示时间;全组无时间时给出固定标签
    def group_time(group):
        for m in group:
            ts = parse_timestamp(m)
            if ts:
                return ts.strftime("%Y-%m-%d %H:%M")
        return "时间未知"
    return [(group_time(g), g) for g in groups]
```

渲染时,时间戳作为分组标题显示一次,组内消息不再重复显示时间：

```html
<div class="time-group">
    <time class="time-header" datetime="2026-03-17T22:30:00+08:00">2026-03-17 22:30</time>
    <div class="msg"><span class="sender">用户A：</span>消息1</div>
    <div class="msg"><span class="sender">用户B：</span>消息2</div>
    <div class="msg"><span class="sender">用户A：</span>消息3</div>
</div>
<div class="time-group">
    <time class="time-header" datetime="2026-03-17T23:15:00+08:00">2026-03-17 23:15</time>
    <!-- 新分组 -->
</div>
```

**要点：**
- 原始数据不修改,仅渲染层合并;JSON 保留完整时间与 message_id
- 同本地日期且间隔 <= 5 分钟(默认 300 秒)才同组;跨本地日期必开新组;阈值可调并在方法中说明
- 每组只显示一个本地 `YYYY-MM-DD HH:mm`(通常无秒与时区);组内不重复时间或 ID
- Markdown 报告、长页、名言、事件片段与名片代表片段同规则;非连续片段各自独立,只标开始时间

**所有片段的统一渲染。** 对每个连续片段单独调用 `merge_time_display`,再用同一个 `.time-group` 渲染;不要在 `.msg` 内输出时间、`message_id` 或 `[derived:...]`。以下模板可供报告引文、人物名片代表片段、名言上下文与事件时间线片段共用(动态文本先按既有约定转义):

```python
def render_time_groups(groups, render_body):
    """groups 来自 merge_time_display; render_body(m) 返回已转义的发言人+正文 HTML。"""
    parts = ['<div class="quote-fragment">']
    for time_str, msgs in groups:
        parts.append('<div class="time-group">')
        if time_str == "时间未知":
            parts.append('<span class="time-header">时间未知</span>')
        else:
            first_ts = next((parse_timestamp(m) for m in msgs if parse_timestamp(m)), None)
            dt = first_ts.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            parts.append(f'<time class="time-header" datetime="{dt}">{html.escape(time_str)}</time>')
        for m in msgs:
            parts.append(render_body(m))   # 形如 <div class="msg" data-message-id="...">...</div>
        parts.append('</div>')
    parts.append('</div>')
    return "\n".join(parts)

def render_quote_fragment(messages, gap_seconds=300):
    return render_time_groups(merge_time_display(messages, gap_seconds), render_msg_body)
```

`render_msg_body` 只输出发言人别名与转义后的正文;`data-message-id` 只能是不显示的回查属性,`aria-label`/`title` 也不得写 ID。名言页的单条原话用 `blockquote` 加发言人别名,时间只在需要时给日期或到分钟,仍不显示 `message_id`、`quote_id` 或秒级时间;若附连续语境片段,同样调用 `merge_time_display` 与 `.time-group`。每个 `<time>`(包括 `.time-header`)都必须带含时区的 `datetime`;可见时间用 `report_timezone` 的本地值,组标题日期必须等于组内每条消息按同一时区换算后的本地日期;不得按 UTC 日期分组,也不得只输出无 `datetime` 的裸时间。

### 3.16 完整聊天记录长页

生成完整聊天记录的单页 HTML(`html/.whole/chat.html`),用于浏览全部原始消息。3.15 的 `merge_time_display` 与 `render_time_groups` 在本页先落地,但同样用于报告引文、事件时间线片段、人物名片代表片段、名言上下文与敏感上下文;本节的 `generate_whole_page` 只处理长页特有的媒体链接与敏感 details,不要在这些玩法页另写逐条带时间或 `message_id` 的模板。

**结构：**

> 安全提示: 下方早期示例中的 f-string 插值未做转义,只用于说明结构,不得直接照抄。实现时必须对 sender、content、time_str 等动态值使用 `html.escape(..., quote=True)`,媒体名只能来自白名单映射;见 [security.md](security.md#安全渲染)。

```python
def generate_whole_page(messages, footer="", asset_prefix=".", *, lang):
    """生成完整聊天记录长页 HTML。
    - 消息按时间合并显示（5分钟分组）
    - 敏感内容用 <details> 隐藏
    - 媒体文件用 <a> 链接（不内嵌）
    """
    groups = merge_time_display(messages, gap_seconds=300)

    body_parts = []
    for time_str, msgs in groups:
        body_parts.append(f'<div class="time-group">')
        if time_str == "时间未知":
            body_parts.append('  <span class="time-header">时间未知</span>')
        else:
            first_ts = next((parse_timestamp(m) for m in msgs if parse_timestamp(m)), None)
            dt = first_ts.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            body_parts.append(f'  <time class="time-header" datetime="{dt}">{html.escape(time_str)}</time>')
        for m in msgs:
            sender = sender_of(m)
            content = m["text"]
            kind = m["kind"]

            # 敏感内容判断（需根据 SKILL.md 敏感内容处理规则实现）
            # is_sensitive(m) 为占位函数，Agent 需根据 Phase 0.3 的“敏感内容判断范围”配置和敏感内容定义自行实现
            if is_sensitive(m):
                body_parts.append(
                    f'  <details><summary>敏感内容（点击展开）</summary>'
                    f'<div class="danger-block">{format_msg(sender, content, kind, m.get("media", []))}</div>'
                    f'</details>'
                )
            else:
                body_parts.append(f'  {format_msg(sender, content, kind, m.get("media", []))}')
        body_parts.append('</div>')

    body = "\n".join(body_parts)
    return make_page("完整聊天记录", "", body, footer, asset_prefix=asset_prefix, lang=lang)


def format_msg(sender, content, kind, media):
    """格式化单条消息。媒体用 <a> 链接,路径只能来自白名单映射。"""
    if kind in {"image", "video", "audio", "file", "sticker"} and media:
        first = media[0]
        label = first.get("filename") or (first.get("path") or "").split("/")[-1] or kind
        href = first.get("path") or "#"
        return f'<div class="msg"><span class="sender">{sender}：</span><a href="{href}" target="_blank">[{kind}: {label}]</a></div>'
    elif kind == "card":
        return f'<div class="msg"><span class="sender">{sender}：</span><span class="card">[卡片] {content}</span></div>'
    elif kind in {"system", "recall"}:
        return f'<div class="msg system">[系统] {content}</div>'
    else:
        return f'<div class="msg"><span class="sender">{sender}：</span>{content}</div>'
```

**CSS：** 时间分组和消息样式见 `frontend_spec.md` 4.6 节。

**要点：**
- 媒体用 `<a>` 链接而非 `<img>` 内嵌,避免页面过大
- 敏感内容用 `<details>` 折叠,与 `.full/` 同逻辑
- 使用时间合并显示(3.15 节),减少时间戳噪音;所有片段组内不显示时间与 `message_id`
- 页脚仅使用体系内文本或相对链接,不注入外部链接

**放置位置与入口：**

完整聊天记录长页固定输出到 `.output/html/.whole/chat.html`,`.whole/` 是 `html/` 下的一个独立可选形式目录,页面、数据与 `.assets/`、`resources/` 均在自身目录内自包含;不生成 `.output/.whole/` 等 `html/` 外的平行目录,整个 `.whole/` 可独立部署。

**禁止跨形式入口:** `.whole/` 与 `.full`、`.pure` 等任何形式之间不得互链、互引或共享资源。其他形式不得放置指向 `.whole/chat.html` 的按钮、导航、占位链接或“查看完整聊天记录”入口,也不得用 `<link>`、`<script>`、`<img>`、`<iframe>` 或 CSS `url()` 引用 `.whole` 的资源;`.whole` 也不得反向链接其他形式。用户要完整长页时按需单独生成 `.whole/`,使用它自身的入口 `html/.whole/chat.html`,单独部署;不得为提供入口自行生成 `.whole`。

---

### 3.17 生成后的体系隔离校验

每次生成完成后,对 `md/` 与每个选中的 `html/<形式>/` 分别检查;不得用整个 `.output/` 或整个 `html/` 的通过结果替代单体系验收。先单独复制该体系目录到全新空目录(无 `.output` 其余文件、无 `data/`、无依赖、无网络、无构建产物),挂到 nginx 任意子路径逐个打开页面;再用下列静态检查确认引用目标均在体系根内。

最低限度的机械检索(命中为候选,必须逐条判断;`../` 在子目录内回指体系根是合法的,解析后越出根才失败):

```bash
grep -rnE 'chat_stats\.json|normalized\.jsonl|conversion_report\.json|deep_analysis\.json|README\.ai\.md|output_manifest\.json|validation\.json|scripts/|\.cache/|\.\./|file:|[A-Za-z]:[\\/]' md/ html/.full/
```

上面的路径按实际选中的形式目录替换。解析式检查样例:

```python
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re

INTERNAL = ("chat_stats.json", "normalized.jsonl", "conversion_report.json",
            "deep_analysis.json", "README.ai.md", "output_manifest.json",
            "validation.json", "scripts/", ".cache/", ".output/")

class Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key.lower() in {"href", "src", "poster", "srcset", "data"} and value:
                for part in (value.split(",") if key.lower() == "srcset" else [value]):
                    self.refs.append(part.strip().split()[0])

def refs_of(path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    refs = []
    if path.suffix.lower() in {".html", ".htm"}:
        parser = Refs()
        parser.feed(text)
        refs = parser.refs
    elif path.suffix.lower() == ".md":
        refs = re.findall(r"!?\[[^\]]*\]\(([^)\s]+)", text)
    for match in re.finditer(r"url\(\s*[\"']?([^)\"']+)|@import\s+[\"']([^\"']+)", text, re.I):
        refs.append(match.group(1) or match.group(2))
    return refs

def check_system(root):
    root = Path(root).resolve()
    errors = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if path.suffix.lower() in {".html", ".htm", ".md", ".json", ".css", ".js", ".txt", ".xml"}:
            errors += [(str(path), "internal:" + name) for name in INTERNAL if name in text]
        if path.suffix.lower() not in {".html", ".htm", ".md", ".css"}:
            continue
        for ref in refs_of(path):
            if not ref or ref.startswith("#"):
                continue
            url = urlsplit(ref)
            if url.scheme:
                errors.append((str(path), "external-link:" + ref))
            elif ref.startswith(("/", "\\")):
                errors.append((str(path), "absolute-or-protocol:" + ref))
            else:
                target = (path.parent / unquote(url.path)).resolve()
                if target != root and root not in target.parents:
                    errors.append((str(path), "escapes-system-root:" + ref))
                elif not target.exists():
                    errors.append((str(path), "missing-target:" + ref))
    return errors

for root in ("md", "html/.full", "html/.pure"):
    print(root, check_system(root))
```

不设任何外部链接白名单;所有 http(s)、`mailto:` 等协议链接均为错误。此样例覆盖常见静态引用,不替代浏览器网络面板与 JS 源码审查: 由脚本拼接的 URL、`<meta http-equiv="refresh">`、SVG `<use>` 与 CSS 变体仍须人工检查。任何内部产物文件名、数据来源标注、跨形式链接、按钮或占位链接均判失败。

### 3.18 全页主题一致性自检

3.17 查的是体系隔离;这里查同一形式内全页是否共用同一个设计源。生成后遍历该形式(包括 `more/`、`.sensitive/`、`.whole/`)全部 `.html`,不要只查入口:

```python
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote, urlsplit

def digest(asset_path, page_path, form_root):
    rel = unquote(urlsplit(asset_path).path)
    target = (page_path.parent / rel).resolve()
    assert form_root in target.parents and target.is_file(), (page_path, asset_path)
    return sha256(target.read_bytes()).hexdigest()
# 用 HTML 解析器取每页 link[rel=stylesheet] 与 script[src] 的实际路径;断言:
# 1) 每页有且只有本形式的一份主题样式与一份主题脚本,解析后都在该形式根内;
# 2) 这两个文件的内容哈希在该形式全部页面唯一且一致(相对前缀可不同);
# 3) 主题脚本在 <head> 且无 defer/async;再逐页扫描 <style>、style 属性与 CSS,
#    除共享 token 定义外无裸颜色值;页面级规则只允许布局尺寸。
# 4) 逐页解析全部 href/src(含导航、返回与分类链接),目标都在形式内且存在,0 悬空;
#    子目录页必须按页深使用 ../.assets/style.css 与 ../index.html 等,不能照抄根页字面路径;
# 5) 每个 <time> 都有带时区的 datetime;用 report_timezone 的本地日历日核对组标题日期与
#    组内消息本地日期一致(不得按 UTC 日期);每组首时间只出现一次,组内无逐条时间或 ID;
# 6) 共享 CSS 覆盖 .msg/.sender/.time-group/.time-header 与页面壳、表格,花括号配平、
#    无未闭合 @media;完整长页复用同一页面壳;
# 7) 渲染后的可见文本不含 |--- 或 |:---: 等未渲染 Markdown,h1-h4 与表头不含目录名。
```

浏览器检查必须用同一浏览器 context 与同源 HTTP 预览(不是 `file://`),可用 Playwright 一类工具;没有浏览器能力时标 unverified。思路如下:

```python
# 逐页切换该路线真实的主题控件;static 查 data-theme,vitepress 查其等价状态
for mode in ("light", "dark"):
    set_theme_via_control(page, mode)
    sig[path][mode] = page.evaluate("""() => ({
      theme: document.documentElement.dataset.theme,
      bg: getComputedStyle(document.body).backgroundColor,
      fg: getComputedStyle(document.body).color,
      link: getComputedStyle(document.querySelector('a')).color }""")
# 断言同模式下的 bg/fg/link 与该形式第一页对应角色一致,两种模式都能切换;
# 在一页切到暗色后导航到另一页并 reload,主题状态与颜色仍保持暗色。
```

实际断言应覆盖背景、正文、链接与次要文字的颜色以及根主题状态,并逐页记录结果。`file://` 下跨页保持只作尽力,不作为硬判据;未逐页执行的检查写“未验证”。

---

## 4. 平台适配速查

原始平台差异只在适配器阶段处理;统计、报告与渲染不感知平台。探测、字段映射与参考程序见 [data_adapters.md](data_adapters.md) 与三份转换指南;不要把平台原始字段直接带进统计脚本。

| 平台或容器 | 原始入口 | 映射到标准字段的要点 |
|:---:|:---:|:---:|
| QCE v6 | 单文件 JSON、分块 JSONL、多行 TXT | `sender.uid` 优先于 `uin`;`timestamp` 为毫秒;回复、转发在 `content.elements[]`;`resources[]` 进 `media` |
| Telegram Desktop | JSON、文本 | `from_id` 是稳定 ID;`date_unixtime` 是字符串秒;`text` 可为数组;`service`/`action` 进系统字段 |
| Slack | 目录或 ZIP 中的 JSON | `users.json` `channels.json` 做名称映射;`ts` 是带小数秒字符串;`subtype` `reactions` 单独处理 |
| WhatsApp | 文本 | 日期顺序必须确认;`<Media omitted>` `<attached: ...>` 转媒体;可能乱序,规范化后按时间排序 |
| 微信 | 用户已合法导出的文本或其他明确格式 | 不内置数据库提取或解密;文本模式按真实样本改写正则 |
| Excel/CSV | .xlsx .csv | 表头映射;Excel 序列号与日期歧义;媒体列转 `media` |
| AI 对话 | ChatGPT/Claude 导出 | 独立模式,先验证字段;不要套用即时通讯线性模型 |

平台特有细节以 [data_adapters.md](data_adapters.md) 为准;旧版中“QQ 的 `type: forward`”“所有时间戳按毫秒”等描述已不再适用。标准字段与枚举以 [input_format.md](input_format.md) 为准。

---

## 5. 错误处理规范

### 5.1 Windows 兼容性

```python
import sys
# Fix Chinese character encoding on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')
```

- Windows 上使用 `python` 而非 `python3`
- 尽量使用正斜杠路径
- 显式处理编码：文件操作始终使用 `encoding='utf-8'`

### 5.2 数据验证

按 [validation_examples.md](validation_examples.md) 与 [input_format.md](input_format.md) 自行编写并运行标准输入校验,再验证:
- 标准文件校验通过,`counts` 与实际行数一致
- 总消息数 > 0;日期范围非空,或说明所有时间均无效
- 至少找到 1 个发送者,或说明发送者缺失
- 无异常的零消息时段

### 5.3 优雅降级

- 时间戳无法解析时由规范化阶段置 null 并标 `timestamp_invalid`;统计跳过时间分析,不伪造时间
- 发送者缺失时 `sender_id` 为 null 并标 `sender_missing`;报告说明缺失
- 消息类型未识别时 `kind` 为 `unknown`,不得默认归为 `text`
- 始终产出部分结果,但 `quality_flags` 与 `completeness` 必须如实
- HTML 路线失败时不静默降级: VitePress 的 Node 缺失、未授权安装、安装或构建失败按 [html_output_routes.md](html_output_routes.md) 告知用户并取得回退确认

---

## 6. 输出 JSON 结构

JSON 结构定义见 [execution_guide.md](execution_guide.md) 的 1.3 节,本节提供实现示例。解析器脚本应输出 `chat_stats.json`,结构如下：

```json
{
    "basic": {
        "total_messages": 100,
        "valid_messages": 90,
        "date_range": {
            "start": "2026-03-17",
            "end": "2026-03-18"
        },
        "active_days": 2,
        "total_days": 2,
        "senders": {
            "用户A": 55,
            "用户B": 35
        },
        "sender_names": {
            "用户A": "用户A",
            "用户B": "用户B"
        },
        "sender_identity_stability": {
            "用户A": "stable",
            "用户B": "stable"
        },
        "message_types": {
            "text": 70,
            "image": 15,
            "other": 5
        },
        "dates": [
            "2026-03-17",
            "2026-03-18"
        ]
    },
    "time": {
        "hourly": {
            "9": 50,
            "20": 40
        },
        "weekday": {
            "Tuesday": 50,
            "Wednesday": 40
        },
        "monthly": {
            "2026-03": 90
        },
        "daily": {
            "2026-03-17": 50,
            "2026-03-18": 40
        },
        "daily_per_sender": {
            "2026-03-17": {
                "用户A": 30,
                "用户B": 20
            },
            "2026-03-18": {
                "用户A": 24,
                "用户B": 16
            }
        },
        "hourly_per_sender": {
            "用户A": {
                "9": 30,
                "20": 24
            },
            "用户B": {
                "9": 20,
                "20": 16
            }
        }
    },
    "content": {
        "chinese_word_freq": {
            "示例词1": 20,
            "示例词2": 15
        },
        "english_word_freq": {
            "example1": 8
        },
        "chinese_by_sender": {
            "用户A": {
                "示例词1": 12
            },
            "用户B": {
                "示例词1": 8
            }
        },
        "english_by_sender": {
            "用户A": {
                "example1": 5
            },
            "用户B": {
                "example1": 3
            }
        },
        "avg_message_length": {
            "用户A": 12.5,
            "用户B": 18
        },
        "message_length_distribution": {
            "用户A": {
                "1-5": 10,
                "6-20": 20,
                "21-50": 12
            },
            "用户B": {
                "1-5": 8,
                "6-20": 15,
                "21-50": 5
            }
        }
    },
    "interaction": {
        "total_rounds": 12,
        "avg_round_length": 7.5,
        "round_length_distribution": {
            "1-5": 6,
            "6-20": 5,
            "21-50": 1
        },
        "reply_latency": {
            "coverage": {
                "resolved_edges": 20,
                "N_H": 90
            },
            "by_sender": {
                "用户A": {
                    "n": 20,
                    "median": 45,
                    "q1": 30,
                    "q3": 90,
                    "gt_1h": 0.1
                }
            }
        },
        "adjacent_turn_gap": {
            "by_sender": {}
        }
    },
    "media": {
        "total_images": 15,
        "total_forwards": 5,
        "total_replies": 20,
        "total_text": 70,
        "image_text_ratio": 0.2143,
        "images_by_sender": {
            "用户A": 10,
            "用户B": 5
        },
        "images_by_date": {
            "2026-03-17": 8,
            "2026-03-18": 7
        }
    },
    "keywords": {
        "科技/AI": 12,
        "娱乐": 13,
        "学业/职场": 8,
        "日常生活": 20,
        "情绪": 10,
        "社交/关系": 15,
        "二次元/游戏": 5,
        "Bot 互动": 7
    },
    "keywords_by_sender": {
        "用户A": {
            "科技/AI": 8,
            "娱乐": 6
        },
        "用户B": {
            "科技/AI": 4,
            "娱乐": 7
        }
    },
    "user_stats": {
        "用户A": {
            "name": "用户A",
            "total_messages": 55,
            "text_messages": 42,
            "image_messages": 10,
            "active_dates": [
                "2026-03-17",
                "2026-03-18"
            ],
            "active_days": 2,
            "peak_hours": {
                "9": 30,
                "20": 24
            },
            "avg_message_length": 12.5,
            "reply_targets": {
                "用户B": 20
            },
            "keyword_profile": {
                "科技/AI": 8,
                "娱乐": 6
            }
        },
        "用户B": {
            "name": "用户B",
            "total_messages": 35,
            "text_messages": 28,
            "image_messages": 5,
            "active_dates": [
                "2026-03-17",
                "2026-03-18"
            ],
            "active_days": 2,
            "peak_hours": {
                "9": 19,
                "20": 15
            },
            "avg_message_length": 18,
            "reply_targets": {},
            "keyword_profile": {
                "科技/AI": 4,
                "娱乐": 7
            }
        }
    },
    "top_users": [],
    "meta": {
        "input_schema_version": "chat-analysis.input.v1",
        "adapter": "qce-json-v6",
        "platform": "qq",
        "mode": "private",
        "report_timezone": "Asia/Shanghai",
        "report_timezone_status": "user_confirmed",
        "completeness": "unknown",
        "focus_users": [],
        "parsed_at": "2026-05-30T14:00:00Z",
        "analysis": {
            "protocol": "play-statistics-2026-12-17",
            "skill_version": "2.0",
            "timezone": "Asia/Shanghai",
            "populations": {
                "N_all": 100,
                "N_V": 90,
                "N_H": 90,
                "N_T": 70,
                "N_E": 20,
                "segments": 12
            },
            "exclusions": {
                "system": 7,
                "recalled": 3,
                "confirmed_bot": 0,
                "suspected_bot": 0,
                "unknown_sender": 0,
                "unresolved_reply_target": 0
            }
        }
    }
}
```

> 示例中的 `reply_latency` 仅表示显式 `reply_to` 的回复延迟;没有显式回复目标时只能用 `adjacent_turn_gap`,两者不得混用。区间、阈值与敏感性字段按 [play_statistics.md](play_statistics.md) 第 2 节和 P1 记录;不得把示例数值当作已校验的真实统计。

> 示例按官方总体记账: `N_all=100`,`N_V=90`,`N_H=90`,`N_T=70`,`N_E=20`,`segments=12`。`basic.senders` 与 `user_stats.*.total_messages` 为合格人类发送者的 `N_H` 消息量(用户A 55、用户B 35,合计 90),不含 system/recall/Bot/未知发送者;`valid_messages`/`message_types` 按 `N_V`(text 70 + image 15 + other 5 = 90),`dates`/`active_days` 与 `time` 按 `N_H`(本例 90 条均有可定日期);`content` 与 `user_stats.text_messages` 的长度/词频按 `N_T`,媒体 `total_text` 及 `image_text_ratio=15/70=0.2143` 的分母是 `N_T`。示例没有 Bot 或未知发送者;system 7 条、recall 3 条只在 `meta.analysis.exclusions` 和 `total_messages` 记账中体现,不计入 `basic.senders`、`message_types` 或 `user_stats`。本例是私聊且 `N_H=90` 未达 P5 的群聊排行门槛,因此 `top_users` 留空;该字段仍需存在。所有键与显示值均为一致的脱敏别名(匿名代号或用户选定的昵称);原始 `sender_id` 与未选作别名的 `display_name` 不进入 `chat_stats.json`。`focus_users` 可为空数组;未指定焦点时可省略,本示例按默认客观双向分析写为空。

### 6.1 控制台摘要输出

解析完成后打印摘要到控制台,方便 Agent 快速验证：

```python
b = stats["basic"]
print(f"\n{'='*50}")
print(f"SUMMARY")
print(f"{'='*50}")
print(f"Total messages:  {b['total_messages']}")
print(f"Date range:      {b['date_range']['start']} → {b['date_range']['end']}")
print(f"Active days:     {b['active_days']} / {b['total_days']}")
print(f"Senders:         {b['senders']}")
print(f"Message types:   {b['message_types']}")
print(f"Images:          {stats['media']['total_images']}")
print(f"Image/Text:      {stats['media']['image_text_ratio']}")
print(f"Keyword hits:    {stats['keywords']}")
print(f"{'='*50}")
```

### 6.2 元数据段落

JSON 输出的 `meta` 字段记录解析上下文,供后续报告引用：

```python
stats["meta"] = {
    "input_schema_version": HEADER["schema_version"],          # chat-analysis.input.v1
    "adapter": HEADER["sources"][0]["adapter"],                # 实际适配器 ID
    "platform": HEADER["conversation"]["platform"],
    "mode": HEADER["conversation"]["mode"],
    "report_timezone": HEADER["report_timezone"],              # 统计使用目标时区
    "report_timezone_status": HEADER["report_timezone_status"],
    "completeness": HEADER["completeness"]["status"],
    "focus_users": focus_users,                                # 可选:焦点用户的脱敏别名列表;未指定时为 [] 或省略
    "parsed_at": datetime.now(timezone.utc).isoformat(),       # UTC 解析时间
}
```

> 新脚本还必须在 `meta.analysis` 记录总体计数、排除账本、随机种子、bootstrap 设置、阈值与版本信息,字段见 [play_statistics.md](play_statistics.md) 第 2.7 节。

---

## 7. 性能指南

- 规范化阶段按行流式读写;统计阶段在内存允许时载入标准消息做跨批分析(25K 消息约 50MB)
- 使用 `Counter` 和 `defaultdict` 进行高效聚合
- 标准文件已按 `timestamp_ms` 排序;统计时直接复用该顺序,不要重新按原始文件排序
- 中文词提取时,n-gram 范围限制为 2-4 个字符
- HTML 渲染时,顺序处理文件(不要一次性全部加载到内存)
- 使用 `os.makedirs(..., exist_ok=True)` 避免目录创建错误
