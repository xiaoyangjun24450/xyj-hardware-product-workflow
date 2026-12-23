#!/usr/bin/env bash
# 仅报告版本和补丁线索，不安装、修复或运行第三方工具。
set -euo pipefail
cd "$(dirname "$0")/../.."

report_eda_version() {
    local name=$1 expected=$2 dir="skills/$1" patch="$PWD/scripts/eda/$1.patch"
    local actual="" evidence=""
    if [[ ! -f "$dir/SKILL.md" ]]; then
        echo "$name  缺少入口，锁定 $expected"
        return
    fi

    # 普通目录里的 git rev-parse 会返回父仓库的 HEAD，不能当作工具版本。
    if [[ -e "$dir/.git" ]]; then
        evidence="Git HEAD"
        actual=$(git -C "$dir" rev-parse --verify HEAD 2>/dev/null || true)
    elif [[ -f "$dir/.workflow-revision" && ! -L "$dir/.workflow-revision" ]]; then
        evidence="安装记录"
        actual=$(head -n 1 "$dir/.workflow-revision")
    fi
    if [[ ! "$actual" =~ ^[0-9a-f]{40}$ ]]; then
        echo "$name  来源版本未知，锁定 $expected"
    elif [[ "$actual" == "$expected" ]]; then
        echo "$name  $evidence 与锁定提交一致 $actual"
    else
        echo "$name  $evidence 为 $actual，与锁定提交 $expected 不同"
    fi

    # 补丁单独更新时，初始来源版本仍可能相同。反向试检只读当前内容。
    if [[ -f "$patch" ]]; then
        if git -C "$dir" apply --no-index --check --reverse "$patch" 2>/dev/null; then
            echo "  检出当前补丁内容"
        else
            echo "  当前补丁未应用或内容有差异，请核对"
        fi
    fi
}

report_eda_version easyeda-cli "$(git rev-parse --verify HEAD:skills/easyeda-cli)"
while read -r name source revision subdir; do
    report_eda_version "$name" "$revision"
done < scripts/eda/sources.lock
