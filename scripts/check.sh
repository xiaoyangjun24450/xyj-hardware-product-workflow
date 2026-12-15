#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# 核心技能必须齐全，可选的 EDA 工具只检查已经安装的部分。
for name in hardware-product hw-animation hw-cad-modeling hw-mechanism hw-pcb-layout hw-pcb-parts hw-review hw-sourcing; do
    if [[ ! -f ".claude/skills/$name/SKILL.md" ]]; then
        echo "缺少核心技能  $name" >&2
        exit 1
    fi
done

count=0
for entry in .claude/skills/*/SKILL.md; do
    dir=${entry%/SKILL.md}
    name=${dir##*/}
    if ! grep -Fxq "name: $name" "$entry" || ! grep -q '^description: ' "$entry"; then
        echo "请检查技能名称和描述  $entry" >&2
        exit 1
    fi
    if [[ ! ".agents/skills/$name" -ef "$dir" ]]; then
        echo "Codex 链接缺失或指向错误  $name" >&2
        exit 1
    fi
    count=$((count + 1))
done
echo "已核对 $count 个技能入口"

# 用临时项目验证模板中的成果列能被实际校验脚本读取。
skill=.claude/skills/hardware-product
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
cp "$skill/templates/product.md" "$temp/product.md"
cp "$skill/templates/status.md" "$temp/状态.md"
echo '| product.md | 用户流程 | v1 | hardware-product | — | — | 待确认 |' >> "$temp/状态.md"
python3 -B "$skill/shared/scripts/check_status.py" "$temp"
python3 -B -m unittest discover -b -s "$skill/shared/scripts"
