"""版式 3：实体结构。区域里放成员和资源，连线表示跨区域的共享，旁边用框写规则。

适合：说明一个系统里「谁在哪、拥有什么、怎么共享给别人」，比如租户和成员、空间和资源、组织和项目。

常用写法：成员用 .chip（「名字 · 角色」），资源用小框加 .ty 类型标签，退出或失效的用 .chip.x，
规则框用 .new 突出，规则里的关键词用 <b>，结论用 .ok / .no。

运行：python3 structure.py [输出目录]
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.claude/skills/flow-arch/scripts"))
from figlib import Fig, H, SM, figure, page, save  # noqa: E402

RES = "padding:5px 8px;font-size:14px"


def res(name):
    return f'<span class="ty">资源</span>{name}'


def build():
    f = Fig(1240, 600)
    f.zone(20, 40, 360, 160, "团队 A")
    f.text(36, 62, '<span class="chip">成员甲 · 管理员</span><span class="chip">成员乙 · 编辑</span>'
           '<span class="chip">成员丙 · 访客</span>', w=330)
    f.box(36, 140, 150, 40, res("a1 甲建"), "", RES)
    f.box(200, 140, 160, 40, res("a2 乙建"), "", RES)
    f.zone(20, 230, 360, 110, "团队 B")
    f.text(36, 252, '<span class="chip">成员丁 · 管理员</span><span class="chip">成员戊 · 访客</span>', w=330)
    f.box(36, 290, 150, 36, res("b1"), "", RES)
    f.zone(20, 370, 360, 120, "团队 C")
    f.text(36, 392, '<span class="chip">成员己 · 管理员</span>', w=180)
    f.box(36, 436, 150, 36, res("c1"), "", RES)
    f.box(220, 400, 145, 34, res("c_shared"), "", "padding:4px 8px;font-size:14px")
    f.box(220, 442, 145, 34, res("c_admin"), "", "padding:4px 8px;font-size:14px")
    f.box(20, 510, 360, 80, SM("团队内", "全部成员能读全部资源；管理员能写全部资源<br/>编辑只能写自己建的资源"))

    f.zone(520, 40, 280, 120, "共享区 X")
    f.text(536, 62, '<span class="tx" style="position:static">成员是团队，各有一个角色</span><br/>'
           '<span class="chip">C · 管理员</span><span class="chip">A · 编辑</span><span class="chip">B · 只读</span>', w=260)
    f.zone(520, 195, 280, 120, "共享区 Y")
    f.text(536, 218, '<span class="chip">B · 编辑</span><br/>'
           '<span class="chip x">A 已退出</span>A 共享到 Y 的资源随之失效', w=260)
    f.wire([(365, 417), (392, 417), (392, 110), (520, 110)], label=(456, 110, "以编辑共享"))
    f.wire([(365, 423), (412, 423), (412, 265), (520, 265)], label=(466, 265, "以只读共享"))
    f.wire([(365, 459), (520, 459)], "mu", label=(445, 459, "以管理员共享"))
    f.zone(520, 375, 280, 115, "共享区 Z")
    f.text(536, 398, '<span class="chip">C · 管理员</span><span class="chip">B · 只读</span>', w=260)

    f.box(840, 40, 380, 280,
          '<div class="h">成员跨团队拿到的权限</div>'
          '<div style="margin-top:6px;font-size:14.5px;line-height:1.7">'
          '① 共享权限、本团队在共享区的角色，<b>取较低</b><br/>'
          '② 成员在自己团队是访客：<b>最多只读</b><br/>'
          '③ 一个资源共享到多处：<b>取最高</b><br/>'
          '④ 来源团队退出共享区：<b>共享失效</b><br/>'
          '⑤ 共享区的管理员能降低、撤销别人的共享，<b>不能调高</b></div>'
          '<div class="ln" style="font-size:14px;line-height:1.6">例：成员丁（B 的管理员）看 c_shared<br/>'
          'X：共享是编辑、B 是只读 → 只读<br/>'
          '两处取最高 → <span class="ok">读</span></div>', "new")
    f.box(840, 345, 380, 110, H("另外两条")
          + '<div class="s" style="line-height:1.6">权限按用户当前所在的团队计算<br/>没有资源以下更细的权限；无权时返回「不存在」</div>')
    body = figure(f.svg("团队、资源和共享"), "图 3　团队、资源和共享")
    return page("实体结构", body)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "structure.html"
    for p in save(build(), out):
        print(p)
