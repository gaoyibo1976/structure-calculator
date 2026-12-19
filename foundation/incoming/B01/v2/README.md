# B01｜截面几何基础函数 · 首审返修说明（v2）

- **任务号**：B01（v2，首审局部返修）
- **版本依据**：PHC-G1.1；审核报告 `foundation/协作/审核/B01.md`（2026-12-18 首审）
- **交付状态**：待复审（最终判定由主审完成）
- **交付目录**：`D:\My Python\结构计算程序\foundation\incoming\B01\v2\`
- **原包保留**：`foundation\incoming\B01\`（v1）未改动；v2 为完整文件
- **对应图集页**：23G409 PDF 第 24、38 页（PHC400AB95）；几何函数不读取原页
- **文件 SHA-256 前 14 位**：`geometry.py` 4B1055417EDB54；`test_geometry.py` 30D6561775CB1F

## 1. 文件清单（UTF-8）

| 文件 | 内容 |
|---|---|
| `geometry.py` | v2 候选实现（接口、frozen、字段顺序与类型均未改，仅处理三处数值边界） |
| `test_geometry.py` | v1 原 22 项测试全部保留 + 新增 7 项数值边界回归（共 29 项） |
| `README.md` | 本文件 |

## 2. 返修响应（逐条）

| 审核项 | 问题 | v2 处理 |
|---|---|---|
| 1 | `ring_geometry(10**400, 95, 308)` 在 `float()` 转换处抛 `OverflowError` | `_finite_real` 捕获 `OverflowError` 并改为 `raise ValueError(...) from exc`；bool/str/None 等非法类型仍在类型检查处抛 `TypeError` |
| 2 | `(400, 1e-9, 399.999999999)` 因 `r₂⁴−r₁⁴` 相减消减，I 相对误差约 1.29e-5 | 惯性矩改为 `I = A·(r₂² + r₁²)/4`（与 `π(r₂⁴−r₁⁴)/4` 代数等价），`A = π·t·(D−t)`、`W = I/r₂` 不变 |
| 3 | `(4e-100, 1e-100, 3e-100)` 返回 I=W=0 | 结果逐项要求有限且为正；`r_outer_mm、r_inner_mm、rp_mm、area_mm2、i_mm4、w_mm3` 任一项非有限或 `<= 0`（含非零量下溢为 0）即抛 `ValueError` |

- 接口签名 `ring_geometry(d_mm, t_mm, dp_mm) -> RingGeometry`、frozen dataclass、字段顺序与 `from __future__ import annotations` 类型注解均保留；严格尺寸边界 `D > 2t > 0`、`D−2t < Dp < D` 未变。
- 未改正式代码、公共记录、原始回包；未执行 Git 操作。

## 3. 新增回归测试（`TestNumericalBoundaryRegressions`，7 项）

1. `test_huge_int_converts_to_value_error`：`10**400` 分别作 d/t/dp 及 `-(10**400)` 作 d，均 `ValueError`。
2. `test_huge_int_still_type_errors_for_bad_types`：超大字符串仍 `TypeError`（类型分支未被误改）。
3. `test_big_int_within_float_range_still_accepted`：`(10**30, 10**29, 9*10**29)` 在 float 范围内仍正常返回正有限值。
4. `test_thin_wall_no_cancellation`：`(400, 1e-9, 399.999999999)` 的 A、I、W 与 80 位十进制（100 位 π 常数）参照相对误差均 < 1e-12（实测约 1e-16）。
5. `test_thin_wall_decimal_reference_not_self_fulfilling`：先证明旧式 `π(r₂⁴−r₁⁴)/4` 对 80 位参照确有 > 1e-6 误差，再核对 v2 结果 < 1e-12，避免同式自证。
6. `test_underflow_to_zero_raises_value_error`：`(4e-100, 1e-100, 3e-100)` 抛 `ValueError`。
7. `test_small_but_representable_section_accepted`：`(4e-50, 1e-50, 3e-50)` 仍返回全正有限值。

参照实现：`decimal.Decimal`，`localcontext()` 设 `prec=80`，π 取 100 位常数独立计算 `A=πt(D−t)`、`I=π(r₂⁴−r₁⁴)/4`、`W=I/r₂`；不使用被测函数作自身预期。

## 4. 复现命令与实际结果

```powershell
Set-Location "D:\My Python\结构计算程序\foundation\incoming\B01\v2"
py -3.12 -B -m unittest -v test_geometry
```

**实际结果**：Python 3.12.0，`Ran 29 tests in 0.001s`，`OK`，退出码 0。
- v1 原 22 项（`TestReferenceSample` 2、`TestAnalyticCases` 4、`TestDomainErrors` 10、`TestTypeErrors` 3、`TestResultObject` 3）全部通过。
- 新增 7 项（`TestNumericalBoundaryRegressions`）全部通过。
- G1 样例 `(400, 95, 308)` 仍逐位等于 `(200.0, 105.0, 154.0, 91027.64713776426, 1161171423.8011053, 5805857.119005526)`。

## 5. 未验证项

- 未做正式集成（未写 `foundation/core/geometry.py`，未改正式代码）。
- 未从 `foundation/test/` 以包导入方式运行 discover（集成后由主审执行）。
- 三组新增用例为主审压力算例，非图集实际尺寸；未另做随机大样本回归（首审主审已用 Random(55) 1000 组核对常规尺寸）。
- 未涉及材料、预应力、损失、换算截面或承载力（范围外）。

## 6. 具体疑点

1. **大面积下溢边界**：当前仅按「结果须为正有限」判断；若输入使 `A` 下溢为 0（如 D、t 同为 1e-200 量级）同样抛 `ValueError`，不再区分是 A、I 还是 W 下溢；若主审需要按字段细分异常文案可再调整。
2. **极小但可表达的次正规数**：如 I 为次正规正数仍按「有限正数」接受，未设最小正常数阈值；是否需要拒绝次正规结果请主审明确。
3. **边界浮点判定**沿用 v1：域校验用 `D−2t < Dp < D`，半径用 `r₁ = D/2 − t`；极端十进制下两者可能 1 ulp 不等，v2 未改。
4. 接受类型仍仅 `int`/`float`（拒绝 bool 与 Decimal/Fraction/numpy）；`dataclasses.fields(...).type` 仍为字符串 `"float"`（因 `from __future__ import annotations` 保留）。