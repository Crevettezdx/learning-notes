# 证据与配图

证据属于一个验证步骤或一条复现记录。先确认来源与时间，再摘录。不要复用样例、重画业务页面或把模拟输出当作真实结果。图文呈现只帮助阅读，不能证明材料真实。

## 命令、日志及 API

有原始文字时可直接使用 `record`。生成器在 HTML 的原始记录中自动用红框标出关键片段，Markdown 加粗对应内容。这是原始文字的排版，不是截图。`source` 提供已脱敏的实际命令、请求或日志位置，`output` 保留上下文及换行，`highlight` 在其中必须精确出现一次，`label` 最多 20 字。重复时扩大摘录范围或加上相邻一行。接口返回成功码只证明请求结果，业务状态需另行核对。

```json
{"record":{"source":"示例任务的导出日志","output":"orders=2\ncsv_rows=1","highlight":"csv_rows=1","label":"只写入了一行"}}
```

## 真实截图

PNG 文件存放在报告目录的 `shots/`。`file` 仅写文件名。先隐去账号、密钥、真实主机、个人信息和敏感输入。保留标题、导航、完整卡片或命令上下文。通常画 1–3 个红框，每个说明最多 20 字。检查器无法读图，需核实框的位置、像素内容、时间和状态。

- 单张图用 `"images":[{"file":"result.png"}]`，不再加标题。多张图逐张给 `caption`，单图列可用列标题代替。宽高比差异大时上下排。并排时单列至少占 25%，一个重点列设 `main` 后至少占 60%。窄屏自动改为上下排。
- 只有浏览器时打开包内 [离线生成器](../build.html)。载入数据后一次选中全部 PNG 和已有的 `marks.json`。展开“给未标注的截图画红框”，选择原图，输入说明后拖动。逐张保存标注图，最后保存整份 `marks.json`。保持原文件名，存入本报告的 shots 目录。原图另存，不能手填标注记录冒充已画框。
- 已有浏览器自动化环境时，可选用 [annotate.py](../scripts/annotate.py) 中的 `Marker(page)`。把该文件复制到采集脚本同目录即可导入。它支持同步 Playwright 页面，核心生成器不需要 Python 或 Playwright。找不到元素先核实页面状态。不要默认安装依赖或修改环境。
- 没有截图工具时，可使用已有真实截图或等价的原始证据，并说明只能证明的范围。仅有后端记录时不能断言界面显示正确。需要真实界面截图而无法取得时列为阻塞。不得擅自将用户要求的图文报告改为无图通过报告。

```python
from annotate import Marker
m = Marker(page)
m.text("导出完成", "下载入口已显示")
m.shot(report_dir / "shots" / "result.png", container=".card", pad=36)
```

`text` 支持 `nth` 和 `frame`，`texts` 合并多段文字，`locator`、`locators` 和 `box(x,y,w,h,label)` 可按元素或坐标画框。完整工作台省略 `container`。必须提供终端截图时，用 `terminal_page(page, command, output)` 展示实际运行记录，标注后用 `shot(path, around=32)` 裁掉空白。明确这是由实测记录排出的终端页面。

```json
{"rows":[{"cols":[
  {"title":"改动前","images":[{"file":"before.png"}]},
  {"title":"改动后","main":true,"images":[{"file":"after.png"}]}
]}]}
```

## 原因机制图

使用原因条目的 `steps` 可同时生成流程与步骤表，不需其他画图技能或字体包。较复杂的拓扑可在 `diagrams` 中附一张或多张真实机制示意图，例如 `[{"file":"flow.png","kind":"diagram","caption":"数据流向"}]`。有图时保留步骤表，编号逐项对应，单独核对因果关系。示意图禁止用作复现截图。

## 发给同事

单独发送 HTML 即可阅读。Markdown 需同时保留同级 `shots/`。已有图片地址时，命令可加 `--image-base "https://example.org/shots"` 或 `--image-map "uploaded.json"`，后者是文件名到网址的 JSON 对象。两者并用时映射优先。不要写入含临时凭据的链接。渲染后核对平台预览和访问权限。只有在明确获准后才上传附件或发布内容。
