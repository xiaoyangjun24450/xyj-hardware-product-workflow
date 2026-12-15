# 硬件产品设计 Skills

用 Claude Code 或 Codex 把产品想法逐步整理成可打样的设计资料。可以从用户流程开始，接着做选型、PCB、结构和装配，也可以单独核对一份接口说明或审查一张原理图。

**第一次使用**从 [hardware-product](.claude/skills/hardware-product/SKILL.md) 开始。它在项目目录维护 `状态.md`，记录每份成果的版本、依据和确认情况。下次打开项目时，可以从上次确认的位置接着做。

[核心技能](#核心技能) · [EDA 扩展与离线示例](docs/eda.md) · [项目文件约定](.claude/skills/hardware-product/shared/conventions.md) · [维护指南](.claude/skills/hardware-product/shared/maintaining.md)

## 快速开始

以下命令适用于支持符号链接的 Bash 环境。准备 Git 和 Python 3.10+ 即可运行核心检查。

```bash
git clone --recurse-submodules https://github.com/xiaoyangjun24450/xyj-hardware-product-workflow.git
cd xyj-hardware-product-workflow
bash scripts/check.sh
```

仓库自带 **8 个核心技能**。递归克隆还会取得 `easyeda-cli` 子模块。需要完整的 **5 个 EDA 工具**时，在仓库根目录运行以下命令。已有的普通克隆也可用它补齐子模块。

```bash
bash scripts/setup-eda.sh
bash scripts/check.sh
```

### 给一个产品项目启用技能

建议把设计资料放在单独的项目目录。下例会创建目录并将本地已有的技能链接到该项目，已有同名入口会保留。

```bash
bash scripts/link-project.sh "../桌面收纳盒"
cd "../桌面收纳盒"
```

在这个目录打开 Codex 或 Claude Code，发出第一条请求。

> 用 hardware-product 初始化桌面收纳盒项目。采用 FDM 打印，有外购件，无自制 PCB，无运动机构。先整理用户流程，等我确认后再做系统方案。

打开 `product.md` 查看用户流程草案，核对 `状态.md` 中的项目画像和版本。准备好后可以说“确认 product.md v1，继续做系统方案”。若只想了解进度，可以说“读取当前状态，列出过期成果和待确认项，不改文件”。

链接指向本机技能仓库，需保留仓库路径。后来增加技能时，重新运行链接命令即可。其他开发者在自己的机器上重新链接，避免将本机绝对路径纳入产品仓库。

## 核心技能

| 我想做什么 | 技能入口 | 主要结果 |
| --- | --- | --- |
| 新建项目、接续迭代、准备交付 | [hardware-product](.claude/skills/hardware-product/SKILL.md) | 用户流程、系统方案、项目状态、整机方案和交付文档 |
| 选择电池、成品模组、线材或五金 | [hw-sourcing](.claude/skills/hw-sourcing/SKILL.md) | 外购件清单、单件描述、物理和电气接口 |
| 选择直接焊在自制板上的元件 | [hw-pcb-parts](.claude/skills/hw-pcb-parts/SKILL.md) | 板载元件清单、机械约束与引脚定义 |
| 绘制原理图、布局布线、导出制板资料 | [hw-pcb-layout](.claude/skills/hw-pcb-layout/SKILL.md) | EDA 工程、网表、BOM、Gerber、STEP |
| 分析运动、传力、回退和卡滞 | [hw-mechanism](.claude/skills/hw-mechanism/SKILL.md) | 运动定义、复核意见和验证方法 |
| 建立外购件和结构模型、准备打印 | [hw-cad-modeling](.claude/skills/hw-cad-modeling/SKILL.md) | STEP、GLB、3MF 和打印参数 |
| 制作装配指导或使用演示 | [hw-animation](.claude/skills/hw-animation/SKILL.md) | Blender 场景、视频或帧序列 |
| 独立核查已有成果 | [hw-review](.claude/skills/hw-review/SKILL.md) | 逐项检查结果、证据、未验证项和修正建议 |

**按需准备工具。** 参数化建模使用 build123d，制作打印文件需要目标切片软件，动画使用 Blender。编辑嘉立创 EDA 专业版工程需要带 CLI 的桌面客户端。只整理需求、核对资料或运行核心检查时可跳过这些软件。

## EDA 工具怎么选

| 任务 | 工具 |
| --- | --- |
| 查编辑器 API、打开工程、导出数据 | `easyeda-cli` |
| 调整原理图分区、连线和视觉层次 | `modular-schematic-layout` |
| 只读审查原理图，生成 HTML 报告 | `easyeda-schematic-review` |
| 按器件手册和工艺要求规划布局、审板 | `lceda-layout-skill` |
| 在工程副本上试布线、检查 DRC、复核网表和生产文件 | `lceda-pcb-automation` |

第一次试用可运行 [NE555 离线审查示例](docs/eda.md#离线审查示例)，不需要连接编辑器。各工具的来源、版本和依赖见 [EDA 指南](docs/eda.md)。

## 项目如何接续

`hardware-product` 根据项目画像选择适用的步骤。各 `hw-*` 技能完成当前任务后返回回执，由主技能统一登记。单独调用某个能力时，只完成这项请求。

| 项目中的位置 | 查什么 |
| --- | --- |
| `product.md`、`系统方案.md` | 已确认的使用需求与系统边界 |
| `状态.md` | 项目画像、成果版本、上游依赖和确认记录 |
| `外购件/`、`PCB/`、`结构/` | 选型资料、接口、设计文件和版本化模型 |
| `记录/回执/`、`记录/审核/` | 谁做了什么、检查证据和未决问题 |
| `交付/` | 整机 BOM、说明、动画和验证报告 |

例如，外购件描述从 v1 改为 v2 后，依赖旧描述的接口说明和模型需要复核。在**产品项目根目录**运行以下只读检查，可以找到遗漏的过期标记。

```bash
python3 .agents/skills/hardware-product/shared/scripts/check_status.py .
```

脚本核对路径、版本和依赖关系。设计质量、实物配合和功能表现仍需各自的验证证据。

## 维护仓库

- 在 [`.claude/skills/`](.claude/skills/) 维护技能内容。[`.agents/skills/`](.agents/skills/) 通过相对符号链接共用同一份文件。
- [`.gitignore`](.gitignore) 只放行根目录的仓库说明、配置、技能、脚本和文档。PCB 工程、模型、采购资料、项目记录、交付物和虚拟环境留在本机。技能自带的模板与测试样例随源码保留。
- 新增技能、更新依赖或调整模板时，参考[维护指南](.claude/skills/hardware-product/shared/maintaining.md)，在仓库根目录运行 `bash scripts/check.sh`。核心技能的变更记录见 [CHANGELOG](.claude/skills/hardware-product/CHANGELOG.md)。
