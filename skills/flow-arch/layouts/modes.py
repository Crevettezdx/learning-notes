"""版式 7：模式和分支。两种画法放在一页里：

  图 A（模式对比）：左边一个输入，分到几行，每行「模式 → 做什么 → 结果」，另画一条出错分支。
       适合配置开关、运行模式、灰度阶段的对比。迁移方案的「网关三种模式」图。
  图 B（分支流程）：从左到右几步，最后分成「通过」「不通过」两个结果，通过用 good（绿色），不通过用 off。
       适合校验、比对、审批这类有结论的流程。迁移方案的「新旧判定并行比对」图。

运行：python3 modes.py [输出目录]
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.claude/skills/flow-arch/scripts"))
from figlib import Fig, H, figure, page, save  # noqa: E402


def fig_modes():
    f = Fig(1240, 420)
    f.text(330, 18, "网关模式", cls="hd")
    f.text(570, 18, "问不问权限服务", cls="hd")
    f.text(880, 18, "返回什么", cls="hd")
    f.box(20, 160, 220, 90, H("同一个请求", "服务密钥 + 有效用户令牌"), "c")
    rows = [("off", "不问", "原结果，不过滤", ""), ("shadow", "问，记日志", "原结果；日志记下本该去掉的资源", ""),
            ("enforce", "问，按结果过滤", "只返回这个人有权的资源", "good")]
    for i, (m, q, r, rc) in enumerate(rows):
        y = 52 + i * 110
        cls = "new" if m == "enforce" else ""
        f.box(320, y, 170, 64, H(m), "c " + cls)
        f.box(570, y, 230, 64, H(q), "c " + cls)
        f.box(880, y, 340, 64, H(r), "c " + rc)
        f.wire([(240, 205), (280, 205), (280, y + 32), (320, y + 32)])
        f.wire([(490, y + 32), (570, y + 32)])
        f.wire([(800, y + 32), (880, y + 32)])
    f.wire([(685, 336), (685, 384), (880, 384)], "on", label=(760, 384, "权限服务不可用", "on"))
    f.box(880, 356, 340, 56, H("返回 HTTP 503，请求失败"), "c new")
    return f.svg("网关三种模式")


def fig_branch():
    f = Fig(1240, 320)
    f.box(20, 115, 210, 90, H("原系统快照", "同步程序每轮读一次"), "c store")
    f.box(310, 30, 290, 90, H("参考实现", "按原系统规则直接计算"), "c")
    f.box(310, 200, 290, 90, H("权限服务", "按换算后的关系判定"), "c new")
    f.box(680, 115, 220, 90, H("逐项比对", "每个用户 × 每个资源"), "c")
    f.box(980, 30, 240, 90, H("差异为 0", "再用真实请求核对，<br/>通过后切到 enforce"), "c good")
    f.box(980, 200, 240, 90, H("有差异", "不开启过滤，先查原因"), "c off")
    f.num(11, 103, 1)
    f.num(301, 18, 2)
    f.num(301, 188, 2)
    f.num(671, 103, 3)
    f.num(971, 18, 4, "on")
    f.wire([(230, 145), (270, 145), (270, 75), (310, 75)])
    f.wire([(230, 175), (270, 175), (270, 245), (310, 245)])
    f.wire([(600, 75), (640, 75), (640, 145), (680, 145)])
    f.wire([(600, 245), (640, 245), (640, 175), (680, 175)])
    f.wire([(900, 145), (940, 145), (940, 75), (980, 75)], "on")
    f.wire([(900, 175), (940, 175), (940, 245), (980, 245)], "ds")
    return f.svg("新旧判定并行比对")


def build():
    body = (figure(fig_modes(), "图 7　网关三种模式", "fig-modes")
            + figure(fig_branch(), "图 8　新旧判定并行比对", "fig-branch"))
    return page("模式和分支", body)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "modes.html"
    for p in save(build(), out):
        print(p)
