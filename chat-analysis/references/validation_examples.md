# 校验样例与验收思路

> 本文件提供可改写的校验样例,不是 SKILL 内置且必须运行的可执行脚本。使用 SKILL 的 Agent 应按实际数据结构、字段覆盖与运行环境自行编写校验。
> 校验应尽量先做确定性检查,再做人或模型的语义复核;通过校验不等于结论正确。

## 1. 何时校验

- Phase 1 规范化后: 检查标准输入 `normalized.jsonl` 的必需字段、计数、唯一性、时间、引用与排序。
- Phase 1 统计后: 检查 `chat_stats.json` 的总和、分母与汇总守恒。
- Phase 2 完成后: 检查报告引用是否可回查、敏感标记是否成对。
- Phase 3 交付前: 按第 8 节逐个交付体系复制到空目录验收,检查链接、自包含资源、相对路径、manifest、形式目录、隐私与验证记录。
- 事件时间线、人物名片、聊天数据海报与名言提取启用时,按各自规范追加检查。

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
assert sum(basic['senders'].values()) == basic['total_messages']
assert sum(basic['message_types'].values()) == basic['valid_messages']
assert basic['active_days'] == len(basic['dates'])
time_totals = {key: sum(stats['time'][key].values())
               for key in ('hourly', 'weekday', 'monthly', 'daily')}
assert len(set(time_totals.values())) == 1
assert time_totals['daily'] <= basic['valid_messages']  # 时间取 N_H 中可定日期的消息,不是 N_V
assert sum(sum(values.values()) for values in stats['time']['daily_per_sender'].values()) == time_totals['daily']
media = stats['media']
assert sum(media['images_by_sender'].values()) == media['total_images']
assert sum(media['images_by_date'].values()) == media['total_images']
if media['total_text'] > 0 and media['image_text_ratio'] is not None:
    assert abs(media['image_text_ratio'] - media['total_images'] / media['total_text']) < 0.01  # total_text 是 N_T
assert sum(entry['total_messages'] for entry in stats['user_stats'].values()) == basic['total_messages']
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

- 人物名片: 检查每张名片含 [text_plays.md](text_plays.md) 2.1 的完整规范声明;仅存在 `kind: text` 文本证据;数字分母为 `N_T`/`N_T_i`。
- 聊天数据海报: 检查没有媒体、头像或 OCR 依赖;未达门槛时只出现简版数据卡;图有文字等价物。
- 名言提取: 检查每条 `quote_text` 是对应 `message_id` 文本的逐字连续子串;`interpretation` 旁有“AI 生成”声明;原话与释义分开显示;status 与 certainty 存在。

```python
# 示例: quote_text 的逐字子串校验
text_by_id = {m['message_id']: m.get('text', '') for m in messages}
for q in maxims['quotes']:
    assert q['quote_text'] in text_by_id[q['message_id']]
    assert q['status'] in {'selected', 'candidate'}
```

## 7. 校验记录与人工复核

- 将运行日期、规则版本、检查项与结果写入 `.output/validation.json`(新任务必需);可在 `README.ai.md` 中引用该记录。`output_manifest.json` 的 `validation` 可先写 `null`,生成记录后回填为 `"validation.json"` 并复跑确认。
- 机器校验不能证明语义结论正确;引文是否支持主张、语气与反例仍需抽样复核。
- 未执行或未通过的检查项须如实披露,不得写成“已通过”。

### 7.1 UI 验收证据结构

`validation.json` 中如有 `ui_checks`,每项至少包含 `id`、`status`、`viewport`、`theme`、`access`、`evidence` 与 `notes`:

- `status`: `pass`、`fail` 或 `unverified`。任一必检项为 `fail` 或 `unverified` 时,顶层 `ok` 不得为 `true`,交付说明不得写“全部通过”。
- `viewport`: 视口尺寸,例如 `1440x1000`、`768x1024`、`375x812`。
- `theme`: 浅色或暗色(`light` 或 `dark`)。两条路线都按用户选定主题验收;VitePress 也使用用户选定主题的自定义主题实现,不再有 `vitepress-default` 记录;主题名与明暗状态可写在 `notes` 或 `evidence` 中。
- `access`: `http`、`file` 或 `none`;未真实打开页面时写 `none` 并将状态标为 `unverified`。
- `evidence`: 截图路径或计算样式、DOM 计数等测量值;没有证据不得写 `pass`。

最小必检覆盖首页、一篇代表正文与一个已启用可选页,并至少各检查桌面与移动视口。静态可判项(唯一 `h1`、skip-link、`main#main-content`、表格 `caption`/`scope`、`.table-scroll`、敏感块独立 `<details>`、路线 `design.effective` 与请求一致)可写入机器校验;对比度、键盘焦点、打印、缩放、读屏与浏览器水合属于人工复核,无对应能力时写 `unverified`。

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

## 8. 交付体系隔离验收

交付体系只有两类: `.output/md/` 整棵目录与每个选中的 `.output/html/<形式>/` 目录。每个体系分别验收,不得用整个 `.output/` 或整个 `html/` 通过来替代。

### 8.1 验收清单

- [ ] Markdown 体系: 只把 `.output/md/` 复制到一个全新空目录(无 `.output` 其余文件、无 `data/`、无依赖、无网络、无构建产物),逐个打开报告与用户要求的子目录页面;正文中的文档链接、图片、音频、视频与下载项都解析成功,且目标均在 `md/` 内。
- [ ] HTML 体系: 对每个选中的形式目录分别只把 `.output/html/<形式>/` 复制到一个全新空目录,再挂到 nginx 任意子路径(如 `/a/b/c/`);从入口开始遍历全部页面,确认所有 a、img、link、script、iframe、audio、video、source 与 CSS `url()`/`@import`、数据文件及下载项均可解析,无悬空引用、无外部请求、无对 `.output` 其他位置或构建环境的依赖。
- [ ] 任一形式(含 `.full`、`.pure`、`.whole`、`.sensitive`、`.parts`)都不指向另一形式: 无跨形式链接、按钮、占位链接、iframe 或共享资源;`.whole` 独立、不反向链接。
- [ ] 全部交付文件 grep 不到内部产物名: `chat_stats.json`、`normalized.jsonl`、`conversion_report.json`、`deep_analysis.json`、`README.ai.md`、`output_manifest.json`、`validation.json`、`scripts/`、`.cache/` 等;无 `stats_path`,无“数据来源: ...”一类外部数据来源标注,也无指向 `.output` 内部或体系外的数据来源路径。
- [ ] 全部引用目标均位于该体系根内: 无根绝对路径、盘符、UNC、`file://`、`../` 越界。`../` 在子目录内回指体系根是合法的,逐个解析后越过体系根才判失败。
- [ ] 无外部资源或外部数据请求: 无 CDN、在线字体、`@import`、第三方脚本或远程数据;不得有任何外部链接(含 http(s) 与 `mailto:` 等),外部链接不得作为数据来源。
- [ ] 事件时间线的 `events.json` 位于同形式 `more/event-timeline/events.json`,名言的 `maxims.json` 位于同形式 `more/maxims/maxims.json`,均由页内相对引用;不得指向 `.output/event_timeline/`、`.output/maxims/` 等内部原文件。
- [ ] 用无头浏览器或网络面板复核: 只保留该体系目录时无 404、无失败请求、无外部请求;静态检查不能证明视觉或 JS 动态引用正确。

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
