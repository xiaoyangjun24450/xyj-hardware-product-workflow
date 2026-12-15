#!/usr/bin/env bash
set -euo pipefail
project=${1:?用法 bash scripts/link-project.sh 项目目录 [技能入口目录 ...]}
shift
repo=$(cd "$(dirname "$0")/.." && pwd -P)
skills="$repo/skills"

# 不指定入口时沿用原来的两个工具，也可以只传一个或指定其他工具的相对路径。
if [[ $# -eq 0 ]]; then
    set -- .agents/skills .claude/skills
fi

for entry in "$@"; do
    target="$project/$entry"
    if [[ "$target" -ef "$skills" ]]; then
        continue
    fi

    # 新项目直接链接整个目录，新增技能会自动出现在所有入口。
    if [[ ! -e "$target" && ! -L "$target" ]]; then
        mkdir -p "$(dirname "$target")"
        ln -s "$skills" "$target"
        echo "已链接  $target"
        continue
    fi
    if [[ -L "$target" || ! -d "$target" ]]; then
        echo "保留已有入口  $target" >&2
        continue
    fi

    # 项目已有自己的技能目录时只补缺项，不覆盖同名技能。
    for file in "$skills"/*/SKILL.md; do
        dir=${file%/SKILL.md}
        dest="$target/${dir##*/}"
        if [[ "$dest" -ef "$dir" ]]; then
            continue
        fi
        if [[ -e "$dest" || -L "$dest" ]]; then
            echo "保留已有技能  $dest" >&2
            continue
        fi
        ln -s "$dir" "$dest"
        echo "已链接  $dest"
    done
done
