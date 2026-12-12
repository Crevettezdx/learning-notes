"""在页面截图上框出要看的地方：红框 + 一句短说明，画在页面上再截图（中文字体由浏览器负责）。

用法（Playwright 同步接口）：

    from annotate import Marker
    m = Marker(page)
    m.text("用户名或密码不对", "错误密码被拒绝")          # 按文字找，主页面和所有 iframe 都找
    m.texts(["示例库甲", "示例库乙"], "能看到的两个库")  # 几段文字合成一个框
    m.locator(page.get_by_role("button", name="上传"), "从这里上传")
    m.locators([row.locator("td").nth(0), row.locator("td").nth(1)], "测试用户是访客")  # 几个元素合成一个框
    m.box(100, 200, 300, 40, "手工指定的区域")             # 页面坐标
    marks = m.shot("shots/08-upload.png")                 # 默认拍完整视口并清掉标注，保留界面上下文
    m.shot("shots/07-cli.png", around=32)                 # 仅用于终端页裁空白，或裁剪后仍可辨认所属界面的区域

marks 记录各个框的说明，保存在 shots/marks.json。report.js 检查记录，实际图像需另行确认。
框上只写简短说明，报告不在图下重复这些说明，编号没有对照对象，还容易被看成字母 l。
找不到要框的东西时抛 LookupError：框不到说明截图没拍到要证明的内容，应该先查原因，不要跳过。
"""

from __future__ import annotations

import json
from pathlib import Path

_FIND_TEXT = """([needle, nth]) => {
  const hits = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walker.nextNode())) {
    let from = 0, at;
    while ((at = node.data.indexOf(needle, from)) !== -1) {
      const range = document.createRange();
      range.setStart(node, at); range.setEnd(node, at + needle.length);
      const r = range.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) hits.push({rect: () => range.getBoundingClientRect(), el: node.parentElement});
      from = at + needle.length;
    }
  }
  if (!hits.length) {
    // the text may be split over several elements: take the smallest visible element that contains it
    let best = null, area = Infinity;
    for (const el of document.body.querySelectorAll('*')) {
      if (!(el.innerText || '').includes(needle)) continue;
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0 && r.width * r.height < area) { best = el; area = r.width * r.height; }
    }
    if (best) hits.push({rect: () => best.getBoundingClientRect(), el: best});
  }
  const hit = hits[nth];
  if (!hit) return null;
  hit.el.scrollIntoView({block: 'nearest', inline: 'nearest'});
  const r = hit.rect();
  return {x: r.x, y: r.y, w: r.width, h: r.height};
}"""

_DRAW = """([marks, color]) => {
  const layer = document.createElement('div');
  layer.id = '__verify_marks__';
  layer.style.cssText = 'position:fixed;left:0;top:0;width:100vw;height:100vh;pointer-events:none;z-index:2147483647';
  marks.forEach((m, i) => {
    const pad = 4;
    const b = document.createElement('div');
    b.style.cssText = `position:fixed;left:${m.x - pad}px;top:${m.y - pad}px;width:${m.w + pad * 2}px;` +
      `height:${m.h + pad * 2}px;border:3px solid ${color};border-radius:6px;box-sizing:border-box;` +
      `box-shadow:0 0 0 2px rgba(255,255,255,.85)`;
    const tag = document.createElement('div');
    tag.textContent = m.label;
    tag.style.cssText = `position:fixed;left:0;top:0;background:${color};color:#fff;` +
      `font:600 14px/22px 'Noto Sans CJK SC','PingFang SC','Microsoft YaHei',sans-serif;padding:2px 9px;` +
      `border-radius:4px;white-space:nowrap;box-shadow:0 1px 3px rgba(0,0,0,.3)`;
    layer.appendChild(tag);
    document.body.appendChild(layer);
    // right of the box when it fits (covers nothing the box points at), else above, else below
    const tw = tag.offsetWidth, th = tag.offsetHeight, vw = window.innerWidth;
    let left, top;
    let right = m.x + m.w + pad + 10;
    const terminal = document.querySelector("pre[data-report-terminal]");
    if (terminal) {
      const range = document.createRange();
      range.selectNodeContents(terminal);
      for (const rect of range.getClientRects()) {
        if (rect.bottom > m.y - pad && rect.top < m.y + th)
          right = Math.max(right, rect.right + 14);
      }
    }
    if (right + tw <= vw - 4) { left = right; top = m.y - pad; }
    else if (m.y - pad - th - 4 >= 2) { left = Math.min(Math.max(2, m.x - pad), vw - tw - 4); top = m.y - pad - th - 4; }
    else { left = Math.min(Math.max(2, m.x - pad), vw - tw - 4); top = m.y + m.h + pad + 4; }
    tag.style.left = `${left}px`; tag.style.top = `${top}px`;
    layer.appendChild(b);
  });
  if (!layer.isConnected) document.body.appendChild(layer);
}"""

_EXTENT = """() => {
  const rs = [...document.getElementById('__verify_marks__').children].map(e => e.getBoundingClientRect());
  return {x0: Math.min(...rs.map(r => r.left)), y0: Math.min(...rs.map(r => r.top)),
          x1: Math.max(...rs.map(r => r.right)), y1: Math.max(...rs.map(r => r.bottom))};
}"""

_CLEAR = "() => { const l = document.getElementById('__verify_marks__'); if (l) l.remove(); }"


class Marker:
    def __init__(self, page, color: str = "#e5484d") -> None:
        self.page, self.color = page, color
        self._marks: list[dict] = []

    def _frames(self, frame):
        return [frame] if frame is not None else [self.page.main_frame, *[f for f in self.page.frames
                                                                       if f != self.page.main_frame]]

    def _offset(self, frame) -> tuple[float, float]:
        if frame == self.page.main_frame:
            return 0.0, 0.0
        box = frame.frame_element().bounding_box()
        return (box["x"], box["y"]) if box else (0.0, 0.0)

    def _find(self, needle: str, nth: int, frame) -> dict:
        if not needle:
            raise ValueError("empty search text")
        for fr in self._frames(frame):
            try:
                r = fr.evaluate(_FIND_TEXT, [needle, nth])
            except Exception:  # a frame that went away or refuses scripts
                continue
            if r:
                dx, dy = self._offset(fr)
                return {"x": r["x"] + dx, "y": r["y"] + dy, "w": r["w"], "h": r["h"]}
        raise LookupError(f"text not on the page: {needle!r}")

    def text(self, needle: str, label: str, *, nth: int = 0, frame=None) -> "Marker":
        self._marks.append({**self._find(needle, nth, frame), "label": label})
        return self

    def texts(self, needles: list[str], label: str, *, frame=None) -> "Marker":
        rects = [self._find(n, 0, frame) for n in needles]
        x0, y0 = min(r["x"] for r in rects), min(r["y"] for r in rects)
        x1, y1 = max(r["x"] + r["w"] for r in rects), max(r["y"] + r["h"] for r in rects)
        self._marks.append({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0, "label": label})
        return self

    def locator(self, loc, label: str) -> "Marker":
        loc.scroll_into_view_if_needed()
        b = loc.bounding_box()
        if not b:
            raise LookupError(f"locator not visible: {loc}")
        self._marks.append({"x": b["x"], "y": b["y"], "w": b["width"], "h": b["height"], "label": label})
        return self

    def locators(self, locs: list, label: str) -> "Marker":
        """Several elements (e.g. a table row's name and role cells) in one box."""
        rects = []
        for loc in locs:
            loc.scroll_into_view_if_needed()
            b = loc.bounding_box()
            if not b:
                raise LookupError(f"locator not visible: {loc}")
            rects.append(b)
        x0, y0 = min(r["x"] for r in rects), min(r["y"] for r in rects)
        x1 = max(r["x"] + r["width"] for r in rects)
        y1 = max(r["y"] + r["height"] for r in rects)
        self._marks.append({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0, "label": label})
        return self

    def box(self, x: float, y: float, w: float, h: float, label: str) -> "Marker":
        self._marks.append({"x": x, "y": y, "w": w, "h": h, "label": label})
        return self

    def shot(
        self,
        path: str | Path,
        *,
        around: int | None = None,
        container=None,
        pad: int = 36,
        **screenshot_args,
    ) -> list[str]:
        """Draw the marks, take the screenshot, remove the marks; returns the numbered captions.

        - ``container`` (CSS selector or Locator): crop to the container plus all drawn marks and
          ``pad`` pixels of margin (clamped to the viewport). Use for centered-card or standalone
          dialog pages so excessive outer whitespace is removed while keeping the full card context.
        - ``around=N``: crop to the marked area plus N pixels on every side (labels included). Use
          mainly for ``terminal_page`` outputs.
        """
        if around is not None and container is not None:
            raise ValueError("use either around or container, not both")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        marks, self._marks = self._marks, []
        self.page.evaluate(_DRAW, [marks, self.color])
        if container is not None:
            loc = self.page.locator(container).first if isinstance(container, str) else container
            b = loc.bounding_box()
            if not b:
                self.page.evaluate(_CLEAR)
                raise LookupError(f"container not visible: {container}")
            x0, y0 = b["x"], b["y"]
            x1, y1 = b["x"] + b["width"], b["y"] + b["height"]
            if marks:
                r = self.page.evaluate(_EXTENT)
                x0, y0 = min(x0, r["x0"]), min(y0, r["y0"])
                x1, y1 = max(x1, r["x1"]), max(y1, r["y1"])
            vw, vh = self.page.viewport_size["width"], self.page.viewport_size["height"]
            x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
            x1, y1 = min(vw, x1 + pad), min(vh, y1 + pad)
            screenshot_args["clip"] = {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}
        elif around is not None and marks:
            # the boxes and their labels as drawn, so a label beside a box is never cut off
            r = self.page.evaluate(_EXTENT)
            vw, vh = self.page.viewport_size["width"], self.page.viewport_size["height"]
            x0, y0 = max(0, r["x0"] - around), max(0, r["y0"] - around)
            x1, y1 = min(vw, r["x1"] + around), min(vh, r["y1"] + around)
            screenshot_args["clip"] = {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}
        try:
            self.page.screenshot(path=str(path), **screenshot_args)
        finally:
            self.page.evaluate(_CLEAR)
        captions = [m["label"] for m in marks]
        index = path.parent / "marks.json"
        saved = json.loads(index.read_text(encoding="utf-8")) if index.exists() else {}
        saved[path.name] = captions
        index.write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")
        return captions


def terminal_page(page, command: str, output: str) -> None:
    """Show a command and its output as a terminal-like page, so command-line evidence gets a screenshot too."""
    import html
    page.set_content(
        "<body style='margin:0;background:#1e1f24;color:#e6e6e6;font:15px/1.6 "
        '\"DejaVu Sans Mono\",\"Noto Sans Mono CJK SC\",\"Noto Sans CJK SC\",'
        '\"PingFang SC\",\"Microsoft YaHei\",monospace\'> '
        "<pre data-report-terminal style='margin:0;padding:22px 26px;white-space:pre-wrap'>"
        f"<span style='color:#7ee787'>$</span> {html.escape(command)}\n{html.escape(output)}</pre></body>")
