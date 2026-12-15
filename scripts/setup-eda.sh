#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ ! -f .claude/skills/easyeda-cli/SKILL.md ]]; then
    git submodule update --init -- .claude/skills/easyeda-cli
fi

# 在临时目录展开指定提交，补丁成功后再移入技能目录。
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
git init -q --bare "$temp/repo"

# 每行依次是技能名、GitHub 仓库、提交号、可选的仓库内子目录。
while read -r name source revision subdir; do
    dest=".claude/skills/$name"
    if [[ -e "$dest" || -L "$dest" ]]; then
        echo "保留已有目录，跳过下载与补丁  $dest"
    else
        echo "安装  $name @ $revision"
        git -C "$temp/repo" fetch -q --depth=1 "https://github.com/$source.git" "$revision"
        mkdir "$temp/$name"
        git -C "$temp/repo" archive "$revision:$subdir" | tar -x -C "$temp/$name"
        patch_file="$PWD/scripts/eda/$name.patch"
        if [[ -f "$patch_file" ]]; then
            git -C "$temp/$name" apply --no-index "$patch_file"
        fi
        test -f "$temp/$name/SKILL.md"
        mv "$temp/$name" "$dest"
    fi

    link=".agents/skills/$name"
    if [[ ! -e "$link" && ! -L "$link" ]]; then
        ln -s "../../$dest" "$link"
    fi
    if [[ ! -f "$dest/SKILL.md" || ! "$link" -ef "$dest" ]]; then
        echo "请检查技能目录和链接  $dest  $link" >&2
        exit 1
    fi
done < scripts/eda/sources.lock
