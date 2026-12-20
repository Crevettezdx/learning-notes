---
name: paseo-watchman
description: >-
  持续看护 Paseo 上指定 provider/model 的活跃 Agent：当上游中转或模型通道出现
  503、连接中断、超时或 5xx 错误时，自动探测通道是否恢复，恢复后唤醒被中断的
  Agent 继续执行；并根据连续正常次数在 5 分钟、10 分钟、20 分钟三档之间调节巡检间隔。
  支持自动纳入新启动的同模型 Agent，且不因 Agent 进入等待用户决策的 idle 状态而移出监控。
  用户说“定时检查某个模型的中转恢复”“每几分钟检查 Paseo Agent 有没有报 503，通了就让它继续”
  “持续监控某个 provider/model 的 Agent”或输入 /paseo-watchman 时使用。
---

# paseo-watchman：Paseo Agent 断连巡检与自动恢复

在 Paseo 平台上持续看护使用指定模型通道的活跃 Agent。上游中转或模型服务偶发 503、超时、连接中断时，定时探测通道；通道恢复后唤醒被中断的 Agent 继续完成工作，减少人工反复查看和重发。

## 适用场景

- 某个中转站或模型通道不稳定，任务执行中途经常报 503、5xx、连接重置或超时。
- 用户同时开着多个同模型 Agent，希望它们中断后自动接续，直到完成任务或需要用户做决策。
- Agent 等待用户回复后，用户再回复时仍可能再次断连，因此需要持续留在监控列表中。

## 默认参数

| 项目 | 默认值 | 说明 |
|---|---|---|
| 监控范围 | 目标 `provider/model` 的全部活跃 Agent | 每次巡检动态查询，自动纳入新启动的同模型 Agent；用户也可指定 Agent ID 白名单 |
| 历史旧会话过滤 | 忽略超过 7 天未更新的 `idle` 会话 | 避免把很久以前的历史会话纳入巡检；如果它们重新变为活跃或 `error`，会自动纳入 |
| 断连探测间隔 | **300 秒（5 分钟）** | 存在可恢复 `error` 且通道探测失败时使用 |
| 恢复观察间隔 | **600 秒（10 分钟）** | 刚唤醒恢复，或首次启动且当前无故障时使用 |
| 稳定看护间隔 | **1200 秒（20 分钟）** | 在 10 分钟档位连续正常达到 3 次后自动切换 |
| 连续正常阈值 | **3 次** | 再次出现可恢复 `error` 时计数重置为 0，恢复后重新从 10 分钟档开始 |
| 空轮次自动停止 | 超过 **2 轮**（即连续 3 轮为空） | 监控集合为空时累计空轮次；只要重新出现活跃目标 Agent 即重置为 0 |
| 停止条件 | 用户明确叫停，或连续超过 2 轮无需要监控的 Agent | 不因某个 Agent 转为 `idle` 而停止；仅当监控集合为空且超过 2 轮时自动停止 |

用户在启动或运行中指定了其他时间间隔、阈值、目标模型或 Agent 列表时，以用户指定为准。

## 配套脚本

- `scripts/probe_channel.py`：从本机 `~/.paseo/config.json` 读取指定 provider 的接口地址与凭据，向对应模型发一次最小探测请求（`max_tokens=5`），以 JSON 返回探测结果，绝不输出密钥、请求头或完整配置。

运行示例：

```bash
python3 scripts/probe_channel.py --provider <provider_name> --model <model_name>
```

支持的协议自动识别规则：

- provider 环境变量中存在 `ANTHROPIC_BASE_URL` / `ANTHROPIC_API_KEY`（或指定 `--protocol anthropic`）：请求 `<base_url>/v1/messages`。
- provider 环境变量中存在 `OPENAI_BASE_URL` / `*_OPENAI_BASE_URL` / `OPENAI_API_KEY`（或指定 `--protocol openai`）：请求 `<base_url>/v1/chat/completions`（若 `base_url` 已以 `/v1` 结尾则直接拼 `/chat/completions`）。
- 退出码 `0` 表示收到 HTTP 200（通道可用）；非 `0` 表示探测失败或配置缺失。

## 启动前准备

1. 明确目标 `provider` 与 `model`（例如从用户输入或 Paseo 的 `list_agents` 结果确认 `provider/model` 标识，必要时向用户确认）。
2. 记录当前守护 Agent 自身的 ID，后续巡检时始终排除自己。
3. 立刻执行一次首轮巡检，向用户回报当前各 Agent 状态与首次定时计划，然后挂起后台定时器等待唤醒。

## 三档自适应状态机

用三个状态变量在每次定时任务 prompt 中向下传递：`consecutive_ok`（连续无故障巡检次数，初始为 0）、`consecutive_empty`（连续无需要监控 Agent 的轮次，初始为 0）与 `reported_idle`（各 `idle` Agent 上次已汇报的 `updatedAt` 时间戳，避免重复播报）。

| 档位 | 下次间隔 | 触发条件 | 后续状态变化 |
|---|---|---|---|
| **断连探测** | 300 秒（5 分钟） | 有目标 Agent 处于可恢复 `error`，且 `probe_channel.py` 返回失败 | `consecutive_ok = 0`，不给任何 Agent 发消息，5 分钟后再探测 |
| **恢复观察** | 600 秒（10 分钟） | ① 探测返回 HTTP 200 并已唤醒被中断 Agent；② 或当前全部正常且 `consecutive_ok < 3` | 唤醒后 `consecutive_ok = 0`；每次正常巡检 `consecutive_ok += 1`，满 3 次后切入稳定看护 |
| **稳定看护** | 1200 秒（20 分钟） | 当前全部正常且 `consecutive_ok >= 3` | 保持 20 分钟巡检；一旦再次发现任一目标 Agent 出现可恢复 `error`，将计数重置为 0 并立即进入断连探测与恢复流程 |

## 单次巡检步骤

每次定时唤醒后，按以下顺序执行：

### 1. 列出活跃 Agent 并过滤

调用 Paseo `list_agents(limit=50, statuses=["initializing", "idle", "running", "error"])`（或等价 CLI），筛选出目标监控集合：

- 排除守护 Agent 自身。
- 匹配目标 `provider/model`（若用户指定了白名单 ID，则仅监控白名单中的 Agent）。
- 若某个 Agent 状态为 `idle` 且距离上次更新超过 7 天（用户特别指定的除外），将其视为历史陈旧会话跳过。

**空集合检查**：

- 若过滤后的目标监控集合为空（没有需要监控的活跃 Agent，注意等待用户回复的近期 `idle` Agent 仍算需要监控）：将 `consecutive_empty` 加 1。
  - 若 `consecutive_empty > 2`（已超过 2 轮没有需要监控的 Agent）：自动停止监控，不再安排下一次定时器，并向用户汇报已自动退出。
  - 若 `consecutive_empty <= 2`：保留当前巡检档位安排下一次定时器，并在简报中告知当前连续空轮次。
- 若目标监控集合非空：将 `consecutive_empty` 重置为 `0`，继续执行第 2 步。

### 2. 检查每个目标 Agent 的状态

对监控集合中的每个 Agent 调用 `get_agent_status`，区分三类状态：

- **`error`**：检查错误信息与最近 5 条活动记录（`get_agent_activity(limit=5)`），判断是否属于**可恢复的通道故障**。
- **`running` / `initializing`**：正常运行中，不打扰。
- **`idle`**：保留在监控集合中，绝不移出，也绝不主动发送 prompt。若这是它新转入 `idle`，或 `updatedAt` 比 `reported_idle` 中记录的新，读取 `get_agent_activity(limit=3)`，向用户简报阶段性完成结果或等待决策的问题，并更新 `reported_idle`。

### 3. 判定可恢复错误

仅当错误符合以下通道故障特征时，才触发探测与自动唤醒：

- HTTP `503`、`502`、`504`、`500`、`529`、`429`（服务过载/通道不可用）。
- `No available channel`、`server_error`、`overloaded_error`、`connection reset`、`ECONNRESET`、`ETIMEDOUT`、网关超时或流式连接意外断开。

以下情况**不自动唤醒**，直接向用户汇报原因并维持正常巡检：

- `401` / `403` 鉴权失败、余额不足、模型名无效等配置问题。
- 代码或工具执行本身的业务报错（非模型连接中断）。

### 4. 故障处理与唤醒

若本轮存在至少一个可恢复 `error` 的目标 Agent：

1. 立即执行 `python3 scripts/probe_channel.py --provider <provider> --model <model>`。
2. **探测失败（退出码非 0）**：
   - 将 `consecutive_ok` 重置为 `0`。
   - **不要**向任何报错 Agent 发送 prompt（通道未恢复时重发只会继续报错）。
   - 安排 **300 秒（5 分钟）** 后下一次定时巡检。
3. **探测成功（退出码 0，HTTP 200）**：
   - 逐一确认报错 Agent 的最近活动确实是在任务中途被通道故障打断。
   - 调用 `send_agent_prompt` 向所有被中断的目标 Agent 发送简短续跑指令，例如：
     `模型通道连接已恢复，请从上次中断处继续完成未完成的工作。`
   - 将 `consecutive_ok` 重置为 `0`。
   - 安排 **600 秒（10 分钟）** 后下一次定时巡检（进入恢复观察档，连续正常满 3 次后再切 20 分钟）。

### 5. 全部正常时的处理

若本轮没有任何目标 Agent 处于可恢复 `error`：

1. `consecutive_ok = consecutive_ok + 1`。
2. 若 `consecutive_ok < 3`，安排 **600 秒（10 分钟）** 后巡检；若 `consecutive_ok >= 3`，安排 **1200 秒（20 分钟）** 后巡检。
3. 将最新的 `consecutive_ok`、`consecutive_empty` 与 `reported_idle` 记录写入下一次定时器的提示词中，确保上下文压缩或跨轮次后状态不丢失。

### 6. 向用户输出简报

每次巡检安排好下一次定时器后，必须向用户输出简短结论，不要不发任何回复就结束当前轮次。简报包含：

- 当前时间、巡检结论（正常 / 探测失败 / 已唤醒）与当前巡检档位（5 分钟 / 10 分钟 / 20 分钟）。
- 每个活跃目标 Agent 的短 ID、标题、当前状态，以及新转入 `idle` 时的关键进展或待决策问题。
- 下一次预计巡检时间。

## 必须遵守的约束

1. **禁止骚扰正常或等待决策的 Agent**：绝不对 `running` 或正常 `idle` 的 Agent 调用 `send_agent_prompt`。
2. **禁止移出等待决策的 Agent**：Agent 处于 `idle` 等待用户回复时必须保留监控，这样用户回复后一旦再次断连仍能自动恢复。
3. **禁止泄露凭据**：严禁在命令输出、日志、定时器提示词或回复文本中打印 API Key、Token 或私钥。所有探测都通过 `scripts/probe_channel.py` 读取本机配置执行。
4. **用户插话后恢复定时器**：当用户在对话中发来新消息（例如调整规则、追加监控对象或询问状态）时，当前挂起的后台定时器通常会被运行时取消。回复完用户后，除非用户明确要求停止监控，必须立刻重新挂起定时器，避免守护悄然中断。
5. **每轮必须汇报**：任何一轮巡检结束前都必须输出简短状态，避免用户误以为守护进程停住不动。
