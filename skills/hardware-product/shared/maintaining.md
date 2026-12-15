# 维护与演进

从[仓库首页](../../../README.md)了解技能分工。日常项目执行中，把改进候选写在回执里。维护技能时，只提取能跨项目复用的规则。

## 分层与依赖

| 层 | 内容 | 可以依赖 |
| --- | --- | --- |
| 编排层 | hardware-product 的 [SKILL.md](../SKILL.md)、模板与参考资料 | 能力层、平台层 |
| 能力层 | hw-* skill | 平台层、工具层 |
| 平台层 | `hardware-product/shared/` | — |
| 工具层 | easyeda-cli 等工具 skill、`shared/scripts/` | — |

能力层不直接调用其他能力。通过[通用约定](conventions.md)第 7 节的成果类型和第 8 节的问题类型衔接。技能资源路径相对于各自的 `SKILL.md`，成果路径相对于产品项目根目录。

## skill 的写法

- frontmatter：`name` 用 `hw-` 加能力名，按能力命名，不按工具命名。`description` 以"用于……时"开头，只写触发场景和容易混淆的边界，不概括流程，500 字符以内。
- 正文开头：一句话说明能力；一行"必读：`../hardware-product/shared/conventions.md`"。
- 每个任务一节，标题 `## 任务：<任务名>`，先写契约五项（输入、输出、必需资料、验收检查、可能回报），再写做法。
- 正文超过约 150 行时，把大段参考资料移到 `references/`，在任务里写明什么时候读。工艺这类随项目变化的规则，一种一个文件，按项目画像加载。
- 共用模板放在 [hardware-product/templates/](../templates/)，专用模板放在对应技能的 `templates/` 下。正文按需链接模板和参考资料。

## 发现的改进放到哪里

| 情况 | 并入方式 |
| --- | --- |
| 固定的命令或转换，不需要判断 | `shared/scripts/` 下的脚本，用 `python3 <路径>` 调用 |
| 工具用法复杂，多个 skill 都要用 | 工具 skill |
| 已有 skill 职责内的新做法或新检查 | 该 skill 新增任务或验收检查 |
| 只在某类项目用到的规则 | 该 skill 的 `references/`，按项目画像加载 |
| 独立的设计判断，有自己的输入输出和检查，流程外也会单独用到 | 新能力 skill，并登记 |
| 两个 skill 总是一起调用、频繁交接 | 合并 |
| 只是某个项目的偏好 | 留在该项目的项目设置，不进 skill |

并入前先确认：换一个产品还成立吗？说不清的不进 skill。

## 集成步骤

1. 只在仓库根目录的 `skills/<名称>/` 维护技能。入口文件名为 `SKILL.md`，其中的 `name` 与目录名一致。工具专用入口由 [link-project.sh](../../../scripts/link-project.sh) 在本地生成。
2. 同步首页、编排层任务分工和 [check.sh](../../../scripts/check.sh) 的核心清单。新增成果类型时同步通用约定第 7 节，新增问题类型时同步第 8 节和编排层路由表。
3. 在仓库根目录执行 `bash scripts/check.sh`，核对入口、模板和状态检查脚本。用独立临时项目试跑受影响的任务，核对实际结果和写入范围。
4. 将可复用的变更写入[变更记录](../CHANGELOG.md)。检查 `git status --short --untracked-files=all`，只保留通用技能、文档、脚本和必要样例。项目资料、工作环境和生成结果留在本机。

### 状态检查负例

[电池审核样例](../tests/fixtures/review-电池/状态.md)故意把描述升到 v2，保留依赖 v1 的接口说明和模型。在仓库根目录运行下列命令，预期返回 1，并分别指出接口说明和几何都应标为过期。样例里的 STEP、GLB 是占位文件。

```bash
skill=skills/hardware-product
python3 "$skill/shared/scripts/check_status.py" "$skill/tests/fixtures/review-电池"
```

### 更新外部工具

CLI 由子模块提交号固定。其余工具的版本和子目录在 [sources.lock](../../../scripts/eda/sources.lock)，本地环境说明保存在旁边的补丁文件中。升级时核对上游差异、补丁和 [EDA 指南](../../../docs/eda.md)。在没有旧工具目录的新检出中运行安装脚本与离线回归，避免误用旧版本。保留已有工具目录内的本地改动和虚拟环境。

## 版本

整组 skill 共用一个版本号，记在 `hardware-product/CHANGELOG.md`。

- 改动整体结构：升主版本。
- 改契约、成果类型、问题类型或登记表：升次版本。
- 只改措辞、补充说明：升修订号。

项目中途遇到 skill 升级的处理方式，见本体 SKILL.md 的"skill 升级"一节。
