"""check_status.py 的测试。运行：python3 test_check_status.py"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_status  # noqa: E402

CONVENTIONS = """# 约定

## 7. 成果类型

| 类型 | 路径 | 版本方式 |
| --- | --- | --- |
| 用户流程 | `product.md` | 文本 |
| 外购件描述 | `外购件/<名称>/文字描述.md` | 文本 |
| 接口说明 | `外购件/<名称>/接口说明.md` | 文本 |
| 外购件几何 | `外购件/<名称>/几何/v<N>/` | 目录 |
| 交付文档 | `交付/整机BOM.md`、`交付/装配说明.md` | 文本 |

## 8. 问题类型
"""

HEADER = (
    "# 项目状态\n\n## 项目画像\n| 字段 | 值 |\n| --- | --- |\n| 外购件 | 有 |\n\n"
    "## 成果\n| 成果 | 类型 | 版本 | 产出方 | 基于 | 确认 | 状态 |\n"
    "| --- | --- | --- | --- | --- | --- | --- |\n"
)


class ProjectCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.conv = self.root / "conventions.md"
        self.conv.write_text(CONVENTIONS, encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text=""):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def mkdir(self, rel):
        (self.root / rel).mkdir(parents=True, exist_ok=True)

    def status(self, rows):
        self.write("状态.md", HEADER + "\n".join(rows) + "\n")

    def run_check(self):
        return check_status.check(self.root, self.conv)

    def errors(self, findings):
        return [f for f in findings if f.level == "错误"]

    def warnings(self, findings):
        return [f for f in findings if f.level == "提醒"]

    def base_project(self):
        """一个全部一致的小项目。"""
        self.write("product.md", "# 用户流程\n\n版本 / 状态：v2（2026-12-10）｜已确认\n")
        self.write("外购件/电池/文字描述.md", "# 电池\n版本：v1\n")
        self.write("外购件/电池/接口说明.md", "# 接口\n版本：v1\n")
        self.mkdir("外购件/电池/几何/v1")
        self.write("外购件/电池/几何/v1/电池.step", "ISO-10303-21;")
        self.write("外购件/电池/几何/v1/电池.glb", "glTF")
        return [
            '| product.md | 用户流程 | v2 | hardware-product:用户流程@2.0.0 | — | 2026-12-10 "确认" | 有效 |',
            '| 外购件/电池/文字描述.md | 外购件描述 | v1 | hw-sourcing:选型@2.0.0 | product.md v2 | 2026-12-11 "可以" | 有效 |',
            '| 外购件/电池/接口说明.md | 接口说明 | v1 | hw-sourcing:接口说明@2.0.0 | 外购件/电池/文字描述.md v1 | 2026-12-12 "可以" | 有效 |',
            '| 外购件/电池/几何/v1/ | 外购件几何 | v1 | hw-cad-modeling:外购件几何@2.0.0 | 外购件/电池/接口说明.md v1 | 2026-12-12 "可以" | 有效 |',
        ]


class TestCheck(ProjectCase):
    def test_consistent_project_has_no_findings(self):
        self.status(self.base_project())
        self.assertEqual(self.run_check(), [])

    def test_missing_file_is_error(self):
        rows = self.base_project()
        (self.root / "外购件/电池/接口说明.md").unlink()
        self.status(rows)
        errs = self.errors(self.run_check())
        self.assertTrue(any("外购件/电池/接口说明.md" == e.item and "不存在" in e.message for e in errs), errs)

    def test_text_version_mismatch_is_error(self):
        rows = self.base_project()
        self.write("外购件/电池/文字描述.md", "# 电池\n版本：v3\n")
        self.status(rows)
        errs = self.errors(self.run_check())
        self.assertTrue(any(e.item == "外购件/电池/文字描述.md" and "v3" in e.message for e in errs), errs)

    def test_valid_text_without_version_line_is_error(self):
        rows = self.base_project()
        self.write("外购件/电池/文字描述.md", "# 电池\n没有版本行\n")
        self.status(rows)
        errs = self.errors(self.run_check())
        self.assertTrue(any(w.item == "外购件/电池/文字描述.md" and "版本" in w.message for w in errs), errs)

    def test_directory_version_must_match_column(self):
        rows = self.base_project()
        rows[3] = rows[3].replace("| 外购件几何 | v1 |", "| 外购件几何 | v2 |")
        self.status(rows)
        errs = self.errors(self.run_check())
        self.assertTrue(any(e.item == "外购件/电池/几何/v1/" and "v2" in e.message for e in errs), errs)

    def test_upstream_new_version_makes_downstream_stale(self):
        rows = self.base_project()
        self.write("外购件/电池/接口说明.md", "# 接口\n版本：v2\n")
        rows[2] = rows[2].replace("| 接口说明 | v1 |", "| 接口说明 | v2 |")
        self.status(rows)
        errs = self.errors(self.run_check())
        self.assertTrue(any(e.item == "外购件/电池/几何/v1/" and "过期" in e.message for e in errs), errs)

    def test_stale_propagates_transitively(self):
        rows = self.base_project()
        self.write("外购件/电池/文字描述.md", "# 电池\n版本：v2\n")
        rows[1] = rows[1].replace("| 外购件描述 | v1 |", "| 外购件描述 | v2 |")
        rows[2] = rows[2].replace("| 有效 |", "| 过期 |")
        self.status(rows)
        errs = self.errors(self.run_check())
        items = {e.item for e in errs}
        self.assertNotIn("外购件/电池/接口说明.md", items)  # 已正确标为过期
        self.assertIn("外购件/电池/几何/v1/", items)  # 上游已过期，自己仍是有效

    def test_unregistered_upstream_is_error(self):
        rows = self.base_project()
        rows[2] = rows[2].replace("外购件/电池/文字描述.md v1", "外购件/电机/文字描述.md v1")
        self.status(rows)
        errs = self.errors(self.run_check())
        self.assertTrue(any("未登记" in e.message for e in errs), errs)

    def test_unknown_type_and_bad_path(self):
        rows = self.base_project()
        self.write("杂项/说明.md", "版本：v1\n")
        rows.append('| 杂项/说明.md | 外购件描述 | v1 | x | — | — | 待确认 |')
        self.write("外购件/电池/备注.md", "版本：v1\n")
        rows.append('| 外购件/电池/备注.md | 不存在的类型 | v1 | x | — | — | 待确认 |')
        self.status(rows)
        msgs = [e.message for e in self.errors(self.run_check())]
        self.assertTrue(any("路径不符合" in m for m in msgs), msgs)
        self.assertTrue(any("类型未定义" in m for m in msgs), msgs)

    def test_valid_requires_confirmation(self):
        rows = self.base_project()
        rows[0] = rows[0].replace('2026-12-10 "确认"', "—")
        self.status(rows)
        errs = self.errors(self.run_check())
        self.assertTrue(any(e.item == "product.md" and "确认" in e.message for e in errs), errs)

    def test_unknown_status_is_error(self):
        rows = self.base_project()
        rows[0] = rows[0].replace("| 有效 |", "| 已完成 |")
        self.status(rows)
        errs = self.errors(self.run_check())
        self.assertTrue(any(e.item == "product.md" and "状态" in e.message for e in errs), errs)

    def test_valid_on_unconfirmed_upstream_is_error(self):
        rows = self.base_project()
        rows[1] = rows[1].replace("| 有效 |", "| 待确认 |")
        self.status(rows)
        findings = self.run_check()
        self.assertTrue(any(w.item == "外购件/电池/接口说明.md" and "未确认" in w.message
                            for w in self.errors(findings)))

    def test_multiple_upstreams_and_cycle(self):
        rows = self.base_project()
        rows[1] = rows[1].replace("product.md v2", "product.md v2、外购件/电池/接口说明.md v1")
        self.status(rows)
        errs = self.errors(self.run_check())
        self.assertTrue(any("成环" in e.message for e in errs), errs)

    def test_missing_status_file(self):
        with self.assertRaises(FileNotFoundError):
            self.run_check()


class TestRealConventions(unittest.TestCase):
    def test_real_conventions_types_load(self):
        real = Path(__file__).resolve().parent.parent / "conventions.md"
        types = check_status.load_types(real)
        self.assertIn("结构几何", types)
        self.assertEqual(types["结构几何"].method, "目录")
        self.assertTrue(types["结构几何"].matches("结构/模型/v3/"))
        self.assertTrue(types["交付文档"].matches("交付/验证报告.md"))
        self.assertTrue(types["PCB 输出"].matches("PCB/主板/v1/"))
        self.assertFalse(types["外购件描述"].matches("外购件/电池/接口说明.md"))


class TestCli(ProjectCase):
    def test_exit_codes(self):
        self.status(self.base_project())
        self.assertEqual(check_status.main([str(self.root), "--conventions", str(self.conv)]), 0)
        (self.root / "product.md").unlink()
        self.assertEqual(check_status.main([str(self.root), "--conventions", str(self.conv)]), 1)
        os.remove(self.root / "状态.md")
        self.assertEqual(check_status.main([str(self.root), "--conventions", str(self.conv)]), 2)


if __name__ == "__main__":
    unittest.main()
