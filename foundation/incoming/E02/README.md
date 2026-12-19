# E02 独立验收与使用说明｜交付说明

- **任务号**：E02（PHC 管桩第 5 批，独立验收与使用说明）
- **交付状态**：**待审**（未自行判为已完成；最终判定由主审/Codex 复审）
- **交付目录**：`D:\My Python\结构计算程序\foundation\incoming\E02\`（该目录位于被 `foundation/.gitignore` 忽略的 `incoming/` 下，仅本地保存）
- **被测基线**：分支 `develop`，HEAD `abb25ba0de9d0b57b5a4781ae7133a3d43b27e75`（docs: 记录 E01 集成提交号与双远端推送核验）；E01 集成功能提交 `5c39a0c`；R5 第一阶段 `3087318`
- **执行边界**：只读运行正式代码，未修改任何正式代码、数据、测试或其他任务包；未切分支、未提交、未推送、未改公共进度表
- **验证环境**：Windows（本机），Python 3.12.0（`D:\Program Files\Python\python.exe`），UTF-8（`PYTHONIOENCODING=utf-8`），仅标准库；验证日期 2026-12-19

## 输入版本与页码

| 数据 | 版本/内容 | 来源与页码 |
|---|---|---|
| `foundation/data/inputs/full_phc.json` | PHC-G1.1，69 个有效配筋键 | 23G409 表 1-1～1-5，PDF 第 24～28 页（D01/D02 录入，G4 签发可作图集复核数据） |
| `foundation/data/reference/full_phc.csv` | 69 行九项表值（σpc、Mr、Mcr1、Mcr2、NT、Ncr1、Ncr2、NR_side_hammer、NR_top），含 `pdf_page`、`source_row` | 同 23G409 表 1-1～1-5；验收主样例 `PHC400AB95/7x10.7` 位于 `pdf_page=24`、`source_row=6` |
| `foundation/data/inputs/inputs.json` | 2 键旧版 G1 样例 | 旧入口默认输入（兼容性验证用） |
| `foundation/协作/签发/G4/README.md` | G4 签发口径与限制 | 决定可用候选域、配筋归属双候选并列、不得工程判定 |

验收主样例为 `PHC400AB95/7x10.7`；另对 `PHC300A70`（单候选仅桩型）与 `PHC1000C130` 等做了选桩/错误输入的抽测。未重新核对源 PDF 原件，数值核对以仓库内 D01/D02 已核表值与 R5 审核记录中发布的服务原值为准。

## 文件清单

| 文件 | 字节数 | SHA-256 | 内容 |
|---|---:|---|---|
| `test_acceptance.py` | 58,586 | `b3072c30cd58950d2a0769bf2f94d5a1eac6762003496c106a8d07a6affd3a35` | 独立验收脚本（Python 3.12、标准库 `unittest`、纯黑盒 `subprocess` 调 CLI） |
| `使用说明.md` | 29,133 | `7fa8a8f2bb2dc17e2fe521a4fe7aba31ecd05316e8faef4fa0d3c802c4ea9407` | 中文操作手册：适用范围与限制、环境、命令与退出码、正常/临界/超限/错误案例及实测数值、`select`/`check`/`curve`/旧入口详解、复验命令、常见问题、未验证项 |
| `issues.md` | 8,467 | `3ade9bb507a2eb3bbf665a6603751e85ed96f5576548e844b88c0b22f96680f7` | 问题清单：总体结论（无阻断缺陷）+ E02-I01/I02/I03 三项非阻断待裁决项（均附复现命令与依据）+ 已接受口径说明 |
| `README.md` | 本文件（不列自引用哈希） | — | 交付总览、复现命令、实际结果与数量、未验证项、疑点 |

> 文件大小与 SHA-256 为定稿时实测值；除 `README.md` 自身外三份文件自定稿后不再修改。

## 交付内容要点

### `test_acceptance.py`（41 项测试）

- 测试类：`TestHelpAndBasics`、`TestSelectAcceptance`、`TestCheckNormalAcceptance`、`TestCheckCriticalAndOverLimit`、`TestCheckErrorsAndFileSafety`、`TestCurveAcceptance`、`TestLegacyEntryCompatibility`。
- 全部通过真实子进程执行 `python -B -m foundation.main.cli`，在项目根目录运行；仅使用系统临时目录（`tempfile.TemporaryDirectory`）并在每个用例结束后自动清理，不向仓库写产物。
- 测试数据来源：所有正常数值来自项目现有只读数据（`full_phc.json` / `full_phc.csv` / `inputs.json`）与 R5 审核记录公布的精度常量；错误输入所用坏 JSON、缺 `release_basis` / 缺字段桩库、缺输入文件、已存在目标文件等均在临时目录中由测试**合成**（如复制正式桩库后删除字段），不修改原件。
- 数值核对方式：`capacity_m_knm`、`mcr2`、`ncr2`、`mcr1`、`ncr1` 等与 R5 记录的原值按 1e−6 比对；与 `full_phc.csv` 的显示值按“半格 + 显示舍入”容差（力/弯矩 0.5 + 0.0005，σpc 0.005 + 0.00005）比对；`curve` JSON 与 CSV 逐点全精度相等；峰值点回查 `check` 同点 PASS、M+1e−6 FAIL。
- 覆盖矩阵：`--help`/无参数/子命令帮助；`select` 完整键/仅桩型（多候选与单候选）/无查询/未知键/`--json`/缺文件/坏 JSON/缺放张依据；`check` 正常 PASS、设计/标准/纯弯/纯轴拉/纯轴压临界及 ±1e−6、上下界外、三类/三a/二a/二类、缺组合、五道门槛缺失或单值不支持、仅桩型/未知键、坏桩库/缺放张依据、缺文件、各类 argparse 错误、`--out` 中文路径/拒绝覆盖/`--overwrite`/同输入路径保护；`curve` 导出点数与数值、JSON/CSV 等价、峰值与平台、仅桩型/未知键/步数越界不落盘、覆盖保护与 `--overwrite`、错误参数；旧入口直接键/`--n-kn`/`--curve` 及错误组合。

### `使用说明.md`

面向命令行使用者，按“能做什么、不能做什么 → 环境 → 命令与退出码 → 快速上手 → 各子命令详解 → 完整复跑 → 常见问题 → 未验证项”组织；所有示例数值均为本次 Python 3.12.0 实测结果，包含正常 PASS、临界等号与 1e−6 超限、超包络域、缺失/未验/错误输入四类案例的退出码与子项状态。

### `issues.md`

结论：未发现影响计算数值、`PASS/FAIL/UNDETERMINED` 判定、导出数值一致性或输入文件安全的阻断性缺陷；列出 3 项非阻断问题（待主审裁决，本批未改被测代码）：

| 编号 | 级别 | 摘要 |
|---|---|---|
| E02-I01 | 轻微（退出码口径） | `curve --steps 1/10001` 返回结果 `INVALID_INPUT`、退出码 1；而 `--steps abc` 为 argparse 退出码 2，帮助称 2=参数错误。E01 测试已锁定为 1 |
| E02-I02 | 轻微（参数校验） | `check --eta nan/inf` 被 argparse 接受，结果 `status=OK`、`design_bearing=UNVERIFIED`、`conclusion=UNDETERMINED`、退出码 1，`missing` 为（无）；与 `--design nan` 的退出码 2 不一致 |
| E02-I03 | 提示（可用性） | `check` 报告称“原精度数值以 service 返回的 JSON 为准”，但 `check` 无 `--json` 输出选项，CLI 仅能取得 3/4 位显示值 |

## 复现命令与实际结果

在项目根目录 `D:\My Python\结构计算程序` 的 PowerShell 中执行（先设 UTF-8 可选，脚本以 `PYTHONIOENCODING=utf-8` 读取输出）：

```powershell
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
python --version

# 基线回归
python -B -m unittest discover -s foundation/test -p "test_*.py"

# E02 独立验收（详细）
python -B -m unittest discover -s foundation/incoming/E02 -p "test_acceptance.py" -v
```

**实际结果（Python 3.12.0，2026-12-19）**：

| 项目 | 命令 | 数量 | 结果 | 退出码 | 耗时 |
|---|---|---:|---|---:|---:|
| 基线回归 | `python -B -m unittest discover -s foundation/test -p "test_*.py"` | 208 项 | `Ran 208 tests ... OK`（有 D03 review 的 `ResourceWarning`，无害） | 0 | 约 5 秒 |
| E02 独立验收 | `python -B -m unittest discover -s foundation/incoming/E02 -p "test_acceptance.py" -v` | 41 项 | `Ran 41 tests ... OK` | 0 | 约 26 秒（首次 25.8 秒，含偶发启动波动） |

说明：`test_acceptance.py` 首次运行发现 2 处测试自身断言写错（非被测代码问题），修正后 41 项全过；最终版在 Python 3.12.0 下重新运行确认 `Ran 41 tests ... OK`，退出码 0。执行环境中 PATH 默认 `python` 为 3.13.16；本验收与基线均显式使用 `D:\Program Files\Python\python.exe`（3.12.0，任务卡指定版本）。

## 未验证项

1. **平台与解释器**：仅在本机 Windows + Python 3.12.0 验证；未验证 Python 3.13、Linux、macOS（任务卡限定 Python 3.12，其他版本不在本批验收范围）。
2. **旧版 Windows 控制台**：未验证 `cmd.exe` 或非 UTF-8 代码页下的交互输出显示；测试中管道/文件读取始终为 UTF-8。PowerShell 管道 `| Select-Object -First N` 会提前断管导致 `$LASTEXITCODE` 不可靠，本次未作为退出码依据。
3. **组合规模**：未对 69 键 × 3 工艺做 CLI 全量 `check`/`curve` 导出；主样例为 `PHC400AB95/7x10.7`（`hammer`、`top_press`；`select`/错误输入另抽测 `PHC300A70`、`PHC1000C130` 等），未逐键验收数值。
4. **性能与并发**：未测 `--steps 10000` 的最大规模耗时/内存，未测多进程并发写同一输出文件、网络盘或只读目录写入失败的具体提示文案。
5. **源图集原件**：未联网、未重新核对 23G409 PDF 原件；表值核对基于仓库内 D01/D02 已核数据（`full_phc.csv`）与 R5 记录发布的服务原值。
6. **上游未实现功能**：压屈/φ、η≠1 二阶效应、非充分传力区、通用设计组合、二a 准永久拉应力与通用裂缝宽度、标准组合弯矩通用 `Mu≥Mcr`、抗剪、钩吊均未实现；本次只验证这些边界按 R5/G4 口径被拒绝或标 `UNVERIFIED`，不验证其工程算法本身。

## 具体疑点（待主审判断）

1. **E02-I01 的退出码取舍**：`curve --steps` 越界当前为 1（E01 测试已锁定），帮助却写 2=参数错误；是否统一为 2（需同步改 E01 测试与审核记录），或仅改文档口径？
2. **E02-I02 的非有限 `--eta`**：是否应在解析层按参数错误拒绝（2），还是允许进入服务层并在 `missing` 中记录？当前理由文字“首期只接受未放大的 eta=1.0（Q11）”对 `nan/inf` 有误导。
3. **E02-I03 的 `check` JSON**：是否在下一批为 `check` 补 `--json`（与 `service.check_load` 同构），或仅把报告末行改为 API 提示？在裁决前 `使用说明.md` 已明确提示 CLI 仅显示舍入值。
4. **图集显示值与程序原值的半格差**：如原表 `Mr=88` 与纯弯容量 `87.5457`、`NT=536` 与下界 `535.5`、`NR_side_hammer=2288` 与上界 `2287.5248`。本次判定为表值显示舍入、非缺陷；但用户若直接拿原表显示值作临界判定可能得到与程序相反的结果（`M=88` 判 FAIL），已在 `使用说明.md` 5.5 与第 9 节强调“不能拿显示值当精确边界”。是否需要在报告中额外显示容量来源说明，请主审决定。
5. **单候选桩型仍 `AMBIGUOUS`、坏 JSON 在 `select`（2）与 `check/curve`（1）的退出码差异**：均为 E01 已接受口径；本次仅确认与记录一致，不另报缺陷。若主审认为应在使用说明之外统一口径，请指示。

## 后续

等待主审复审回包；如需按裁决修订交付文件，仅修改本目录内对应文档/测试并重新汇总文件清单与验收结果。