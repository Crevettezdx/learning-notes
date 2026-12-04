"""检查 flow-arch 画的图：用浏览器打开 HTML，逐张图找布局问题。

用法：python3 check.py 页面.html

报错（退出码 1）：
  - 框里的文字超出框（框设了 overflow: hidden，超出部分会被裁掉）
  - 连线标签遮住了框或区域名；编号圆圈遮住区域名，或者大半落在框里（放在框角、和框重叠不到一半的不算）
  - 标签之间、编号之间、标签和编号互相重叠
  - 标签或编号遮住箭头（线段太短时标签底色会把整段线连同箭头遮住）
  - 连线从框中间穿过（连线的起点或终点在这个框里的不算，比如从容器框里的子框连出去）
  - 框、标签、编号超出画布
提醒（不影响退出码）：
  - 两条连线交叉
  - 两个框部分重叠（一个完全在另一个里面的不算）
  - 箭头没有指向任何框或区域
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

JS = r"""
() => {
  const out = [];
  document.querySelectorAll('svg.dkf').forEach((svg, fi) => {
    const vb = svg.viewBox.baseVal;
    const sr = svg.getBoundingClientRect();
    const k = sr.width / vb.width;
    const R = el => { const r = el.getBoundingClientRect();
      return {x: (r.left - sr.left) / k, y: (r.top - sr.top) / k, w: r.width / k, h: r.height / k}; };
    const name = el => (el.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 24);
    const boxes = [...svg.querySelectorAll('.bx')].map(el => ({el, r: R(el), t: name(el),
      over: el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1}));
    const labels = [...svg.querySelectorAll('.al')].map(el => ({r: R(el), t: name(el)}));
    const nums = [...svg.querySelectorAll('.nb')].map(el => ({r: R(el), t: name(el)}));
    const zones = [...svg.querySelectorAll('.znl')].map(el => ({r: R(el), t: name(el)}));
    const areas = [...svg.querySelectorAll('.zn, .zoom')].map(el => ({r: R(el)}));
    const wires = [...svg.querySelectorAll('.wr')].map(g => ({
      pts: [...g.querySelector('polyline').points].map(p => [p.x, p.y]),
      arrow: !!g.querySelector('polygon')}));
    out.push({fig: fi + 1, w: vb.width, h: vb.height,
      boxes: boxes.map(b => ({r: b.r, t: b.t, over: b.over})), labels, nums, zones, areas, wires});
  });
  return out;
}
"""


def inter(a, b, pad=0):
    return (a["x"] < b["x"] + b["w"] - pad and b["x"] < a["x"] + a["w"] - pad
            and a["y"] < b["y"] + b["h"] - pad and b["y"] < a["y"] + a["h"] - pad)


def area(a, b):
    w = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    h = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return max(w, 0) * max(h, 0)


def inside(a, b, tol=1):
    return (a["x"] >= b["x"] - tol and a["y"] >= b["y"] - tol
            and a["x"] + a["w"] <= b["x"] + b["w"] + tol and a["y"] + a["h"] <= b["y"] + b["h"] + tol)


def pt_in(p, r, tol=2):
    return r["x"] - tol <= p[0] <= r["x"] + r["w"] + tol and r["y"] - tol <= p[1] <= r["y"] + r["h"] + tol


def seg_hits_box(p, q, r, pad=3):
    """线段是否穿过框的内部（框四边各内缩 pad，贴边走的不算）。"""
    x0, y0, x1, y1 = r["x"] + pad, r["y"] + pad, r["x"] + r["w"] - pad, r["y"] + r["h"] - pad
    if x0 >= x1 or y0 >= y1:
        return False
    # Liang-Barsky 裁剪
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if pp == 0:
            if qq < 0:
                return False
        else:
            t = qq / pp
            if pp < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def seg_cross(a, b, c, d, eps=1.0):
    """两条线段是否在各自内部相交（端点落在另一条线上的汇线不算）。"""
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    d1, d2, d3, d4 = orient(c, d, a), orient(c, d, b), orient(a, b, c), orient(a, b, d)
    if not ((d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0)):
        return None
    if 0 in (d1, d2, d3, d4):
        return None
    t = d1 / (d1 - d2)
    x, y = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
    for e in (a, b, c, d):
        if abs(e[0] - x) <= eps and abs(e[1] - y) <= eps:
            return None
    return round(x), round(y)


def check(fig):
    errs, warns = [], []
    W, H = fig["w"], fig["h"]
    boxes, labels, nums, wires = fig["boxes"], fig["labels"], fig["nums"], fig["wires"]
    zones = fig["zones"]
    for b in boxes:
        if b["over"]:
            errs.append(f"文字超出框：「{b['t']}」")
    for kind, items in (("框", boxes), ("标签", labels), ("编号", nums)):
        for it in items:
            r = it["r"]
            if r["x"] < -1 or r["y"] < -1 or r["x"] + r["w"] > W + 1 or r["y"] + r["h"] > H + 1:
                errs.append(f"{kind}超出画布：「{it['t']}」")
    for lb in labels:
        for b in boxes:
            if inter(lb["r"], b["r"], 1):
                errs.append(f"标签「{lb['t']}」遮住框「{b['t']}」")
        for z in zones:
            if inter(lb["r"], z["r"], 1):
                errs.append(f"标签「{lb['t']}」遮住区域名「{z['t']}」")
    for nb in nums:
        r = nb["r"]
        for b in boxes:
            if area(r, b["r"]) > r["w"] * r["h"] / 2:
                errs.append(f"编号 {nb['t']} 大半落在框「{b['t']}」里面")
        for z in zones:
            if inter(r, z["r"], 1):
                errs.append(f"编号 {nb['t']} 遮住区域名「{z['t']}」")
    for nb in nums:
        for lb in labels:
            if inter(nb["r"], lb["r"], 1):
                errs.append(f"编号 {nb['t']} 遮住标签「{lb['t']}」")
    for i, a in enumerate(labels):
        for c in labels[i + 1:]:
            if inter(a["r"], c["r"], 1):
                errs.append(f"标签「{a['t']}」和「{c['t']}」重叠")
    for i, a in enumerate(nums):
        for c in nums[i + 1:]:
            if inter(a["r"], c["r"], 1):
                errs.append(f"编号 {a['t']} 和 {c['t']} 重叠")
    for wr in wires:
        if not wr["arrow"]:
            continue
        tip = wr["pts"][-1]
        if not any(pt_in(tip, it["r"], 3) for it in boxes + fig["areas"]):
            warns.append(f"指向 {tip} 的箭头没有连到任何框或区域")
        for kind, items in (("标签", labels), ("编号", nums)):
            for it in items:
                if pt_in(tip, it["r"], 0):
                    errs.append(f"{kind}「{it['t']}」遮住了指向 {tip} 的箭头")
    wires = [wr["pts"] for wr in wires]
    for pts in wires:
        ends = (pts[0], pts[-1])
        for b in boxes:
            if any(pt_in(e, b["r"]) for e in ends):
                continue
            if any(seg_hits_box(pts[j], pts[j + 1], b["r"]) for j in range(len(pts) - 1)):
                errs.append(f"连线 {pts[0]}→{pts[-1]} 穿过框「{b['t']}」")
    segs = [(i, pts[j], pts[j + 1]) for i, pts in enumerate(wires) for j in range(len(pts) - 1)]
    for x in range(len(segs)):
        for y in range(x + 1, len(segs)):
            if segs[x][0] == segs[y][0]:
                continue
            hit = seg_cross(segs[x][1], segs[x][2], segs[y][1], segs[y][2])
            if hit:
                warns.append(f"连线交叉于 {hit}")
    for i, a in enumerate(boxes):
        for c in boxes[i + 1:]:
            if inter(a["r"], c["r"], 1) and not inside(a["r"], c["r"]) and not inside(c["r"], a["r"]):
                warns.append(f"框「{a['t']}」和「{c['t']}」部分重叠")
    return errs, warns


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = Path(sys.argv[1]).resolve()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1500, "height": 1000})
        pg.goto(path.as_uri())
        pg.wait_for_timeout(300)
        figs = pg.evaluate(JS)
        b.close()
    if not figs:
        print("页面里没有 svg.dkf 图")
        return 1
    bad = 0
    for f in figs:
        errs, warns = check(f)
        print(f"图 {f['fig']}（{f['w']:.0f}×{f['h']:.0f}）：{len(errs)} 个问题，{len(warns)} 个提醒")
        for e in errs:
            print("  问题：" + e)
        for w in warns:
            print("  提醒：" + w)
        bad += len(errs)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
