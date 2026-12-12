# 数据约定

所有环境统一使用 UTF-8 编码的 `report.json`。普通文本直接填写，不嵌入 HTML。可选字段没内容就省略。示例中的订单、日志、时间和指标均为演示，实际使用时用本次材料替换。

## 通用字段

- `mode` 只取 `verify`、`diagnose` 或 `combined`。旧版无 mode 的报告按字段识别，仅旧版省略 result 时沿用原来的“通过”含义。新报告逐项明确写结果。
- `title` 为报告标题。`short_title` 为文件名短标题，最多 10 字，不含空白或路径字符。输出为 `【报告类型】短标题.html` 和同名 `.md`。
- `meta` 可选，字符串数组，写明已知环境、日期、版本或证据提供者。`environment` 可选表格数组。每表可有 `title`，必填表头 `header` 和二维数组 `rows`，列数一致。单元格可用文本、数字和布尔值。
- 所有编号为无空格的字符串，在各自数组内唯一。多项引用使用逗号，如 `"R1,R2"`。各类记录用 [证据与配图](evidence.md) 的 `record`、`images` 或 `rows`。
- 尽量让结论本身说明验证范围和例外。不要把未定位、建议、未执行或测试环境结论写成已修复、已上线或全量通过。

## 验证字段

参见 [verify.json](../examples/verify.json)。

- `background` 为非空字符串数组，每条不超过 80 字。`scope` 为验证点数组，每项含 `point`、`how` 和 `steps`。每个步骤至少被一个验证点引用。`conclusion` 可选，生成器会另外统计各状态数量。
- `steps` 每项含 `id`、`title`、`action`、`result`、`verified`。标题、操作、结果和影响各不超过 120 字。通过时 `verified` 解释实际证明了什么，其他状态写影响或未能确认的范围。
- `通过` 与 `失败` 均需实测证据，并填写 `expect` 和 `actual`。通过且两者一致时可合写为 `outcome`。失败时必须分开。不能因测试失败把它从范围中删去。
- `阻塞` 和 `未执行` 需写 `reason` 和计划操作，可写预期。没有完成时不填实际结果或通过证据。已执行但得不到可核实证据时标明证据缺口，不推断通过。

## 定位字段

参见 [diagnose.json](../examples/diagnose.json)。

- `overview` 为 3–5 条短句，每条最多 100 字，说明现象、预期、影响和状态。可选 `summary` 是多问题摘要数组，每项含 `title`、`cause`、`recommendation`。
- `reproductions` 每项含 `id`、`title`、`tag`、`action`、`phenomenon` 和证据。`tag` 说明“原始记录”“已复现”“未复现”或“可控触发复现”等。可控、模拟或注入场景必须写 `trigger`。操作、现象和触发条件各不超过 140 字。只有原始记录时写明取得记录的方式和未能复现的限制，勿声称实操。`evidence` 仅作补充。
- `root_causes` 每项含 `id`、`title`、`summary`（最多 140 字）、`refs`（复现编号）、`basis`（论据）和 `confidence`（已证实、待确认、未定位）。后两种必须填 `next`，说明怎样区分可能原因。仅模拟重现相同表象不足以证明原故障原因。只有可控材料时，需独立佐证并核对实际版本，不能拿无关代码凑数。
- 机制图默认从 `steps` 自动生成，每项含唯一的 `no`、阶段 `stage` 和事实 `detail`。提供至少两个步骤或人工核实的 `diagrams`。未定位时可以省略机制图。推测处标“待核实”。`code_refs` 可选，每项含相对位置 `path` 和说明 `note`。`details` 可选字符串数组。
- `solutions` 每项的 `id` 与原因一一对应，含 `title`、`recommended`，再提供实施步骤 `actions`（字符串数组）或 `options`，也可都写。方案对比每项包含 `name`、`scope`、`pros`、`cons` 和 `priority`（推荐、备选、长期）。原因未知时先提下一项能区分假设的检查。

## 合并字段

参见 [combined.json](../examples/combined.json)。同一顶层对象同时放入验证和定位字段，环境只写一次。另填 `change` 说明实际改动、版本和未实施部分。每个复验步骤增加 `causes` 引用对应原因编号。每个原因至少对应一个复验状态。修复前后的证据分开放，各写自己的时间或版本。恢复配置不等于业务已经恢复。
