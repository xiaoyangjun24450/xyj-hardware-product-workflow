#!/usr/bin/env python3
"""核对 hardware-product 项目的 状态.md 与实际文件是否一致。

用法：python3 check_status.py <项目根目录> [--conventions <conventions.md>]

检查：成果类型与路径模式、文件或目录是否存在、文本里的版本行、目录的 v<N>、
状态取值、"有效"是否有确认记录、"基于"引用是否登记、上游变化后下游是否已标为过期
（含间接依赖）、依赖是否成环、有效成果是否基于未确认的上游。

退出码：0 没有错误；1 有错误；2 找不到 状态.md 或项目契约。
只检查登记、最低上游和基础文件条件，不证明工程合格或授权真实。
"""

import argparse
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

STATUSES = ("待确认", "有效", "过期")
EMPTY = {"", "—", "-", "无"}
TEXT_VERSION = re.compile(r"^\s*版本(?: *[/／] *状态)? *[:：] *v(\d+)", re.MULTILINE)
DIR_VERSION = re.compile(r"v(\d+)")
BASED_ON_ITEM = re.compile(r"^(.*\S)\s+v(\d+)$")


@dataclass
class Finding:
    level: str  # 错误 / 提醒
    item: str
    message: str

    def __str__(self):
        return f"{self.level}｜{self.item}｜{self.message}"


class ArtifactType:
    def __init__(self, name, patterns, method, required, approvals):
        self.name = name
        self.patterns = patterns
        self.method = method
        self.required = required
        self.approvals = approvals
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
    approval: str | None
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
    """读取同名二级标题下的表格，兼容旧版的数字章节编号。"""
    lines = text.splitlines()
    inside = False
    header, rows = None, []
    for line in lines:
        if line.startswith("## "):
            title = re.sub(r"^\d+\.\s*", "", line[3:].strip())
            if title == heading_keyword and header is not None:
                return None, []  # 重复章节可能藏有另一份结论，不任选其中一份
            inside = title == heading_keyword
            continue
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().removeprefix("|").removesuffix("|").split("|")]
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
    # 原入口仍可用，正式登记表已从通用规则拆到同目录的项目契约。
    if header is None and Path(conventions_path).name == "conventions.md":
        project = Path(conventions_path).with_name("project.md")
        text = project.read_text(encoding="utf-8")
        header, rows = _section_tables(text, "成果类型")
    if header is None:
        raise ValueError(f"{conventions_path} 里找不到“成果类型”表")
    types = {}
    for row in rows:
        name = _cell(header, row, "类型")
        path_cell = row[header.index("路径")] if "路径" in header else ""
        patterns = re.findall(r"`([^`]+)`", path_cell)
        required = _cell(header, row, "必要上游")
        approvals = _cell(header, row, "确认类型")
        types[name] = ArtifactType(name, patterns, _cell(header, row, "版本方式"),
                                   [] if required in EMPTY else required.split("、"),
                                   approvals.split("、") if approvals else [])
    return types


def _parse_rows(status_text, findings):
    header, raw_rows = _section_tables(status_text, "成果")
    rows = {}
    if header is None:
        findings.append(Finding("错误", "状态.md", "找不到“## 成果”表"))
        return rows
    columns = {"成果", "类型", "版本", "产出方", "基于", "确认", "状态"}
    # 只对原七列表兼容，防止新表的列名错误绕过确认类型检查。
    if len(header) != len(columns):
        columns.add("确认类型")
    if not columns.issubset(header) or len(set(header)) != len(header):
        findings.append(Finding("错误", "状态.md", "成果表缺少必要列或存在重复列"))
        return rows
    for raw in raw_rows:
        if len(raw) != len(header):
            findings.append(Finding("错误", "状态.md", "成果表行与表头列数不一致"))
            continue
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
        approval = _cell(header, raw, "确认类型") if "确认类型" in header else None
        row = Row(path, _cell(header, raw, "类型"), version,
                  _cell(header, raw, "状态"), _cell(header, raw, "确认"), approval, based_on)
        if path in rows:
            findings.append(Finding("错误", path, "同一成果登记了不止一行"))
            continue
        rows[path] = row
    return rows


def _check_confirmation(root, row, art_type, findings):
    if row.confirmation in EMPTY:
        findings.append(Finding("错误", row.path, "状态为有效，但没有确认记录"))
        return
    if row.approval is None:
        # 旧七列表没有显式类型，不能凭一句确认话推断已经做过独立审核。
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2} .+', row.confirmation):
            findings.append(Finding("错误", row.path, "旧版确认记录缺少日期或依据"))
        elif art_type.approvals:
            findings.append(Finding("提醒", row.path, "旧版确认记录需复查原始依据，更新时补确认类型"))
        return

    if row.approval not in art_type.approvals:
        findings.append(Finding("错误", row.path, f"确认类型应为 {' 或 '.join(art_type.approvals)}"))
        return
    parts = row.confirmation.split(maxsplit=2)
    if len(parts) != 3 or parts[1] != f"v{row.version}":
        findings.append(Finding("错误", row.path, "确认记录须含日期、本版 vN 和依据"))
        return
    try:
        date.fromisoformat(parts[0])
    except ValueError:
        findings.append(Finding("错误", row.path, "确认日期无效"))

    evidence = parts[2]
    if row.approval == "用户确认":
        match = re.fullmatch(r'(.+) ["“](.+)["”]', evidence)
        if not match or match[1].strip() in EMPTY:
            findings.append(Finding("错误", row.path, "用户确认须有确认人和带引号的原文片段"))
            return
        quote = match[2].strip().rstrip("。！!")
        versions = re.findall(r"v(\d+)", quote)
        if quote in EMPTY or quote in ("继续", "下一步", "?", "？") or (versions and str(row.version) not in versions):
            findings.append(Finding("错误", row.path, "用户确认原文未指向本版成果"))
        return

    directory = "记录/审核" if row.approval == "独立审核" else "记录/回执"
    record = root / evidence
    if (record.parent != root / directory or record.suffix != ".md"
            or not record.resolve().is_relative_to(root.resolve()) or not record.is_file()):
        findings.append(Finding("错误", row.path, f"缺少 {directory} 下的确认依据"))
        return
    _check_report(record, row, findings)


def _check_report(record, row, findings):
    text = record.read_text(encoding="utf-8")
    objects = [line.strip() for line in text.splitlines() if line.strip().startswith("对象：")]
    if objects != [f"对象：{row.path} v{row.version}"]:
        findings.append(Finding("错误", row.path, "确认依据没有对应的对象及版本"))
    header, checks = _section_tables(text, "验收检查")
    columns = {"检查项", "要求", "结果", "证据或说明"}
    if not checks or len(header) != len(set(header)) or not columns.issubset(header):
        findings.append(Finding("错误", row.path, "确认依据缺少验收检查表或检查项"))
        return
    has_required_pass = False
    for check in checks:
        item = _cell(header, check, "检查项")
        kind = _cell(header, check, "要求")
        result = _cell(header, check, "结果")
        reason = _cell(header, check, "证据或说明")
        if (len(check) != len(header) or item in EMPTY or reason in EMPTY
                or kind not in ("必需", "后置") or result not in ("通过", "未做", "不通过", "不适用")):
            findings.append(Finding("错误", row.path, f"检查项“{item}”缺少有效判定或证据说明"))
        elif result == "不通过" or (kind == "必需" and result == "未做"):
            findings.append(Finding("错误", row.path, f"检查项“{item}”{result}，不能生效"))
        elif kind == "必需" and result == "通过":
            has_required_pass = True
    if not has_required_pass:
        findings.append(Finding("错误", row.path, "没有通过的必需检查项"))


def _check_files(target, row, findings):
    # 只筛掉空交付、缺少配对文件和明显占位内容，精度及实际配合仍需回读。
    files = []
    for path in target.rglob("*"):
        if path.is_symlink():
            continue
        if path.is_file():
            if path.stat().st_size:
                files.append(path)
            elif path.suffix in (".step", ".glb"):
                findings.append(Finding("错误", row.path, f"{path.name} 为空文件"))
    if not files:
        findings.append(Finding("错误", row.path, "有效成果目录没有非空文件"))
        return
    if row.type_name == "PCB 输出":
        name = target.parent.name
        for filename in (f"{name}.eprj3", f"{name}-netlist.md", f"{name}-BOM.csv", f"{name}.step"):
            if target / filename not in files:
                findings.append(Finding("错误", row.path, f"缺少非空的 {filename}"))
        if not any(target / "gerber" in p.parents for p in files):
            findings.append(Finding("错误", row.path, "gerber/ 中缺少制板文件"))
    if row.type_name == "打印文件" and target / "打印参数.md" not in files:
        findings.append(Finding("错误", row.path, "缺少打印参数.md"))
    if row.type_name == "装配指导" and target / "步骤说明.md" not in files:
        findings.append(Finding("错误", row.path, "缺少步骤说明.md"))
    if row.type_name not in ("外购件几何", "结构几何"):
        return
    steps = {p.with_suffix("") for p in files if p.suffix == ".step"}
    glbs = {p.with_suffix("") for p in files if p.suffix == ".glb"}
    if not steps or steps != glbs:
        findings.append(Finding("错误", row.path, "逐件 STEP 与 GLB 缺失或未同名配对"))
    for path in files:
        signature = {".step": b"ISO-10303-21;", ".glb": b"glTF"}.get(path.suffix)
        if signature:
            with path.open("rb") as stream:
                if not stream.read(64).lstrip().startswith(signature):
                    findings.append(Finding("错误", row.path, f"{path.name} 文件头不符"))


def _check_row(root, row, types, findings):
    art_type = types.get(row.type_name)
    if art_type is None:
        findings.append(Finding("错误", row.path, f"类型未定义：“{row.type_name}”"))
    elif not art_type.matches(row.path):
        findings.append(Finding("错误", row.path, f"路径不符合类型“{row.type_name}”的路径模式"))

    if row.status not in STATUSES:
        findings.append(Finding("错误", row.path, f"状态只能是 {' / '.join(STATUSES)}，现在是“{row.status}”"))
    if row.status == "有效" and art_type:
        _check_confirmation(root, row, art_type, findings)

    is_dir = row.path.endswith("/") or (art_type is not None and art_type.method == "目录")
    target = root / row.path
    if not target.resolve().is_relative_to(root.resolve()):
        findings.append(Finding("错误", row.path, "成果路径超出项目目录"))
        return
    if is_dir:
        if not target.is_dir():
            findings.append(Finding("错误", row.path, "目录不存在"))
        elif row.status == "有效":
            _check_files(target, row, findings)
        m = DIR_VERSION.fullmatch(target.name)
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
        findings.append(Finding("错误" if row.status == "有效" else "提醒", row.path, "文件开头没有“版本：vN”行，无法核对版本"))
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


def _check_required_inputs(row, required, rows, findings):
    # 只把同一零件或板的专属成果计入必要上游，避免误借另一件的同名类型。
    inputs = set()
    for ref, _ in row.based_on:
        if ref not in rows:
            continue
        if row.path.startswith(("外购件/", "PCB/")) and ref.startswith(("外购件/", "PCB/")):
            if ref.split("/")[:2] != row.path.split("/")[:2]:
                continue
        inputs.add(rows[ref].type_name)
    for name in required:
        if name not in inputs:
            findings.append(Finding("错误", row.path, f"缺少必要上游：{name}"))


def _check_dependencies(rows, types, findings):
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

    active_dirs = {}
    for path, row in rows.items():
        art_type = types.get(row.type_name)
        if row.status == "有效" and art_type and art_type.method == "目录":
            owner = Path(path).parent
            if owner in active_dirs:
                findings.append(Finding("错误", path, f"与 {active_dirs[owner]} 同时有效，请核对当前版本"))
            active_dirs[owner] = path
        for ref, ver in row.based_on:
            if ref not in rows:
                findings.append(Finding("错误", path, f"“基于”的 {ref} v{ver} 未登记"))
        reasons = stale_reasons(path)
        if reasons and row.status != "过期":
            findings.append(Finding("错误", path, "应标为过期：" + "；".join(reasons)))
        if row.status == "有效" and not reasons:
            if art_type:
                _check_required_inputs(row, art_type.required, rows, findings)
            for ref, ver in row.based_on:
                up = rows.get(ref)
                if up is not None and up.status == "待确认":
                    findings.append(Finding("错误", path, f"上游 {ref} v{ver} 尚未确认"))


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
    _check_dependencies(rows, types, findings)
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="核对 hardware-product 项目的 状态.md")
    parser.add_argument("project_root")
    parser.add_argument("--conventions",
                        default=str(Path(__file__).resolve().parent.parent / "project.md"))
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
