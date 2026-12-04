#!/usr/bin/env bash
# 为一个任务新建存档目录，打印目录路径。
# 目录里放 plan.md（计划）、issues.md（问题记录）和每一步的子目录（由 dispatch.sh 创建）。
#
# 用法：new-task.sh 任务标题
set -euo pipefail

title="${1:?用法: new-task.sh 任务标题}"
here="$(cd "$(dirname "$0")/.." && pwd)"

dir="$HOME/.paseo-delegate/$(date +%Y%m%d-%H%M%S)-$(echo "$title" | tr -c 'A-Za-z0-9\n-' '-' | tr -s '-' | cut -c1-30)"
mkdir -p "$dir"
printf '# %s\n\n' "$title" > "$dir/plan.md"
sed "s|{{TITLE}}|$title|g" "$here/templates/issues.md" > "$dir/issues.md"

echo "TASK_DIR=$dir"
