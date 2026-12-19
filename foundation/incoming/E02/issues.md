# E02 独立验收问题清单

- 任务：E02｜独立验收与使用说明
- 被测版本：`develop` 提交 `abb25ba`（含 E01 集成 `5c39a0c`、R5 接口 `3087318`）
- 环境：Windows、Python 3.12.0、UTF-8（`PYTHONIOENCODING=utf-8`）
- 验证日期：2026-12-19
- 范围：真实子进程运行 `python -B -m foundation.main.cli`，覆盖正常、临界、超限、错误输入，核对退出码与导出数值；只报缺陷，未修改任何被测代码。

## 总体结论

**未发现影响承载力/抗裂计算结果、`PASS/FAIL/UNDETERMINED` 判定、曲线导出数值一致性或输入文件安全的阻断性缺陷。**

- 全量回归 `python -B -m unittest discover -s foundation/test -p "test_*.py"`：**208 项通过**，退出码 0。
- E02 独立验收 `python -B -m unittest discover -s foundation/incoming/E02 -p "test_acceptance.py" -v`：**41 项通过**，退出码 0（真实子进程，约 26 秒）。
- 数值核对：报告容量与 `foundation/data/reference/full_phc.csv` 原表显示值全部在半格（0.5 kN / 0.5 kN·m；σpc 0.005 MPa）加显示舍入误差以内；与 R5 记录发布的三个示例原值在 1e−6 级别一致；`curve` 的峰值点回查 `check`：同点 PASS，M 增加 1e−6 即 FAIL。

发现 **3 项非阻断性口径/可用性问题**（均不产生错误 PASS，不改变导出数值），列在下面供主审裁决；在裁决前 `使用说明.md` 已按**实际行为**书写。

---

## E02-I01（轻微｜退出码口径）`curve --steps` 数值越界返回退出码 1，而非参数错误的 2

- **位置**：`foundation/main/cli.py` `_run_curve`（把 `--steps` 原样交给 `service.interaction_curve`）。
- **复现**（项目根目录，Python 3.12.0）：

```powershell
python -B -m foundation.main.cli curve PHC400AB95/7x10.7 --process hammer --steps 1 --out 某临时目录/不应生成.json
python -B -m foundation.main.cli curve PHC400AB95/7x10.7 --process hammer --steps 10001
python -B -m foundation.main.cli curve PHC400AB95/7x10.7 --process hammer --steps abc
```

- **实测**：
  - `--steps 1`：退出码 **1**，摘要 `结果状态（status）：INVALID_INPUT`，原因“每段采样数须为 2 至 10000 的整数”，未生成输出文件。
  - `--steps 10001`：同上，退出码 **1**。
  - `--steps abc`：argparse 退出码 **2**。
- **依据/不一致点**：`cli.py` 文件头与帮助把退出码 2 定义为“命令行参数错误”；`curve --help` 明示 `--steps` 范围“2 至 10000”。数值越界属于参数错误，却与“结果未求解/未通过”共用退出码 1；非数字时又是 2，同一参数两类非法输入口径不一致。
- **影响**：不会给错误 PASS，不落盘；调用方脚本若用 `退出码==2` 区分“参数/环境错误”与“结果未通过”，会误分类。
- **备注**：现有 `foundation/test/test_cli.py::test_curve_ambiguous_and_invalid_do_not_create_output` 已把 `steps=1` 期望写为退出码 1；如统一为 2，需同步修改该测试与 E01 说明。
- **建议（任选其一，由主审定）**：在 argparse 层限制 `1 < steps < 10001` 返回 2；或保留现状并在 `curve --help`/README 明确“steps 越界返回 1”。
- **状态**：待主审裁决；非阻断。

## E02-I02（轻微｜参数校验）`check --eta nan/inf` 被接收为门槛值，退出码 1 且 `missing` 为空

- **位置**：`foundation/main/cli.py`（`--eta` 仅 `type=float`）与 `foundation/core/checks.py` `_design_prerequisites`。
- **复现**：

```powershell
python -B -m foundation.main.cli check PHC400AB95/7x10.7 --process hammer --environment 二b `
  --section-region pile_body --needs-buckling false --eta nan --eta-source x `
  --moment-basis first_order_untreated --design 800 100 --standard -300 60
```

- **实测**：退出码 **1**；`结果状态（status）：OK`；`综合结论（conclusion）：UNDETERMINED`；`design_bearing｜状态 UNVERIFIED`，原因“首期只接受未放大的 eta=1.0（Q11）”；【四、缺失输入（missing）】为“（无）”。`--eta inf` 同样表现。
- **对照**：`--design nan 0` 返回退出码 **2**，标准错误“参数错误：n_kn 须为有限实数”。
- **影响**：不产生 PASS，也不输出错误数值；但非法数值在 `missing` 中不可见，且与同属数值输入的 `--design nan` 的退出码/提示不一致；理由文字把“非有限数”说成“未放大 eta=1.0”，容易误解。
- **建议（由主审定）**：在 argparse 层校验有限实数并返回 2；或在 core 报告中把 `eta` 非有限情形列入 `missing` 并给出“eta 须为有限实数”的原因。
- **状态**：待主审裁决；非阻断。

## E02-I03（提示｜可用性）`check` 报告让用户看“service 返回的 JSON”，但 `check` 没有 JSON 输出选项

- **位置**：`foundation/main/report.py` `check_report` 末行“原精度数值以 service 返回的 JSON 为准”；`foundation/main/cli.py` `check` 子命令选项（只有 `--out` 文本，没有 `--json`）。
- **复现**：

```powershell
python -B -m foundation.main.cli check --help
python -B -m foundation.main.cli check PHC400AB95/7x10.7 --process hammer --environment 二b `
  --section-region pile_body --needs-buckling false --eta 1.0 --eta-source x `
  --moment-basis first_order_untreated --design 800 100 --standard -300 60
```

- **实测**：`check --help` 无 `--json`；报告只显示 `capacity_m_knm=142.335 kN·m` 等 3/4 位显示舍入值，末行却提示以 service 返回的 JSON 为准。`select` 有 `--json`，`curve` 可导出全精度 JSON；只有 `check` 无法从 CLI 取得原精度结果（本次临界判定需通过 Python 调用 `service.check_load` 取原值）。
- **影响**：不影响计算；用户在临界比较时可能误把 `142.335` 显示值当作精确容量（如原表 `Mr=88` 与程序纯弯容量 87.546 的差别），也难以自动化消费 `check` 结果。
- **建议（由主审定）**：为 `check` 增加 `--json`（输出与 `service.check_load` 一致的字典）；或把报告末行改为“如需原精度请直接调用 `foundation.main.service.check_load`”。同时可在使用说明强调“PASS/FAIL 判定始终使用原值，显示值只用于阅读”。
- **状态**：待主审裁决；非阻断。

---

## 已核实、与 E01 记录一致的非缺陷口径（供使用说明与主审复核，不计为缺陷）

1. **仅桩型（含单候选桩型）不自动选中**：`select PHC300A70` 只有一个候选仍返回 `AMBIGUOUS`、退出码 1；`check`/`curve` 与旧入口对仅桩型同样 `AMBIGUOUS`。这是 E01 记录已接受的设计（不悄悄选第一行）。
2. **坏 JSON / 缺放张依据的退出码差异**：`select` 走严格目录装载，分别退出 2（“桩库装载失败 [INVALID_INPUT]”）与 2（“桩库装载失败 [UNVERIFIED]”）；`check`/`curve` 走 `service`，分别得到结果 `status=INVALID_INPUT` / `UNVERIFIED`、结论 `UNDETERMINED`、退出码 1（且 `curve` 不落盘）。E01 记录的 `test_check_error_inputs` 已明确期望此行为。
3. **`select` 列出全库模式退出 0**：即使输入桩库有被拒绝键也只要求装载成功；当前 `full_phc.json` 实测“有效配筋键：69 被拒绝键：0”。
4. **不支持的 `--section-region` / `--needs-buckling true` / `--eta 1.1` / `--moment-basis` 非 `first_order_untreated`**：`status=OK`、`conclusion=UNDETERMINED`、`design_bearing=UNVERIFIED`，标准组合抗裂仍照常评估；不输出 PASS。与 R5 记录一致。
5. **`--environment 二类` 与 `二a`**：“二类”未细分时两项图集抗裂 `UNVERIFIED`；“二a”图集抗裂按二级评估但附加两项恒 `UNVERIFIED`，即使提供 `--quasi-permanent` 也不能 PASS，只增加诊断量；与 R5/Q06 一致。
6. **`check --out` / `curve --out` 保护**：默认独占创建拒绝覆盖（退出码 2、标准输出为空）；`--overwrite` 才覆盖；`--out` 与 `--inputs` 同路径即使 `--overwrite` 也拒绝（退出码 2），输入文件字节不变；`curve` 结果非 OK 时不创建输出文件。
7. **旧入口兼容**：首项不是子命令时走旧入口；默认输入是 `inputs.json`（2 键）；`--n-kn 800 --process hammer` 返回 `m_knm=142.3350219958294`，与 `check` 在 N=800 kN 的设计容量一致；`--curve`/`--n-kn` 缺 `--process`、`--steps` 脱离 `--curve` 时 argparse 退出 2。