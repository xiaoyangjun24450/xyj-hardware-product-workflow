# 硬件产品设计 Skills

一套从产品想法到打样资料的硬件设计工作流。可以从用户流程开始，接着做选型、PCB、结构和装配，也可以单独核对一份接口说明或审查一张原理图。

**所有技能都在 [`skills/`](skills/) 中，每个技能只定义一次。** 支持自定义技能目录的工具可直接读取这个目录。使用固定入口的工具可以通过下方脚本接入同一份内容。

**第一次使用**从 [hardware-product](skills/hardware-product/SKILL.md) 开始。它在项目目录维护 `状态.md`，记录每份成果的版本、依据和确认情况。下次打开项目时，可以从上次确认的位置接着做。

[核心技能](#核心技能) · [EDA 扩展与离线示例](docs/eda.md) · [项目文件约定](skills/hardware-product/shared/project.md) · [维护指南](skills/hardware-product/shared/maintaining.md)

## 快速开始

以下命令使用 Bash、Git 和 Python 3.10+。只有链接项目时需要文件系统支持符号链接。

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

建议把设计资料放在单独的项目目录。从技能仓库根目录运行以下命令，为项目创建指向 `skills/` 的本地入口。默认同时接入 Codex 和 Claude Code。

```bash
bash scripts/link-project.sh "../桌面收纳盒"
```

也可以按工具指定一个或多个入口，路径相对于产品项目根目录。

| 场景 | 命令 |
| --- | --- |
| 只接入 Codex | `bash scripts/link-project.sh "../桌面收纳盒" .agents/skills` |
| 只接入 Claude Code | `bash scripts/link-project.sh "../桌面收纳盒" .claude/skills` |
| 其他工具 | `bash scripts/link-project.sh "../桌面收纳盒" .my-tool/skills`，替换成工具实际读取的目录 |
| 在技能仓库本身启用默认入口 | `bash scripts/link-project.sh .` |

新项目使用目录链接，新增技能会自动可见。如果目标已有技能目录，脚本只补缺失的技能链接，保留同名内容。此时新增技能后需再运行一次脚本。已有的目录链接若指向别处，脚本会跳过。保留仓库路径，避免把本机链接提交到产品仓库。

### 第一次使用

在工具中打开产品项目目录，发出第一条请求。

> 用 hardware-product 初始化桌面收纳盒项目。采用 FDM 打印，有外购件，无自制 PCB，无运动机构。先整理用户流程，等我确认后再做系统方案。

打开 `product.md` 查看用户流程草案，核对 `状态.md` 中的项目画像和版本。准备好后可以说“确认 product.md v1，继续做系统方案”。若只想了解进度，可以说“读取当前状态，列出过期成果和待确认项，不改文件”。

## 核心技能

| 我想做什么 | 技能入口 | 主要结果 |
| --- | --- | --- |
| 新建项目、接续迭代、准备交付 | [hardware-product](skills/hardware-product/SKILL.md) | 用户流程、系统方案、项目状态、整机方案和交付文档 |
| 选择电池、成品模组、线材或五金 | [hw-sourcing](skills/hw-sourcing/SKILL.md) | 外购件清单、单件描述、物理和电气接口 |
| 选择直接焊在自制板上的元件 | [hw-pcb-parts](skills/hw-pcb-parts/SKILL.md) | 板载元件清单、机械约束与引脚定义 |
| 绘制原理图、布局布线、导出制板资料 | [hw-pcb-layout](skills/hw-pcb-layout/SKILL.md) | EDA 工程、网表、BOM、Gerber、STEP |
| 分析运动、传力、回退和卡滞 | [hw-mechanism](skills/hw-mechanism/SKILL.md) | 运动定义、复核意见和验证方法 |
| 建立外购件和结构模型、准备打印 | [hw-cad-modeling](skills/hw-cad-modeling/SKILL.md) | STEP、GLB、3MF 和打印参数 |
| 制作装配指导或使用演示 | [hw-animation](skills/hw-animation/SKILL.md) | 可复现的动画、帧序列或交互演示 |
| 独立核查已有成果 | [hw-review](skills/hw-review/SKILL.md) | 逐项检查结果、证据、未验证项和修正建议 |

**按需准备工具。** 可复用同版 CAD，参数化建模首选 build123d。动画按交付目标选择 Blender 或其他展示工具。指定原生工程与目标切片仍须实际回读。嘉立创 EDA 按任务核实 CLI、MCP 或离线资料能完成的操作。可用 `bash scripts/eda/check-versions.sh` 离线检查工具来源，缺工具不阻塞独立工作。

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

按[通用约定](skills/hardware-product/shared/conventions.md)从已有输入开始。单项咨询、草稿预检和只读诊断可直接回答。正式项目按实际依赖并行推进，能力任务交回证据，主技能统一登记和确认。某个零件缺图只阻塞依赖它的决定。打印文件和动画按需交付。

| 项目中的位置 | 查什么 |
| --- | --- |
| `product.md`、`系统方案.md` | 已确认的使用需求与系统边界 |
| `状态.md` | 项目画像、成果版本、上游依赖和确认记录 |
| `外购件/`、`PCB/`、`结构/` | 选型资料、接口、设计文件和版本化模型 |
| `记录/回执/`、`记录/审核/` | 谁做了什么、检查证据和未决问题 |
| `交付/` | 整机 BOM、说明、动画和验证报告 |

例如，外购件描述从 v1 改为 v2 后，依赖旧描述的接口说明和模型需要复核。在**技能仓库根目录**运行以下只读检查，传入产品项目路径，可以找到遗漏的过期标记。

```bash
python3 skills/hardware-product/shared/scripts/check_status.py "../桌面收纳盒"
```

脚本核对登记、必要依赖、确认依据格式和部分文件条件。旧七列表仍可读，更新前按[项目登记与交接](skills/hardware-product/shared/project.md)复查原始依据并补列。退出码 0 不能证明设计质量、资料授权或实物配合。每个适用的必需项都要有可核对的通过证据。

## 维护仓库

- 在 [`skills/`](skills/) 下按 `<技能名>/SKILL.md` 维护内容。工具入口由 [link-project.sh](scripts/link-project.sh) 在本地创建。
- [`.gitignore`](.gitignore) 只放行根目录的仓库说明、配置、技能、脚本和文档。PCB 工程、模型、采购资料、项目记录、交付物和虚拟环境留在本机。技能自带的模板与测试样例随源码保留。
- 新增技能、更新依赖或调整模板时，参考[维护指南](skills/hardware-product/shared/maintaining.md)，在仓库根目录运行 `bash scripts/check.sh`。核心技能的变更记录见 [CHANGELOG](skills/hardware-product/CHANGELOG.md)。
