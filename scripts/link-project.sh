#!/usr/bin/env bash
set -euo pipefail
project=${1:?用法 bash scripts/link-project.sh 项目目录}
repo=$(cd "$(dirname "$0")/.." && pwd -P)

# 逐个链接已有技能，目标项目中的其他技能和配置保持原样。
for host in .claude .agents; do
    mkdir -p "$project/$host/skills"
    for entry in "$repo"/.claude/skills/*/SKILL.md; do
        source_dir=${entry%/SKILL.md}
        dest="$project/$host/skills/${source_dir##*/}"
        if [[ "$dest" -ef "$source_dir" ]]; then
            continue
        fi
        if [[ -e "$dest" || -L "$dest" ]]; then
            echo "同名入口已存在，保留原样  $dest" >&2
            continue
        fi
        ln -s "$source_dir" "$dest"
        echo "已链接  $dest"
    done
done
