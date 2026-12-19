# G4 签发记录 · 2026-12-19

**G4 通过（限 23G409 图集复现：PHC 全库九项表值及候选 N–M 包络）。** 本记录由 DeepSeek Flash 代主审在用户授权下出具，待 Codex 恢复后复审。基准 develop `9f72c23` + 本批；沿用 [G1 字典](../G1/数据字典.md)、Q01～Q17、[G2 记录](../G2/README.md)、[G3 限制签发](../G3/README.md)及 D01～D04 复验记录。

## 签发对象

- **PHC 全库**：23G409 第 24～28 页表 1-1～1-5 的 **69 个数据行 / 69 个唯一配筋键 / 47 个（直径-型号-壁厚）分组**，含 22 个括号备选配筋行；未删行、未按误差剔除、未把同名变体合并。来源为 D01 复验版（D02 逐格一致）的 1173 格原表，经 [build_full_library.py](../../../validation/build_full_library.py) 确定性生成：
  - [full_phc.json](../../../data/inputs/full_phc.json)：`PHC-G1.1` 结构，69 条 `PileSpec` 候选输入，3 种工艺。
  - [full_phc.csv](../../../data/reference/full_phc.csv)：69 行九项参考显示值（另带 key、pdf_page、source_row 溯源），仅用于比较，不传入求解器。
- **表值复现**：`core.section.solve_section` 对 69 条记录输出九项值，Q14 显示后与 D01 **621/621 MATCH**；69 条全部 `OK`；无缺键、重复、空值、非有限值。原值最大绝对差：σpc 0.0049985 MPa（半格 0.005），MR 0.49315、Mcr1 0.48841、Mcr2 0.49981、NT 0.5、Ncr1 0.49817、Ncr2 0.49518、抱压/锤击 NR 0.47523、顶压 NR 0.37821 kN·m 或 kN（半格 0.5）。逐格明细在 [table_comparison.csv](table_comparison.csv)。
- **候选 N–M 包络**：`Envelope.build` 与 `main.service` 对 69 个截面 × `hammer`/`side_press`/`top_press`，以每段 64 等分生成候选：**207/207 OK、27,117 个点全部有效**，最大轴力残差 `3.73e-9 N`，点在 `alpha∈[0,1]` 内。上端控制：锤击/抱压各 `AXIAL_CAP` 65、`ZERO_MOMENT` 4；顶压 `ZERO_MOMENT` 57、`AXIAL_CAP` 12。原 `SIGNED` 两候选保持原样；新增 [phc_full.py](../../../core/phc_full.py) 的 `G4_SIGNED` 全库 69 条，G3 的两条为其子集。
- **D03 批量入口**：D03 候选经修正提升为 `main/atlas_catalog.py` 与 `main/atlas_batch.py`（文件读取→选桩→求解；参考比较；分组统计）并在全库运行：`run_batch` 退出 0，69 个请求全部 OK，621 个指标 MATCH，守恒 `ok=true`。修正：公称直径只接受签发的 `7.1/9.0/10.7/12.6/14.0` 文本（`10.70`、`9.00` 等不再绕过重复检测）；`bar_area_mm2` 必须等于该公称直径的公称面积（7.1→40、9.0→64、10.7→90、12.6→125、14.0→154 mm²）。未知顶层字段状态复测为 `UNKNOWN_FIELD`，[D03 记录](../../审核/D03.md)原先误记的第三条已撤回。

## 全库回归发现并修正的内核边界

仅在把签发范围扩到全部 69 条后暴露：**全部 20 个 C 型 × `top_press`** 的表值 NR=0.8fcA 对应轴力比 `alpha=(N+…)/H > 1`（约 1.019～1.023），超出 Q15 的 `alpha∈[0,1]` 几何域；原 `Envelope.build` 直接抛 `ArithmeticError("截面参数或单调域异常")`，207 条中 20 条不能生成。A/B 型及锤击、抱压不受影响。

修正（[core/interaction.py](../../../core/interaction.py)）：上限搜索取 `min(axial_cap_kn, N(alpha=1))` 后仍要求端点导数变号、定位峰值并按外矩非负性找零点；不外推 `alpha>1`，也不把负外矩截为零。例 PHC1000C130/32x14.0 的 `top_press` 现为 `ZERO_MOMENT`，`upper_kn=9215.418`，表值 `axial_cap_kn=10204.622` 保留；请求 `upper_kn+1` 返回 `OUT_OF_DOMAIN`。`solve_section` 九项未改，G1/G2/G3 两候选原结果未变；既有 139 项测试与新增 31 项全部通过（**170 项**）。

## 抽样与例外清单

- D04 的 166 个点中，29 个平台/平台角点（同一 N 对应一段 M，不可按单值 N 外推）、137 个非平台点可与 `hammer` 候选在相同 N 下对照；无点落在域外。**131/137 的 |M读−M算| ≤ 该点 `dm_knm`；6 个超过**，均为 `normal` 的受拉段且读值偏大：S02 N=−500.85/Δ12.83(限12.6)、−1397.72/Δ14.92(12.6)、−1550.01/Δ12.79(12.6)；S03 N=−698.18/Δ15.60(11.7)、−898.72/Δ12.29(11.7)、−1099.25/Δ14.35(11.7) kN·m。全部明细在 [summary.json](summary.json) 的 `d04.exceed`。这些是读图-候选差异的例外，**不改读数、不反推公式、不用于配筋归属或按误差挑线**；G4 不宣称逐点精确吻合。
- D04 的 `quality=normal/uncertain` 只表示墨线可辨性，不等于配筋归属确认；归属仍是标签邻接判读假定。S01 的 N≈810～−842 合并暗带按 D04 限制留缺不补；四张 overlay 不入库。
- **G4 不包含**：`vr_kn`（受剪）与 `lift_limit_m`（钩吊长度）——D01 中这 **138 格**（69×2）仍仅存档，当前没有实现/核对公式；`螺旋箍筋规格`（69 格）仅原表资料，未参与现受弯/轴力公式。其余 5 个输入列（D、t、型号、纵筋、Dp）进入 `PileSpec`。因此 1173 格中 621 格计算对照、5×69 输入进入计算、1×69 与 2×69 仍为输入存档/未核。不得把 G4 说成 1173 格全部计算通过。
- G1/G2/G3 的假设全部继续有效：C45 放张代理、方案 L 的 p0、未计压屈、η=1、受压扣 20 mm、仅图集模式、均匀充分传力、无设计工况判定。除 D04 四个样本外的曲线未逐图核对；D04 也只有读图包络，不是统计置信区间。配筋归属（尤其 PHC400AB95 双候选）未由文字证据确认，禁止按最小残差选；不得作为工程设计合格判定。

## 复跑与证据

2026-12-19 项目根目录、Python 3.12.0：

```powershell
python -B -m foundation.validation.build_full_library   # 重生成 full_phc 输入/参考
python -B -m foundation.validation.review_r4            # 读已核数据复核；退出 0
python -B -m unittest discover -s foundation/test -p "test_*.py"   # 170 项通过
python -B -m unittest discover -s 项目工作记录/对话归档           # 6 项通过
python -B -m foundation.main.cli --inputs foundation/data/inputs/full_phc.json PHC1000C130/32x14.0
python -B -m foundation.main.cli --inputs foundation/data/inputs/full_phc.json --curve --process top_press --steps 8 PHC1000C130/32x14.0
```

`review_r4.py` 的 `summary()` 输出保存在 [summary.json](summary.json)；其中 `table` 给出 69 OK/621 MATCH 与原始最大差，`curves` 给出 207/207、27,117 点、残差与上端控制，`batch` 给出 D03 批处理结果与守恒。全表逐格原值/差值/显示差见 [table_comparison.csv](table_comparison.csv)（621 行，`status` 全为 MATCH）。

**G4 结论：通过（限上述图集复现全库九项表值与候选包络）。** 下一步进入 R5：先做设计/标准/图集工况边界与应用接口，再分发 E01、E02；组合验算、抗剪、钩吊、压屈、工程设计及发布范围均未签发。R4 主审复核记录见 [审核/R4.md](../../审核/R4.md)。未改 main，不推送归档正文；本批代码、文档与证据按 V1.4 推送 gitee、github 的 develop。
