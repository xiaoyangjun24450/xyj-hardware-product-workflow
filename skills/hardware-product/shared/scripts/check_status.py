#!/usr/bin/env python3
"""核对 hardware-product 项目的 状态.md 与实际文件是否一致。

用法：python3 check_status.py <项目根目录> [--conventions <conventions.md>]

检查：成果类型与路径模式、文件或目录是否存在、文本里的版本行、目录的 v<N>、
状态取值、"有效"是否有确认记录、"基于"引用是否登记、上游变化后下游是否已标为过期
（含间接依赖）、依赖是否成环、有效成果是否基于未确认的上游。

退出码：0 没有错误；1 有错误；2 找不到 状态.md 或 conventions.md。
只做机械核对，不判断设计是否合理。
"""

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

STATUSES = ("待确认", "有效", "过期")
EMPTY = {"", "—", "-", "无"}
TEXT_VERSION = re.compile(r"版本[^:：\n]{0,12}[:：]\s*v(\d+)")
DIR_VERSION = re.compile(r"(?:^|/)v(\d+)(?:/|$)")
BASED_ON_ITEM = re.compile(r"^(.*\S)\s+v(\d+)$")


@dataclass
class Finding:
    level: str  # 错误 / 提醒
    item: str
    message: str

    def __str__(self):
        return f"{self.level}｜{self.item}｜{self.message}"


class ArtifactType:
    def __init__(self, name, patterns, method):
        self.name = name
        self.patterns = patterns
        self.method = method
        self._regexes = [_pattern_regex(p) for p in patterns]

    def matches(self, path):
        p = path.rstrip("/")
        return any(r.fullmatch(p) for r in self._regexes)


@dataclass
class Row:
    path: str
    type_name: str
    version: int | None
    status: str
    confirmation: str
    based_on: list = field(default_factory=list)  # [(path, version)]


def _pattern_regex(pattern):
    out = []
    for part in re.split(r"(<[^>]+>)", pattern.rstrip("/")):
        if part == "<N>":
            out.append(r"\d+")
        elif part.startswith("<") and part.endswith(">"):
            out.append(r"[^/]+")
        else:
            out.append(re.escape(part))
    return re.compile("".join(out))


def _section_tables(text, heading_keyword):
    """返回标题含关键字的二级标题下的表格行（不含表头和分隔行），以及表头。"""
    lines = text.splitlines()
    inside = False
    header, rows = None, []
    for line in lines:
        if line.startswith("## "):
            if inside:
                break
            inside = heading_keyword in line
            continue
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
        elif all(set(c) <= set("-: ") for c in cells):
            continue
        else:
            rows.append(cells)
    return header, rows


def _cell(header, row, name):
    try:
        value = row[header.index(name)]
    except (ValueError, IndexError):
        return ""
    return value.strip().strip("`").strip()


def load_types(conventions_path):
    text = Path(conventions_path).read_text(encoding="utf-8")
    header, rows = _section_tables(text, "成果类型")
    if header is None:
        raise ValueError(f"{conventions_path} 里找不到“成果类型”表")
    types = {}
    for row in rows:
        name = _cell(header, row, "类型")
        path_cell = row[header.index("路径")] if "路径" in header else ""
        patterns = re.findall(r"`([^`]+)`", path_cell)
        types[name] = ArtifactType(name, patterns, _cell(header, row, "版本方式"))
    return types


def _parse_rows(status_text, findings):
    header, raw_rows = _section_tables(status_text, "成果")
    rows = {}
    if header is None:
        findings.append(Finding("错误", "状态.md", "找不到“## 成果”表"))
        return rows
    for raw in raw_rows:
        path = _cell(header, raw, "成果")
        version_text = _cell(header, raw, "版本")
        m = re.fullmatch(r"v(\d+)", version_text)
        version = int(m.group(1)) if m else None
        if version is None:
            findings.append(Finding("错误", path, f"版本应写成 vN，现在是“{version_text}”"))
        based_on = []
        for item in re.split(r"[、,，;；]", _cell(header, raw, "基于")):
            item = item.strip().strip("`").strip()
            if item in EMPTY:
                continue
            bm = BASED_ON_ITEM.match(item)
            if not bm:
                findings.append(Finding("错误", path, f"“基于”应写成 <成果路径> vN，现在是“{item}”"))
                continue
            based_on.append((bm.group(1).strip("`"), int(bm.group(2))))
        row = Row(path, _cell(header, raw, "类型"), version,
                  _cell(header, raw, "状态"), _cell(header, raw, "确认"), based_on)
        if path in rows:
            findings.append(Finding("错误", path, "同一成果登记了不止一行"))
            continue
        rows[path] = row
    return rows


def _check_row(root, row, types, findings):
    art_type = types.get(row.type_name)
    if art_type is None:
        findings.append(Finding("错误", row.path, f"类型未定义：“{row.type_name}”"))
    elif not art_type.matches(row.path):
        findings.append(Finding("错误", row.path, f"路径不符合类型“{row.type_name}”的路径模式"))

    if row.status not in STATUSES:
        findings.append(Finding("错误", row.path, f"状态只能是 {' / '.join(STATUSES)}，现在是“{row.status}”"))
    if row.status == "有效" and row.confirmation in EMPTY:
        findings.append(Finding("错误", row.path, "状态为有效，但没有确认记录"))

    is_dir = row.path.endswith("/") or (art_type is not None and art_type.method == "目录")
    target = root / row.path
    if is_dir:
        if not target.is_dir():
            findings.append(Finding("错误", row.path, "目录不存在"))
        m = None
        for m in DIR_VERSION.finditer(row.path):
            pass
        if m is None:
            findings.append(Finding("错误", row.path, "目录路径里缺少 v<N>"))
        elif row.version is not None and int(m.group(1)) != row.version:
            findings.append(Finding("错误", row.path,
                                    f"目录是 v{m.group(1)}，登记的版本是 v{row.version}"))
        return
    if not target.is_file():
        findings.append(Finding("错误", row.path, "文件不存在"))
        return
    head = "\n".join(target.read_text(encoding="utf-8", errors="replace").splitlines()[:20])
    tm = TEXT_VERSION.search(head)
    if tm is None:
        findings.append(Finding("提醒", row.path, "文件开头没有“版本：vN”行，无法核对版本"))
    elif row.version is not None and int(tm.group(1)) != row.version:
        findings.append(Finding("错误", row.path,
                                f"文件里写的是 v{tm.group(1)}，登记的是 v{row.version}"))


def _cycle_nodes(rows):
    cyclic, state, stack = set(), {}, []

    def visit(path):
        state[path] = "visiting"
        stack.append(path)
        for ref, _ in rows[path].based_on:
            if ref not in rows:
                continue
            if state.get(ref) == "visiting":
                cyclic.update(stack[stack.index(ref):])
            elif ref not in state:
                visit(ref)
        stack.pop()
        state[path] = "done"

    for path in rows:
        if path not in state:
            visit(path)
    return cyclic


def _check_dependencies(rows, findings):
    cyclic = _cycle_nodes(rows)
    for path in sorted(cyclic):
        findings.append(Finding("错误", path, "依赖成环：“基于”最终又引用了自己"))

    memo = {}

    def stale_reasons(path):
        if path in memo:
            return memo[path]
        reasons = []
        if path not in cyclic:
            for ref, ver in rows[path].based_on:
                up = rows.get(ref)
                if up is None:
                    continue
                if up.version is not None and up.version != ver:
                    reasons.append(f"{ref} 已是 v{up.version}，本成果基于 v{ver}")
                elif up.status == "过期" or (ref not in cyclic and stale_reasons(ref)):
                    reasons.append(f"{ref} v{ver} 已过期")
        memo[path] = reasons
        return reasons

    for path, row in rows.items():
        for ref, ver in row.based_on:
            if ref not in rows:
                findings.append(Finding("错误", path, f"“基于”的 {ref} v{ver} 未登记"))
        reasons = stale_reasons(path)
        if reasons and row.status != "过期":
            findings.append(Finding("错误", path, "应标为过期：" + "；".join(reasons)))
        if row.status == "有效" and not reasons:
            for ref, ver in row.based_on:
                up = rows.get(ref)
                if up is not None and up.status == "待确认":
                    findings.append(Finding("提醒", path, f"上游 {ref} v{ver} 尚未确认"))


def check(project_root, conventions_path):
    root = Path(project_root)
    status_path = root / "状态.md"
    if not status_path.is_file():
        raise FileNotFoundError(f"找不到 {status_path}")
    if not Path(conventions_path).is_file():
        raise FileNotFoundError(f"找不到 {conventions_path}")
    types = load_types(conventions_path)
    findings = []
    rows = _parse_rows(status_path.read_text(encoding="utf-8"), findings)
    for row in rows.values():
        _check_row(root, row, types, findings)
    _check_dependencies(rows, findings)
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="核对 hardware-product 项目的 状态.md")
    parser.add_argument("project_root")
    parser.add_argument("--conventions",
                        default=str(Path(__file__).resolve().parent.parent / "conventions.md"))
    args = parser.parse_args(argv)
    try:
        findings = check(args.project_root, args.conventions)
    except FileNotFoundError as exc:
        print(f"错误｜{exc}")
        return 2
    for f in sorted(findings, key=lambda f: (f.level != "错误", f.item)):
        print(f)
    errors = sum(f.level == "错误" for f in findings)
    print(f"共 {len(findings)} 条：错误 {errors} 条，提醒 {len(findings) - errors} 条")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
