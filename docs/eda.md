# EDA 扩展

[返回仓库首页](../README.md)

在技能仓库根目录执行 `bash scripts/setup-eda.sh`。脚本使用 Git、Bash 和 tar，初始化缺失的 CLI 子模块，从 GitHub 获取另外四个指定版本，再建立 Codex 入口。安装技能不会启动编辑器或安装 Python 依赖。

## 来源和版本

| 技能与对应源码 | 获取方式 | 用到的环境 |
| --- | --- | --- |
| [easyeda-cli](https://github.com/easyeda/easyeda-cli-skill/tree/0bbcd31e0903db6b4ca2db35129d8a68fea27bb0) | [Git 子模块](../.gitmodules) | 嘉立创 EDA 专业版或 EasyEDA Pro 内置 CLI |
| [modular-schematic-layout](https://github.com/Ausanx/modular-schematic-layout/tree/932e73cfd34d6ed25be62defc2454067d819fb2f/modular-schematic-layout) | 只提取同名子目录 | 排版规则可直接阅读 |
| [easyeda-schematic-review](https://github.com/easyeda/easyeda-schematic-review-skill/tree/9158d0ee061f625abb6438081d93ace17ceb7297) | 完整技能目录 | 离线用 Node.js 18+。CLI 模式用专业版 4.1.70+，连接已打开的编辑器另需 Bridge |
| [lceda-layout-skill](https://github.com/staystrongluo-eng/lceda-layout-skill/tree/19820c1b6177125ce4c8e8776cb2e4062ced101b) | 目录与 [PDF 环境说明补丁](../scripts/eda/lceda-layout-skill.patch) | Python，提取 PDF 时需要 pypdf |
| [lceda-pcb-automation](https://github.com/v0id-byte/lceda-pcb-automation/tree/8edf100a2abbc4928f33e6a9d5257c7d7bd1c307) | 目录与 [Linux 环境说明补丁](../scripts/eda/lceda-pcb-automation.patch) | Bash、Python 3.10+、requirements.txt 和专业版 CLI |

四个扩展的来源及提交号由 [sources.lock](../scripts/eda/sources.lock) 固定。重复执行会保留已有目录及其本地改动，不检查或替换已有版本。只需要 CLI 时可单独运行 `git submodule update --init -- .claude/skills/easyeda-cli`。

各工具沿用上游授权。CLI 和原理图审查工具随附 Apache-2.0，PCB 自动化工具随附 MIT。其余两份技能在锁定版本的安装目录中未附 LICENSE，分发前请核对上游授权。

## 离线审查示例

用随工具提供的 NE555 网表试跑。结果写入一个新临时目录，可以直接打开打印出的 `report.html` 路径。

```bash
review=.claude/skills/easyeda-schematic-review
out=$(mktemp -d)
node "$review/scripts/review.mjs" run --source file \
  --netlist "$review/tests/fixtures/projects/ne555.enet" \
  --mode quick --out "$out"
```

改用自己的文件时，替换 `--netlist` 路径，使用嘉立创 `.enet` 网表。快速模式执行规则检查，完整的原理图判断还需结合器件资料和电路用途。

## 布局和布线环境

只为需要的工具创建虚拟环境。下面的命令使用 uv，在各自目录执行，避免两套 Python 依赖互相影响。

```bash
(
  cd .claude/skills/lceda-layout-skill || exit 1
  uv venv .venv && uv pip install --python .venv/bin/python pypdf
)
(
  cd .claude/skills/lceda-pcb-automation || exit 1
  uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt
)
```

已有 `.venv` 时跳过创建。Linux 下使用 PCB 自动化工具时，先在终端设置编辑器路径和板级工作目录。

```bash
cd .claude/skills/lceda-pcb-automation
source .venv/bin/activate
export LCEDA_BIN="$(command -v lceda-pro)"
export LCEDA_WORK="$HOME/pcb-work/board-a"
mkdir -p "$LCEDA_WORK"
```

若 `LCEDA_BIN` 为空，改用已安装客户端的实际可执行文件路径。每块板使用独立的 `LCEDA_WORK`，按该技能的 `SKILL.md` 和 `examples/project.example.json` 配置真实工程信息。先在工程副本上试运行，分别核对保存结果、DRC、网表与导出文件。

## 离线回归

以下两组测试使用随附样例，在技能仓库根目录执行。

```bash
(cd .claude/skills/easyeda-schematic-review && node --test tests/rules.test.mjs)
(cd .claude/skills/lceda-layout-skill && python3 -B -m unittest discover -s tests)
```
