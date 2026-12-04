---
name: flow-arch
description: 画「架构图 + 数据流」：组件分区摆放，连线上写清各组件之间传的是什么（令牌、密钥、请求、权限结果、同步的数据），主线和后台流程按 1、2、3 和 A、B、C 编号，图下方配步骤表等说明，输出 HTML 和 PNG。也能画同一套样式的配套图：底图突出某几个组件并放大内部数据、实体结构、新旧概念对照、分组和继承关系、分阶段步骤、模式和分支对比。用户说「画个架构图」「画一下数据流」「梳理一下链路」「令牌/身份/权限是怎么传的」「按迁移方案那种图画」时用。时序图、状态机、甘特图、统计图这类其他图交给 diagram-design。
---

# flow-arch：架构图 + 数据流

用 Python 写坐标生成图：一张 SVG，框和文字是嵌在里面的 HTML（中文多行、标签、分行列表都好排），连线是 SVG 折线。
配色和 diagram-design 的默认配色一致，两种图放进同一份文档看起来是一套。

## 文件

| 文件 | 用途 |
|---|---|
| `scripts/figlib.py` | 画图基础代码：`Fig`（区域、框、文字、标签、编号、连线、放大区、图例）、`H`/`SM`（框标题）、`page`/`figure`/`table`/`n`（说明页）、`save`（写 HTML 并截 PNG） |
| `scripts/check.py` | 用浏览器检查布局：文字超出框、标签遮住框、箭头被遮住、连线穿框、超出画布；提醒连线交叉、箭头悬空 |
| `layouts/*.py` | 7 种版式的示例，每个都能直接运行，是新图的起点 |
| `references/layout.md` | 坐标怎么定、连线怎么走、标签和编号放哪、样式含义、改过的问题。**画图前读** |
| `references/page.md` | 图下方可以配哪些说明，按图的内容挑。**写说明前读** |

## 选版式

| 版式 | 文件 | 什么时候用 |
|---|---|---|
| 总体架构 + 编号数据流 | `arch_flow.py` | 系统有哪些组件、一次请求怎么走、每段传什么、后台怎么同步。大多数情况从这个开始 |
| 底图突出 + 放大 | `arch_focus.py` | 文档后面各节各讲一部分：同一张底图只突出相关组件，下方放大一个组件内部的数据 |
| 实体结构 | `structure.py` | 谁在哪、拥有什么、怎么共享给别人（租户、成员、空间、资源） |
| 对照表式 | `mapping.py` | 迁移、对接时旧系统的每样东西在新系统里变成什么 |
| 分组和继承 | `relation.py` | 组怎么嵌套、权限怎么一层层传、改一处影响谁 |
| 分阶段步骤 | `steps.py` | 上线、迁移、操作步骤 |
| 模式和分支 | `modes.py` | 开关或模式的行为对比；有「通过/不通过」结论的流程 |

一份文档常见的组合：一张 `arch_flow` 总图，后面各节用 `arch_focus` 突出相关部分，再按需要配其他版式。

## 步骤

1. **查事实。** 组件、接口、请求头、令牌、配置项都要在代码或配置里找到出处。先列一张清单：每一步谁传给谁、带什么、谁签发、算法、有效期。图和说明都按这张清单来。
2. **选版式，复制示例。** 把 `layouts/` 里对应的示例复制到输出目录，改名（比如 `xxx_arch.py`），在副本上改。示例开头已经把 `scripts/` 加进了 `sys.path`；`arch_focus.py` 还会从同目录导入 `arch_flow.py` 的 `draw()`，复制时一起复制、一起改名。
3. **排布局。** 按 `references/layout.md` 先排区域，再放框，最后画连线、标签、编号。主线用 `on`（橙）和 1、2、3，后台用 `bl`（蓝）和 A、B、C，辅助调用用 `ds` 虚线；这次改动的组件用 `new`，不超过五个。每张图都要有图例。
4. **写说明。** 按 `references/page.md` 挑需要的部分。图上有编号就必须配步骤表，编号一一对应。
5. **生成并检查。** 运行脚本（`save()` 生成 HTML、每张图一个 PNG、整页 PNG），然后：
   ```bash
   python3 ~/.claude/skills/flow-arch/scripts/check.py 输出.html
   ```
   改到没有「问题」为止；「提醒」逐条看，有意为之的可以保留。再用 Read 打开 PNG 自己看一遍：线是否连到了该连的框，标签是否清楚，有没有大片空白，元素有没有靠得太近。
6. **查用词。** 说明文字和图里的文字用 no-wenyan 的词表查一遍。
7. **交付。** 告诉用户三样东西的路径：HTML 页面（建议打开这个看，图下有说明）、PNG、生成脚本。图上画的是设计、还没实测的，要说明。

## 输出位置

默认放在当前任务的工作目录下（用户在哪个目录做这件事就放哪）；用户指定了位置就按指定的放。
生成脚本和图放在一起，不放进代码仓库，除非用户要求。

## figlib 常用写法

```python
import os, sys
sys.path.insert(0, os.path.expanduser("~/.claude/skills/flow-arch/scripts"))
from figlib import Fig, H, SM, figure, n, page, save, table

f = Fig(1240, 640)                                   # 宽、高
f.zone(20, 150, 400, 300, "应用平台")                 # 区域：x, y, w, h, 名称[, "solid"/"acc"]
f.box(40, 175, 360, 60, H("应用入口", "验身份断言"))   # 框：x, y, w, h, HTML[, 样式, style]
f.wire([(400, 205), (490, 205)], "on",               # 连线：折线点[, 样式]
       label=(445, 205, "委托令牌", "on"),            #   标签中心点和文字
       step=(6, 432, 220, "on"))                     #   编号、左上角
f.legend(20, 480, 400, 100, "图例的 HTML")
html = page("标题", figure(f.svg("图的说明"), "图 1　标题")
            + "<h2>步骤</h2>" + table(["步骤", "谁 → 谁", "带什么", "做了什么"],
                                      [[n(1, "on"), "A → B", "令牌", "……"]]))
save(html, "out/xxx.html")                           # 写 HTML 和 PNG
```

元素都可以加 `key=`，配合 `Fig(..., focus={...}, hl={...})` 画突出版，见 `layouts/arch_focus.py`。

## 和 diagram-design 的分工

- flow-arch：架构图、数据流、令牌和权限的传递路径，以及上面 7 种配套版式。框里要写好几行中文、连线上要写传的内容时用。
- diagram-design：时序图、状态机、ER 图、甘特图、统计图等其他几十种图。它的 `scripts/export_png.py` 也能把 flow-arch 的 HTML 导成 PNG，但它的几何检查只认 SVG 的 `<rect>`，查不了 flow-arch 的 HTML 框，所以 flow-arch 用自己的 `check.py`。
- 两边配色一致：底色 `#f5f5f5`、文字 `#2d3142`、重点色 `#bf4520`、辅助色 `#2e5aa8`。项目若给 diagram-design 换了配色，把 `figlib.CSS` 里这几个颜色一起换掉。

## 依赖

Python 3 和 Python 版 Playwright（带 Chromium）。没有时：`pip install playwright && python3 -m playwright install chromium`。
