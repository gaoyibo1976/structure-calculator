# B02｜独立测试与防串值 · 首审返修说明（v2）

- **任务号**：B02（v2，首审退回局部返修）
- **版本依据**：PHC-G1.1；审核报告 `foundation/协作/审核/B02.md`（2026-12-18 首审）
- **交付状态**：待复审（生产接口未实现，契约断言未联调）
- **交付目录**：`D:\My Python\结构计算程序\foundation\incoming\B02\v2\`
- **原包保留**：`foundation\incoming\B02\`（v1）未改动；v2 为完整文件
- **图集页码**：黑盒契约测试，不读取图集原页与 `reference.csv` 内容
- **文件 SHA-256 前 14 位**：`test_isolation.py` 236A3773F94274；`cases.json` 37DF76F6FD0634

## 1. 文件清单（UTF-8）

| 文件 | 内容 |
|---|---|
| `test_isolation.py` | 完整测试源码：3 个辅助测试类（12 方法，无生产依赖）+ 6 个生产契约测试类（26 方法，延迟导入生产接口）+ 公共基类 `_ProductionBase`；共 38 个测试方法 |
| `cases.json` | v2 场景：辅助测试 H01～H12、生产契约 S01～S24、显示舍入规则、执行路径与实际结果、缺失接口、未决假设 |
| `README.md` | 本文件 |

## 2. 返修响应（逐条）

| 审核项 | 问题 | v2 处理 |
|---|---|---|
| 1 复制错误 | `read_text`/`write_text` 在 Windows 把 55 个 LF 改成 CRLF（1058→1113 字节），setUpClass 哈希失败；默认路径在回包与 v2 下定位不到 | 新增 `copy_inputs_exact`（`shutil.copyfile` 字节级复制）与 `write_text_utf8`（`write_bytes`）；保留哈希断言，并在 `setUpClass` 首步注册 `addClassCleanup(_verify_and_cleanup)`，初始化异常也核对基准哈希；`find_g1_dir` 保留 `PHC_G1_DIR` 优先，否则从本文件逐级向上找 `<项目根>/foundation/协作/签发/G1/inputs.json`，回包 B02、B02/v2、正式 foundation/test 均可定位 |
| 2 舍入 | 内置 `round` 对 88.5 得 88，违反 G1 Q14 | 新增 `display_half_up`：`Decimal(str(float(value))).quantize(quantum, ROUND_HALF_UP)`；`display_sigma_pc_mpa` 用 0.01 两位小数（5.125→5.13），`display_integer` 用 1 取整（88.5→89）；`display_reference_row` 只用于参考显示值，computed/delta 用求解全精度，断言 `delta==computed−reference` |
| 3 未改字段误通过 | 仅检查状态属于枚举 | 一致样本九项**全部 MATCH**；MR+10 后**仅** `mr_knm` 为 DIFFERENCE，其余八项仍 MATCH 且 `computed/reference/delta/status` 与修改前逐项相等；保留整体与逐项断言、结果不变检查、全精度检查 |
| 4 隔离覆盖 | 临时文件用随机名，检不出偷读同目录固定名 `reference.csv` | 每测试独立 `TemporaryDirectory`，`inputs.json` 与 `reference.csv` 同目录；`test_reference_lifecycle_with_immutable_snapshot` 依次走 无文件→合成一致→仅 MR+10→篡改为荒谬值→删除，每步求解结果与首次深拷贝快照对比；新增 `test_sibling_reference_not_read_by_solver`（干净目录快照 vs 同目录含篡改 reference 的目录求解）与 `test_each_test_gets_distinct_temp_dir`；AMBIGUOUS 补查 `values=={}` 且 `reason` 非空字符串；基准目录只读（class cleanup 核对 SHA-256） |
| 延迟导入 | 无生产模块时需独立验证助手 | 生产模块仅在 `_ProductionBase.setUpClass` 的 `load_production()` 内导入；辅助测试类不触发导入，可单独运行 |

无 skip、无 mock、无模拟求解器；未导入或调用 `probe.py`。

## 3. 复现命令与实际结果（Python 3.12.0）

```powershell
Set-Location "D:\My Python\结构计算程序\foundation\incoming\B02\v2"

# 静态检查
py -3.12 -m py_compile test_isolation.py    # 实际：退出码 0
py -3.12 -m json.tool cases.json            # 实际：退出码 0

# 辅助测试（无生产依赖，可独立运行并实际通过）
py -3.12 -B -m unittest -v test_isolation.TestCopyHelpers test_isolation.TestPathHelpers test_isolation.TestDisplayHelpers
# 实际：Ran 12 tests in 0.085s，OK，退出码 0
#   TestCopyHelpers 4、TestPathHelpers 4、TestDisplayHelpers 4

# 完整模块（含生产契约断言）
py -3.12 -B -m unittest test_isolation
# 实际：Ran 12 tests in 0.051s，FAILED (errors=6)，退出码 1
#   6 个生产契约测试类在 setUpClass 延迟导入 foundation.core.units 报 ModuleNotFoundError: No module named 'foundation'
```

- **已实际通过（12 项辅助测试）**：复制助手 4（LF 字节一致、CRLF 字节一致、真实 inputs.json 副本字节/大小/SHA-256 与原件一致、文本写入助手的换行保持）；路径助手 4（PHC_G1_DIR 优先、从 v2 文件位置定位、模拟 B02/v2 与 B02 与 foundation/test 及项目根起点定位、无标记抛 FileNotFoundError）；舍入助手 4（88.5→89 等整数半入、5.125→5.13 等 σpc 两位半入、不改写输入、参考行 14 列布局与 mr_offset 仅改 MR 列）。
- **未运行（26 项生产契约断言）**：生产接口未实现，全部 6 个生产契约测试类在延迟导入处报错（测试运行器显示为 6 个 errors，内含 26 个方法）；**不得视为通过**。
- 集成后运行：`python -m unittest discover -s foundation/test -p "test_*.py" -v`（项目根目录）。

## 4. 测试结构

| 类 | 依赖 | 方法 | 覆盖 |
|---|---|---:|---|
| `TestCopyHelpers` | 无 | 4 | H01–H04 字节级复制（LF/CRLF/真实 inputs.json） |
| `TestPathHelpers` | 无 | 4 | H05–H08 环境变量优先、多位置定位、缺标记异常 |
| `TestDisplayHelpers` | 无 | 4 | H09–H12 ROUND_HALF_UP 舍入与参考行构造 |
| `TestSelectionAndSingle` | 生产接口（延迟） | 3 | S01–S03 |
| `TestBatch` | 生产接口（延迟） | 3 | S04–S06 |
| `TestUnits` | 生产接口（延迟） | 3 | S07 |
| `TestInvalidInputs` | 生产接口（延迟） | 9 | S08–S16 |
| `TestUnverifiedAndMissing` | 生产接口（延迟） | 3 | S17–S19 |
| `TestReferenceIsolation` | 生产接口（延迟） | 5 | S20–S24 |
| `_ProductionBase` | 生产接口（延迟） | 0 | 公共夹具：独立临时目录、字节复制、基准哈希 addClassCleanup |

## 5. 未验证项

- 26 个生产契约断言全部未联调（生产接口 `foundation.main.service`、`foundation.core.units`、`foundation.validation.compare` 不存在）。
- 未验证 `compare_one` 实际容差与 `items` 实际形态（测试用 `_items_by_field` 兼容 dict 与 list）。
- 未验证 `AMBIGUOUS` 的返回结构是否与首审要求一致（v2 按首审要求断言 `values=={}` 且 `reason` 非空）。
- 「硬编码读取其他目录」无法由本测试检出，按首审说明由 R2 代码审查排除。
- 本测试只验证契约与隔离，不证明算法正确，不替代 R2 复算与 G2 审核。

## 6. 具体疑点（同 cases.json `unverified_and_assumptions`）

1. `items` 若为 list，要求项内含 `field` 键；若正式实现为其它键名需同步测试。
2. 一致样本按显示半单位处理，若主审容差定义不同需按 G1 正式容差复核 S20 第一步。
3. `AMBIGUOUS` 附带候选列表的字段名未定；当前仅查 `values` 为空与 `reason` 非空。
4. S12 用合法 JSON 数字字面量 `1e999` 解析为 inf；加载器若先字符串校验仍应得 `INVALID_INPUT`，触发路径可能不同。
5. S15「未知单位字段」以在 pile 增加 `d_mm_unit="cm"` 构造；若正式定义不同需调整。
6. `reference.csv` 的 `vr_kn`、`lift_limit_m` 为存档列，临时参考行占位填 `0`/`0.0`，不参与九项比较。