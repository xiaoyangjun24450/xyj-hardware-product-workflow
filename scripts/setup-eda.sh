#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# 只初始化空的子模块，避免重置已切换版本或正在修改的 CLI。
cli=skills/easyeda-cli
if [[ ! -L "$cli" && ( ! -e "$cli" || -z "$(ls -A "$cli")" ) ]]; then
    git submodule update --init -- "$cli"
fi
if [[ ! -f "$cli/SKILL.md" ]]; then
    echo "保留已有入口，请检查 $cli/SKILL.md" >&2
    exit 1
fi

# 在临时目录展开指定提交，补丁成功后再移入技能目录。
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
git init -q --bare "$temp/repo"

# 每行依次是技能名、GitHub 仓库、提交号、可选的仓库内子目录。
while read -r name source revision subdir; do
    dest="skills/$name"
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
        # 归档不含 .git，留下本次安装来源。后续检查不会改写旧目录。
        record="$temp/$name/.workflow-revision"
        if [[ -e "$record" || -L "$record" ]]; then
            echo "归档已占用版本记录路径  $record" >&2
            exit 1
        fi
        echo "$revision" > "$record"
        mv "$temp/$name" "$dest"
    fi

    if [[ ! -f "$dest/SKILL.md" ]]; then
        echo "请检查技能目录  $dest" >&2
        exit 1
    fi
done < scripts/eda/sources.lock

bash scripts/eda/check-versions.sh
