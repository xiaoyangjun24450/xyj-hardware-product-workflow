# 维护与演进

给修改 hw 系列 skill 的维护会话使用。项目进行中不修改 skill。

## 分层与依赖

| 层 | 内容 | 可以依赖 |
| --- | --- | --- |
| 编排层 | hardware-product：`SKILL.md`（规则、登记表）、`stages/` | 能力层、平台层 |
| 能力层 | hw-* skill | 平台层、工具层 |
| 平台层 | `hardware-product/shared/` | — |
| 工具层 | easyeda-cli 等工具 skill、`shared/scripts/` | — |

能力层 skill 不知道阶段，不点名其他能力 skill，只通过成果类型（conventions 第 7 节）和问题类型（第 8 节）与外部衔接。引用共享文件一律用相对路径 `../hardware-product/shared/`。

## skill 的写法

- frontmatter：`name` 用 `hw-` 加能力名，按能力命名，不按工具命名。`description` 以"用于……时"开头，只写触发场景和容易混淆的边界，不概括流程，500 字符以内。
- 正文开头：一句话说明能力；一行"必读：`../hardware-product/shared/conventions.md`"。
- 每个任务一节，标题 `## 任务：<任务名>`，先写契约五项（输入、输出、必需资料、验收检查、可能回报），再写做法。
- 正文超过约 150 行时，把大段参考资料移到 `references/`，在任务里写明什么时候读。工艺这类随项目变化的规则，一种一个文件，按项目画像加载。
- 模板放在产出它的 skill 的 `templates/` 下。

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

1. 在 `hardware-product/tests/` 写测试场景，用子 agent 跑一遍没有这项改动时的表现，记下失败之处，作为基线。基线没有失败，就不需要改。
2. 按上面的写法修改或新建。原位置的内容删除，只留调用，不能两处并存。
3. 登记：本体登记表加行或改格；新成果类型加入 conventions 第 7 节，新问题类型加入第 8 节和本体路由表。
4. 用子 agent 跑新场景和受影响的回归场景；改了 `shared/` 就跑全部场景。全部通过才算完成。
5. 改了脚本就运行 `python3 shared/scripts/test_check_status.py`。
6. 在 `CHANGELOG.md` 记下版本号、改动、原因和来源项目，然后 git 提交。

## 版本

整组 skill 共用一个版本号，记在 `hardware-product/CHANGELOG.md`。

- 改动整体结构：升主版本。
- 改契约、成果类型、问题类型或登记表：升次版本。
- 只改措辞、补充说明：升修订号。

项目中途遇到 skill 升级的处理方式，见本体 SKILL.md 的"skill 升级"一节。
