"""版式 4：对照表式的图。上方一行画数据怎么流过去，下方逐行对照「原来的概念 → 经哪个接口 → 新系统里的表示」。

适合：迁移、对接、换算时说明「旧系统里的每样东西在新系统里变成什么」。比表格多两样东西：
上方的数据流交代对照发生在哪一段，中间的接口标签说明每一行经哪条路过去。

运行：python3 mapping.py [输出目录]
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.claude/skills/flow-arch/scripts"))
from figlib import Fig, H, figure, page, save  # noqa: E402

IFC = {"②": "② 资源", "③": "③ 身份", "④": "④ 授权"}

# (原概念, 说明, 经哪些接口, 新系统里的表示, 说明, 是否突出)
ROWS = [
    ("用户", "", "③", "外部用户", "和账号服务里的用户邮箱一致时自动关联", False),
    ("团队成员角色", "管理员 · 编辑 · 访客", "③ ④", "每个角色一个组，团队上授同名角色",
     "名称和效果都和原系统一样", True),
    ("资源和创建者", "", "② ④", "团队 → 资源的层级；资源上的创建者授权", "", False),
    ("共享区成员", "团队 + 它在共享区的角色", "③", "分级组：只读及以上 · 编辑及以上",
     "按角色把成员团队的组加进去，几级就加到几级", True),
    ("资源共享", "只读 · 编辑 · 管理员", "④", "分级组在资源上的授权", "和共享时选的权限同名", True),
]


def build():
    top, rh = 175, 92
    f = Fig(1240, top + len(ROWS) * rh + 20)
    f.box(20, 28, 250, 72, H("原系统数据库", "成员、共享、密钥"), "store")
    f.box(320, 28, 210, 72, H("同步程序", "每 30 秒读一次"), "new")
    f.box(600, 28, 300, 72, H("权限服务", "".join(f'<span class="pt">{v}</span>' for v in IFC.values())), "new")
    f.box(970, 28, 250, 72, H("关系库", "存授权关系"), "store")
    f.wire([(270, 64), (320, 64)], label=(295, 48, "读取"))
    f.wire([(530, 64), (600, 64)], "on", label=(565, 48, "整批写入", "on"))
    f.wire([(900, 64), (970, 64)], label=(935, 48, "写入"))
    f.text(20, 128, "原系统里的设置", cls="hd")
    f.text(468, 128, "经哪类接口", cls="hd")
    f.text(640, 128, "新系统里的表示", cls="hd")
    for i, (a, a2, ifc, b, b2, hot) in enumerate(ROWS):
        y = top + i * rh
        f.box(20, y, 400, rh - 14, H(a, a2), "" if a2 else "c")
        f.box(640, y, 580, rh - 14, H(b, b2), "new" if hot else ("" if b2 else "c"))
        f.wire([(420, y + 39), (640, y + 39)])
        f.text(470, y + 27, " ".join(f'<span class="pt">{IFC[p]}</span>' for p in ifc.split()))
    body = figure(f.svg("原系统的设置怎样对应到新系统"), "图 4　原系统的设置怎样对应到新系统（橙色是需要换算的几项）")
    return page("对照表式的图", body)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "mapping.html"
    for p in save(build(), out):
        print(p)
