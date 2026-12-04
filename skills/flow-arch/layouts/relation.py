"""版式 5：分组和继承关系。几列区域从左到右排，连线表示「加入」「授予」，底部一个框写结果。

适合：说明组怎么嵌套、权限怎么一层层传下去、改一处会影响谁。用虚线加重点色画「变化后多出的那一条」，
读者能看出变化只动了哪里。迁移方案的「分级组」图就是这个版式。

运行：python3 relation.py [输出目录]
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.claude/skills/flow-arch/scripts"))
from figlib import Fig, H, figure, page, save  # noqa: E402


def build():
    f = Fig(1240, 560)
    f.zone(20, 40, 330, 360, "团队的组")
    f.zone(450, 40, 330, 360, "共享区 X 的分级组", "acc")
    f.zone(880, 40, 340, 360, "资源 c_shared 上的授权")
    f.box(40, 70, 290, 64, H("A 的编辑及以上", "成员甲、成员乙"))
    f.box(40, 160, 290, 64, H("A 的全部成员", "成员甲、成员乙、成员丙"))
    f.box(40, 250, 290, 64, H("B 的全部成员", "成员丁、成员戊"))
    f.box(40, 330, 290, 56, H("B 的编辑及以上", "成员丁"), "dim")
    f.box(470, 110, 290, 64, H("X · 编辑及以上", "成员：A 的编辑及以上"), "new")
    f.box(470, 230, 290, 64, H("X · 只读及以上", "成员：A、B 的全部成员"))
    f.box(900, 110, 300, 64, H("编辑", "读、检索、下载、写"), "new")
    f.box(900, 230, 300, 64, H("只读", "读、检索"))
    f.wire([(330, 102), (400, 102), (400, 142), (470, 142)], label=(400, 122, "A 是编辑"))
    f.wire([(330, 192), (400, 192), (400, 255), (470, 255)])
    f.wire([(330, 282), (420, 282), (420, 270), (470, 270)])
    f.label(400, 220, "加入")
    f.wire([(330, 358), (440, 358), (440, 160), (470, 160)], "on ds",
           label=(440, 380, "B 在 X 升为编辑：只加这一条", "on"))
    f.wire([(760, 142), (900, 142)], label=(830, 126, "以编辑共享时授"))
    f.wire([(760, 262), (900, 262)], label=(830, 246, "授"))
    f.box(20, 430, 1200, 110,
          '<div class="h" style="font-size:15px">结果</div>'
          '<div style="margin-top:6px;font-size:15px;line-height:1.8">'
          '<span class="chip on">成员乙 · 编辑</span>A 在 X 是编辑，他也在 A 的编辑及以上　　'
          '<span class="chip">成员丙 · 只读</span>他在 A 是访客，只进只读组　　'
          '<span class="chip">成员丁 · 只读</span>B 在 X 只是只读<br/>'
          '<span class="no">B 升级后</span>：成员丁进编辑组，拿到编辑；资源上的授权一条不改</div>')
    body = figure(f.svg("分级组表达取较低"), "图 5　分级组：改一个团队的角色，只动一条加入关系")
    return page("分组和继承关系", body)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "relation.html"
    for p in save(build(), out):
        print(p)
