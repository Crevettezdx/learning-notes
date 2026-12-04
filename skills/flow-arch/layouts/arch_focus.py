"""版式 2：同一张底图，只突出某几个组件，其余变浅，下方放大一个组件内部的数据。

适合：文档第一章放总图（版式 1），后面各节各讲一部分时，用同一张底图突出这一节涉及的组件和连线，
读者始终知道这部分在整体里的位置。迁移方案第 4 章各节就是这样画的。

做法：
  - Fig(W, 高度, focus={...}, hl={...})：focus 里的 key 保持原色，其余变浅；hl 里的框加一圈重点色。
  - 底图高度加上放大区的高度；f.zoom(...) 画放大区，frm 是被放大组件底边上的一点。
  - 放大区里用普通的 box、text 写数据，常用 .kv（两列：名称、内容）和 .rows（逐行列出）。

运行：python3 arch_focus.py [输出目录]
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.claude/skills/flow-arch/scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from arch_flow import BASE_H, W, draw  # noqa: E402
from figlib import Fig, H, figure, page, save  # noqa: E402

ZOOM_H = 220


def build():
    f = Fig(W, BASE_H + ZOOM_H + 40,
            focus={"adapter", "sync", "db", "authz", "store", "syncdb"}, hl={"sync"})
    draw(f)
    y = BASE_H + 30
    f.zoom(20, y, 1200, ZOOM_H - 10, "放大：同步程序一轮做什么", frm=(680, 584))
    kv = '<div class="kv">{}</div>'.format("".join(
        f'<span class="k">{k}</span><span>{v}</span>' for k, v in [
            ("读哪些表", "成员、角色、共享（一个只读事务里读完）"),
            ("读不到", "密钥表（只读账号没有权限）"),
            ("换算成", "资源、组和成员、授权三份期望状态"),
            ("和上一轮一样", "不写，避免无意义的写入"),
        ]))
    f.box(40, y + 30, 540, 160, H("一轮的输入和换算") + kv, "new")
    f.box(640, y + 30, 560, 160,
          H("写进权限服务", "三份期望状态整批交给权限服务")
          + '<div class="ln rows">权限服务和已有数据比较，只把变化写进关系库<br/>'
            '业务系统里删掉的，权限服务里也删掉<br/>'
            '<span class="g">数量举例：资源 18 项 · 组 77 个 · 授权 55 条</span></div>')
    f.wire([(580, y + 110), (640, y + 110)], "on", label=(610, y + 92, "整批", "on"))
    body = figure(f.svg("同步流程"), "图 2　同步流程：其余组件变浅，下方放大同步程序")
    return page("底图突出与放大", body, lead="和图 1 是同一张底图，只保留同步流程的颜色。")


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "arch_focus.html"
    for p in save(build(), out):
        print(p)
