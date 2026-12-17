# 檩条防火计算程序 · 代码调用思维导图

![檩条防火计算程序代码调用思维导图](purlin_fire_call_mindmap.png)

> 依据当前源码静态整理，生成脚本：[purlin_fire_call_mindmap.py](purlin_fire_call_mindmap.py)。  
> 图中“→”表示调用或数据流，“≡”表示同一函数对象。只列主要调用链，绘图、摘要、缓存与参数校验从略。

## 一眼看懂的调用主线

```text
启动界面.bat / python main.py
        │
        ├─ gui.py → ThreadedServer → Handler
        │      ├─ GET  /api/meta   → build_meta
        │      ├─ POST /api/calc   → do_calc
        │      ├─ POST /api/export → do_export
        │      └─ POST /api/pkpm   → do_pkpm → pkpm_import
        │
        └─ main.py → run
               │
               └──────────────┬──────────────────┐
                              ▼
                   verify.verify_purlin
                              │
       ┌──────────────┬───────┼────────┬──────────────┐
       ▼              ▼       ▼        ▼              ▼
   材性/截面      弯矩/应力 临界温度  附录D查表   温度时程→承载力/临界校核
       │              │        │        │              │
       └──────────────┴────────┴────────┴──────────────┘
                              │
                      format_report / plot_b64 / summarize / time_table
```

## ① 启动入口

| 入口 | 主要动作 | 最终去向 |
|---|---|---|
| `启动界面.bat` | 切 UTF‑8 代码页、探测可用 Python | `python gui.py [--port] [--no-browser]` |
| `gui.main()` | `pick_port` → `ThreadedServer(Handler).serve_forever()` | 后台预热 `_warmup → purlin_section`；定时 `webbrowser.open(url)` |
| `main.py → main(argv) → run(case)` | 读默认或 `case.json` 参数 | `verify_purlin → format_report → plot_curves → dump_json` |
| 命令行输出 | — | `output/计算书.txt`、`升温曲线.png`、`result.json` |

## ② 界面交互层：gui.py

| 路由 | 主要调用链 | 返回/作用 |
|---|---|---|
| `GET /api/meta` | `build_meta → _default_case` | 默认工况、钢材、保护类型、附录D档位等界面选项 |
| `POST /api/calc` | `do_calc → build_case → verify_purlin → summarize / time_table / plot_b64 / format_report` | JSON：摘要、时程表、base64 曲线图、计算书文本 |
| `POST /api/export` | `do_export → build_case → verify_purlin → format_report / plot_b64 / summarize / time_table` | 写入 `output/` 的 4 个结果文件 |
| `POST /api/pkpm` | `do_pkpm → pkpm_import`：`decode_bytes → parse_text → compare_section / load_ratio → gui_payload / summary_dict` | 解析 PKPM 檩条计算书，缓存 `_LAST_IMPORT` 供后续 `build_case` 回填 |

界面与命令行最终都进入同一个主验算函数，没有第二套防火算法。

## ③ 核心验算：verify.verify_purlin(**case)

1. **材料**：`steel_bridge.steel_material()` → `get_steel_material_properties(grade,t)`，取得 `f / fy / fv / E`。
2. **截面**：`steel_bridge.purlin_section()` → 默认 `_section_fast()` → `sectionproperties` 的 `cee_section → Section → 几何特性`，得到 `A / Ix / Iy / Wx / Wy`；同时按所选 `fv_mode` 计算 `F/V`。只有 `warping=True` 才走完整的 `inward_lipped_channel_section`。
3. **内力与应力**：`steel_bridge.purlin_moments ≡ bending_moments → Mx、My`；`steel_bridge.section_corner_stress → c_section_corner_stresses → σ1..σ4 → σmax、R`。
4. **临界温度**：`critical_temperature()` 取表7.2.1 强度比临界温度 `T′d`；`critical_temperature_723()` 取表7.2.3 稳定比临界温度 `T″d`；`Td=min(T′d,T″d)`。
5. **高大空间参数**：`appendix_d.lookup(area,space_height,z,power_type,growth_rate)` → `Tz、η、μ、β`。
6. **逐曲线验算**：循环 `standard`、`large_space`：
   - `sb.temperature_history(...)` → `t_list、Ts_list、Tg_list`；
   - `_safe_eta → sb.eta_sT → strength_reduction_factor` → 高温强度 `fT`；
   - `_first_crossing` → `t_capacity、t_critical、pass`；
   - 保存 `eta_at_Tm、fT_at_Tm、overall` 等。
7. **报告**：`format_report(res)` 汇总输入、截面、内力、`R/Td`、两法时程，生成中文计算书。

## ④ 共享基础库：steel.core

| 模块 | 主要被调用的函数 | 调用方 |
|---|---|---|
| `steel.core.fire.temperature` | `steel_temperature_history`；其内部按曲线调用 `standard_fire_temperature`、`large_space_fire_temperature` | `steel_bridge.temperature_history` / `verify_purlin` |
| `steel.core.fire.heat_transfer` | `bare_heat_transfer_coefficient`、`protection_heat_transfer_coefficient`、`steel_temperature_rate` | 温度时程内部 |
| `steel.core.fire.material` | `strength_reduction_factor` | `sb.eta_sT` ← `_safe_eta` / `_at_Tm` |
| `steel.core.fire.critical_temperature` | `critical_temperature_by_strength_ratio`、`bending_critical_temperature_by_stability_ratio` | `critical_temperature`、`table_723`、钢梁模块 |
| `modules.steel.purlin` | `bending_moments`、`c_section_corner_stresses` | `steel_bridge.purlin_moments = bending_moments`、`section_corner_stress` |
| `modules.steel.material_properties` | `get_steel_material_properties` | `steel_bridge.steel_material`、旧材性入口 |
| `config.steel_fire` / `config.appendix_d` | 规范常数、高温参数表、附录D数据与查表 | 各共享计算模块 |

`steel_bridge.py` 中导入但未被本主链调用的 `high_temperature_design_strength`、`light_protection_temperature_approx` 等导出名未画入核心节点；后者只在[验证脚本](../steel/purlin_fire/validate.py)中使用。`appendix_d.py`、`table_723.py` 以及 `steel.core` 内保留的历史模块名是兼容入口或薄包装，实际公式统一位于 `steel.core.fire` 等共享模块，不再保有第二套防火公式。

**开发期验证旁路（不在运行调用链）**：`steel/purlin_fire/validate.py` 直接调用 `steel_bridge.fire_standard`、`fire_large_space`、`temperature_approx_623` 等共享函数做基准核对；`tests/test_purlin_gui_startup.py` 从真实批处理启动界面，经 `/api/meta`、`/api/calc` 做到端到端验证。

## 重新生成

```powershell
D:\Python37\python.exe docs\purlin_fire_call_mindmap.py
```

生成的 PNG 为 5145×4094 像素，适合放大查看；放大后函数名、参数和箭头均可辨认。
