# E01｜选桩查询、单次验算与曲线导出入口 · 交接说明

- 任务号：E01（PHC 管桩项目，第 5 批；交付状态：待主审复核）
- 交付目录：`D:\My Python\结构计算程序\foundation\incoming\E01\`
- 性质：候选实现，只写本目录；未改正式代码、其他任务包、原件、公共进度表；未切分支、未提交、未推送。
- 交付方式：`foundation/incoming/` 被 `.gitignore` 忽略，由主审复核后 `git add -f` 或复制入库。

## 一、输入版本与页码

| 项目 | 版本 / 摘要 |
|---|---|
| 分支与 HEAD | `develop`，`55b03c1`（R5 接口提交为 `3087318`；`git diff --stat 3087318 HEAD -- foundation` 仅 `协作/审核/R5.md` 2 行文档变化，`core/`、`main/`、`test/` 代码 0 行变化） |
| 接口依据 | R5 第一阶段（`foundation/协作/审核/R5.md`）、G4 限制签发（`foundation/协作/签发/G4/README.md`）、PHC-G1.1 数据字典与接口、PHC-G2.1 点列协议 |
| 只读依赖 | `core/models.py` `469525da…52db`；`core/checks.py` `aceeec1c…71f7`；`core/interaction.py` `1a629694…9814`；`main/service.py` `8b83d06a…e00a`；`main/catalog.py` `bbd72805…c2ad`；`main/atlas_catalog.py` `93bc1cf2…a94b`；`main/cli.py`（旧入口基线）`26cd2887…162b` |
| 数据文件 | `foundation/data/inputs/full_phc.json`（G4 全库 69 键）`de6836d3…c8ff9`；`foundation/协作/签发/G1/inputs.json`（2 键样例）`3e41ba31…63f5` |
| PDF 页码 | 本任务为应用入口与报告层，不读图集 PDF，无页号适用；所有承载力/抗裂数值均来自已签发 `service` 结果，未新引图集表值 |
| 运行解释器 | 本机 `python --version` 为 **3.13.16**（非 3.12，见“未验证项”） |

交付文件（SHA-256 全值）：

| 文件 | SHA-256 |
|---|---|
| `cli.py` | `61de97a33fc513ccc194b88d1a8babaa3ab650e10f6abe4ceb7f4b0263903b9f` |
| `report.py` | `2e7f9aa2d102372f4f3762c8aa8007299b0da49d5f604c03b71e215c9b1bb77e` |
| `test_cli.py` | `76a7d61cc99f984da98accda194a9176836f6fa8a29c25493fd14160c0fc5e82` |

> 集成对应关系：`cli.py` → `foundation/main/cli.py`，`report.py` → `foundation/main/report.py`，`test_cli.py` → `foundation/test/test_cli.py`。`cli.py` 已按文件位置自适应（包内相对导入失败时回退 `foundation.main.*` 绝对导入），`test_cli.py` 自动识别候选目录与 `foundation/test/` 两种位置。

## 二、文件清单与职责

- **`report.py`**（纯函数、仅标准库：`csv/io/json/decimal/math/typing`，不导入任何 core 模块）：
  - 只消费 `service.check_load` / `service.interaction_curve` / `atlas_catalog` 的冻结字段，做中文文本、CSV、JSON 序列化与显示舍入（十进制 `ROUND_HALF_UP`：力/kN、弯矩/kN·m 3 位，应力/MPa 4 位，几何去尾零）；不重算承载力、抗裂、余量或结论；不读写文件。
  - `pile_fields` / `pile_line`：显示系列、型号、外径 D、壁厚 t、纵筋重心圆直径 Dp、配筋 `根数×直径`、单根公称面积、普通纵筋 as，全部带 mm / mm² 单位。
  - `check_report`：依次输出计算版本（`method`）、输入文件、桩键与配筋、工况（mode/process/工艺中文/environment/section_region/needs_buckling/eta/eta_source/moment_basis）、三种组合输入（未提供显式写“未提供”）、`status`、`conclusion`、原因与候选；然后**分节**输出【一、承载力（设计组合）】【二、抗裂（标准组合）】【三、诊断量（不参与 PASS/FAIL）】【四、缺失输入】【五、警告】与图例。每个子项显示 id、状态、条款、`字段=值 单位` 明细；数值不做二次判定。失败/未执行结果显式写“未执行：status=…”，不渲染通过。
  - `curve_summary` / `curve_json` / `curve_csv`：曲线摘要把轴力上下界、轴压上限、`upper_control`、预测偏心、峰值、平台与警告带单位列出；JSON 为全精度 `ensure_ascii=False, allow_nan=False`；CSV 为点列 13 列（列名带 `_kn/_knm/_knm/_nmm` 等单位后缀），仅 `status=OK` 且全部数值有限时可导出，否则抛 `ValueError`。
  - `select_report`：选桩文本，列出计算版本、有效键数/被拒绝键数；`OK` 显示完整配筋行；`AMBIGUOUS` 列出全部候选并注明“未默认选择”。
  - `display_number` / `format_quantity` 对非有限值、bool、未知单位后缀显式抛 `ValueError`，不静默。
- **`cli.py`**（入口；只调用 `service.check_load` / `service.interaction_curve` / `atlas_catalog.select_pile`，从 core 只导入 `CalculationOptions`、`LoadCase`（类型）与 `PROCESSES`（工艺常量），不导入任何求解/包络函数）：
  - `select [--inputs PATH] [--json] [QUERY ...]`：无查询列出全部声明键（含被拒绝项）；给查询逐个调用 `atlas_catalog.select_pile`；完整键 `OK`，仅桩型（如 `PHC400AB95`）`AMBIGUOUS` 并列全部候选；`--json` 输出 JSON 列表。
  - `check KEY --process PROCESS [--environment] [--section-region] [--needs-buckling] [--eta] [--eta-source] [--moment-basis] [--design N M] [--standard N M] [--quasi-permanent N M] [--out PATH] [--overwrite] [--inputs PATH]`：调用 `service.check_load`；**工况门槛不设默认值**（缺少则 service 返回 UNVERIFIED 与 missing，命令行不替用户填“一阶/eta=1/不计压屈”）；文本报告写 stdout，`--out` 另存。
  - `curve KEY --process PROCESS [--steps N] [--out PATH] [--format json|csv] [--overwrite] [--inputs PATH]`：调用 `service.interaction_curve`；`--out` 时先渲染摘要并写出导出文件，再打印摘要与“已导出”；省略 `--out` 时把完整 JSON（或 `--format csv` 的 CSV）写到标准输出；失败结果只打印摘要、不创建文件。
  - 输出安全：`write_text_output` 默认 `open(..., "x")` 独占创建，已存在即 `OutputExistsError`（退出码 2）；显式 `--overwrite` 才覆盖；拒绝把 `--out` 指到输入桩库同一路径（即使 `--overwrite`）；`--out` 的父目录自动创建，支持中文/空格路径，UTF-8、`\n` 换行。
  - 退出码：`0` select 全部查询 OK（列表模式桩库装载即 0）/ check `status=OK` 且 `conclusion=PASS` / curve `status=OK` 且写出成功；`1` 存在非 OK 项或 check 未整体通过（FAIL、UNDETERMINED，含缺标准组合、超域、缺门槛、AMBIGUOUS）；`2` 命令行错误、文件/桩库装载错误、输出已存在拒绝覆盖或与输入同路径。
  - 兼容：首项不是 `select/check/curve` 时沿用旧版 `main/cli.py` 的直接键入口（位置参数键 + `--curve/--n-kn/--process/--steps/--inputs`，输出 JSON），行为与原 `cli.py` 一致。
  - 同名多配筋显示：`service.check_load` 对 `PHC400AB95` 返回的 `candidates` 是整库键列表（69 键全库下混入其他桩型）；`cli.py` 仅在 `status=AMBIGUOUS` 时用已集成 `atlas_catalog.select_pile` 按桩型过滤后交给报告显示，`status/conclusion` 原样转述 service，不改写结果（见“疑点 2”）。
- **`test_cli.py`**：`unittest`，29 项。数据来源：G4 已签发 69 键全库 `full_phc.json`、G1 已签发 2 键样例 `inputs.json`（均随项目提供，非合成）；非法 JSON、缺 `release_basis` 桩库、输出覆盖与中文路径文件在临时目录合成，不写项目正式目录。

## 三、复现命令与实际结果

均在本机项目根目录 `D:\My Python\结构计算程序` 执行，Python 3.13.16：

```powershell
python -B -m unittest discover -s foundation/incoming/E01 -p "test_cli.py" -v
python -B -m unittest discover -s foundation/test -p "test_*.py"   # 正式测试回归
```

- 结果：E01 候选测试 **29 项全部通过**（1.84 s）；正式 `foundation/test` 回归 **178 项全部通过**（2.75 s，正式代码未改动，仅作回归确认）。
- 集成导入分支模拟：用 `importlib` 以 `foundation.main.report` / `foundation.main.cli` 模块名加载候选文件（不落盘修改正式目录），`select PHC400AB95 --json` 与 `check` PASS 例分别返回 1 / 0，证明相对导入分支可用；真实文件放置仍由主审执行。

真实子进程/命令实跑（已实测，退出码经 `$LASTEXITCODE` 或 `subprocess.run` 核对）：

| 场景 | 命令（`python -B -m ...` 等价：`python -B -c "import sys;sys.path.insert(0,r'foundation/incoming/E01');import cli;raise SystemExit(cli.main([...]))"`） | 结果 |
|---|---|---|
| 选桩：仅桩型（同名多配筋） | `select PHC400AB95` | 退出码 1；`AMBIGUOUS`；候选 2 项：`PHC400AB95/7x10.7`（7×10.7，单根 90 mm²）、`PHC400AB95/10x9.0`（10×9.0，单根 64 mm²）；未混入其他桩型 |
| 选桩：完整键 | `select PHC400AB95/7x10.7` | 退出码 0；状态 OK；显示 D=400/t=95/Dp=308 mm、配筋 7×10.7、as=0 mm²、方法 `PHC-23G409-R1` |
| 选桩：全库列表 | `select` | 退出码 0；69 键逐项状态 OK |
| 单次验算：PASS 例（R5 记录值） | `check PHC400AB95/7x10.7 --process hammer --environment 二b --section-region pile_body --needs-buckling false --eta 1.0 --eta-source 示例 --moment-basis first_order_untreated --design 800 100 --standard -300 60` | 退出码 0；status=OK，conclusion=PASS；承载力节 `design_bearing PASS`，`capacity_m_knm=142.335 kN·m`；抗裂节 `service_bending PASS`、`capacity_mcr_knm=69.569 kN·m`，`service_axial_tension PASS`、`capacity_ncr_kn=830.642 kN`；诊断 `edge_plus_m_mpa=13.2598 MPa` 单列 |
| 单次验算：FAIL | 同上，`--environment 三类` | 退出码 1；conclusion=FAIL；承载力节仍 `design_bearing PASS`，抗裂节 `service_bending FAIL`、`service_axial_tension PASS`（control_level=1） |
| 缺标准组合 | `check ... --process hammer --environment 二b --section-region pile_body --needs-buckling false --eta 1.0 --eta-source 示例 --moment-basis first_order_untreated --design 800 100` | 退出码 1；conclusion=UNDETERMINED；`service_standard UNVERIFIED`（缺少标准组合）；missing 含 `standard` |
| 超范围（超轴力上界） | `check ... --process top_press --environment 二b ... --design 2500 0 --standard 0 50` | 退出码 1；conclusion=UNDETERMINED；承载力节 `design_bearing OUT_OF_DOMAIN`（轴力超出 7.6 偏心包络域，`upper_kn=2452.354 kN`，`upper_control=ZERO_MOMENT`）+ `design_pure_compression PASS`（`capacity_nr_kn=2614.314 kN`） |
| 二a 缺准永久组合 | `check ... --environment 二a --design 800 100 --standard -300 60` | 退出码 1；conclusion=UNDETERMINED；`quasi_permanent_tensile_stress`、`general_crack_width` 均 UNVERIFIED；missing 含 `quasi_permanent` |
| 缺工况门槛 | 省略 `--section-region/--needs-buckling/--eta/--eta-source/--moment-basis` | 退出码 1；`design_bearing UNVERIFIED`；missing 列出五项；抗裂节正常 PASS，不静默默认门槛 |
| 同名多配筋（验算） | `check PHC400AB95 ...` | 退出码 1；status=AMBIGUOUS，conclusion=UNDETERMINED；候选仅 7x10.7、10x9.0 两项；承载力/抗裂节标注未执行 |
| 曲线导出 JSON（中文路径） | `curve PHC400AB95/7x10.7 --process hammer --steps 8 --out <中文目录>\曲线导出.json` | 退出码 0；文件内容与 `service.interaction_curve(full_phc.json, KEY, "hammer", 8)` 全等；摘要显示点数 19、峰值 `n_kn=946.421 kN, m_knm=143.825 kN·m`、两平台、5 条警告 |
| 曲线导出 CSV | `curve ... --steps 6 --out <目录>\曲线.csv` | 退出码 0；表头 13 列；数据行数=点数；逐行与 service 点列浮点相等且有限 |
| 拒绝静默覆盖 | 对已存在 `--out` 再跑一次（check 与 curve 均测） | 退出码 2；stdout 空；stderr 含“拒绝覆盖…--overwrite”；原文件字节不变；加 `--overwrite` 后退出码 0 且内容更新 |
| 输出路径=输入桩库 | `--out <桩库副本> --overwrite` | 退出码 2；“输出路径与输入桩库相同，拒绝写入”；桩库字节不变 |
| 错误输入 | `--design nan 0` / 输入文件不存在 / 未知工艺 / `--needs-buckling 也许` | 分别退出码 2（参数错误/文件错误/argparse）；stdout 空 |
| 错误桩库 | 非法 JSON / 缺 `release_basis` 桩库 | 退出码 1；status 分别 INVALID_INPUT / UNVERIFIED，conclusion=UNDETERMINED |
| 曲线失败不落盘 | `curve PHC400AB95`、未知键 `PHC400AB95/99x9.9`、`--steps 1` | 退出码 1；分别 AMBIGUOUS（列两项候选）/ INVALID_INPUT / INVALID_INPUT（每段采样数须为 2 至 10000 的整数）；`--out` 文件均未创建 |
| 旧入口兼容 | `--inputs full_phc.json PHC400AB95/7x10.7` | 退出码 0；输出 JSON 列表 status=OK，method=PHC-23G409-R1；`PHC400AB95` 退出码 1（AMBIGUOUS） |

测试逐项对应任务卡“必须测到”的要求：中文路径（check、curve、子进程真实写文件均测）；错误输入（非有限荷载、缺文件、非法工艺、非法布尔、非法 JSON、缺放张依据、未知键、steps 越界）；缺标准组合（UNDETERMINED + UNVERIFIED + missing）；超范围（OUT_OF_DOMAIN + UNDETERMINED，无整体 PASS）；同名多配筋（select/check/curve 三入口均列 2 候选且不默认第一行）；拒绝静默覆盖（check 与 curve 均默认拒绝、字节不变、显式 `--overwrite` 才覆盖）。

## 四、未验证项与具体疑点

1. **未跑 Python 3.12**：本机只有 3.13.16；代码只用标准库与 3.12 兼容语法，未在 3.12.10 实跑。
2. **service 对 `PHC400AB95` 的 candidates 未按桩型过滤（待主审裁决是否回修 R5）**：`service.check_load` / `solve_many` 返回 `candidates=list(catalog)`，在 69 键 `full_phc.json` 下为全部 69 键，不是同桩型的 2 个配筋变体。本包不改正式 `service`，仅在 CLI 显示层对 `status=AMBIGUOUS` 用已集成 `atlas_catalog.select_pile(PHC400AB95)` 过滤为 2 项（status/conclusion 仍原样转述 service）；`failure` 路径下过滤失败时回退原 candidates。建议主审在 `service` 中按桩型过滤（D03 的 `select_pile` 已有该逻辑），本包测试断言的是“显示候选仅 2 项”。
3. **`--overwrite` 是否允许**：任务卡要求“拒绝静默覆盖”。本包默认拒绝覆盖（独占创建），仅显式 `--overwrite` 才允许；若主审要求绝对不可覆盖，删去两处 `--overwrite` 参数及 `mode="w"` 分支即可（测试“显式覆盖”两处需同步调整）。
4. **退出码口径**：`check` 只有 `status=OK 且 conclusion=PASS` 才返回 0；`FAIL` 与 `UNDETERMINED`（缺组合、超域、缺门槛等）都返回 1；`select` 只要有非 OK 查询即返回 1；`curve` 失败返回 1，输出被拒/文件错误返回 2。若主审希望 `FAIL`/`UNDETERMINED` 区分退出码（如 1/3），需改 `_run_check` 返回值并更新测试。
5. **旧入口默认桩库路径**：旧直接键入口沿用原 `main/cli.py` 的 `parents[1]/data/inputs/inputs.json` 默认（集成后正确指向 `foundation/data/inputs/inputs.json`）；新三入口默认自动定位 `foundation/data/inputs/full_phc.json`。在 `incoming/E01` 下直接跑旧入口不带 `--inputs` 会找不到文件（测试都显式传 `--inputs`）；集成到 `foundation/main/` 后与正式默认一致。若主审希望旧入口默认也改全库，请裁决。
6. **集成后的测试位置**：`test_cli.py` 已按“候选目录有 cli.py 则 `import cli/report`，否则 `from foundation.main import cli, report`”自适应，并向上搜索 `foundation/data/inputs/full_phc.json` 定位根目录；但“文件确实复制到 `foundation/main/` 与 `foundation/test/` 后”的完整实跑未做（未改正式目录，仅用 `importlib` 模块名模拟相对导入分支）。
7. **同名多配筋的曲线失败信息**：`service.interaction_curve` 对 `PHC400AB95` 的失败结果不带 candidates，CLI 用 `select_pile` 过滤后补显示（2 项）；若 `atlas_catalog` 装载失败则只显示 service 的原因文本。
8. **未运行/未纳入**：不涉及 `--n-kn` 指定轴力查询的新子命令（保留在旧入口中）；未做性能/大库批量基准；未改公共 `基础/foundation/test` 及任何生产文件；未切分支、未提交、未推送（交付文件位于被忽略的 `incoming/E01/`，待主审入库）。