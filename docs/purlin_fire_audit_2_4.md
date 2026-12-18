# 檩条防火专项审查 · 第 2.4 批

基线为 `refactor/steel-fire` 的 `e52dd18`。本批只提交审查记录，未修复生产代码。优先处理同一请求随缓存状态改变验算结论的问题。涉及切换形状系数的历史连续计算结果应在修复后重新计算，核对实际采用值与原始输入。

## 1. 紧急复现 PF-01

> 第 2.5 批更新：已修复。以下为旧版复现记录。现在仅缓存快速路径的截面几何标量，每次重算受火口径与人工值。预热前后，人工 200 均为 450.08℃，code4 均为 850.57℃。另用 24 次并行调用对照两条独立时程，并在临时目录验证切换后的导出。历史结果不会自动更新，请重启旧服务后复算。回归见[缓存测试](../tests/test_steel/test_purlin_fire_cache.py)与[启动接口测试](../tests/test_purlin_gui_startup.py)。

[钢结构适配层](../steel/purlin_fire/steel_bridge.py#L194)把截面尺寸、外圆角半径和翘曲开关作为缓存键。缓存中却包含本次请求的 F/V 数值和口径。命中时直接返回旧结果，跳过第 207～221 行口径选择。浅复制也共享内部字典。[界面预热](../steel/purlin_fire/gui.py#L91)会提前计算默认截面，因而第一次人工输入也可能失效。

### 本地接口复现

在相同的 Python 3.7 环境启动独立的本地 Handler，使用同一服务进程依次 POST 到 `/api/calc`。其余字段采用界面默认值，截面 C200×70×20×2.5，Q235，跨度 6 m，线荷载 1.59 kN/m，耐火时间 60 min。两条请求如下。

```json
{"fv_mode":"override","fv_override":200,"fire_rating_min":60,"protection":{"kind":"expanding","Ri":0.20}}
```

```json
{"fv_mode":"code4","fv_override":null,"fire_rating_min":60,"protection":{"kind":"expanding","Ri":0.20}}
```

下表只列标准火灾，临界温度均为 506.2163℃。每组开始前在测试进程清空截面缓存，组内不清空。预热组显式调用一次界面同名预热函数。未调用导出接口。

| 初始状态 | 请求顺序 | 实际口径 | F/V (m⁻¹) | 最高钢温 (℃) | 程序结论 |
|---|---|---|---:|---:|---|
| 空缓存 | 先人工 | override | 200.0000 | 450.08 | 满足 |
| 同上 | 再 code4 | override | 200.0000 | 450.08 | 满足 |
| 预热后 | 先人工 | code4 | 841.3635 | 850.57 | 不满足 |
| 同上 | 再 code4 | code4 | 841.3635 | 850.57 | 不满足 |
| 空缓存 | 仅 code4 | code4 | 841.3635 | 850.57 | 不满足 |

这组对照验证请求隔离性，未裁定 code4 几何公式是否适用于具体构造。相同问题也在裸钢内核复现，顺序为 code4、code3、人工 200、人工 350。独立执行分别取 841.3635、763.3563、200、350，连续执行全部取 841.3635。

**修复验收**：仅缓存与截面几何有关的数据，按每次请求计算形状系数并校验人工值。预热、正序、逆序、重复人工值变更、不同圆角及并行请求都应与独立执行一致。比较输入、实际口径、F/V、两条曲线、计算书及重新导出结果。不能依赖用户重启或手工清缓存。

## 2. 目录与调用关系

审查前 `steel/purlin_fire/` 下有 32 个 Git 跟踪文件。14 个 Python 文件共 3,206 行，包含注释和空行。另有 4 个批处理、1 个 HTML、2 个 JSON、2 个 Markdown、6 个 PNG、3 个 TXT。下表行数只统计 Python。

| 文件 | 行数 | 职责 |
|---|---:|---|
| __init__.py | 33 | 包入口，向 sys.path 追加平铺脚本目录 |
| gui.py | 708 | HTTP 服务、输入规范化、预热、导入、绘图、摘要、导出 |
| main.py | 194 | CLI、默认算例、模板、绘图与含时程的结果 |
| verify.py | 543 | 内核与文本计算书 |
| steel_bridge.py | 253 | 库定位、截面计算与缓存、受火口径、公共函数适配 |
| pkpm_import.py | 687 | OUT 解码、解析、组合、对照、荷载比及 CLI 接力 |
| appendix_d.py、table_723.py | 30、33 | 公共库兼容入口，不是独立数据源 |
| validate.py | 224 | 多组算例及验证报告生成 |
| tools/build_zip.py、check_env.py、make_portable.py | 114、158、158 | 打包、环境自检、便携运行时 |
| tools/scan_jgt.py、scan_radius.py | 32、39 | 截面和半径扫描辅助脚本 |

其余文件包括根目录启动批处理、case.json、ui/index.html，tools 下的说明与三个启动/打包批处理，docs 下的圆角说明、规范文本及五张参考图，output 下的计算书、验证报告、升温曲线及 result.json。输出是历史快照，本批没有覆盖。已有[调用导图](purlin_fire_call_mindmap.md)可配合阅读。

### 三条入口

1. [网页](../steel/purlin_fire/ui/index.html#L458)通过 /api/meta 读取选项，collect 提交到 [gui.py](../steel/purlin_fire/gui.py#L438) 的 do_calc，经 build_case、verify_purlin 后生成摘要、时程表、图和计算书。/api/export 使用 LAST.case 重新计算并写四个固定文件。
2. [命令行](../steel/purlin_fire/main.py#L149)直接传入默认值或 JSON，绕过 GUI 校验。case.json 比内置默认值少两个空明细键，其余相同。CLI 的 result.json 有完整时程，GUI 的同名文件是 case、summary、time_table。两套文件不能直接互换。
3. [PKPM 导入](../steel/purlin_fire/pkpm_import.py#L73)经 parse_text、组合解析、截面对比、fire_load_line、load_ratio、normal_check 和 gui_payload 回填。命令行 --fire 直接构造 fire_case。GUI 回填将 R 舍入到六位，CLI 直接传值。导入界面明确限定简支卷边 C 形，未找到独立 Z 形、连续或搭接模型入口。

### 计算与依赖

- [verify_purlin](../steel/purlin_fire/verify.py#L56)调用 steel_bridge。默认通过 sectionproperties 的 cee_section 做几何分析，翘曲可选路径调用 steel/core/inward_lipped_channel.py。显式 r_out 优先于 r_ratio×t。口径有 code4、code4_plain、code3、box、double、single、lib 及人工值。
- [公共檩条力学](../steel/core/purlin.py)将线荷载按坡度分解，强轴用全跨，弱轴用 L/(n+1)，分别按简支均布弯矩计算。四角应力叠加轴力和双向弯矩，手工自算按最大绝对值除以 f。拉条数量改变弱轴计算长度，不等于完成整体稳定验算。
- 材料经 steel_material_properties、material_properties 和 config/steel_material。防火共享模块位于 steel/core/fire：config、material、critical_temperature、temperature、heat_transfer、appendix_d，插值依赖 core/utils/interpolation。钢梁专用 beam.py 不在檩条主链。GUI 有给定热阻、厚度、非轻质参数和直接传热系数等输入，未见调用钢梁设计反算流程。
- PKPM 的 R_direct 取轴力与双轴应力组合，R_legacy 按常温应力比例折算，两者可用时取大。R′ 由强轴和常温稳定系数计算。自算或人工路径缺少 R′ 或 φb 时只有强度临界温度。两条曲线均逐步比较材料强度与判定应力，并与临界温度法取逻辑与，再分场景返回。large_space=None 会启用示例场景。

## 3. 其余问题及证据等级

下列编号为本次问题清单，早期讨论中的 PF 分类仅是审查方向。P0 优先处理可能改变结论或给出错误依据的问题，P1 需核定模型及输入，P2 关注可复现性和维护。合成数据只用于软件路径测试。

| 编号 | 证据与影响 | 验收要求 |
|---|---|---|
| PF-02 P0 | pkpm_import.py:412–439，实测空 combos 且无警告返回 pass=True。gui.py:510–545 对不通过仅提示，verify.py:214–218 没有接收常温结论 | 区分未识别、失败、通过，缺资料或失败不得呈现无条件合格。GUI、CLI、导出一致 |
| PF-03 P0 | pkpm_import.py:342–352 的 full_effective=False 不阻止采用原截面。verify.py:299 判断非 None，False 也走肯定分支。合成无锚点输入实测输出“85.49 MPa < — MPa → 全截面有效” | 分别测试真、假、缺证据，缺证据不得推导全截面有效，计算路径先专项核定 |
| PF-04 P0 | verify.py:89、111–130 说明明细不参与计算，实际读取 R_prime 和 phi_b。默认 self 经 build_case 注入 0.85 和 0.6，R 仍为 0.689961，Td 从 506.216℃ 变为 384℃。此为直接接口实验，未证明正常页面会发出该组合 | 定义来源互斥、明细和数值一致性，切换来源清除无关字段。gui.py:70–82 全局最近导入键缺牌号、轴力、R 等，应测试两个会话交错 |
| PF-05 P0 | pkpm_import.py:253–272 解析风参数后未用于火灾组合，仅计算单组线荷载。verify.py:251、348 沿用“6.3”引用。手填 q 已是设计值，不能再次组合 | 分离直接输入与 PKPM 组合，核查风向、投影、活雪积灰、频遇和准永久值、最不利效应及采用依据 |
| PF-06 P1 | pkpm_import.py:318、393–409，合成 1 kN 轴力产生 N_fire=1000 N，fire_case 却传 N_axial=0。折算与自算、报告数据来源不一致 | 保留原值及单位，区分常温与火灾轴力，缺失字段不得直接解释为零 |
| PF-07 P1 | verify.py:38–53、194–213 两个等值均记为失效，材料 ValueError 统一按零强度。R>0.90 的外部路径还断言常温超限 | 独立测试达到、超过及材料异常，区分表外值和常温结论 |
| PF-08 P1 | gui.py:194–236 实测 1.9 道拉条被转成 1，道数减少改变计算长度。_num 没有统一有限性检查，界面与内核轴力限制不一致 | 拒绝小数、布尔、非有限值；统一符号、单位和输入边界 |
| PF-09 P1 | verify.py:99–134、194–213 的自算是毛截面强度；接力路径可能额外比较稳定临界温度。未见逐时独立高温稳定承载力分支。不能直接移植钢梁算法 | 核定冷弯薄壁、双向弯曲、局部屈曲、拉条及屋面约束适用条件，明确未验项目 |
| PF-10 P1 | steel_bridge.py:207–221 多种卷边周长和盒式口径并存。verify.py:278–280 固定说明 r=3t 和两面受火。PKPM 截面显示与实际 F/V 分母可能来自不同截面 | 按构造核定周长，报告分别列实用半径、面积来源和受火面；核对保护层与口径组合 |
| PF-11 P2 | ui/index.html:830–875 使用上次结果导出，修改、失败和重置时需核对状态。gui.py:452–481 与 main.py:124–168 写同名不同结构结果 | 检测过期结果，避免并发覆盖，保存可回放输入及版本 |
| PF-12 P2 | validate.py:25–29、193–224 允许跳过或捕获接力异常，结尾仍固定输出已校核。环境和工具还存在路径依赖 | 校核分通过、失败、跳过，失败应有非零退出码，保存独立回归夹具 |

规范核对入口为 [GB 51249 第3.2节](https://gf.cabr-fire.com/m/article-27441.htm)、[第7.1节](https://gf.cabr-fire.com/article-27453.htm)、[第7.2节](https://gf.cabr-fire.com/article-27454.htm)。本批记录程序行为，未完成冷弯构件规范适用性裁定。

## 4. 验证范围与后续顺序

在项目根目录使用 D:\Python37\python.exe，分别运行以下 unittest 发现命令，7 + 68 + 4 = 79 项通过。

```powershell
python -B -m unittest discover -s tests/test_steel -p test_purlin_shared.py
python -B -m unittest discover -s tests/test_steel -p test_fire_*.py
python -B -m unittest discover -s tests -p test_purlin_gui_startup.py
```

前两组覆盖共享力学及防火公共函数，第三组覆盖批处理启动、元数据、默认 API 及服务存活。均不能替代连续请求测试。项目 .venv 的 Python 3.14 在本机加载到 Python 3.7 的 NumPy 1.21.6，截面计算导入扩展失败。未改解释器或安装依赖。未执行覆盖历史报告的 validate.py、打包、真实 OUT 全流程、实际浏览器操作或并发压测。

1. 第 2.5 批先为 PF-01 建立失败回归并修复缓存，分别验证同进程内核和预热后的 HTTP 接口。复查既有输出时另存结果。
2. 紧接着完成 PF-02～04、06 的 PKPM 输入、有效性和报告核对，增加匿名样例及缺项反例。同步核定冷弯截面和温度验算方法。
3. 交叉处理 PF-05 与钢梁 BF-26。共享组合规则，保留檩条坡度、荷载方向和直接输入路径。
4. 接续输入、稳定、周长、传热和保护层专项，随后完成界面导出、运行环境及两模块回归。节点和连接模块维持冻结。
