"""交给人之前检查验证报告是否齐全、是否简洁、有没有泄露敏感信息。

    python3 check.py <报告目录>

检查：
- 必填字段；验证内容引用的步骤都存在。
- 每一步：标题、操作、结果（outcome，或 expect + actual）、验证了；至少一张截图，截图存在且画了标注框。
- 一步有多张图时，每张图要有标题（显示在图上方）；并排时一列只有一张图，列标题就算它的标题；
  整步只有一张图时不写标题（图上的框已经说明了）。
- 只写已经执行并通过的验证：result 只能是「通过」，不写遗留问题（issues）。
- 文字长度：操作、结果、预期、实际、验证了各不超过 MAX 个字；背景每条不超过 MAX_BG 个字。
- 敏感信息：除 127.0.0.1 外的 IP 地址、像密码或密钥的字符串、「密码：」「token」这类字样。
- 不体现是 AI 做的验证：Claude、AI 验证、大模型、自验证这类字样。
有问题时退出码为 1，逐条打印。
"""

from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path

MAX, MAX_BG, MAX_SHORT_TITLE = 120, 80, 10
MIN_COL_PCT = 25.0  # 并排时单列最小宽度占比，低于该值容易看不清文字或标题折行挤压
CONTENT_W, COL_GAP, IMG_GAP, TITLE_H, CAPTION_H, MAIN_MIN = 1040, 16, 10, 30, 26, 60
FILENAME_UNSAFE = re.compile(r'[\\/:*?"<>|\s]')


def _png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def _column_widths(shots: Path, cols: list[dict], show_caps: bool) -> list[float]:
    per_width, fixed = [], []
    for col in cols:
        ratio = sum(h / w for w, h in (_png_size(shots / img["file"]) for img in col["images"]))
        extra = (TITLE_H if col.get("title") else 0) + IMG_GAP * (len(col["images"]) - 1)
        if show_caps and not (col.get("title") and len(col["images"]) == 1):
            extra += CAPTION_H * sum(1 for img in col["images"] if img.get("caption"))
        extra += 2 * len(col["images"])
        per_width.append(ratio)
        fixed.append(extra)
    usable = CONTENT_W - COL_GAP * (len(cols) - 1)
    height = (usable + sum(g / s for g, s in zip(fixed, per_width))) / sum(1 / s for s in per_width)
    shares = [(height - g) / s / usable * 100 for g, s in zip(fixed, per_width)]
    main = [i for i, col in enumerate(cols) if col.get("main")]
    if main and sum(shares[i] for i in main) < MAIN_MIN:
        rest = sum(shares[i] for i in range(len(cols)) if i not in main)
        for i in range(len(cols)):
            shares[i] = MAIN_MIN / len(main) if i in main else shares[i] / rest * (100 - MAIN_MIN)
    return shares
LOCAL_IPS = {"127.0.0.1", "0.0.0.0"}
IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
# 报告不体现是 AI 做的验证（被测产品自己的「智能体」等功能名不算）
AI_WORDS = re.compile(r"claude|anthropic|openai|chatgpt|\bgpt\b|\bllm\b|大模型|AI ?(验证|生成|助手|自动)|"
                      r"人工智能|智能助手|自验证|由 ?AI", re.I)
SECRET_WORDS = re.compile(r"(密码|口令|密钥|token|secret|api[_-]?key)\s*[:：=]", re.I)
# 至少 20 位、同时有字母和数字的连续串，或带 ! 等符号的 12 位以上串：像密码、密钥、令牌
SECRET_LIKE = re.compile(r"(?=[A-Za-z0-9_\-]*\d)(?=[A-Za-z0-9_\-]*[A-Za-z])[A-Za-z0-9_\-]{20,}|\S*[!@#$%^&]\S{10,}")


def images_of(step: dict) -> list[dict]:
    imgs = list(step.get("images", []))
    for row in step.get("rows", []):
        for col in row.get("cols", []):
            imgs += col.get("images", [])
    return imgs


def texts(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k != "file":
                yield from texts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from texts(v)


def check(root: Path) -> list[str]:
    problems: list[str] = []
    try:
        report = json.loads((root / "report.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [f"找不到 report.json：{root / 'report.json'}"]
    except json.JSONDecodeError as exc:
        return [f"report.json JSON 格式错误：第 {exc.lineno} 行第 {exc.colno} 列，{exc.msg}"]
    except (OSError, UnicodeError) as exc:
        return [f"无法读取 report.json：{exc}"]
    if not isinstance(report, dict):
        return ["report.json 顶层必须是 JSON 对象"]
    shots = root / "shots"
    marks_file = shots / "marks.json"
    try:
        marks = json.loads(marks_file.read_text(encoding="utf-8")) if marks_file.exists() else {}
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [f"无法读取 shots/marks.json：{exc}"]
    if not isinstance(marks, dict) or any(
        not isinstance(labels, list) or any(not isinstance(label, str) or not label.strip() for label in labels)
        for labels in marks.values()
    ):
        return ["shots/marks.json 必须是图片文件名到标注说明列表的 JSON 对象"]
    for key in ("title", "short_title", "background", "scope", "steps"):
        if not report.get(key):
            problems.append(f"缺少 {key}")
    short_title = str(report.get("short_title") or "").strip()
    if short_title:
        if len(short_title) > MAX_SHORT_TITLE:
            problems.append(f"short_title「{short_title}」{len(short_title)} 字，超过 {MAX_SHORT_TITLE} 字：文件名需控制在 10 个字以内")
        if FILENAME_UNSAFE.search(short_title):
            problems.append(f"short_title「{short_title}」含路径非法字符或空格：仅保留简洁标题文字")
    if report.get("issues"):
        problems.append("报告里不写遗留问题：没解决的问题在交付时单独告诉用户")
    for i, line in enumerate(report.get("background", []), 1):
        if len(line) > MAX_BG:
            problems.append(f"背景第 {i} 条 {len(line)} 字，超过 {MAX_BG}：改短，技术细节放到需求文档里")
    ids = {s.get("id") for s in report.get("steps", [])}
    for scope in report.get("scope", []):
        for sid in re.split(r"[,，、\s]+", str(scope.get("steps", ""))):
            if sid and sid not in ids:
                problems.append(f"验证点「{scope.get('point')}」引用了不存在的步骤 {sid}")
    for s in report.get("steps", []):
        name = f"步骤 {s.get('id')}"
        if s.get("evidence"):
            problems.append(f"{name} 不要用纯文本 evidence 替代截图：命令或接口输出请用 annotate.terminal_page 生成终端截图并画红框标注")
        for key in ("title", "action", "verified"):
            if not s.get(key):
                problems.append(f"{name} 缺少 {key}")
        if not s.get("outcome") and not (s.get("expect") and s.get("actual")):
            problems.append(f"{name} 缺少结果：预期和实际一致时写 outcome，不一致时写 expect 和 actual")
        if s.get("outcome") and s.get("expect"):
            problems.append(f"{name} 同时写了 outcome 和 expect：二选一")
        if s.get("result", "通过") != "通过":
            problems.append(f"{name} 结果是「{s.get('result')}」：报告只写已执行并通过的验证，先修好或去掉这一步")
        for key in ("action", "outcome", "expect", "actual", "verified"):
            if len(str(s.get(key, ""))) > MAX:
                problems.append(f"{name} 的 {key} {len(s[key])} 字，超过 {MAX}")
        images = images_of(s)
        # 有列标题、且这一列只有一张图时，列标题就是图的标题
        titled_alone = {c["images"][0]["file"] for r in s.get("rows", []) for c in r.get("cols", [])
                        if c.get("title") and len(c.get("images", [])) == 1}
        if not images:
            problems.append(f"{name} 没有截图")
        for img in images:
            if not (shots / img.get("file", "")).exists():
                problems.append(f"{name} 的截图不存在：{img.get('file')}")
            elif not marks.get(img["file"]):
                problems.append(f"{name} 的截图 {img['file']} 没有标注框：用 annotate.Marker 框出要看的地方")
            if len(images) > 1 and not img.get("caption") and img.get("file") not in titled_alone:
                problems.append(f"{name} 有多张图，{img.get('file')} 要写标题（显示在图上方）")
            if len(images) == 1 and img.get("caption"):
                problems.append(f"{name} 只有一张图，不写标题：图上的框已经说明了")
        show_caps = len(images) > 1
        for ri, row in enumerate(s.get("rows", []), 1):
            cols = row.get("cols", [])
            if len(cols) > 1 and all((shots / img.get("file", "")).exists() for c in cols for img in c.get("images", [])):
                widths = _column_widths(shots, cols, show_caps)
                for ci, (col, w) in enumerate(zip(cols, widths), 1):
                    if w < MIN_COL_PCT:
                        files = "、".join(img["file"] for img in col.get("images", []))
                        problems.append(
                            f"{name} 第 {ri} 行第 {ci} 列（{files}）并排宽度仅 {w:.1f}%（低于 {MIN_COL_PCT:.0f}%），"
                            f"图上文字会太小：请改为上下排列（拆成两行或通栏）"
                        )
    found = set()
    for text in texts(report):
        for ip in IP.findall(text):
            if ip not in LOCAL_IPS:
                found.add(f"真实 IP：{ip}")
        if SECRET_WORDS.search(text):
            found.add(f"疑似密码或密钥：{SECRET_WORDS.search(text).group(0)}")
        for hit in SECRET_LIKE.findall(text):
            found.add(f"疑似密码或密钥：{hit[:6]}…")
    for mark_list in marks.values():
        for text in mark_list:
            for ip in IP.findall(text):
                if ip not in LOCAL_IPS:
                    found.add(f"截图标注里有真实 IP：{ip}")
    problems += [f"敏感信息：{x}（报告和截图里不写服务器地址、密码和密钥）" for x in sorted(found)]
    ai = set()
    for text in [*texts(report), *(t for mark_list in marks.values() for t in mark_list)]:
        ai.update(m.group(0) for m in AI_WORDS.finditer(text))
    problems += [f"出现了「{w}」：报告不体现是 AI 做的验证，验证人写用户本人（git config user.name）"
                 for w in sorted(ai)]
    return problems


if __name__ == "__main__":
    found = check(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
    for p in found:
        print("✗", p)
    print("检查通过" if not found else f"共 {len(found)} 处问题")
    sys.exit(1 if found else 0)
