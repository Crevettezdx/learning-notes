"""按 report.json 生成验证报告：

    python3 build.py <报告目录> [--image-base URL | --image-map 文件名到地址的 JSON]

- <目录>/【验证报告】<短标题>.html：完整阅读版，左侧目录，截图以 base64 内嵌，单个文件可以直接发。
- <目录>/【验证报告】<短标题>.md：贴进 PR 用。图片路径默认是 shots/<文件名>；截图上传后，用 --image-base 换成统一的
  地址前缀，或用 --image-map <json> 按文件名逐个换（{"01-xxx.png": "https://…"}，每张图地址不同时用）。并排的图用 HTML 表格，GitLab、AtomGit、GitHub 的 Markdown 都能显示。

report.json 的格式见 SKILL.md。图上的框和说明由 annotate.py 画在截图里，这里不再重复；
一步有不止一张图时，在每张图上方写它的标题。
"""

from __future__ import annotations

import base64
import html
import json
import re
import struct
import sys
from pathlib import Path

# 使用脚本自身的目录，调用方的当前工作目录不影响 check 的定位。
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check

CONTENT_W = 1040  # 正文宽度（px），并排图按这个宽度算各列比例
COL_GAP, IMG_GAP, TITLE_H, CAPTION_H = 16, 10, 30, 26
MAIN_MIN = 60  # 重点列（"main": true）至少占的宽度百分比
MAX_SHORT_TITLE = 10
FILENAME_UNSAFE = re.compile(r'[\\/:*?"<>|\s]+')


def report_stem(report: dict) -> str:
    """生成报告文件名前缀：【验证报告】<短标题>（短标题不超过 10 字）。"""
    short = str(report.get("short_title") or "").strip()
    if not short:
        title = str(report.get("title") or "").strip()
        short = re.sub(r"^(?:【)?验证报告(?:】)?[：:\s\-—]*", "", title)
        short = re.sub(r"验证报告$", "", short).strip()[:MAX_SHORT_TITLE]
    short = FILENAME_UNSAFE.sub("", short)[:MAX_SHORT_TITLE]
    return f"【验证报告】{short}" if short else "【验证报告】"

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f6f7f9;color:#23262f;font:15px/1.7 'Noto Sans CJK SC','PingFang SC','Microsoft YaHei',sans-serif}
nav{position:fixed;left:0;top:0;bottom:0;width:230px;overflow-y:auto;background:#fff;border-right:1px solid #e5e7eb;
  padding:22px 14px;font-size:14px}
nav .nt{font-weight:600;margin:0 0 10px 6px;color:#111827}
nav a{display:block;color:#374151;text-decoration:none;padding:3px 6px;border-radius:5px;line-height:1.5}
nav a:hover{background:#eff6ff;color:#1d4ed8}nav a.sub{padding-left:18px;font-size:13.5px;color:#4b5563}
main{margin-left:230px;padding:30px 36px 80px;max-width:1140px}
h1{font-size:25px;margin:0 0 4px}.meta{color:#6b7280;font-size:13.5px;margin-bottom:20px}
h2{font-size:19px;margin:34px 0 12px;padding-left:10px;border-left:4px solid #2563eb;scroll-margin-top:16px}
.card{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:14px 20px;margin:12px 0}
ul{margin:2px 0;padding-left:22px}
table.t{border-collapse:collapse;width:100%;font-size:14px;background:#fff}
table.t th,table.t td{border:1px solid #e5e7eb;padding:7px 10px;text-align:left;vertical-align:top}
table.t th{background:#f3f4f6;font-weight:600;white-space:nowrap}
.badge{display:inline-block;border-radius:10px;padding:0 9px;font-size:12.5px;font-weight:600;white-space:nowrap;
  background:#dcfce7;color:#166534}
.step{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:16px 20px 8px;margin:18px 0;scroll-margin-top:16px}
.step h3{margin:0 0 10px;font-size:17px;display:flex;gap:10px;align-items:center}
.step .no{background:#2563eb;color:#fff;border-radius:6px;padding:0 9px;font-size:14px}
.kv{display:grid;grid-template-columns:70px 1fr;gap:3px 12px;font-size:14.5px;margin-bottom:8px}.kv .k{color:#6b7280}
.verified{background:#eff6ff;border-left:3px solid #2563eb;padding:6px 12px;margin:8px 0 14px;font-size:14.5px}
.row{display:flex;gap:16px;align-items:stretch;margin:6px 0 16px}
.col{display:flex;flex-direction:column;gap:10px;justify-content:space-between;min-width:0}
.col .imgs{display:flex;flex-direction:column;gap:10px;flex:1;justify-content:space-between}
.coltitle{font-weight:600;font-size:14px;color:#1f2937;line-height:1.4;min-height:20px}
.rowtitle{font-weight:600;font-size:14.5px;margin:14px 0 6px;color:#111827}
.cap{font-size:13.5px;color:#374151;font-weight:600;margin-bottom:4px}
.fig img{width:100%;display:block;border:1px solid #d1d5db;border-radius:6px}
pre{background:#1e1f24;color:#e6e6e6;border-radius:6px;padding:12px 14px;white-space:pre-wrap;font-size:13px}
"""


def esc(text) -> str:
    return html.escape(str(text))


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def blocks_of(step: dict) -> list[dict]:
    """images（逐张通栏）和 rows（并排）统一成块的列表。"""
    out = [{"image": img} for img in step.get("images", [])]
    out += [{"row": row} for row in step.get("rows", [])]
    return out


def all_images(step: dict) -> list[dict]:
    imgs = list(step.get("images", []))
    for row in step.get("rows", []):
        for col in row["cols"]:
            imgs += col["images"]
    return imgs


def column_widths(shots: Path, cols: list[dict], show_caps: bool) -> list[float]:
    """各列宽度（占正文宽度的百分比），使各列总高度相同：底边对齐。"""
    per_width, fixed = [], []
    for col in cols:
        ratio = sum(h / w for w, h in (png_size(shots / img["file"]) for img in col["images"]))
        extra = (TITLE_H if col.get("title") else 0) + IMG_GAP * (len(col["images"]) - 1)
        if show_caps and not (col.get("title") and len(col["images"]) == 1):
            extra += CAPTION_H * sum(1 for img in col["images"] if img.get("caption"))
        extra += 2 * len(col["images"])  # image borders
        per_width.append(ratio)
        fixed.append(extra)
    usable = CONTENT_W - COL_GAP * (len(cols) - 1)
    height = (usable + sum(g / s for g, s in zip(fixed, per_width))) / sum(1 / s for s in per_width)
    shares = [(height - g) / s / usable * 100 for g, s in zip(fixed, per_width)]
    # the column the step is about ("main": true) gets at least MAIN_MIN of the width; the other columns
    # then come out shorter, and CSS spreads their images over the full height so top and bottom still line up
    main = [i for i, col in enumerate(cols) if col.get("main")]
    if main and sum(shares[i] for i in main) < MAIN_MIN:
        rest = sum(shares[i] for i in range(len(cols)) if i not in main)
        for i in range(len(cols)):
            shares[i] = MAIN_MIN / len(main) if i in main else shares[i] / rest * (100 - MAIN_MIN)
    return shares


def figure_html(shots: Path, img: dict, show_cap: bool, *, single: bool = False) -> str:
    img_path = shots / img["file"]
    data = base64.b64encode(img_path.read_bytes()).decode()
    cap = f"<div class='cap'>{esc(img['caption'])}</div>" if show_cap and img.get("caption") else ""
    style = ""
    if single:
        w, _ = png_size(img_path)
        if w < CONTENT_W:
            style = f" style='max-width:{w}px'"
    return f"<div class='fig'>{cap}<img src='data:image/png;base64,{data}' alt='{esc(img.get('caption', ''))}'{style}></div>"


def step_text(s: dict) -> list[tuple[str, str]]:
    rows = [("操作", s["action"])]
    if s.get("outcome"):
        rows.append(("结果", s["outcome"]))
    else:
        rows += [("预期", s["expect"]), ("实际", s["actual"])]
    return rows


def build_html(root: Path, report: dict) -> Path:
    shots = root / "shots"
    steps = report["steps"]
    nav = ["<nav><div class='nt'>目录</div>", "<a href='#bg'>一、需求背景</a>", "<a href='#scope'>二、验证内容</a>",
           "<a href='#sum'>三、结果汇总</a>"]
    if report.get("environment"):
        nav.append("<a href='#env'>四、环境和账号</a>")
    nav.append("<a href='#steps'>五、验证步骤</a>")
    nav += [f"<a class='sub' href='#s{esc(s['id'])}'>{esc(s['id'])}. {esc(s['title'])}</a>" for s in steps]
    nav.append("</nav>")

    out = [f"<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><title>{esc(report['title'])}</title>"
           f"<style>{CSS}</style></head><body>", *nav, "<main>",
           f"<h1>{esc(report['title'])}</h1><div class='meta'>{esc(' · '.join(report.get('meta', [])))}</div>",
           "<h2 id='bg'>一、需求背景</h2><div class='card'><ul>"
           + "".join(f"<li>{esc(b)}</li>" for b in report["background"]) + "</ul></div>",
           "<h2 id='scope'>二、验证内容</h2><table class='t'><tr><th>验证点</th><th>怎么验证</th><th>步骤</th></tr>"
           + "".join(f"<tr><td>{esc(x['point'])}</td><td>{esc(x['how'])}</td><td>{esc(x['steps'])}</td></tr>"
                     for x in report["scope"]) + "</table>",
           "<h2 id='sum'>三、结果汇总</h2><table class='t'><tr><th>步骤</th><th>内容</th><th>结果</th></tr>"
           + "".join(f"<tr><td>{esc(s['id'])}</td><td><a href='#s{esc(s['id'])}'>{esc(s['title'])}</a></td>"
                     f"<td><span class='badge'>{esc(s.get('result', '通过'))}</span></td></tr>" for s in steps)
           + "</table>"]
    if report.get("conclusion"):
        out.append(f"<div class='card'><b>结论：</b>{esc(report['conclusion'])}</div>")
    if report.get("environment"):
        out.append("<h2 id='env'>四、环境和账号</h2>")
        for block in report["environment"]:
            if block.get("title"):
                out.append(f"<p><b>{esc(block['title'])}</b></p>")
            out.append("<table class='t'><tr>" + "".join(f"<th>{esc(h)}</th>" for h in block["header"]) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in block["rows"])
                       + "</table>")
    out.append("<h2 id='steps'>五、验证步骤</h2>")
    for s in steps:
        show_caps = len(all_images(s)) > 1
        out.append(f"<div class='step' id='s{esc(s['id'])}'><h3><span class='no'>{esc(s['id'])}</span>"
                   f"{esc(s['title'])}<span class='badge'>{esc(s.get('result', '通过'))}</span></h3><div class='kv'>"
                   + "".join(f"<div class='k'>{k}</div><div>{esc(v)}</div>" for k, v in step_text(s))
                   + f"</div><div class='verified'><b>验证了：</b>{esc(s['verified'])}</div>")
        for block in blocks_of(s):
            if "image" in block:
                out.append(figure_html(shots, block["image"], show_caps, single=True))
                continue
            row = block["row"]
            if row.get("title"):
                out.append(f"<div class='rowtitle'>{esc(row['title'])}</div>")
            single_col = len(row["cols"]) == 1
            widths = column_widths(shots, row["cols"], show_caps)
            out.append("<div class='row'>")
            for col, w in zip(row["cols"], widths):
                title = f"<div class='coltitle'>{esc(col['title'])}</div>" if col.get("title") else ""
                caps = show_caps and not (col.get("title") and len(col["images"]) == 1)
                out.append(f"<div class='col' style='width:{w:.2f}%'>{title}<div class='imgs'>"
                           + "".join(figure_html(shots, img, caps, single=single_col) for img in col["images"])
                           + "</div></div>")
            out.append("</div>")
        out.append("</div>")
    out.append("</main></body></html>")
    target = root / f"{report_stem(report)}.html"
    target.write_text("\n".join(out), encoding="utf-8")
    return target


def build_md(root: Path, report: dict, image_base: str, image_map: dict | None = None) -> Path:
    shots = root / "shots"
    image_map = image_map or {}
    src = lambda f: image_map.get(f) or f"{image_base.rstrip('/')}/{f}"  # noqa: E731
    lines = [f"# {report['title']}", "", " · ".join(report.get("meta", [])), "", "## 需求背景", ""]
    lines += [f"- {b}" for b in report["background"]]
    lines += ["", "## 验证内容", "", "| 验证点 | 怎么验证 | 步骤 |", "|---|---|---|"]
    lines += [f"| {x['point']} | {x['how']} | {x['steps']} |" for x in report["scope"]]
    lines += ["", "## 结果汇总", "", "| 步骤 | 内容 | 结果 |", "|---|---|---|"]
    lines += [f"| {s['id']} | {s['title']} | {s.get('result', '通过')} |" for s in report["steps"]]
    if report.get("conclusion"):
        lines += ["", f"**结论：**{report['conclusion']}"]
    for block in report.get("environment", []):
        lines += ["", f"**{block['title']}**" if block.get("title") else "", "",
                  "| " + " | ".join(block["header"]) + " |", "|" + "---|" * len(block["header"])]
        lines += ["| " + " | ".join(map(str, r)) + " |" for r in block["rows"]]
    lines += ["", "## 验证步骤"]
    for s in report["steps"]:
        show_caps = len(all_images(s)) > 1
        lines += ["", f"### {s['id']}. {s['title']}", ""]
        lines += [f"- **{k}**：{v}" for k, v in step_text(s)]
        lines += [f"- **验证了**：{s['verified']}", ""]
        for block in blocks_of(s):
            if "image" in block:
                img = block["image"]
                if show_caps and img.get("caption"):
                    lines.append(f"**{img['caption']}**")
                    lines.append("")
                lines += [f"<img src=\"{src(img['file'])}\" width=\"100%\">", ""]
                continue
            row = block["row"]
            if row.get("title"):
                lines += [f"**{row['title']}**", ""]
            widths = column_widths(shots, row["cols"], show_caps)
            cells = []
            for col, w in zip(row["cols"], widths):
                parts = [f"<b>{esc(col['title'])}</b><br>"] if col.get("title") else []
                caps = show_caps and not (col.get("title") and len(col["images"]) == 1)
                for img in col["images"]:
                    if caps and img.get("caption"):
                        parts.append(f"{esc(img['caption'])}<br>")
                    parts.append(f"<img src=\"{src(img['file'])}\" width=\"100%\"><br>")
                cells.append(f"<td width=\"{w:.0f}%\" valign=\"top\">{''.join(parts)}</td>")
            lines += ["<table><tr>" + "".join(cells) + "</tr></table>", ""]
    target = root / f"{report_stem(report)}.md"
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def main(argv: list[str]) -> None:
    root = Path(argv[1] if len(argv) > 1 and not argv[1].startswith("--") else ".")
    problems = check.check(root)
    if problems:
        for problem in problems:
            print("✗", problem)
        sys.exit(1)
    image_base = argv[argv.index("--image-base") + 1] if "--image-base" in argv else "shots"
    image_map = {}
    if "--image-map" in argv:
        image_map = json.loads(Path(argv[argv.index("--image-map") + 1]).read_text(encoding="utf-8"))
    report = json.loads((root / "report.json").read_text(encoding="utf-8"))
    print(build_html(root, report))
    print(build_md(root, report, image_base, image_map))


if __name__ == "__main__":
    main(sys.argv)
