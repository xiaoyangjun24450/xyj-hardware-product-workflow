"""用正式模板和登记契约核对新旧项目。"""

import unittest
from pathlib import Path

from test_check_status import ProjectCase
import check_status

SKILL = Path(__file__).resolve().parents[2]
GEOMETRY = "外购件/电池/几何/v1/"
RECEIPT = "记录/回执/电池-v1.md"
REPORT = """对象：外购件/电池/几何/v1/ v1

## 验收检查

| 检查项 | 要求 | 结果 | 证据或说明 |
| --- | --- | --- | --- |
| 外形 | 必需 | 通过 | 检查记录第 1 页 |
| 试装 | 后置 | 未做 | 样件到货后试装，未验证前不放行生产 |
"""


class TestProject(ProjectCase):
    def setUp(self):
        super().setUp()
        self.conv = SKILL / "shared/conventions.md"
        self.template = (SKILL / "templates/status.md").read_text(encoding="utf-8")
        self.base_project()
        self.write(RECEIPT, REPORT)
        self.rows = [
            '| product.md | 用户流程 | v2 | 主控 | — | 2026-12-10 v2 用户 "确认流程 v2" | 有效 | 用户确认 |',
            '| 外购件/电池/文字描述.md | 外购件描述 | v1 | 选型 | product.md v2 | 2026-12-11 v1 用户 "确认电池 v1" | 有效 | 用户确认 |',
            '| 外购件/电池/接口说明.md | 接口说明 | v1 | 选型 | 外购件/电池/文字描述.md v1 | 2026-12-12 v1 用户 "确认接口 v1" | 有效 | 用户确认 |',
            f'| {GEOMETRY} | 外购件几何 | v1 | 建模 | 外购件/电池/接口说明.md v1 | 2026-12-13 v1 {RECEIPT} | 有效 | 自动检查 |',
        ]

    def check_rows(self):
        self.write("状态.md", self.template + "\n".join(self.rows) + "\n")
        return self.errors(self.run_check())

    def test_valid_project_with_deferred_trial(self):
        self.assertEqual(self.check_rows(), [])

    def test_legacy_status_still_finds_stale_inputs(self):
        results = check_status.check(SKILL / "tests/fixtures/review-电池", self.conv)
        self.assertEqual({e.item for e in self.errors(results)},
                         {"外购件/电池/接口说明.md", GEOMETRY})
        self.assertEqual(len(self.warnings(results)), 2)

    def test_header_typo_cannot_disable_checks(self):
        self.template = self.template.replace("确认类型", "确认方式")
        self.assertTrue(self.check_rows())

    def test_pending_draft_can_have_empty_approval(self):
        self.rows = ['| product.md | 用户流程 | v2 | 主控 | — | — | 待确认 ||']
        self.assertEqual(self.check_rows(), [])

    def test_approval_must_match_version_and_type(self):
        original = self.rows[0]
        for bad in ('?', '2026-12-10 v1 用户 "确认流程 v1"',
                    '2026-12-10 v2 用户 "继续"', '2026-12-10 v2 用户 "确认流程 v1"'):
            with self.subTest(bad=bad):
                self.rows[0] = original.replace('2026-12-10 v2 用户 "确认流程 v2"', bad)
                self.assertTrue(self.check_rows())
        self.rows[0] = original.replace("用户确认", "自动检查")
        self.assertTrue(self.check_rows())

    def test_missing_or_unrelated_evidence_is_rejected(self):
        (self.root / RECEIPT).unlink()
        self.assertTrue(self.check_rows())
        self.write(RECEIPT, REPORT.replace("外购件/电池/", "外购件/电机/"))
        self.assertTrue(self.check_rows())

    def test_frame_sequence_may_be_in_a_subdirectory(self):
        self.write("交付/使用演示/v1/frames/frame1.png", "仅测试目录结构")
        self.write("记录/审核/使用演示.md", REPORT.replace(GEOMETRY, "交付/使用演示/v1/"))
        self.rows.append('| 交付/使用演示/v1/ | 使用演示 | v1 | 动画 | product.md v2 | 2026-12-10 v1 记录/审核/使用演示.md | 有效 | 独立审核 |')
        self.assertEqual(self.check_rows(), [])

    def test_required_input_must_match_part(self):
        self.write("外购件/电机/文字描述.md", "版本：v1")
        self.rows.append(self.rows[1].replace("电池", "电机"))
        for ref in ("—", "外购件/电机/文字描述.md v1", "DEMO/M@1"):
            with self.subTest(ref=ref):
                original = self.rows[2]
                self.rows[2] = original.replace("外购件/电池/文字描述.md v1", ref)
                self.assertTrue(self.check_rows())
                self.rows[2] = original

    def test_report_needs_same_version_and_passing_evidence(self):
        for bad in ("", REPORT.replace(" v1", " v2"), REPORT.replace("检查记录第 1 页", "—"),
                    REPORT.replace("通过", "不适用"), REPORT.replace("通过", "不通过"),
                    REPORT.replace("后置", "必需"), REPORT.replace("未做", "不通过")):
            with self.subTest(bad=bad):
                self.write(RECEIPT, bad)
                self.assertTrue(self.check_rows())

    def test_empty_unpaired_and_placeholder_geometry(self):
        for filename in ["电池.step", "电池.glb"]:
            (self.root / GEOMETRY / filename).unlink()
            self.assertTrue(self.check_rows())
        self.write(GEOMETRY + "电池.step", "placeholder step")
        self.write(GEOMETRY + "电池.glb", "placeholder glb")
        self.assertEqual(sum("文件头" in e.message for e in self.check_rows()), 2)

    def test_report_must_identify_one_object_and_one_result(self):
        for bad in (REPORT + REPORT, "对象：主板 v1\n" + REPORT,
                    REPORT.replace("要求 | 结果", "结果 | 结果"),
                    REPORT + "## 验收检查\n| 另一个结论 |\n"):
            with self.subTest(bad=bad):
                self.write(RECEIPT, bad)
                self.assertTrue(self.check_rows())

    def test_hardware_version_does_not_mask_document_version(self):
        self.write("product.md", "硬件版本：v2\n版本：v3")
        self.assertTrue(self.check_rows())

    def test_independent_review_needs_actual_board_files(self):
        self.write("系统方案.md", "版本：v1")
        self.write("PCB/主板/板载元件清单.md", "版本：v1")
        self.write("PCB/主板/机械约束.md", "版本：v1")
        self.rows += [
            '| 系统方案.md | 系统方案 | v1 | 主控 | product.md v2 | 2026-12-10 v1 用户 "确认系统 v1" | 有效 | 用户确认 |',
            '| PCB/主板/板载元件清单.md | 板载元件清单 | v1 | 选型 | product.md v2、系统方案.md v1 | 2026-12-10 v1 用户 "确认清单 v1" | 有效 | 用户确认 |',
            '| PCB/主板/机械约束.md | 机械约束 | v1 | 选型 | PCB/主板/板载元件清单.md v1 | 2026-12-10 v1 用户 "确认约束 v1" | 有效 | 用户确认 |',
            '| PCB/主板/v1/ | PCB 输出 | v1 | 布板 | PCB/主板/板载元件清单.md v1、PCB/主板/机械约束.md v1 | 2026-12-10 v1 记录/审核/主板.md | 有效 | 独立审核 |',
        ]
        self.write("记录/审核/主板.md", REPORT.replace(GEOMETRY, "PCB/主板/v1/"))
        self.write("PCB/主板/v1/说明.md", "仅说明")
        self.assertEqual(len(self.check_rows()), 5)
        for name in ("主板.eprj3", "主板.step", "主板-netlist.md", "主板-BOM.csv", "gerber/铜层.gbr"):
            self.write("PCB/主板/v1/" + name, "仅测试存在性")
        self.assertEqual(self.check_rows(), [])

    def test_only_one_effective_directory_version(self):
        for ext, content in [("step", "ISO-10303-21;"), ("glb", "glTF")]:
            self.write(f"外购件/电池/几何/v2/电池.{ext}", content)
        self.write("记录/回执/电池-v2.md", REPORT.replace("v1", "v2"))
        self.rows.append(self.rows[-1].replace("v1", "v2").replace("接口说明.md v2", "接口说明.md v1"))
        self.assertTrue(any("同时有效" in e.message for e in self.check_rows()))
        self.rows[3] = self.rows[3].replace("有效", "过期")
        self.assertEqual(self.check_rows(), [])
