# 校验样例与验收思路

> 本文件提供可改写的校验样例,不是 SKILL 内置且必须运行的可执行脚本。使用 SKILL 的 Agent 应按实际数据结构、字段覆盖与运行环境自行编写校验。
> 校验应尽量先做确定性检查,再做人或模型的语义复核;通过校验不等于结论正确。

## 1. 何时校验

- Phase 1 规范化后: 检查标准输入 `normalized.jsonl` 的必需字段、计数、唯一性、时间、引用与排序。
- Phase 1 统计后: 检查 `chat_stats.json` 的总和、分母与汇总守恒;按第 10 节核对总体守恒、发送者合计等于 `N_H`、份额闭合与同指标唯一值。
- Phase 2 完成后: 检查报告引用是否可回查、敏感标记是否成对。
- Phase 3 交付前: 按第 8 节逐个交付体系复制到空目录验收,检查链接、自包含资源、相对路径、manifest、形式目录、隐私与验证记录;按第 10 节核对每条清单路径存在、各形式用自己的计数、派生形式重建扫描与断言驱动记录。
- 事件时间线、人物名片、聊天数据海报与名言提取启用时,按各自规范追加检查。
- 启用敏感内容大赏时: 核对 `output_manifest.json` 的 `sensitive_award.detail_mode` 必须等于用户明确选择;`full_details` 检查 `.sensitive` 页面实际含敏感原文细节与语境,`categories_only` 检查不含敏感原文;用户未选或 mode 缺失不得按默认放行。

## 2. 标准输入校验样例(Python,仅作改写起点)

```python
import json
from collections import Counter

with open('.output/normalized/normalized.jsonl', encoding='utf-8') as f:
    records = [json.loads(line) for line in f if line.strip()]

header, messages = records[0], records[1:]
assert header['record_type'] == 'header'
assert header['schema_version'] == 'chat-analysis.input.v1'
assert header['counts']['messages_total'] == len(messages)
ids = Counter(m['message_id'] for m in messages)
assert all(n == 1 for n in ids.values())
sender_ids = {s['id'] for s in header['senders']}
assert all(m.get('sender_id') in sender_ids for m in messages if m.get('sender_id'))
# 继续按 input_format.md 检查: 必填字段、枚举、时间一致性、source_seq 唯一、
# 回复目标存在、rich_text 与 text 拼接一致、media 路径安全、quality_flags 约束等。
```

这只是示例,不是完整校验器。字段缺失时记录 `quality_flags` 与覆盖缺口;不要把无法解析的时间伪造成有效时间。

## 3. 统计汇总校验样例

```python
stats = json.load(open('.output/chat_stats.json', encoding='utf-8'))
basic = stats['basic']
assert sum(basic['senders'].values()) == stats['meta']['analysis']['populations']['N_H']
assert sum(basic['message_types'].values()) == basic['valid_messages']
assert basic['active_days'] == len(basic['dates'])
time_totals = {key: sum(stats['time'][key].values())
               for key in ('hourly', 'weekday', 'monthly', 'daily')}
assert len(set(time_totals.values())) == 1
assert time_totals['daily'] <= stats['meta']['analysis']['populations']['N_H']  # 时间取 N_H 中可定日期的消息,不是 N_V
assert sum(sum(values.values()) for values in stats['time']['daily_per_sender'].values()) == time_totals['daily']
media = stats['media']
assert sum(media['images_by_sender'].values()) == media['total_images']
assert sum(media['images_by_date'].values()) == media['total_images']
if media['total_text'] > 0 and media['image_text_ratio'] is not None:
    assert abs(media['image_text_ratio'] - media['total_images'] / media['total_text']) < 0.01  # total_text 是 N_T
assert sum(entry['total_messages'] for entry in stats['user_stats'].values()) == stats['meta']['analysis']['populations']['N_H']
# 再按 script_writing_guide.md 第 6 节核对 top_users 引用与 meta.analysis 的官方总体计数。
```

## 4. 输出、链接与安全校验样例

```python
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

# 读取页面并检查相对路径、危险协议、事件属性;使用标准库 HTMLParser 遍历标签。
# 对每个 href/src: 跳过 # 锚点;拒绝 javascript:/data:/file: 等协议;
# 解析后的目标必须位于当前 .xxx/ 形式目录内且存在;
# 同时检查 html lang、meta charset、敏感标记是否成对。
```

完整字段与规则见 [output_structure.md](output_structure.md)、[frontend_spec.md](frontend_spec.md)、[security.md](security.md)。HTML 界面另按 frontend_spec.md 第 12 节交付前 UI 验收清单执行;对交付物扫描绝对路径、原始身份、媒体元数据与危险内容。

## 5. 事件时间线校验样例

```python
# 以 normalized.jsonl 的 message_id 顺序建立切片;对每个 fragment:
# 1) 相邻 message_id 在原顺序中连续;2) 每条 text 与 normalized 逐字一致(redacted 例外);
# 3) start_ms/end_ms 等于 anchor/supporting 证据时间极值;
# 4) intervals 无重无漏,views 的数字由 events 重新计算后一致;
# 5) coverage 计数与实际 events、fragments 一致。
```

完整规则见 [event_timeline.md](event_timeline.md) 第 7、12 节。

## 6. 纯文本玩法校验样例

- 人物名片: 检查每张名片顶部恰一次含 [text_plays.md](text_plays.md) 2.1 的完整规范声明且边界区块不重复全文;仅存在 `kind: text` 文本证据;数字分母为 `N_T`/`N_T_i`;代表片段与反例按 2.3 的证据绑定规则核对。
- 聊天数据海报: 检查没有媒体、头像或 OCR 依赖;未达门槛时只出现简版数据卡;图有文字等价物。
- 名言提取: 检查每条 `quote_text` 是对应 `message_id` 文本的逐字连续子串;selected 含连续 `context_span`、具体的 `context_summary`、`speech_act`、`context_dependency`、`original_context_meaning`、`selection_basis`;原语境含义先于 AI 独立语境释义,后者不冒充原意;status、certainty(阅读置信度)与 AI 声明存在;通用说明按 [presentation_guide.md](presentation_guide.md) 1.1 只在最高作用域出现一次。

```python
# 示例: quote_text 的逐字子串校验
text_by_id = {m['message_id']: m.get('text', '') for m in messages}
for q in maxims['quotes']:
    assert q['quote_text'] in text_by_id[q['message_id']]
    assert q['status'] in {'selected', 'candidate'}
```

## 7. 校验记录与人工复核

- 将运行日期、规则版本、检查项与结果写入 `.output/validation.json`(新任务必需);可在 `README.ai.md` 中引用该记录。`output_manifest.json` 的 `validation` 可先写 `null`,生成记录后回填为 `"validation.json"` 并复跑确认。
- `validation.json` 必须由实际断言结果生成:每个结论可追溯到断言名、输入、命令或测量值;顶层 `ok` 只有在全部必检项为 `pass` 时为 `true`,任一项为 `fail` 或 `unverified` 都为 `false`。不得在收尾脚本中硬编码 `ok: true`、`errors: []` 或无证据的 `pass`;只查链接的脚本不得称为全量校验。
- 机器校验不能证明语义结论正确;引文是否支持主张、语气与反例仍需抽样复核。
- 未执行或未通过的检查项须如实披露,不得写成“已通过”。

### 7.1 UI 验收证据结构

`validation.json` 中如有 `ui_checks`,每项至少包含 `id`、`status`、`viewport`、`theme`、`access`、`evidence` 与 `notes`:

- `status`: `pass`、`fail` 或 `unverified`。任一必检项为 `fail` 或 `unverified` 时,顶层 `ok` 不得为 `true`,交付说明不得写“全部通过”。
- `viewport`: 视口尺寸,例如 `1440x1000`、`768x1024`、`375x812`。
- `theme`: 浅色或暗色(`light` 或 `dark`)。两条路线都按用户选定主题验收;VitePress 也使用用户选定主题的自定义主题实现,不再有 `vitepress-default` 记录;主题名与明暗状态可写在 `notes` 或 `evidence` 中。
- `access`: `http`、`file` 或 `none`;未真实打开页面时写 `none` 并将状态标为 `unverified`。
- `evidence`: 截图路径或计算样式、DOM 计数等测量值;没有证据不得写 `pass`。

最小必检覆盖首页、一篇代表正文与一个已启用可选页,并至少各检查桌面与移动视口;但人类向展示与跨页主题一致性必须遍历该形式的全部 HTML 页面(见第 9 节),不可用最小抽样替代,每页的 light/dark 与路径解析都需记录。静态可判项(唯一 `h1`、skip-link、`main#main-content`、表格 `caption`/`scope`、`.table-scroll`、敏感块独立 `<details>`、路线 `design.effective` 与请求一致)可写入机器校验;对比度、键盘焦点、打印、缩放、读屏与浏览器水合属于人工复核,无对应能力时写 `unverified`。

```json
{
  "ok": false,
  "ui_checks": [
    {
      "id": "home-desktop",
      "status": "unverified",
      "viewport": "1440x1000",
      "theme": "light",
      "access": "none",
      "evidence": null,
      "notes": "当前环境无浏览器截图工具,未做视觉验收"
    }
  ]
}
```

---

### 7.2 分析深度复核

深度检查是语义复核,不能靠关键字数量或模板存在代替。对每个分析型报告,读主发现及其上下文,按 [play_guide.md](play_guide.md) 的“分析深度阶梯”记录: 事实是否可回查,模式是否与同口径基线比较,解释是否至少有一个证据支持的说明与替代解释,边界是否包括反例/未找到反例的范围。机器可核对分母、引文、数值一致性;不能核对的推论写人工或模型复核结果,未做写 `unverified`。

- 只有表格、栏目或定义复述,却读不出一句这份聊天独有的判断,记 fail。
- 把同一事实换几个指标重复、只给形容词、把单次观察写成规律、或结论换成任何群都成立,记 fail。
- 报告已明确标为描述性、因样本不足不解释,并把证据与限制写清,可通过;不得为了显得深入而补无据推断。
- 纯回看/展示型的敏感内容大赏与完整长页按完整性与上下文核对,不套用分析型报告的解释层要求。

## 8. 交付体系隔离验收

交付体系只有两类: `.output/md/` 整棵目录与每个选中的 `.output/html/<形式>/` 目录。每个体系分别验收,不得用整个 `.output/` 或整个 `html/` 通过来替代。

### 8.1 验收清单

- [ ] Markdown 体系: 只把 `.output/md/` 复制到一个全新空目录(无 `.output` 其余文件、无 `data/`、无依赖、无网络、无构建产物),逐个打开报告与用户要求的子目录页面;正文中的文档链接、图片、音频、视频与下载项都解析成功,且目标均在 `md/` 内。
- [ ] HTML 体系: 对每个选中的形式目录分别只把 `.output/html/<形式>/` 复制到一个全新空目录,再挂到 nginx 任意子路径(如 `/a/b/c/`);从入口开始遍历全部页面,确认所有 a、img、link、script、iframe、audio、video、source 与 CSS `url()`/`@import`、数据文件及下载项均可解析,无悬空引用、无外部请求、无对 `.output` 其他位置或构建环境的依赖。
- [ ] 任一形式(含 `.full`、`.pure`、`.whole`、`.sensitive`、`.parts`)都不指向另一形式: 无跨形式链接、按钮、占位链接、iframe 或共享资源;`.whole` 独立、不反向链接。
- [ ] 全部交付文件 grep 不到内部产物名: `chat_stats.json`、`normalized.jsonl`、`conversion_report.json`、`deep_analysis.json`、`README.ai.md`、`output_manifest.json`、`validation.json`、`scripts/`、`.cache/` 等;无 `stats_path`,无“数据来源: ...”一类外部数据来源标注,也无指向 `.output` 内部或体系外的数据来源路径。
- [ ] 全部引用目标均位于该体系根内: 无根绝对路径、盘符、UNC、`file://`、`../` 越界。`../` 在子目录内回指体系根是合法的,逐个解析后越过体系根才判失败。
- [ ] 无外部资源或外部数据请求: 无 CDN、在线字体、`@import`、第三方脚本或远程数据;不得有任何外部链接(含 http(s) 与 `mailto:` 等),外部链接不得作为数据来源。
- [ ] Phase 1 授权前未为私有目录写工作区;`.agent/`、`.agents/`、`temp/` 未被任何交付体系、manifest 或发布包引用;`temp/` 旧材料已移入 `temp/.trash/`,未直接删除用户材料。
- [ ] 事件时间线的 `events.json` 位于同形式 `more/event-timeline/events.json`,名言的 `maxims.json` 位于同形式 `more/maxims/maxims.json`,均由页内相对引用;不得指向 `.output/event_timeline/`、`.output/maxims/` 等内部原文件。
- [ ] 启用敏感内容大赏时: `output_manifest.json` 的 `sensitive_award.enabled` 为 `true`,`detail_mode` 等于用户明确选择(`full_details` 或 `categories_only`),`pages` 指向实际生成页面;未选或缺失不得以默认补齐。
- [ ] `full_details`: `.sensitive` 页面与 `.parts` 敏感分块实际包含敏感原文、链接文本、上下文等真实细节(可用源标注原文抽样逐字核对),不是只有类别计数或 AI 概括;敏感 details 独立、警告可见、原文已转义、外部链接仅为文本。
- [ ] `categories_only`: 仅在用户明确选择后生成,`.sensitive` 与 `.parts` 敏感分块不含敏感原文细节,页面显著标注“按用户选择,仅分类概览”;不得把只分类当默认或合规要求。
- [ ] 用户未选择展示深度或 `detail_mode` 缺失/含糊: 停在待配置确认并只补问 `sensitive_award_detail`,不得默认 `full_details` 或 `categories_only`。
- [ ] 用无头浏览器或网络面板复核: 只保留该体系目录时无 404、无失败请求、无外部请求;静态检查不能证明视觉或 JS 动态引用正确。
- [ ] 若按流程复制了 `.output/ui-preview/`: 确认 `preview.html` 及 `ui/` 的相对资源齐全,可切换主题、布局与亮暗;它是仅供人类查看的预览辅助,不属于交付体系,不得被任何 md/HTML 报告或数据文件引用。

### 8.2 引用解析与内部名扫描样例

```python
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re

FORBIDDEN = ("chat_stats.json", "normalized.jsonl", "conversion_report.json",
             "deep_analysis.json", "README.ai.md", "output_manifest.json",
             "validation.json", "scripts/", ".cache/", ".output/")

class Links(HTMLParser):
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
    if path.suffix.lower() in {".html", ".htm"}:
        parser = Links(); parser.feed(text); refs = parser.refs
    elif path.suffix.lower() == ".md":
        refs = re.findall(r"!?\[[^\]]*\]\(([^)\s]+)", text)
    else:
        refs = []
    for m in re.finditer(r"url\(\s*[\"']?([^)\"']+)|@import\s+[\"']([^\"']+)", text, re.I):
        refs.append(m.group(1) or m.group(2))
    return refs

def check_system(root):
    root = Path(root).resolve(); errors = []
    for p in root.rglob("*"):
        if not p.is_file(): continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        if p.suffix.lower() in {".html", ".htm", ".md", ".json", ".css", ".js", ".txt", ".xml"}:
            errors += [(str(p), "internal-name:" + n) for n in FORBIDDEN if n in text]
        if p.suffix.lower() not in {".html", ".htm", ".md", ".css"}: continue
        for ref in refs_of(p):
            if not ref or ref.startswith("#"): continue
            u = urlsplit(ref)
            if u.scheme:
                errors.append((str(p), "external-link:" + ref)); continue
            if ref.startswith(("/", "\\")):
                errors.append((str(p), "absolute-or-protocol:" + ref)); continue
            target = (p.parent / unquote(u.path)).resolve()
            if target != root and root not in target.parents:
                errors.append((str(p), "escapes-root:" + ref))
            elif not target.exists():
                errors.append((str(p), "missing-target:" + ref))
    return errors

for system in ("md", "html/.full", "html/.pure"):
    print(system, check_system(system))
```

此样例是改写起点: 路径按实际选择的形式替换;不设任何外部链接白名单,所有 http(s)、`mailto:` 等协议链接按失败处理。它检查常见 `href`/`src`/`poster`/`srcset`、`object[data]`、Markdown 链接与 CSS `url()`/`@import`,但不覆盖 JS 动态拼接、`<meta http-equiv="refresh">`、SVG `<use>` 等,仍须查看浏览器网络面板并审查脚本。只复制单个体系目录后无论其他形式是否存在,结论都不应受影响。

### 8.3 敏感内容大赏展示深度验收样例

```python
import json
from pathlib import Path

manifest = json.loads(Path(".output/output_manifest.json").read_text(encoding="utf-8"))
award = manifest.get("sensitive_award")
# user_choice: 从本次配置确认记录读取,不得来自 Agent 默认;未明确选择时不得继续生成或交付
user_choice = user_choice_from_confirmed_config
if award is not None:
    assert award.get("enabled") is True
    assert user_choice in {"full_details", "categories_only"}
    assert award["detail_mode"] == user_choice, "detail_mode 必须等于用户明确选择"
    assert award["pages"], "pages 必须映射实际生成的页面"
    for form, page in award["pages"].items():
        assert Path(".output", page).is_file()
        html = Path(".output", page).read_text(encoding="utf-8")
        if user_choice == "full_details":
            # 以源标记原文、链接文本、上下文抽样逐字核对(内部可用 message_id 定位,页面不显示): 页面须含真实细节,不能只有类别/计数
            ...
        else:
            # 确认 .sensitive 与 .parts 敏感分块不含敏感原文,且显著出现“按用户选择,仅分类概览”
            ...
# 用户未选择或 detail_mode 缺失/含糊: 不得默认补齐,停在待配置确认并只补问 sensitive_award_detail
```

---

## 9. 人类向展示与主题一致性验收

本节检查给人读的 md/HTML: 数据正确还不够,页面上的文字、时间、标题、渲染结果以及全页主题也必须一致。规则见 [presentation_guide.md](presentation_guide.md) 与 [frontend_spec.md](frontend_spec.md) 2.5、第 12 节。必须遍历每个选中形式的全部 HTML 页面(含首页、深层分类页、`more/` 各玩法、`.sensitive/`、`.whole/`),不得只查首页或抽样页。未真实执行的项在 ui_checks/交付说明中写 unverified 或“未验证”,不得写全站通过。

### 9.1 可见文本与渲染结果

先收集每页的可见文字(文本节点、`th`/`td`/`caption`、`summary`、`aria-label`、`title`、`alt`,以及折叠 `<details>` 内要展开给读者的文字),再检查以下内容;聊天原文本身偶然出现同一词不计模板缺陷,但列名、表头、前缀、标题、属性等模板位置出现即失败。检查结构语法时排除 `pre`/`code`、`kbd`/`samp` 与明确作为聊天原文的纯文本引文节点;引用原文里的 Markdown 字符不算渲染缺陷。

- 内部 ID: 可见 `message_id`/`event_id`/`interval_id`/`fragment_id`/`quote_id`、`derived:[0-9a-f]{24}`、`[derived:...]` 前缀;`message_id` 等只允许在 `data-*` 或锚点属性。
- 原始时间: `timestamp_ms`/`timestamp_utc`、毫秒时间戳、每条消息的秒级带时区时间(`YYYY-MM-DD HH:mm:ss+08:00` 或 `...T...Z`)。
- 内部字段与路径: `stats_path`、`.output`、`.cache`、`normalized.jsonl`、`chat_stats.json`、`coverage=`、`stratum=`、`review_method`、`seed`、`timezone_status`、裸 `N_all`/`N_V`/`N_H`/`N_T`/`N_E` 或 `N_[A-Z]+=`。
- 渲染失败: 可见文字中出现未渲染的 Markdown 表格分隔行(`|---`、`|:---:`)、整行竖线假表、行首 `#{2,6}` 标题符、原始 `[文字](./x.md)`/`- [文字]` 列表或链接,或 h1 至 h4/表头等于 `root`、`analyse`、`more`、`personality`、`report`、`topic` 等目录名;Markdown 表格必须已变成真正的 `<table>`。源 Markdown 的原始 HTML 块(`<details>`、`<ul>` 等)结束后接下一段 Markdown 前必须有空行,不能把标题或列表吞成原始 HTML 文本。

```python
from html.parser import HTMLParser
import re

# 用实际 HTML 解析器和/或浏览器 innerText 收集可见块;以下为示意入口。
text = visible_text_of(page_html)   # 含文本、caption、summary、aria-label、title、alt
banned = [
    r"message_id", r"event_id", r"interval_id", r"fragment_id", r"quote_id",
    r"derived:[0-9a-f]{24}", r"timestamp_ms", r"timestamp_utc", r"stats_path",
    r"\bN_(?:all|V|H|T|E)\b", r"coverage\s*=", r"stratum\s*=",
    r"review_method", r"seed", r"\.output", r"\.cache",
]
assert not any(re.search(p, text) for p in banned)
assert "|---" not in text and "|:---:" not in text
assert not re.search(r"\b\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:?\d{2}|Z)?\b", text)
assert not ({"root", "analyse", "more", "personality", "report", "topic"} & heading_texts)
# 排除 pre/code 与聊天原文节点后再查;行首标题符和原始列表/链接同样属渲染失败。
assert not re.search(r'(?m)^\s{0,3}#{2,6}\s', template_text)
assert not re.search(r'(?m)^\s*[-*]\s+\[[^\]]+\]\([^)]+\)', template_text)
assert not re.search(r'(?m)^\s*#{2,6}\s', page.select_one('main').get_text('\n'))  # 先剔除聊天原文节点
```

### 9.2 时间分组与语义时间

- 所有逐条聊天(长页、报告引文、事件片段、名片代表片段、名言上下文、敏感上下文)用 `.time-group`: 同一本地日期且相邻间隔不超过 5 分钟(默认,可调整并说明)同组,跨本地日期或超过阈值开新组;组首只显示一个本地 `YYYY-MM-DD HH:mm`,组内每条仅显示发言人别名与正文,不重复时间或 ID;不连续片段各自只标开始时间。引用表没有 `message_id` 列。
- 每个实际输出的 `<time>` 都有含时区的 `datetime`(UTC ISO 或带偏移 ISO);`datetime` 的本地日期必须等于它在页面上所属组标题的日期,组标题日期必须等于组内每条消息按 `report_timezone` 换算后的本地日期;不得按 UTC 日期分组。只有日期标题的组也要给对应的机器可读时间。
- 校验可从 `data-message-id` 回到 normalized 的 `timestamp_ms`,按报告的 `report_timezone` 求本地日期,再与最近的前一个 `.time-header time[datetime]` 比对;没有回查属性时用生成分组记录核对。

```python
# page 为已加载 HTML;normalized 已读入(测试内部数据,不进入交付)
for group in page.select(".time-group"):
    headers = group.select(".time-header time[datetime]")
    assert len(headers) == 1, "每组只在组首有一个可解析时间"
    day = local_date(headers[0]["datetime"], report_timezone)
    for msg in group.select(".msg"):
        mid = msg.get("data-message-id")
        if mid:
            assert local_date_ms(normalized[mid]["timestamp_ms"], report_timezone) == day
```

另测一个刻意跨本地日期但间隔小于 5 分钟的样例,断言出现两个组;所有 `<time>` 的 datetime 带时区、可见文字无秒与时区后缀。未做浏览器/渲染检查时标 unverified。

### 9.3 全页 CSS/主题静态检查

- 对每个形式遍历全部页面: 逐个把 `link[rel=stylesheet]`、`script[src]` 以及导航/返回链接的 `href` 相对当前页面解析,目标必须在本形式根内存在(0 条悬空);子目录页应使用 `../.assets/style.css`、`../.assets/theme.js` 与按深度计算的返回链接。把根页的 `.assets/style.css` 或 `index.html` 照抄到子目录是失败。
- 每页解析到的主题样式与主题脚本必须内容哈希一致且唯一;每页与同形式其他页使用同一页面壳(`page-header`、skip-link、breadcrumb、`main#main-content`、footer),完整长页也不例外。页面级 `<style>`、配色 `style` 属性、`<link>` 到第二份 CSS、第二套主题都失败。
- 共享 CSS 必须包含 `.msg`、`.sender`、`.time-group`、`.time-header` 及页面壳、表格选择器;用浏览器 computed style 核验它确实生效。花括号配平、无未闭合 `@media`;打印用完整 token 覆盖。对 `style` 属性、`<style>`、共享 CSS 的裸颜色扫描除 token 定义外应为 0。

```python
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote, urlsplit

def resolve(page, url):
    return (page.parent / unquote(urlsplit(url).path)).resolve()

hashes = {}
for page in form_root.rglob("*.html"):
    text = page.read_text(encoding="utf-8")
    sheets, scripts = stylesheet_and_script_srcs(text)   # 用 HTML 解析器取
    assert len(sheets) == 1 and len(scripts) == 1
    for url in sheets + scripts:
        target = resolve(page, url)
        assert form_root in target.parents and target.is_file(), (page, url)
        hashes.setdefault(target.name, set()).add(sha256(target.read_bytes()).hexdigest())
    # 同时检查所有本地 href/src(参考 8.2),任何一条缺失即失败。
assert all(len(v) == 1 for v in hashes.values()), hashes
```

### 9.4 同一浏览器 context 的亮暗与跨页保持

必须在同一浏览器 context、同源 HTTP 预览(`http://...`,不是 `file://`)中做,不能用静态检查代替。逐页(不是只首页)打开页面并等待样式加载,通过该路线真实的主题控件分别切到浅色与暗色;记录根元素主题状态、`body`/主内容的背景色、正文色、链接色、弱文字色与边框色。对每个模式,断言同形式各页对应角色的 computed 颜色一致;根页暗色而内页默认浅色、某页样式未加载,都直接判失败。

然后在一页切到暗色,导航到同形式其他页(含 `more/` 与长页)并 reload:主题状态与计算颜色必须保持。同一形式所有页读写同一 `localStorage` 键;`file://` 下跨页保持只作尽力。再在禁用 JavaScript 的 context 打开页面,确认默认浅色下正文、表格与导航可读。`ui_checks` 用 7.1 的结构逐页记录 status、viewport、theme、access、evidence;未执行写 unverified。

```python
# 伪代码;按候选环境选 Playwright 等已有浏览器能力,无浏览器时标 unverified
context = browser.new_context()
page = context.new_page()
for path in all_pages:
    page.goto(base_url + path)
    for mode in ("light", "dark"):
        set_theme_via_route_control(page, mode)   # static: data-theme;vitepress: 等价状态
        sig[path][mode] = page.evaluate("""() => {
          const b = getComputedStyle(document.body);
          const m = document.querySelector('main');
          return {theme: document.documentElement.dataset.theme || window.__theme,
                  bg: b.backgroundColor, fg: b.color,
                  mainBg: m ? getComputedStyle(m).backgroundColor : b.backgroundColor,
                  link: getComputedStyle(document.querySelector('a')).color};
        }""")
    assert sig[path]["light"]["bg"] == sig[first]["light"]["bg"]
    assert sig[path]["dark"]["fg"] == sig[first]["dark"]["fg"]
# 从任一页切暗色后访问另一页与 reload,state 与颜色仍为暗色;切回同理。
```

### 9.5 验收记录

- [ ] 逐页可见文本检查无内部 ID、派生 ID、毫秒或逐条秒级时间、流水线键、内部路径与裸统计符号;引用表无 `message_id` 列。
- [ ] 每组首时间一次;组内无时间或 ID;跨本地日期新组;非连续片段各自只标开始时间;每个 `<time>` 有带时区 `datetime`;组标题日期等于消息本地日期。
- [ ] 标题与表头无目录名;Markdown 表格已是真实 `<table>`;未渲染的 `|---` 或管道假表为 0。
- [ ] 每个本地 href/src 逐页按页深解析存在;每页解析到同一份 CSS 与 theme.js(内容哈希一致);无页面级配色、硬编码色或第二套主题;共享 CSS 覆盖 `.msg`/`.time-group` 且花括号配平。
- [ ] 同一浏览器 context、同源 HTTP 逐页测浅色与暗色 computed 颜色一致;切换后导航与 reload 保持;无脚本默认浅色可读。
- [ ] 以上逐页结果写入 validation.json 的 ui_checks;失败/未验证项如实记录,不得写“全站通过”。
- [ ] 可见模板文字没有行首 `#{2,6}`、未解析的 Markdown 链接或列表;原始 HTML 块与后续 Markdown 之间空行正确;排除聊天原文与 `pre`/`code` 后仍为 0。
- [ ] 通用说明只在其作用域出现一次;逐项安全警告仍保留;阅读置信度与语境依赖分别表达并各有条目独有理由。

---

## 10. 通用约束断言样例

以下断言接收实际源数据、配置与渲染结果作为输入,不写死某次实践的数字、昵称、事件名或句子。守恒、路径、结构与状态关系可直接脚本化;证据绑定、语境顺序与去重例外需要语义复核时,按 7.1 记录证据,未做写 `unverified`。

| 断言 | 检查的关系 |
|:---:|:---|
| `notices.scope_once` | 同一通用声明、口径、复核状态或确定性图例只在其适用作用域展示一次。比较同组条目时排除逐字引文、代码原文与逐项必需的安全警告;同一通用说明在多个同级条目复读即不通过。 |
| `interpretation.context_grounded` | 每条 selected 名言的 `context_span` 能在 normalized 顺序中连续解析,`context_summary` 至少含一条来自相邻原文的具体事实,不得用同一句样板替代多条语境;`speech_act`、`context_dependency` 与各自依据必须存在。 |
| `interpretation.context_order` | 高语境依赖项的 `original_context_meaning` 必须存在并显示在 `independent_meaning` 之前;独立语境释义必须标为 AI 延伸而不是原发言人的本意。字段或段落在 DOM 中的先后也须一致。 |
| `claims.evidence_supported` | 标题、简述、主题标签、画像判断中的专有实体与具体事实必须能在对应证据原文或连续片段中找到支持;无支持时删除该实体或改为中性表述。独立的 AI 延伸释义必须与关于原话的事实主张分开。 |
| `metrics.population_invariants` | 从已落盘数据重算总体与类别计数: `N_all` 等于分析记录与系统/撤回等排除项之和; `N_V = N_H + 已确认 Bot + unknown_sender`; 各合格人类发送者 `N_H` 计数之和等于 `N_H`; 同一分母上的份额合计在舍入误差内为 100%; `N_T`、`N_E` 不得大于 `N_H`; 子集不得大于总体; `S` 只由 `N_H` 计算。未报告项不能按 0 处理。 |
| `metrics.single_canonical_value` | 同一指标在 md、HTML 与 JSON 中同名同义同值;例如对话段数、事件确认/候选数、总体份额只能有一个值。发现两个值时失败并按冲突处理,不得以“略有差异”同时发布。 |
| `derived.source_rebuild_and_scan` | 每个派生形式从过滤后的源重新生成页面、JS、数据与搜索索引;对其整棵目录扫描被移除事件的标题、摘要特征、anchor 与片段特征,允许命中数为 0。不得只过滤一个 JSON 或只查 HTML。 |
| `manifest.paths_exist` | `output_manifest.json` 的 `entry`、`pages`、`md`、`data` 每条路径都存在且位于允许的根内;每个形式的页面路径实际存在,`event_count`、`candidate_count` 等计数与该形式的数据相等。 |
| `listing.display_count` | 页面上的有上限列表必须声明“前 N 项 / 共 M 项”,实际可见条目数等于 N,M 来自完整候选集;若标题或说明声称“全部”,则完整集合必须确实被列出。完整候选集须可在同形式数据文件或同页附录查看或复算,不得无声截断或只挑好看的。 |
| `samples.claim_bound` | 选取代表片段或反例的规则须预先声明并可从数据复算;反例必须绑定具体观察或假设并说明为何是反证。全是同一人连续发言或同一时段连发的片段可以展示为案例,但不得称整体代表;无绑定对象时改称“其他片段”或“未找到反例”。 |
| `ui.ok_gate` | `ok == true` 当且仅当全部必检项为 `pass`;任何 `fail` 或 `unverified` 都使 `ok` 为 `false`。每个 `pass` 有实际测量证据与输入来源;`access=none` 不得记为 pass;最低覆盖每种已选形式的结构页、正文页与已启用玩法页,并覆盖桌面/移动与亮/暗。 |
| `validation.assertion_driven` | `validation.json` 由逐项断言的真实结果生成;每个失败或未验证值可追溯到断言名、输入、命令或测量。禁止在收尾脚本硬编码 `ok: true`、`errors: []` 或无证据的 pass;只查链接的脚本不能称为全量校验。 |
| `render.no_raw_markdown` | 排除 `pre`/`code`、`kbd`/`samp` 与作为引文的聊天原文节点后,可见模板文字不得出现行首 `#{2,6}`、未解析的 `[文字](...)`、原始列表或 Markdown 表格分隔符;章节文字应真实对应 h2/h3 元素。 |
| `render.html_block_boundary` | 源 Markdown 中的原始 HTML 块(`<details>`、`<ul>` 等)结束后,接后续 Markdown 前必须有空行;逐页解析确认没有 Markdown 被吞进原始 HTML 文本。 |

守恒关系可由源数据用参数化函数核对,例如:

```python
assert N_all == N_V + excluded_system + excluded_retracted + other_excluded_from_ledger
assert N_V == N_H + confirmed_bot + unknown_sender
assert sum(sender_h_counts.values()) == N_H
assert abs(sum(shares_of_same_denominator) - 1.0) <= rounding_tolerance
assert N_T <= N_H and N_E <= N_H
# 每个选中形式分别从自己的 events 重算这些值,不能用另一形式的计数替代。
```

实践案例只用于回归夹具: 如一段以解释规则为主的对话、一个证据重叠的事件对、一个含系统消息的守恒样本、一张敏感事件被多文件打包的派生形式。不要把其中的句子、实体名或数值写成规范条文。

---

## 11. 标题、信息架构与导航断言样例

本节针对已构建的最终 DOM,逐形式(包括每个形式的 404,如果发布)运行。它检查的是结构语义,不是链接目标存在性;不可只用 `href` 能否打开或内部名扫描来代替。规则与默认预算见 [information_architecture.md](information_architecture.md)。只读检查可以用 HTML 解析器加链接图遍历;浏览器渲染、主题与交互仍按第 9 节另验。

| 断言 | 必须验证的关系 |
|:---:|:---|
| `structure.single_h1` | 每个可导航页面的可见 `h1` 数等于 1(含 404、长页与玩法页);数量不是 0 或 2。Markdown 的 `#` 与 Layout 输出的 h1 不能同时存在。 |
| `titles.registry_consistent` | 页面 `<title>`、frontmatter title、唯一 h1、面包屑当前项与目录根目标都来自同一页面/标题注册表;`<title>` 只用作浏览器标签,不渲染成第二个 h1。 |
| `titles.scoped_unique` | 给每个 h1 至 h4 计算“祖先标题路径 + 自身文本”的限定名,限定名在页内唯一;同一父标题下的直接子标题不重名;不同父级允许同名小节。 |
| `html.lang_actual` | 每页 `html lang` 符合实际内容的主要语言,含 404 与长页;不把框架默认值当实际语言。 |
| `nav.entry_target` | 多页形式所有“首页”链接解析到该形式入口(如根 `index.html`);根页不自指,子目录页不把 `./index.html` 错当入口,入口有正常入链。单页 `.whole` 的 `chat.html` 可以不提供“首页”链接;若提供则仍须指向唯一页面,不得做导航自环。 |
| `nav.breadcrumb_ancestry` | 面包屑按注册表祖先链(首页 > 分类 > 当前页)输出;祖先链接解析到正确父路由,当前项不是链接且 `aria-current="page"`;不得一律只有“首页 + 当前标题”。 |
| `nav.label_matches_target` | 导航/面包屑的每个标签对应目标注册标题或约定“首页”;同一导航区的同一目标不重复,同一标签不指向两个不同目标。 |
| `nav.forward_reachable` / `nav.reverse_reachable` | 多页形式从形式入口的站内链接图能到达全部可导航页,从每一页也能沿站内链接回到入口;页面只自指、只有浏览器后退可用或入口无入链均失败。只有一个可导航页的单页形式(如 `.whole/chat.html`)入口即目标,正反向可达平凡成立,不要求非自指入链。 |
| `ia.budget_and_confirmation` | 页面数量、顶层入口、最大点击深度、索引层数、索引子目标数与例外符合用户确认的信息架构;超预算有明确同意记录;没有单子分类索引或连续纯索引层。 |
| `titles.no_phantom_pages` | 页面注册表与实际 HTML 文件一一对应(含发布 404),不发布未登记的空白错误页或别处复制来的页面。 |

### 断言落地要点

- **h1 以最终 DOM 为准。** 在构建后的输出上解析,不是搜索 Markdown 源。对 VitePress 特别核对自定义 Layout:如果它把 frontmatter title 再输出成 `<h1>`,而 Markdown 内容也含 `#`,计数会是 2,立即失败。修复后重新构建并复验,不得只改源码未重建。
- **限定唯一不是全页禁用重复。** 用祖先标题路径限定:某人物的“不确定性”与另一个人的“不确定性”不冲突;同一个父标题下两个同名直接子标题才失败。
- **可达性必须双向(多页形式)。** 以注册表入口为根做正向 BFS,确认能到所有可导航页;再对反向链接做 BFS,确认所有页能回入口。只查 href 目标存在、0 个 404 或单页自检不能说明可达。只有一个可导航页的单页形式入口即目标,正反向可达平凡成立,不要求非自指入链;不能把这条例外用于多页形式或含任何孤立页的形式。
- **信息架构预算的默认值。** 内容足够时顶层入口约 5 到 8 个、点击深度不超过 2、分类索引至少 3 个不同子目标、不设连续两层纯索引。预算与例外随页面安排预览一起交用户确认;用户没有确认过结构时不得写“用户没计划好”。
- **写入校验记录。** 每个形式记录各断言的 `pass`/`fail`/`unverified`、检查页数、h1 计数、断链或失败页、入口可达的页数、最大点击深度、索引页与子项数、用户确认来源。任一必检项未通过,顶层 `ok` 与交付声明不得写“通过”;不能用旧的链接扫描或“浏览器没报错”替代。
- **重新生成即重验。** 改动 Layout、导航、页面数量或 Markdown 标题后,重新构建并重跑本节全部断言;修复记录中的旧通过不算当前通过。
