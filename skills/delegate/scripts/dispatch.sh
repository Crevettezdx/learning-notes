#!/usr/bin/env bash
# 把一份任务说明交给 Paseo 子 Agent 执行，打印子 Agent ID 和报告文件路径。
#
# 用法：
#   dispatch.sh --task-dir 任务目录 --spec 任务说明.md --title 标题 --dir 工作目录 [选项]
#   dispatch.sh --task-dir 任务目录 --spec 任务说明.md --title 标题 --worktree 仓库目录 --branch 新分支 --base 基准分支 [选项]
# --task-dir 是整个任务的存档目录（由 new-task.sh 创建），每次调用在里面新建一个子目录存这一步的说明和报告。
# 选项：
#   --model provider/model   默认取环境变量 DELEGATE_DEFAULT_MODEL（也可改下方默认值）
#   --thinking id            默认 high
#   --mode id                默认按 provider 选全部放开的模式（Codex: full-access，Claude: bypassPermissions）
set -euo pipefail

model="${DELEGATE_DEFAULT_MODEL:-<provider>/<model>}"
thinking="high"
mode=""
task_root="" spec="" title="" dir="" repo="" branch="" base=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --task-dir) task_root="$2"; shift 2 ;;
    --spec) spec="$2"; shift 2 ;;
    --title) title="$2"; shift 2 ;;
    --dir) dir="$2"; shift 2 ;;
    --worktree) repo="$2"; shift 2 ;;
    --branch) branch="$2"; shift 2 ;;
    --base) base="$2"; shift 2 ;;
    --model) model="$2"; shift 2 ;;
    --thinking) thinking="$2"; shift 2 ;;
    --mode) mode="$2"; shift 2 ;;
    *) echo "未知参数: $1" >&2; exit 2 ;;
  esac
done

[[ -f "$spec" ]] || { echo "缺少 --spec 或文件不存在: $spec" >&2; exit 2; }
[[ -n "$title" ]] || { echo "缺少 --title" >&2; exit 2; }
[[ -d "$task_root" ]] || { echo "缺少 --task-dir 或目录不存在: $task_root（先用 new-task.sh 创建）" >&2; exit 2; }

# 不指定工作区时，子 Agent 会用上级 Agent 的工作区，--cwd 不起作用，所以两种方式必须选一种。
if [[ -n "$dir" && -n "$repo" ]] || [[ -z "$dir" && -z "$repo" ]]; then
  echo "--dir 和 --worktree 必须且只能给一个" >&2; exit 2
fi
if [[ -n "$repo" && ( -z "$branch" || -z "$base" ) ]]; then
  echo "--worktree 需要同时给 --branch 和 --base" >&2; exit 2
fi

if [[ -z "$mode" ]]; then
  case "${model%%/*}" in
    claude|claude-*) mode="bypassPermissions" ;;
    *) mode="full-access" ;;
  esac
fi

n=$(( $(find "$task_root" -mindepth 1 -maxdepth 1 -type d | wc -l) + 1 ))
task_dir="$task_root/$(printf '%02d' "$n")-$(echo "$title" | tr -c 'A-Za-z0-9\n-' '-' | tr -s '-' | cut -c1-30)"
mkdir -p "$task_dir"
cp "$spec" "$task_dir/spec.md"
report="$task_dir/report.md"

# 给子 Agent 的执行要求单独放在 templates/executor-rules.md，{{REPORT}} 换成报告路径。
rules="$(sed "s|{{REPORT}}|$report|g" "$(dirname "$0")/../templates/executor-rules.md")"
prompt="$(cat "$task_dir/spec.md")

---
$rules"

args=(run --no-wait -q --title "$title" --provider "$model" --thinking "$thinking" --mode "$mode"
      --label "delegated-by=${PASEO_AGENT_ID:-unknown}")
if [[ -n "$dir" ]]; then
  args+=(--new-workspace local --cwd "$dir")
else
  args+=(--new-workspace worktree --worktree-mode branch-off --new-branch "$branch" --base "$base" --cwd "$repo")
fi

# paseo 会往输出里混入“Created workspace …”提示，最后一行才是 Agent ID。
out="$(paseo "${args[@]}" "$prompt" 2>&1)"
agent_id="$(printf '%s\n' "$out" | tail -n1)"
if ! [[ "$agent_id" =~ ^[0-9a-f-]{36}$ ]]; then
  echo "启动子 Agent 失败，paseo 输出：" >&2; printf '%s\n' "$out" >&2; exit 1
fi

cwd="$(paseo inspect "$agent_id" --json | python3 -c 'import json,sys; import os; print(os.path.expanduser(json.load(sys.stdin)["Cwd"]))')"
cat > "$task_dir/meta.env" <<EOF
AGENT_ID=$agent_id
MODEL=$model
THINKING=$thinking
MODE=$mode
CWD=$cwd
BRANCH=$branch
BASE=$base
EOF

echo "AGENT_ID=$agent_id"
echo "CWD=$cwd"
echo "REPORT=$report"
echo "STEP_DIR=$task_dir"
