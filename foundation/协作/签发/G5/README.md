# G5 签发记录 · 2026-12-19

**G5 通过（限制签发：23G409 PHC 首期图集复现版）。** 由 DeepSeek Flash 代主审在用户授权下，对 R5、E01、E02 完成最终复核后出具；待 Codex 恢复后复审。**这不是工程设计合格许可**：可发布的是 PHC 图集复现计算、两级抗裂图集检查和候选曲线导出，全部限制见下。

## 依据与版本

- 依据：[G1](../G1/README.md)、[G2](../G2/README.md)、[G3 限制](../G3/README.md)、[G4 全库](../G4/README.md)、[R5 工作记录](../../审核/R5.md)、[E01 审核记录](../../审核/E01.md)、[E02 审核记录](../../审核/E02.md)。
- 代码/验收基准：`abb25ba`（含 E01 集成 `5c39a0c`、R5 接口 `3087318`；E02 的实测基线即 `abb25ba`）。本轮 G5 签审不改生产公式；最终文档提交号见回复。未改 `main`。

## 签发范围（首期可运行 CLI）

在项目根目录，Python 3.12、仅标准库：

```powershell
python -B -m foundation.main.cli select [--json] [QUERY ...]
python -B -m foundation.main.cli check KEY --process hammer --environment 二b `
  --section-region pile_body --needs-buckling false --eta 1.0 --eta-source "一阶未放大" `
  --moment-basis first_order_untreated --design 800 100 --standard -300 60 [--quasi-permanent N M] [--out PATH]
python -B -m foundation.main.cli curve KEY --process hammer --steps 64 [--out 曲线.json|csv]
```

- **数据**：`full_phc.json` 69 个已核 PHC 配筋键（D01/D02）；G4 的九项表值全库 621/621 MATCH；旧 `inputs.json` 两键样例与旧入口保留兼容。
- **`select`**：按完整键、仅桩型（列出同型全部候选，不默认第一行；单候选也 AMBIGUOUS）或无查询列全库选择；使用 D03 集成的严格装载/选桩。E01 集成时主审修复了 `service` 的 AMBIGUOUS 候选：`_type_candidates` 只返回同桩型键。
- **`check`**：调用 `main.service.check_load` → `core.checks.check_load`。仅 `mode="atlas"`；设计组合按 G4 包络（|M| 对 capacity(N)，超域 OUT_OF_DOMAIN 不通过；m=0 另列 7.5 纯轴压、7.4 纯轴拉）；标准组合按 23G409 7.7/7.8、Q06 环境等级分列受弯/轴拉抗裂（二b 二级、三类/三a/三b/中腐蚀/强腐蚀一级；二a 因附加检查未实现恒不得 PASS；一类/未细分二类不猜）。Q17 偏心应力仅是诊断，不计结论。施工/设计门槛必须显式提交 `section_region=pile_body`、`needs_buckling=false`、`eta=1.0`+来源、`moment_basis=first_order_untreated`，缺一项只给 UNVERIFIED/UNDETERMINED，不静默代替。
- **`curve`**：只调用 `service.interaction_curve` 导出已签 G4 候选 N–M 点列/峰值/平台（JSON 全精度或 CSV 13 列）；不参与工程合格判定，不逐点代表原图吻合。
- **报告**：`main.report` 只格式化 service 结果、显示舍入（ROUND_HALF_UP），不重算公式/判定；状态与 conclusion 原样转述；全部带单位、method、mode、process、环境与门槛。
- **写保护**：`--out` 默认独占创建，已存在拒绝覆盖（exit2），显式 `--overwrite` 才覆盖；输出等于输入桩库时即使 `--overwrite` 也拒绝；curve 结果非 OK 不创建文件。

## 验收证据

2026-12-19，本机项目根目录，Python **3.12.0**：

| 复核 | 命令 | 结果 |
|---|---|---|
| 正式回归 | `python -B -m unittest discover -s foundation/test -p "test_*.py"` | **Ran 208 tests ... OK**（170 至 R4 +8 R5 +29 E01 +1 主审候选回归） |
| 独立验收（E02，镜像） | `python -B -m unittest discover -s foundation/.cache/review_E02 -p "test_acceptance.py"` | **Ran 41 tests ... OK**（真实 CLI 子进程，约29s） |
| 核心回归 | `python -B -m unittest foundation.test.test_checks` | 8+1 项 OK |
| E02 文件 | SHA-256 | 与交付 `README` 一致：test_acceptance `b3072c30…aaffd3a35`、使用说明 `7fa8a8f2…c4ea9407`、issues `3ade9bb5…f96680f7`；README 自引用哈希不列 |

E01 候选 29 项已原样入正式 suite（`test_cli.py`）；E02 41 项保持外部独立黑盒。两者都通过。G4 的 69/69 表值、621/621 MATCH、207/207 候选包络已在 R4 证据中，G5 未重开其未实现项。

实际集成 CLI 示例：`select PHC400AB95 --json` 退出 1、列同型 2 候选（无误选）；R5 PASS 例（N=800,M=100; 标准 -300,60; hammer; 二b; 显式门槛）退出0、`conclusion=PASS`，容量 `142.3350219958294 kN·m`、`mcr2=69.56876977912925`、`ncr2=830.6419166692415`；同例 M 或 N 超界不 PASS。`使用说明.md` 记录正常/临界/超限/错误输入、退出码0/1/2、原值与显示值区别及全部常见问题。E02 `issues.md` 三项非阻断的裁定见 [E02 记录](../../审核/E02.md)：I01 `curve --steps` 数值越界为结果 INVALID_INPUT/exit1（语法错才2）接受现状；I02 `--eta nan/inf` 不会 PASS，但提示/ missing 口径列整改项；I03 check 无 JSON 为已知可用性项，原精度请直接调用 `foundation.main.service.check_load`。均不妨碍本受限版本发布。

## 不能发布的结论/未实现项（必须保留）

- **范围限 PHC、23G409、图集复现**：不是通用 GB50010 设计程序，不是施工、审查或实际工程合格判定；不得用显示舍入值当精确边界或替换原表显示值。
- 未实现或未核、因此不输出 PASS：Q08 通用 `Mu≥Mcr`；二a 的准永久组合拉应力检查与通用三级裂缝宽度；压屈/φ；二阶效应 η≠1；已放大/已加 ea 输入；非充分传力/端部/接头/局部区；通用设计组合与 C45_PROXY/方案 L 之外的工况。`soil/phi/phi_source` 仅保留字段，不因传入即视为已验。
- G4 已明确：`vr_kn` 受剪与 `lift_limit_m` 钩吊长度共 138 格仅存档、公式未实现；螺旋箍筋未进本批受弯/轴力公式。G4 的 69 键 N–M 候选只是 G1/G2 公式候选，D04 仅四样本抽样，配筋归属仍是标签邻接判读假定（PHC400AB95 双候选须并列，不按误差选）；有 6 个 D04 对照超读图包络例外，已在 G4 记录，未改读图。
- G3 的 C45 放样代理、方案 L 的 p0、未计压屈、η=1、EA 处理等假设全部继续有效；不得将本版用于未列表的 PC/PRC、抗剪、设计组合或实际含水/土/腐蚀等工程条件。

## 裁定与后续

- **G5 结论：通过（限制签发）。** E01/E02/R5/G4 的交付物可进入本机首期使用；任何超出上述范围的功能（通用设计、压屈、抗剪、钩吊、附加裂缝/准永久检查、逐条原图等）须另立任务、核源、复验并重新签发，不得沿用本记录。
- 发布后若修改公式、输入、接口或 R5 判定/边界，须重跑 `foundation/test`（当前208项）与 E02 独立验收（41项）并更新本 G5 记录。归档正文/原始 PDF 不上传；源码与文档只推 `develop`，`main` 不变；不发布到远端仓库的 release。
- 首期图集复现版交付完成；其余模块（钢结构等）未动。后续由用户决定是否启用其他任务；Codex 恢复后按 E01/E02/R5/G4/G5 记录复审。

本批提交 `73ff837` 已推送 gitee、github 的 develop；记录订正在其之上。
