# 旧版验证报告兼容说明

新项目请安装 [report](../report/SKILL.md)。统一技能支持验证、问题定位和修复复验。本目录保留旧项目调用的 Python 脚本和脱敏样例，不再提供独立的技能入口。

## 迁移已有报告

1. 将同级的 `report/` 整个目录复制到技能目录。若已有 `verify-report` 或 `issue-diagnosis`，先备份，再将旧版 `SKILL.md` 移出技能目录。仍有采集脚本引用旧路径时，保留这些脚本。
2. 将旧报告的 `report.json` 和 `shots/` 一起复制到工作目录。旧格式可以直接读取。若需要保留旧版输出，请在副本上试用，生成器会更新同名文件。
3. 从仓库根目录执行 `node skills/report/scripts/report.js "<工作目录>" --check` 做结构检查。去掉 `--check` 即可生成 HTML 和 Markdown。也可通过新版 `build.html` 导入数据和图片。
4. 把项目规则中的旧命令改为统一入口。使用新格式时显式填写报告类型和每一步的结果。字段见[数据约定](../report/references/data.md)。

## 旧版使用说明

以下内容仅适用于本目录原有脚本，保留供需要重建历史报告的项目查阅。新版的安装、证据和输出规则以 [report](../report/SKILL.md) 为准。

## 硬性规则（执行前必读）

1. **每步必须有真实截图，每张图必须用 `scripts/annotate.py` 画红框标注。** 没有网页界面的纯后端、脚本、API 验证，也必须用 `terminal_page()` 将实际执行的命令和真实输出渲染为终端截图，再画红框。禁止用纯文字、代码块或 `evidence` 字段替代截图，禁止编造输出或借用参考图充当本次验证。
2. **禁止绕过脚本手写 HTML 或 Markdown 报告。** 必须由 `scripts/check.py` 检查通过，再用 `scripts/build.py` 生成。`build.py` 会自动调用检查；任一步缺图、缺标注或含非空 `evidence` 都会失败，不生成报告文件。`marks.json` 由截图脚本自动记录，不能手写条目冒充标注。
3. **禁止无图降级。** 开始前运行 `scripts/doctor.py`。缺少 Playwright / Chromium，或被测服务未启动、无法访问时，先按 [ENV.md](ENV.md) 安装依赖、解决服务问题，或停下来向用户说明原因。严禁跳过截图直接交付无图文字报告。

`<SKILL_DIR>` 指当前 `SKILL.md` 所在目录；执行命令时替换为实际路径，路径含空格时加引号。本包无外部 skill 依赖。

## 工作目录与执行顺序

同一需求只维护一份报告，迭代时更新原目录、重拍变化的截图，不另建第二份。目录放在被测代码仓库之外，例如 `<报告根目录>/verify-<需求名>/`。用户未指定时，可选仓库同级目录或系统临时/工作区目录，并告知完整路径。

目录包含 `capture.py`、`report.json`、`shots/*.png`、`shots/marks.json` 及生成的 `【验证报告】<短标题>.html` / `.md`。短标题由 `short_title` 指定，最多 10 字，不含空格或路径非法字符。

1. **检查环境**：`python3 <SKILL_DIR>/scripts/doctor.py`。安装说明和跨平台命令见 [ENV.md](ENV.md)；`--quick` 只查安装，不能代替首次实际启动检查。
2. **确定验证点**：覆盖正常操作和应该被拒绝的操作。结论依赖身份、权限或配置状态时，也拍下对应前提。只执行用户授权范围内的操作。
3. **编写并运行 `capture.py`**：用 Playwright 操作真实服务，确认结果后画框截图。会修改测试数据的步骤应有 `try ... finally` 清理，仅恢复本次产生的变更；失败时不得继续写成通过。
4. **填写 `report.json`**：采用下方结构，写清实际操作与观察结果。参考 [examples/sample-report/](examples/sample-report/) 的单图、并排对照和终端截图；其素材仅供学习，不能作为新任务的证据。
5. **检查并生成**：
   ```sh
   python3 <SKILL_DIR>/scripts/check.py <报告目录>
   python3 <SKILL_DIR>/scripts/build.py <报告目录>
   ```
   修复全部检查问题再交付。浏览器打开生成的 HTML，确认四周留白适当、红框说明完整、文字可读、并排不挤压。HTML 内嵌截图，可单文件阅读；Markdown 默认引用 `shots/`。
6. **交付**：告知报告路径和结果。未执行的验证、失败及未解决问题在消息里单独说明，不隐瞒，也不写成通过。格式规范维护在本文件和 `scripts/` 中。

## 截图接口与便携导入

在自己的 `capture.py` 中把本包 `scripts` 目录加入 Python 搜索路径，不依赖当前工作目录：

```python
import os
import sys
from pathlib import Path

scripts = Path(os.environ.get("VERIFY_REPORT_SCRIPTS") or "<SKILL_DIR>/scripts")
sys.path.insert(0, str(scripts.resolve()))
from annotate import Marker, terminal_page
```

将占位路径替换为当前 skill 的实际目录，或设置环境变量 `VERIFY_REPORT_SCRIPTS`。包内 [capture.py](examples/sample-report/capture.py) 在未设置变量时使用 `Path(__file__).resolve().parents[2] / "scripts"`，复制到自己的报告目录后应改用上面的写法。

[scripts/annotate.py](scripts/annotate.py) 保持以下接口：

- `m = Marker(page)`；`m.text("页面文字", "说明", nth=0, frame=None)` 按文字定位，默认搜索主页面和 iframe。
- `m.texts(["文字甲", "文字乙"], "说明")` 将多个文字区域合成一个框。
- `m.locator(loc, "说明")`、`m.locators([loc1, loc2], "说明")` 按元素定位；`m.box(x, y, w, h, "说明")` 按页面坐标定位。
- `m.shot(路径)` 拍完整视口，自动保存标注说明到同目录 `marks.json`，并清除页面上的框。
- `m.shot(路径, container=".card", pad=36)` 按完整卡片、红框及说明的并集裁切，保留边距；适用于居中登录、注册、初始化卡片。
- `terminal_page(page, 命令, 真实输出)` 后用 `m.text()` 框出关键结果，再 `m.shot(路径, around=32)` 裁掉终端空白。输出必须来自实际运行，不能只填预期结果；裁切后要能看清命令和所引用的结果。

找不到标注内容会抛 `LookupError`，应核对服务状态和定位器，不能去掉标注继续交付。截图前遮盖敏感输入，保留证明结果所需的状态与上下文，不修改业务结果。

## report.json 结构

```json
{
  "title": "验证报告：登录提示",
  "short_title": "登录提示",
  "meta": ["分支 feat/example", "验证时间 2026-01-15", "环境 本地测试", "验证人 example-user"],
  "background": ["以前的使用问题", "本次希望改善的行为"],
  "scope": [{"point": "错误登录反馈", "how": "提交错误密码并检查提示", "steps": "1"}],
  "conclusion": "错误登录反馈符合预期。",
  "environment": [{"title": "测试账号", "header": ["账号", "身份"], "rows": [["example-user", "普通用户"]]}],
  "steps": [{
    "id": "1", "title": "错误密码被拒绝", "result": "通过",
    "action": "在登录页输入错误密码并提交。",
    "outcome": "显示登录失败提示，用户名保留。",
    "verified": "输入有误后可以保留用户名并重新尝试。",
    "images": [{"file": "01-login-error.png"}]
  }]
}
```

- 顶层必填 `title`、`short_title`、`background`（字符串数组）、`scope`（验证点数组）、`steps`（步骤数组）。`meta`、`conclusion`、`environment` 为可选信息，结构如上。
- 每个验证点包含 `point`、`how`、`steps`；步骤引用使用字符串编号，多项用逗号分隔，必须能对应到步骤 `id`。
- 步骤包含字符串 `id`、`title`、`action`、`verified` 和结果；预期与实际一致时写 `outcome`，需分开说明时改写 `expect` 和 `actual`，不要两套并写。`result` 仅可为「通过」，省略时默认通过。预期拒绝且实际被拒绝也属于通过；实际不符合预期时先修复或单独告知，不能强写通过。
- `images` 为逐张通栏的图片数组，`file` 是 `shots/` 下的 PNG 文件名。一步仅一张图时不写 `caption`；多张图时每张需标题，放在 `caption`，或由单图列的 `title` 提供，二者不重复。
- `rows` 为并排行数组，每行含可选 `title` 和 `cols`。列含可选 `title`、`main` 与非空 `images` 数组。示例：
  ```json
  {"rows": [{"cols": [
    {"title": "登录页正常提示", "images": [{"file": "normal.png"}]},
    {"title": "登录页错误反馈", "images": [{"file": "error.png"}]}
  ]}]}
  ```
  一列多图时上下排列，分别提供 `caption`。列宽按图尺寸计算，使底边对齐；单个重点列可标 `"main": true`，至少占 60%。
- 不使用 `evidence` 或 `issues` 字段；不写未执行步骤。缺图和缺标注会被 [check.py](scripts/check.py) 及 [build.py](scripts/build.py) 拦截。

## 排版、写作和隐私

- 截图保留可辨认的页面上下文（标题、导航、完整表单卡片等）。居中卡片用 `container=` 去除大片空白；不要将网页裁成只剩提示或按钮，`around=` 主要用于终端页。
- 并排只适合宽高比接近的图；扁终端图和方图/竖图必须上下排，不强行并排。单列至少占 25%，检查脚本会拦截过窄列。独立窄图不会被 HTML 强行拉大到超过原宽。
- 每图一般 1–3 个框，说明不加编号，尽量不超过 20 字。标题简短，图下不重复框上说明；列标题与单图 `caption` 不重复。
- 用直白、准确的日常技术表达，写具体动作和观察现象，不用「全绿」「兜住」「打回」等口号或空泛修辞。背景每条 ≤ 80 字；步骤标题、操作、结果、预期、实际、验证了各 ≤ 120 字。
- 从测试视角说明现象和业务含义，不写内部函数名或配置实现。标题直接写要证明的结论；「验证了」说明对用户的意义，不重复结果。跨界面时，在步骤、列或图标题中注明界面名称。
- 报告和截图不出现真实服务器 IP、真实账号、密码、令牌或密钥；使用专用测试账号和本地地址，输入值在截图前遮盖。文本检查不能识别图片像素，必须逐图人工核对。
- 不出现 AI、模型名、智能助手、自验证等署名或生成说明；被测产品本身的功能名称按事实保留。验证人优先取 `git config user.name`，无 git 或未配置时用用户提供的姓名，不冒填。

## 参考样例与贴到 PR

[examples/sample-report/](examples/sample-report/) 包含报告源码、通用截图模板及四张脱敏真实截图，分别演示初始化单卡片、登录页对照和 `/auth/capabilities` 终端结果。元信息为通用示例，图中本地端口来自历史素材；注册开启与关闭属于不同场景。模板需要按实际页面选择器和接口字段调整；不自动创建管理员或切换服务配置。登录页样例副本已遮盖测试密码输入。

包内不保留生成的 HTML/Markdown。需要预览时，将样例复制到独立临时目录，执行 `python3 <SKILL_DIR>/scripts/build.py <样例副本目录>` 即可。

用户要求发布到 PR 时，按平台支持的方式上传截图并保存 URL 映射为 `uploaded.json`（`{"图片文件名": "https://平台/图片地址"}`）。AtomGit / GitCode 可使用其当前文档中的图片上传 API 或网页附件上传；其他平台同样使用对应接口或网页编辑器，凭据不得写入报告。

```sh
python3 <SKILL_DIR>/scripts/build.py <报告目录> --image-map <报告目录>/uploaded.json
python3 <SKILL_DIR>/scripts/build.py <报告目录> --image-base https://平台/图片目录
```

两种参数择一。把生成的 Markdown 放到 PR 描述的验证报告部分；并排图使用 HTML 表格，发布前核对目标平台的 Markdown 渲染与图片权限。平台不支持 HTML 表格时，将 `report.json` 改为通栏图片后重新生成，不手写替代报告。
