"""版式 6：分阶段的步骤序列。一行步骤框，按阶段用区域分组，每步左上角一个编号。

适合：上线步骤、迁移步骤、操作流程。关键一步用 new（重点色），回退或可选的一步用 off（灰色虚线），
通向它的连线用虚线。步骤多于 7 个时拆成两行或两张图。迁移方案的「迁移步骤」图就是这个版式。

运行：python3 steps.py [输出目录]
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.claude/skills/flow-arch/scripts"))
from figlib import Fig, H, figure, page, save  # noqa: E402

STEPS = [("部署权限服务", "服务 · 关系库 · 数据库"), ("建只读账号", "原系统数据库"),
         ("打开同步", "每 30 秒一轮"), ("看比对结果", "差异必须为 0"),
         ("网关观察", "shadow"), ("网关过滤", "enforce"), ("必要时切回", "shadow 或 off")]
PHASE2 = 4      # 第二阶段从第几步开始（从 0 数）
KEY, BACK = 5, 6  # 关键一步、回退一步


def x_of(i):
    return 30 + i * 172 + (14 if i >= PHASE2 else 0)


def build():
    f = Fig(1240, 250)
    f.zone(14, 40, 680, 180, "先验证同步")
    f.zone(706, 40, 520, 180, "再开网关过滤", "acc")
    for i, (t, s) in enumerate(STEPS):
        x = x_of(i)
        cls = "new" if i == KEY else ("off" if i == BACK else "")
        f.box(x, 80, 148, 110, H(t, s), "c " + cls)
        f.num(x - 9, 68, i + 1, "on" if i == KEY else "")
        if i < len(STEPS) - 1:
            f.wire([(x + 148, 135), (x_of(i + 1), 135)], "ds" if i + 1 == BACK else "")
    body = figure(f.svg("上线步骤"), "图 6　上线步骤")
    return page("分阶段的步骤序列", body)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "steps.html"
    for p in save(build(), out):
        print(p)
