# D03｜数据装载和批量统计 · 交接说明

- 任务号：D03（PHC 管桩项目第 4 批，G3 限制范围内；交付状态：待审）
- 交付目录：`D:\My Python\结构计算程序\foundation\incoming\D03\`
- 性质：候选实现，只写本目录；未改正式代码、其他任务包、原件、公共进度表；未切分支、未提交、未推送。

## 一、输入版本与页码

派单资料（`foundation/协作/派单/第4批D02-D04.md`）标注冻结基准为 `develop` `428fc10`。交付时实收：

| 项目 | 版本 / 摘要 |
|---|---|
| 分支与 HEAD | `develop`，`6dcf0c7`；`git diff --stat 428fc10 HEAD -- foundation` 仅 5 个协作文档变化，`core/`、`main/`、`validation/` 代码 0 行变化 |
| 签发依据 | PHC-G1.1 数据字典与接口、PHC-G2.1 点列协议、G3 限制签发记录（README 文字） |
| 只读依赖 | `foundation/core/models.py` `f1bc4c50…3bbb`；`foundation/main/catalog.py` `5ccd70b5…85dc`；`foundation/main/service.py` `262f48d1…9470`；`foundation/validation/compare.py` `ea399bf7…f9d6` |
| 已签发样例 | `foundation/协作/签发/G1/inputs.json` `3e41ba31…63f5`；`reference.csv` `2179751c…fb77b`（仅作结构与接口样例，未当作全库数据） |
| PDF 页码 | 本任务不读图集 PDF，无页号适用；未读取 `incoming/D01`、`incoming/D02` 或任何未最终核定的回包 |
| 运行解释器 | 本机 `python --version` 为 **3.13.16**（非 3.12.10，见“未验证项”） |

交付文件（SHA-256 全值见回复附注或 `Get-FileHash`）：

| 文件 | SHA-256 |
|---|---|
| `catalog.py` | `83a1dc3db909aa46d83656eb95cfd8b6e122c2a96d9cfa40f69280dbeb4081d1` |
| `batch.py` | `164cbf77f3b1d70fd846591131b74c68e10a2ef67d7ba22a686ef99244c9d9dd` |
| `test_catalog.py` | `3307585c8d980eb081a71cfcffeb7f321f6aa8a227f5bad492d345a91f5e5baa` |

## 二、文件清单与职责

- **`catalog.py`**：严格装载 PHC-G1.1 结构桩库 JSON + 按“桩型/配筋变体”选桩。
  - 严格校验：顶层 schema/mode/method/processes、材料 17 项须符合 G1 字典、配筋字段类型（`bars` 精确 int 拒 bool、`diam_mm` 十进制字符串、有限实数）、几何域 `D>2t>0` 且 `D−2t<Dp<D`、键与字段一致。
  - 单位检查：字段名须带单位后缀；与期望字段同基名但缺后缀报 `MISSING_UNIT`，单位不符报 `UNIT_MISMATCH`，其余未知报 `UNKNOWN_FIELD`。
  - 重复：JSON 重复字段（含同一对象内）→ `INVALID_INPUT`；配筋键重复 → 同键全部记 `DUPLICATE` 拒绝，不默认取第一行；其他合法记录仍可装载。
  - 放张依据缺 `ec_release_mpa`/`release_basis` → `UNVERIFIED`，禁止代入代理值。
  - 选桩：完整键唯一命中 → `OK`；仅桩型（如 `PHC400AB95`）→ `AMBIGUOUS` 并列出候选；未找到/格式非法 → `INVALID_INPUT`；被拒绝键透传拒绝状态。
  - 不求解、不读参考表、不写文件、无全局可变状态。
- **`batch.py`**：三阶段分离的批量入口。
  - `solve_batch`：只加载桩库、选桩、逐条求解，不接触参考表；默认求解器为已签发 `foundation.main.service.solve_one`（延迟导入）；求解器返回结构违约（缺九项指标、非有限值、key 不一致、非映射）直接抛异常，不吞。测试可注入合成求解器。
  - `compare_batch`：只对求解成功项调用已签发 `foundation.validation.compare.compare_one`；参考表列名缺单位后缀/单位不符单独标 `MISSING_UNIT`/`UNIT_MISMATCH`；无参考文件、参考表无该键 → `NO_REFERENCE`。
  - `summarize`：按 **桩型、配筋变体、指标、状态** 分组，输出 `item_groups`、`metric_groups` 与总数守恒：
    - 请求总数 = OK + 失败；指标格总数 = 请求数 × 9（失败项的九格全部继承失败状态，失败数量不从分母消失）。
  - CLI 退出码：`0` 全部选桩/求解 OK 且九项均为 `MATCH`/`DIFFERENCE` 且守恒；`1` 存在逐项失败、`NO_REFERENCE`/`UNCERTAIN`/单位异常或守恒失败；`2` 输入/参考文件不可读或命令行错误。`DIFFERENCE` 是比对结果不是批次失败（若主审要求差异也非 0，可调策略）。
  - `--out-dir` 输出 `summary.json`、`items.csv`、`metric_groups.csv`；省略时只打印 JSON 到标准输出，不写文件。
- **`test_catalog.py`**：标准库 `unittest`，25 项。数据来源：已签发 G1 两桩样例 + 测试内构造的合成桩库/合成参考/合成求解器（`TST` 前缀，明确非图集数据）；只用临时目录。

## 三、复现命令与实际结果

均在本机项目根目录 `D:\My Python\结构计算程序` 执行，Python 3.13.16：

```powershell
python -B -m unittest discover -s foundation/incoming/D03 -p "test_*.py" -v
python -B foundation/incoming/D03/test_catalog.py
```

- 结果：**25 项全部通过**（0.24 s / 直接运行 0.18 s）。

CLI 实跑（退出码由 `$LASTEXITCODE` 核对）：

```powershell
# 1) 成功：已签发两桩，18/18 MATCH
python -B foundation/incoming/D03/batch.py --inputs "foundation/协作/签发/G1/inputs.json" --reference "foundation/协作/签发/G1/reference.csv" PHC400AB95/7x10.7 PHC400AB95/10x9.0
#    -> 退出码 0；requests_total=2；metric_status_counts={"MATCH":18}；conservation.ok=true
# 2) 逐项失败：第 2 项仅给桩型
python -B foundation/incoming/D03/batch.py --inputs "foundation/协作/签发/G1/inputs.json" --reference "foundation/协作/签发/G1/reference.csv" PHC400AB95/7x10.7 PHC400AB95
#    -> 退出码 1；items 状态 ["OK","AMBIGUOUS"]；候选 [7x10.7, 10x9.0]；18 格=9 MATCH+9 AMBIGUOUS，守恒成立
# 3) 缺参考：
python -B foundation/incoming/D03/batch.py --inputs "foundation/协作/签发/G1/inputs.json" PHC400AB95/7x10.7
#    -> 退出码 1；metric_status_counts={"NO_REFERENCE":9}
# 4) 输入文件不存在：
python -B foundation/incoming/D03/batch.py --inputs "foundation/协作/签发/G1/不存在.json" PHC400AB95/7x10.7
#    -> 退出码 2；stderr "文件错误…"
```

测试覆盖（对应任务卡逐项）：重复（配筋键重复全拒、JSON 重复字段）、模糊选桩（仅桩型列候选）、缺单位（材料缺/错后缀、单条记录缺后缀、参考表列缺单位/单位不符）、缺参考（文件缺失、参考表缺行）、单行失败（合成求解器单项 `NON_CONVERGED`，其余项保留、守恒成立）、总数守恒（请求数与 9×请求数逐项核对）、批次失败异常退出码（0/1/2 与 CLI 输出目录）。

## 四、未验证项与具体疑点

1. **未跑 Python 3.12**：本机只有 3.13.16；代码仅用标准库和 3.12 兼容语法（`from __future__ import annotations`、`X | None`、dataclass/replace），未在 3.12.10 实跑。
2. **未用全库数据验证**：未读 D01/D02 回包（D01 尚未最终核定；D02 不在本卡范围），全库规模性能、真实字段名与 17 列到本候选九项指标的列名映射未验证；本候选以 G1 字段英文名为准，需要主审在集成时按最终库结构映射。
3. **不签发新桩型**：候选 `catalog.py` 只做结构/单位校验与选桩，可装载合成结构；默认求解器仍是生产 `solve_one`，对未签发键返回 `INVALID_INPUT`，未扩写任何公式或设计判定。
4. **退出码口径**：`DIFFERENCE` 当前返回 0（比对已完成、差异是结果）；若主审希望全库回归中任何差异也返回非 0，需改 `batch_exit_code`，请裁决。
5. **未运行公共测试**：`foundation/test` 属于主审集成范围，本交付未改生产测试；未切分支、未提交、未推送。交付时工作区存在其他已暂存改动（与 D02 复核有关），非本任务所为，本任务仅写 `incoming/D03/`（该目录被 `.gitignore` 忽略，待主审 `git add -f` 入库）。