"""flow-arch 画图基础代码：区域、框、连线、标签、编号，以及说明页和导出。

图是一个 SVG：底层和顶层各一个 foreignObject 放 HTML（区域在底层，框、标签、编号在顶层），
中间一层是 SVG 连线。坐标单位是像素，原点在左上角，和 SVG 的 viewBox 一致。

用法见 ~/.claude/skills/flow-arch/SKILL.md 和 layouts/ 下的示例。
"""
import html as _html
from pathlib import Path

# 配色和 diagram-design 的默认配色一致：底色 #f5f5f5、文字 #2d3142、重点色 #bf4520、辅助色 #2e5aa8
CSS = """
    svg.dkf { min-width: 900px; width: 100%; height: auto; background: #f5f5f5; border: 1px solid #d8d8dc; border-radius: 8px; }
    .dkc { position: relative; font-family: 'Geist','Noto Sans SC','PingFang SC','Microsoft YaHei',system-ui,sans-serif; color: #2d3142; }
    .dkc .bx, .dkc .tx, .dkc .zn, .dkc .al, .dkc .nb, .dkc .zoom { position: absolute; }
    .dkc .bx { box-sizing: border-box; overflow: hidden; border: 1.5px solid #2d3142; border-radius: 8px; background: #fff; padding: 6px 12px; font-size: 15px; line-height: 1.4; }
    .dkc .bx .h { font-weight: 600; font-size: 17px; }
    .dkc .bx .s { color: #4f5d75; font-size: 14px; }
    .dkc .bx.c { display: flex; flex-direction: column; justify-content: center; text-align: center; }
    .dkc .bx.store { background: #eeeef0; border-color: #4f5d75; }
    .dkc .bx.ext { border-style: dashed; border-color: rgba(45,49,66,.45); background: #f9f9fa; }
    .dkc .bx.new { border-color: #bf4520; background: #fbefea; }
    .dkc .bx.good { border-color: #2f7d4f; background: #eef5f0; }
    .dkc .bx.off { background: #e8e8eb; border-style: dashed; border-color: rgba(45,49,66,.35); color: #5a6580; }
    .dkc .bx.ifc { border-color: #2e5aa8; background: #edf3ff; color: #2e5aa8; }
    .dkc .bx.ifc .h { font-size: 15px; }
    .dkc .bx.ifc .s { color: #2e5aa8; font-size: 12.5px; }
    .dkc .bx.legend { background: #fafafa; }
    .dkc .bx.dim { opacity: .45; }
    .dkc .bx.hl { border-color: #bf4520; box-shadow: 0 0 0 4px rgba(191,69,32,.16); }
    .dkc .tx { font-size: 14px; line-height: 1.45; color: #4f5d75; }
    .dkc .tx.hd { font-size: 15px; font-weight: 600; color: #2d3142; }
    .dkc .zn { border: 1.5px dashed rgba(45,49,66,.3); border-radius: 10px; }
    .dkc .zn.solid { border-style: solid; border-color: rgba(45,49,66,.5); background: rgba(255,255,255,.5); }
    .dkc .zn.acc { border-style: solid; border-color: rgba(191,69,32,.6); background: rgba(191,69,32,.03); }
    .dkc .znl { position: absolute; left: 14px; top: -11px; background: #f5f5f5; padding: 0 8px; font-size: 14px; font-weight: 600; color: #4f5d75; white-space: nowrap; }
    .dkc .zn.acc .znl { color: #bf4520; }
    .dkc .zoom { border: 1.5px dashed rgba(191,69,32,.55); border-radius: 10px; background: #fffaf7; }
    .dkc .zoom .znl { color: #bf4520; background: #fffaf7; }
    .dkc .al { font-size: 13px; color: #4f5d75; background: #f5f5f5; padding: 0 5px; transform: translate(-50%,-50%); white-space: nowrap; }
    .dkc .al.on { color: #bf4520; font-weight: 600; }
    .dkc .al.bl { color: #2e5aa8; font-weight: 600; }
    .dkc .al.w { background: #fff; }
    .dkc .chip { display: inline-block; border: 1.2px solid #4f5d75; border-radius: 14px; padding: 0 10px; margin: 2px 3px 2px 0; font-size: 13.5px; background: #fff; }
    .dkc .chip.sm { font-size: 12px; padding: 0 7px; }
    .dkc .chip.on { border-color: #bf4520; color: #bf4520; background: #fff6f2; font-weight: 600; }
    .dkc .chip.g { border-color: #2f7d4f; color: #2f7d4f; }
    .dkc .chip.x { border-color: rgba(45,49,66,.3); color: #5a6580; }
    .dkc .pt { display: inline-block; font-size: 12px; font-weight: 600; color: #fff; background: #2e5aa8; border-radius: 4px; padding: 1px 7px; margin: 1px 3px 1px 0; white-space: nowrap; }
    .dkc .ty { display: inline-block; font-size: 11.5px; color: #5a6580; border: 1px solid rgba(45,49,66,.3); border-radius: 3px; padding: 0 5px; margin-right: 6px; vertical-align: 1px; background: #fff; }
    .dkc .mono { font-family: 'Geist Mono',ui-monospace,Menlo,monospace; font-size: .92em; }
    .dkc .ok { color: #2f7d4f; font-weight: 600; } .dkc .no { color: #bf4520; font-weight: 600; }
    .dkc .ln { border-top: 1px solid rgba(45,49,66,.14); margin-top: 6px; padding-top: 6px; }
    .dkc .rows { font-size: 13.5px; line-height: 1.7; color: #2d3142; }
    .dkc .rows .g { color: #5a6580; }
    .dkc .rows b { font-weight: 600; }
    .dkc .kv { display: grid; grid-template-columns: auto 1fr; column-gap: 10px; font-size: 13.5px; line-height: 1.75; }
    .dkc .kv .k { color: #5a6580; white-space: nowrap; }
    .dkc .nb { width: 26px; height: 26px; border-radius: 50%; background: #2d3142; color: #fff; font: 600 13px/26px 'Geist Mono',ui-monospace,monospace; text-align: center; }
    .dkc .nb.on { background: #bf4520; }
    .dkc .nb.lt { background: #2e5aa8; }
    .dkc .fade { opacity: .26; }
    .dkf .wr polyline { fill: none; stroke: #2d3142; stroke-width: 1.6; }
    .dkf .wr polygon { fill: #2d3142; }
    .dkf .wr.ds polyline { stroke-dasharray: 5 4; }
    .dkf .wr.on polyline { stroke: #bf4520; stroke-width: 2.2; }
    .dkf .wr.on polygon { fill: #bf4520; }
    .dkf .wr.bl polyline { stroke: #2e5aa8; }
    .dkf .wr.bl polygon { fill: #2e5aa8; }
    .dkf .wr.mu polyline { stroke: #8a92a3; }
    .dkf .wr.mu polygon { fill: #8a92a3; }
    .dkf .wr.fade { opacity: .2; }
"""

PAGE_CSS = """
  body { margin: 0; background: #fff; color: #2d3142; font: 15px/1.75 'Noto Sans SC','PingFang SC','Microsoft YaHei',system-ui,sans-serif; }
  main { max-width: 1480px; margin: 0 auto; padding: 28px 24px 60px; }
  h1 { font-size: 24px; margin: 0 0 6px; }
  h2 { font-size: 19px; margin: 34px 0 10px; border-bottom: 1px solid #d8d8dc; padding-bottom: 4px; }
  .lead { color: #4f5d75; margin: 0 0 18px; }
  table { border-collapse: collapse; width: 100%; font-size: 14px; margin: 8px 0; }
  th, td { border: 1px solid #d8d8dc; padding: 6px 10px; text-align: left; vertical-align: top; }
  th { background: #f3f3f5; font-weight: 600; white-space: nowrap; }
  code { font-family: 'Geist Mono',ui-monospace,Menlo,monospace; font-size: .9em; background: #f3f3f5; padding: 0 4px; border-radius: 3px; }
  .n { display: inline-block; min-width: 22px; height: 22px; border-radius: 11px; background: #2d3142; color: #fff; font: 600 12px/22px ui-monospace,monospace; text-align: center; }
  .n.on { background: #bf4520; } .n.lt { background: #2e5aa8; }
  figure { margin: 0 0 8px; }
  figcaption { color: #4f5d75; font-size: 14px; margin-top: 6px; }
"""


def H(title, sub=""):
    """框里的标题和说明。"""
    return f'<div class="h">{title}</div>' + (f'<div class="s">{sub}</div>' if sub else "")


def SM(title, sub=""):
    """小框用的标题和说明（标题 15px）。"""
    return f'<div class="h" style="font-size:15px">{title}</div>' + (f'<div class="s">{sub}</div>' if sub else "")


def _num_cls(cls):
    if cls is True:
        return "on"
    return cls or ""


class Fig:
    """一张图。

    focus 不为空时画「突出版」：key 在 focus 里的框、文字、连线保持原色，其余变浅；
    没给 key 的元素（区域、图例等）不受影响。hl 里的框额外加一圈重点色。
    """

    def __init__(self, w, h, focus=(), hl=()):
        self.w, self.h = w, h
        self.back, self.front, self.wires = [], [], []
        self.focus, self.hl = set(focus), set(hl)

    def _c(self, key, cls=""):
        out = cls
        if key is not None:
            if self.focus and key not in self.focus:
                out += " fade"
            if key in self.hl:
                out += " hl"
        return out.strip()

    @staticmethod
    def _pos(x, y, w=None, h=None, extra=""):
        s = f"left:{x}px;top:{y}px;"
        if w is not None:
            s += f"width:{w}px;"
        if h is not None:
            s += f"height:{h}px;"
        return s + extra

    def zone(self, x, y, w, h, label, cls="", key=None):
        """区域：给组件分组的虚线框（cls: solid 实线、acc 重点色）。"""
        self.back.append(f'<div class="zn {self._c(key, cls)}" style="{self._pos(x, y, w, h)}">'
                         f'<span class="znl">{label}</span></div>')

    def box(self, x, y, w, h, html, cls="", style="", key=None):
        """组件框（cls: new 改动、store 存储、ext 外部、good 结果好、off 停用、ifc 接口、c 居中、legend 图例）。"""
        self.front.append(f'<div class="bx {self._c(key, cls)}" style="{self._pos(x, y, w, h, style)}">{html}</div>')

    def text(self, x, y, html, w=None, cls="", style="", key=None):
        """框外的说明文字（cls: hd 列标题）。"""
        self.front.append(f'<div class="tx {self._c(key, cls)}" style="{self._pos(x, y, w, None, style)}">{html}</div>')

    def label(self, x, y, text, cls="", key=None):
        """连线标签，(x, y) 是标签中心（cls: on 主线、bl 后台、w 白底）。"""
        self.front.append(f'<div class="al {self._c(key, cls)}" style="left:{x}px;top:{y}px">{text}</div>')

    def num(self, x, y, n, cls="", key=None):
        """编号圆圈，(x, y) 是左上角，直径 26（cls: on 主线、lt 后台；也接受 True 表示 on）。"""
        c = self._c(key, _num_cls(cls))
        self.front.append(f'<div class="nb {c}" style="left:{x}px;top:{y}px">{n}</div>')

    def wire(self, pts, cls="", arrow=True, label=None, step=None, key=None):
        """折线连线，只支持水平、竖直线段的箭头方向。

        label=(x, y, 文字[, 样式])，step=(编号, x, y[, 样式])：和连线一起变浅。
        """
        cls = self._c(key, cls)
        p = " ".join(f"{x},{y}" for x, y in pts)
        head = ""
        if arrow:
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            if x1 == x2:
                d = 1 if y2 > y1 else -1
                tri = [(x2, y2), (x2 - 5, y2 - 9 * d), (x2 + 5, y2 - 9 * d)]
            else:
                d = 1 if x2 > x1 else -1
                tri = [(x2, y2), (x2 - 9 * d, y2 - 5), (x2 - 9 * d, y2 + 5)]
            head = '<polygon points="' + " ".join(f"{a},{b}" for a, b in tri) + '"/>'
        self.wires.append(f'<g class="wr {cls}"><polyline points="{p}"/>{head}</g>')
        if label:
            self.label(label[0], label[1], label[2], label[3] if len(label) > 3 else "", key=key)
        if step:
            self.num(step[1], step[2], step[0], step[3] if len(step) > 3 else "", key=key)

    def zoom(self, x, y, w, h, label, frm=None):
        """放大区：画在图的下方，展开某个组件内部的数据；frm 是被放大组件底边上的一点，画虚线连过去。"""
        if frm:
            self.wire([frm, (frm[0], y)], "ds on", arrow=False)
        self.back.append(f'<div class="zoom" style="{self._pos(x, y, w, h)}"><span class="znl">{label}</span></div>')

    def legend(self, x, y, w, h, html):
        """图例框。"""
        self.box(x, y, w, h, SM("图例") + f'<div class="s">{html}</div>', "legend")

    def svg(self, label):
        fo = ('<foreignObject x="0" y="0" width="{w}" height="{h}"><div xmlns="http://www.w3.org/1999/xhtml" '
              'class="dkc" style="width:{w}px;height:{h}px">{body}</div></foreignObject>')
        return (f'<svg class="dkf" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{_html.escape(label)}">'
                + fo.format(w=self.w, h=self.h, body="".join(self.back))
                + "".join(self.wires)
                + fo.format(w=self.w, h=self.h, body="".join(self.front))
                + "</svg>")


# ---------- 说明页 ----------

def n(x, cls=""):
    """说明文字里的编号圆圈，和图上的编号对应（cls: on、lt）。"""
    return f'<span class="n {_num_cls(cls)}">{x}</span>'


def table(head, rows):
    """生成 HTML 表格；单元格内容按 HTML 原样写入。"""
    th = "".join(f"<th>{h}</th>" for h in head)
    trs = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>\n" for r in rows)
    return f"<table>\n<tr>{th}</tr>\n{trs}</table>"


def figure(svg, caption="", fid="fig"):
    cap = f"<figcaption>{caption}</figcaption>" if caption else ""
    return f'<figure id="{fid}">{svg}{cap}</figure>'


def page(title, body, lead="", extra_css=""):
    """整页 HTML：body 里按顺序放 figure(...)、<h2>、table(...) 等。"""
    lead_html = f'<p class="lead">{lead}</p>' if lead else ""
    return (f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">\n<title>{_html.escape(title)}</title>\n'
            f'<style>{PAGE_CSS}{CSS}{extra_css}</style></head><body><main>\n<h1>{title}</h1>\n{lead_html}\n'
            f'{body}\n</main></body></html>')


def save(html, out, png=True, full=True, scale=2):
    """写 HTML；png=True 时把每张图各截一张 <名字>.png（多张图时 <名字>-2.png……），
    full=True 时再截整页 <名字>-page.png。返回生成的文件列表。"""
    out = Path(out).resolve()
    out.write_text(html, encoding="utf-8")
    files = [out]
    if not (png or full):
        return files
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1500, "height": 1000}, device_scale_factor=scale)
        pg.goto(out.as_uri())
        pg.wait_for_timeout(300)
        if png:
            for i, el in enumerate(pg.query_selector_all("svg.dkf")):
                p = out.with_name(out.stem + ("" if i == 0 else f"-{i + 1}") + ".png")
                el.screenshot(path=str(p))
                files.append(p)
        if full:
            p = out.with_name(out.stem + "-page.png")
            pg.screenshot(path=str(p), full_page=True)
            files.append(p)
        b.close()
    return files
