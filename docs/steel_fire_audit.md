# 钢结构防火计算治理记录

日期：2026-12-17  
范围：钢结构库，优先防火计算。混凝土旧程序冻结，不在本轮范围。

## 1. 唯一实现位置

唯一共享计算核心是 `steel/core`（Python 包 `steel.core`）。当前仍在维护的钢结构公共
计算均从这里调用；`structure_calc` 已整体迁回并删除，不再存在第二套核心包。位置如下：

| 模块 | 职责 |
|---|---|
| `fire/config.py` | GB 51249 高温折减、临界温度、稳定参数的常量与数据表 |
| `config/steel_stability.py` | GB 50017 附录C βb、附录D 轴压稳定系数表 |
| `config/steel_material.py` | GB 50017 表4.4.1 钢材强度指标及厚度分档数据 |
| `fire/appendix_d.py` | CECS 200:2006 附录D 规范表和参数查表；旧数据唯一来源 |
| `utils/interpolation.py` | 线性插值、端点截断、最近档位选择 |
| `fire/temperature.py` | 标准/高大空间空气升温、钢构件温度时程 |
| `fire/heat_transfer.py` | 裸钢与保护层综合传热系数、温度变化速率、式 6.2.3 近似式 |
| `fire/material.py` | 高温强度折减（结构钢/耐火钢）、αb、表7.1.2 αc及φT |
| `stability.py` | GB 50017 附录D 轴压构件常温稳定系数 |
| `section_geometry.py` | 由 shapely 实际截面几何积分半截面对形心轴的静矩 |
| `joints.py` | GB 50017 附录H 无加劲圆管/矩管节点刚度及刚性判别 |
| `material_properties.py` | 钢材常温设计指标查询、厚度分档及输入校验 |
| `fire/critical_temperature.py` | 表 7.2.1、7.2.2、7.2.3 临界温度查表与插值 |
| `fire/protection.py` | 式 7.2.8 轻质保护层等效热阻反算 |
| `fire/beam.py` | 钢梁耐火验算全流程：H型钢截面、荷载组合、稳定、保护层设计、时程验算 |
| `fire/temperature_plot.py` | 标准火灾空气升温曲线绘图（只绘图，用核心函数取数） |

这些模块只做计算：不读文件、不绘图、不依赖界面。规范表集中在 `config`；防火专用算法和表集中到 `fire`。

## 2. 功能归并清单

| 功能 | 唯一权威函数 | 调用/兼容入口 |
|---|---|---|
| 标准火灾空气升温 | `standard_fire_temperature` | `steel_bridge.fire_standard` 直接别名；旧 `get_standard_fire_temperature` 转发并保留一位小数显示 |
| 高大空间空气升温（s） | `large_space_fire_temperature` | `steel_bridge.fire_large_space` 直接别名；旧 `get_high_space_fire_temperature` 按 min 接收后换算为 s |
| 附录D 参数查表 | `fire.appendix_d.lookup` | `steel_bridge`、`steel.core.fire.beam`、旧 `appendix_d.lookup` 均引用同一函数 |
| 裸钢综合传热系数 | `bare_heat_transfer_coefficient` | `steel_bridge.alpha_bare` 直接别名；旧 `_get_heat_transfer_no_insulation` 转发 |
| 保护层综合传热系数 | `protection_heat_transfer_coefficient` | `steel_bridge.protection_alpha` 直接别名；旧三个 `_get_heat_transfer_*` 转发 |
| 温度增量、变化速率 | `steel_temperature_rate`、`steel_temperature_history` | 檩条、钢梁均通过 `steel_bridge.temperature_history` 使用同一函数；旧时程函数只做参数适配 |
| 式 6.2.3 近似式 | `light_protection_temperature_approx` | `steel_bridge.temperature_approx_623` 直接别名 |
| 高温强度折减 | `strength_reduction_factor`、`high_temperature_design_strength` | `steel_bridge.eta_sT` 等直接别名；旧接口仅负责旧格式舍入 |
| 表 7.1.4 高温稳定参数 | `stability_parameter_alpha_b` | `steel.core.fire.beam.alpha_b` 直接别名 |
| 式 7.1.4-2 高温整体稳定系数 | `bending_stability_coefficient_at_high_temp` | `steel.core.fire.beam.verify_beam` 的承载力法稳定分支；薄钢梁不可误用旧公式 |
| 表 7.2.1 强度荷载比临界温度 | `critical_temperature_by_strength_ratio` | `steel_bridge.critical_temperature` 直接别名；旧接口舍入一位 |
| 表 7.2.2 轴压稳定临界温度 | `axial_compression_critical_temperature` | 旧 `get_critical_temperature_by_R_prime` 调用后保留旧舍入格式 |
| 表 7.2.3 受弯稳定临界温度 | `bending_critical_temperature_by_stability_ratio` | `table_723.critical_temperature_723`、`steel.core.fire.beam` 直接引用同一函数 |
| 式 7.2.8 等效热阻 | `light_protection_thermal_resistance`、`non_expanding_protection_thermal_resistance` | 旧两个 `get_*_equivalent_thermal_resistance` 与 `steel.core.fire.beam.design_protection` 均调用共享函数 |
| 线性插值 | `linear_interpolate` | 临界温度表、αb 表统一调用 |
| C型檩条双向弯矩 | `steel.core.purlin.bending_moments` | `steel_bridge.purlin_moments` 与旧 `c_section_stress.calculate_bending_moments` 为同一函数对象 |
| C型钢四角应力 | `steel.core.purlin.c_section_corner_stresses` | 旧 `calculate_c_section_stress` 与 `steel_bridge.section_corner_stress` 均调用同一共享函数 |
| 轴压常温稳定系数 | `steel.core.stability.axial_compression_stability_coefficient` | `steel.core.get_stability_coefficient`、旧带空格文件中的同名函数均为同一函数对象 |
| 轴压高温稳定系数 | `steel.core.fire.material.high_temperature_axial_stability_coefficient` | 按GB51249式7.1.2-2计算 φT=αc·φ；旧轴压示例已改用 |
| 圆管/矩管节点刚度 | `steel.core.joints` 的圆形T、圆形X、矩形T函数 | 旧 `steel.core.joint_stiffness` 全部旧名称直接别名或薄包装 |
| 钢材常温材性 | `steel.core.material_properties.get_steel_material_properties` | `steel.core.steel_material_properties`、防火 `steel_material_properties` 薄包装均调用它 |

以上“直接别名”关系由 `tests/test_steel/test_fire_single_source.py` 用 `assertIs` 锁定，防止后续又复制出独立函数。

## 3. 已确认并修正的问题

### 3.1 高大空间空气升温把 min 当 s

CECS 200:2006 式 6.2.2 的时间为 s，β 的量级为 1/s。旧库
`get_high_space_fire_temperature` 的文档写 t 为 min，内部却直接代入 exp(-βt)。

对照工况：Tz=500℃、β=0.002、b=1m、η=1、μ=10、x=0、t=60min。

- 旧实现：66.4℃；
- 共享实现按 3600 s：471.026℃。

旧时程接口同步修正。对照工况：固定 α=10、F/V=100、Δt=5s、时长60min。

- 旧实现末温：34.231℃；
- 共享实现末温：228.907℃。

### 3.2 旧四参数附录D 查表混淆空间高度与测点高度

旧 `get_high_space_fire_parameters(area, height, power_type, growth_rate)` 把 `height`
同时当空间高度和测点高度，且数据缺少 6000 m² 的若干档。完整规范表与五参数
`lookup(area, space_height, z, power_type, growth_rate)` 已作为唯一实现。
旧四参数函数只保留兼容转发，新代码不再使用。

### 3.3 表 7.2.2 长细比方向漏掉 200～250 区间插值

旧实现在 100～200 各区间插值，但 λ√(fy/235)>200 时直接取 ≥250 列。

以 R'=0.60、λ√(fy/235)=225 为例：

| 钢材类型 | 旧实现 | 修正后 |
|---|---:|---:|
| 结构钢：200 列559、250 列560 | 560.0 | 559.5 |
| 耐火钢：200 列686、250 列691 | 691.0 | 688.5 |

### 3.4 裸钢 α 在 Tg=Ts 时除零

旧 `_get_heat_transfer_no_insulation` 在 Tg=Ts 时抛 ValueError。该点的辐射传热
热流为零，共享函数返回对流项 αc=25 W/(m²·℃)，避免时程计算在温差趋零处中断。

### 3.5 逐步舍入和最后一步越过设计时间

- 共享核心返回未舍入结果；旧接口保留自己的显示舍入，不再污染计算过程。
- 新时程最后一步自动缩短以准确停在设计耐火时间；旧实现对非整除步长会多算一步。
- 旧时程 API 传入超过 Δt≤5s 的步长时按规范报错，不再静默计算。
- 新共享核心严格校验温度范围、插值参数、保护层参数和时间步长；旧接口只在边界做格式兼容。

### 3.6 钢梁高温整体稳定系数 φbT 套用了错误分支

GB 51249-2017 式 7.1.4-2 为：

```text
φbT = αb·φb                                      (αb·φb ≤ 0.6)
φbT = min(1.07 − 0.282/(αb·φb), 1.0)            (αb·φb > 0.6)
```

条文说明明确：式中的 φb 是 GB50017 算出的**未修正值**；即使 φb>0.6，
也不先用 φb′ 替换。分支判断和修正都应针对 αb·φb，不能在 αb 外再乘一次修正值。
该公式另与公开解析文章《建筑钢结构防火设计的规范理解与软件应用》式(2)逐项核对。

旧 `beam_core.py` 写成了
`αb(Ts) * (φb if φb>0.6 else min(1.07-0.282/φb,1.0))`：

- 分支条件用常温 φb 而不是 αb·φb；
- 对 φb>0.6 直接跳过修正，只把未修正的常温修正值 φb′ 再乘 αb；
- 对 φb≤0.6 反而做了本应在高温乘积超过0.6才做的修正；
- `overall_stability_coefficient` 返回的已是 φb′，直接传入会重复修正。

现新增共享函数 `bending_stability_coefficient_at_high_temp`；`overall_stability_coefficient`
的 `phi_raw` 始终保存未修正 φb，`verify_beam` 稳定分支用它计算。
同时修正适用性：受压翼缘有可靠侧向支承时，按 GB50017 6.2.1 本就不计算整体稳定，
火灾下也不再执行7.1.4稳定分支（结果中 `stability_applicable=False`、`t_stability=None`）。

典型数值：

| αb | φb（未修正） | 旧错误值 | 修正后 φbT |
|---:|---:|---:|---:|
| 0.80 | 0.80 | 0.6400 | 0.629375 |
| 1.00 | 1.00（非约束原始值） | 1.0000 | 0.7880 |
| 0.905 | 1.00 | 0.9050 | 0.758398 |
| 1.20 | 0.80 | 0.9600 | 0.776250 |

集成工况（默认H400×200×8×8，Q355B）：

- 侧向可靠约束：旧实现仍以 φb=1、φbT=αb 得到稳定失效14.50 min；
  现在不执行稳定分支，仅由强度控制，失效时刻14.75 min，结论仍不满足。
- 跨度11.4m、跨内支承距2.85m：旧稳定失效13.9167 min；
  修正后φbT采用未修正原始φb=2.3550，稳定失效14.1667 min。
- 人工指定φb=0.9：旧稳定失效13.4167 min；修正后12.75 min（更不利，因旧实现漏掉高温修正）。

计算书原第4、5条说明了旧公式，已改为规范公式及适用条件；GUI/JSON输出增加
`phi_b_raw`、`stability_applicable`、`phi_bT_at_Tm` 便于审计。

### 3.7 钢梁自动 βb 查表错误，且错误排除了下翼缘受荷工况

旧 `beam_core.overall_stability_coefficient` 只要发现 `l1<L`，不论实际内部有几个
支承点、不论均布还是集中荷载，都统一取 βb=1.20；对于下翼缘受荷则直接报错。
这与 GB 50017-2017 表 C.0.1 不符：

| 跨内侧向支承情况 | 均布上翼缘 | 均布下翼缘 | 集中荷载（任意高度） |
|---|---:|---:|---:|
| 无（项次1~4） | 0.69+0.13ξ（ξ≤2），否则0.95 | 1.73−0.20ξ，否则1.33 | 上翼缘0.73+0.18ξ→1.09；下翼缘2.23−0.28ξ→1.67 |
| 跨度中点一个（项次5~7） | **1.15** | **1.40** | **1.75** |
| 跨中不少于两个等距（项次8~9） | **1.20** | **1.40** | 上翼缘1.20；下翼缘1.40 |

现规范系数集中在 `config/steel_stability.py`，`_beta_b` 按无支承/一个中点支承/
至少两个等距支承三组取值，并支持上、下翼缘的均布和集中荷载。
自动查表仅接受等间距布置 `l1=L/n`（n≥2整数），非等间距应由人工给 `beta_b`，
不再默默套错表格。

实例（H400×200×8×8、Q355B，其余采用程序默认参数）：

- L=11.4m、l1=5.70m（一个中点支承）、均布上翼缘：βb由旧1.20纠正为 **1.15**；
  未修正φb由0.663255降至0.635619；稳定荷载比R′由约0.421升到0.433；
  表7.2.3临界温度由约618.16℃降到614.63℃。旧计算偏于不安全。
- 相同 l1=5.70m、均布下翼缘：旧程序报错，现在βb=1.40，可正常验算；
  对应稳定失效时刻约11.25 min。
- L=11.4m、l1=2.85m 时有3个等距内支承，统一取βb=1.20只是对本工况碰巧正确，
  不能作为旧算法对一般支承数量正确的依据。

### 3.8 钢梁输入口径与“可不计算稳定”的一致性

- `section_factor` 的默认参数原为无效值 `fv_mode='code'`，直接按默认调用会报错。
  现默认随 exposure 取 three/four；`fv_override` 明确优先；`exact` 在四面受火时也可用。
  `exact` 按无焊缝圆角的薄壁H形轮廓计算实际暴露周长：四面 `2h+4b−2tw`、
  三面 `2h+3b−2tw`；表9的 `−2tf` 偏保守近似仍作为默认口径。
- 常温复核字典原先把 `stability_ok` 一律计入 `normal['ok']`，即使该构件是可靠侧向
  支承、根本不需要计算整体稳定。示例 H400×200×8×12、Q355B、活载11.5kN/m：
  γx=1.05，强度应力297.43≤305 MPa，但 M/Wx=312.30>305 MPa；旧代码因此把常温复核
  误判为不满足。现 `normal['stability_applicable']=False`、`stability_ok=True`、
  `normal['ok']=True`，不再用无关的隐藏稳定项否定常温复核。

### 3.9 檩条弯矩和四角应力仍有第二份公式，已统一

旧 `steel_bridge.purlin_moments` 对 n=0/1/2 调旧库、对 n>2 再算一遍同一公式；
`steel_bridge.section_corner_stress` 又复制了一份 `c_section_stress` 的四角公式。
现集中到 `steel/core/purlin.py`：

- `bending_moments`：统一支持任意非负整数拉条数，并校验整数、跨度、有限数值；
- `c_section_corner_stresses`：轴力+双向弯矩四角应力唯一实现；
- 檩条旧入口与 steel_bridge 均为别名或薄包装，不再自行展开公式。

### 3.10 “耐火钢”选项仍误用了普通结构钢的高温强度折减

旧 `strength_reduction_factor(Ts)` 只有普通结构钢公式，`verify_beam`/`verify_purlin`
虽然接收 `steel_type='fire_resistant'` 并用于 αb、临界温度表，但高温强度折减 ηsT
仍一律调用普通结构钢公式。GB 51249-2017 第5.1.4条对耐火钢另给公式：

```text
ηsT = 6(Ts−768) / [5(Ts−918)]          20℃ ≤ Ts < 700℃
ηsT = (1000−Ts) / [8(Ts−600)]          700℃ ≤ Ts ≤ 1000℃
```

普通结构钢仍按式5.1.2-2：20～300℃取1.0，300～800℃三次式，800～1000℃线性式。
两者在600℃：普通钢0.4528，耐火钢1008/1590≈0.63396；700℃分别为0.2256、
0.375。规范在700℃处分段取值有约0.000688的跳变，代码按规范分段原样实现，
不擅自平滑；900℃以上耐火钢公式可以低于普通钢。

现 `strength_reduction_factor(Ts, steel_type='structural')` 与
`high_temperature_design_strength` 统一接收钢材类型；`steel_bridge.eta_sT` 直接引用；
钢梁、檩条承载力法的每个时步、`eta_at_Tm`、`fT_at_Tm` 都按所选类型计算。
默认 H400×200×8×8、Q355B、选“耐火钢”、无保护标准火灾：

- 旧实现误用普通钢公式，强度分支在14.75 min 失效；
- 修正后耐火钢强度分支在17.50 min 失效；
- 耐火膨胀型涂料 Ri=0.05、耐火极限60min：强度失效时刻由35.33 min延后到40.33 min。

该公式对照了本地下载的住房城乡建设部标准 PDF 第20页（5.1.4条）原式。

### 3.11 轴压稳定旧示例误传参数，并把高温稳定系数算成“降低屈服强度后的常温φ”

- 旧 `steel/main/轴心受压构件耐火验算.py` 曾把归一化长细比 `λn` 和强度设计值 `f`
  传给 `get_stability_coefficient(λ,fy)`，而函数要求实际长细比 λ 与屈服强度 fy，
  内部还会再归一化一次。旧批量测试也调用同错口径。现共享实现只接受
  `axial_compression_stability_coefficient(lamda,fy,section_class)`，并直接导出旧别名。
- GB 51249-2017 第7.1.2条规定火灾下轴压稳定系数为 **φT=αc·φ**，αc按表7.1.2
  依钢材类型、温度Ts、λ√(fy/235)查取，不是令 `λn/√ηsT` 后重算常温曲线。
  旧示例原做法已被替换；表7.1.2全部16×12个值收入 `fire/config.py`，
  由 `axial_compression_stability_parameter` 双向线性插值并严格校验。
- 旧轴压示例改用共享φ、ηsT、αc、临界温度、保护层和温度时程函数；示例默认圆管
  D121×8、Q235、N100kN、L0=6m、膨胀型保护设计耐火极限90min。修正后：
  常温φ=0.3080，λ√(fy/235)=149.93，R=0.1674，R'=0.5325，Td=581.63℃；
  90min时Ts=607.34℃，ηsT=0.4343、αc=1.0537、φT=0.3246，稳定验算不通过。
- 旧 `steel/core` 带空格的稳定模块现仅为兼容入口，直接引用新函数对象；旧
  `钢材稳定性测试.py` 可正常运行。

### 3.12 旧截面库对 sectionproperties 的导入和物理量含义错误

安装的 sectionproperties 2.1.4 中：

- `Section` 位于 `sectionproperties.analysis.section`；
- 钢截面构造器位于 `pre.library.steel_sections`；
- **`get_As()` 返回剪切面积，不是截面静矩 Sx/Sy**；
- **`get_zp()` 返回主轴弹性截面模量，不是塑性截面模量 Zx/Zy**；
- 塑性模量应调用 `get_s()`（`calculate_plastic_properties` 后）。

旧 `steel_section_properties.py` 的旧导入路径使圆管、焊接工字钢接口在当前依赖下
全部报“需要 sectionproperties”。修复兼容导入后还发现 `Sx/Sy` 实际返回剪切面积
（圆管约1429 vs 正确51161 mm³）、`Zx/Zy` 实为弹性模量。现：

- 导入先试2.1.x路径，失败回退旧顶层路径；
- 圆管和双轴对称焊接H形钢的塑性模量取 `get_s()`；
- 半截面对形心轴的静矩用解析式：圆环 `Sx=Sy=(D³−d³)/12`；焊接H形
  `Sx=b·tf(h−tf)/2 + tw(h−2tf)²/8`、`Sy=tf·b²/4+tw²(h−2tf)/8`；
- 自动测试用解析值对照圆管/工字钢；旧轴压耐火示例已完整运行。

同一类问题也存在于 `inward_lipped_channel.py` 和带孔C型钢模块，本轮已一并修复，
见3.14。当前钢梁防火主程序使用 `welded_h_section` 的解析 Sx，不依赖上述错误返回值。

### 3.13 C型钢/带孔C型钢静矩、塑性模量误用 sectionproperties 接口

- 旧 `inward_lipped_channel_section` 把 `get_As()`（剪切面积）当作毛截面 `Sx/Sy`；
  带孔后把 `sec_net.get_As()` 当作 `Snx/Sny`。例如 C100×50×15×2 的净毛截面静矩
  旧值仅约139/151 mm³（剪切面积）。现按实际 `Geometry`（带孔时为带孔
  `Geometry/CompoundGeometry`）用形心轴切分并积分面积一阶矩，返回真实半截面静矩：
  毛截面 `Sx≈7931.02、Sy≈3577.99 mm³`；三腹板孔净截面 `Snx≈6586.66、
  Sny≈2552.27 mm³`。共享实现为 `steel.core.section_geometry`
  中的 `static_moments_from_geometry`，支持孔洞和分片几何。
- 旧 `perforated_inward_lipped_channel_section` 把 `get_zp()`（主轴弹性模量）当作
  塑性模量 `Wpx1/Wpx2/Wpy1/Wpy2`。现改取 `get_s()`。塑性模量不区分拉压方向，
  因此旧四个方向键均赋对应轴的同一塑性模量，并保留 min/max；C100×50×15×2
  单腹板孔时 `Wpx=14662.04、Wpy=6420.92 mm³`，旧值实际为弹性模量。
- 同模块的旧导入路径也一并兼容 sectionproperties 2.1.4；带孔C型功能恢复可运行。
- 已知限制：全厚度多腹板孔可能把几何切成多个不连通区域，
  sectionproperties 的翘曲分析会警告“disjoint regions invalid for warping”。
  此时面积、形心、惯性矩、静矩等几何量仍可计算；不得把该警告下的翘曲结果用于设计。

### 3.14 默认工况前后对照

| 项目 | 重构前 | 重构后 |
|---|---:|---:|
| 檩条 Td（默认 C200×70×20×2.5） | 506.2℃（旧接口只返回1位小数） | 506.2162509℃ |
| 檩条标准火灾最高气温 Tg_max | 945.3℃ | 945.3400513℃ |
| 檩条标准火灾最高钢温 Tm | 944.7769470℃ | 944.7988784℃ |
| 钢梁标准火灾最高钢温 Tm | 1003.8222292℃ | 1003.8224654℃ |

默认檩条/钢梁的通过结论、控制时刻、截面应力、荷载比均未改变。檩条现有
`validate.py` 全部检查通过，钢梁 `selftest.py` 七项自检全部通过。

### 3.15 停用会误算的旧轴压批量脚本

`steel/test/轴心受压构件耐火验算批量测试.py` 基线状态即引用已删除的
`steel.core.steel_structrue`，并把错误的高温稳定方法批量输出到结果文件。
继续保留可运行代码会让人误把旧结论当成规范结果，因此先将其改为只打印迁移说明的
停用入口；后按维护决定与全部旧临时脚本一并删除（见3.20）。正确入口为已修正的
`steel/main/轴心受压构件耐火验算.py` 及自动测试；原先“最终温度超过临界温度但
强度验算通过”的旧批量结论作废。

### 3.16 节点刚度模块多处公式与 GB50017 附录H 不一致

旧 `steel/core/joint_stiffness.py` 对照 GB50017-2017 附录H 正文逐式核对后，
发现除圆管T节点外的多条回归公式有误。已迁入
`steel/core/joints.py` 并修正：

- **圆管T节点**：公式正确；γ适用范围规范为[10,50]，旧实现放宽到[5,50]，已收紧。
- **圆管X节点轴向刚度** `K_nX = 0.952 E D (sinθ)^-1.74 γ^(0.97β^2.58−2.65) exp(1.16β)`。
  旧代码把嵌套指数误写成 `γ^0.97·β^2.58`。D200/d150/t8/θ70°时旧值约
  5.75×10^8，正确值约4.15×10^5 N/mm。
- **圆管X节点面内弯曲刚度** `K_mX = 0.303 E D³ β^2.35 γ^(0.3β^13.62−1.75) (sinθ)^(2.89β−2.52)`。
  旧代码错写成 `γ^0.36·β^2.62·sin^-1.75`；同参数旧值约3.31×10^11，
  正确值约3.17×10^9 N·mm²/mm。
- **圆管X节点面外弯曲刚度** `K_moX` 的指数项确为 `(cosφ′)^6.85`，旧公式该项正确，
  不能用某二手OCR的cosθ误改；典型值约3.66×10^9保持。
- **矩形管T节点**：规范 t 指**矩形主管壁厚**。旧 `Kn` 误用
  `5E·t_branch^2.2`，正确为 `2E·t_main³/[b²(1−β)³]` 乘括号项及 μ1；
  `Km` 的 `(t²−1.659t+0.711)` 也误用支管壁厚，应改主管壁厚，系数5.49×10⁸正确。
  b200/bb150/hb150/t_main8时，旧 Kn≈1.43×10⁵、正确≈5.69×10⁵ N/mm；
  旧 Km≈6.41×10⁸、正确≈1.23×10⁹ N·mm²/mm。
- H.0.3 判别阈值：偶数跨及奇数跨非跨中邻节点 `60/(1+G)`，奇数跨跨中邻节点
  `1080G/[(3G+1)(3G+4)]`。原实现正确，已新增等于阈值判刚接、略小判半刚接的测试。

旧函数名全部保留为别名或薄包装，`test_joint_stiffness_auto.py` 可正常运行。
新返回字典同时给出规范名 `K_nX/K_mX/K_moX` 与旧键 `K_ix/K_mx/K_mox`（值相同）。

### 3.17 钢材表 Q420 厚板屈服强度录入错误

对照从规范网站下载的 GB50017-2017 表4.4.1 原图逐档复核。旧材料表
`Q420 >63~100mm` 写为 `fy=400`，规范原值为 **360 MPa**；同一行
`f=305、fv=175、fce=440、fu=520` 均正确。旧值导致该档屈服强度（400）
反而高于较薄档>40~63mm（380），明显不符合随厚度增加强度降低的规律。
这不影响Q420该档的抗拉/抗压/抗弯设计强度f，但影响用fy计算的正则化长细比、
常温稳定系数和高温稳定参数。例如λ=100时，b类φ由误用fy=400的0.38535
更正为0.41740；λ√(fy/235)由130.47改为123.77。

全部材料数据已迁至 `steel/core/config/steel_material.py`，查询逻辑迁至
`steel/core/material_properties.py`。测试逐行覆盖官方表内
Q235/Q345/Q390/Q420/Q460的所有厚度档及边界；旧模块与防火材料封装均委托共享实现。
Q355不在2017版表4.4.1的印刷行中，是现行牌号扩展；保留既有数据并单独验证单调性，
不把它宣称为原表逐行核对结果。同时新增正厚度、有限数值、牌号合法性和超过100mm
时拒绝取用强度指标的校验。

### 3.18 冷弯薄壁探索接口与调用方签名脱节，已隔离而非继续输出结果

- `steel/core/cold_formed_steel_functions.py` 的注释已指向 GB/T 50018-2025，
  部分加劲板件函数的参数已改为 `(psi,a,b,t,L0,sigma_a,sigma_b)`；但旧
  `calculate_web_buckling_range` 仍传入已不存在的 `lambda_n` 和 `case_type`，
  调用必抛 TypeError。旧测试还导入了不存在的
  `calculate_partially_stiffened_plate_moment_of_inertia` 和
  `calculate_distortional_buckling_wavelength`。这不是可继续回归的可用实现。
- `calculate_web_buckling_range` 现明确抛出 `NotImplementedError`，不再继续执行
  未经新版规范核对的“有效宽度→中和轴→屈曲洞口”近似链。旧 `test_web_buckling.py`
  与 `steel/test/冷弯薄壁型钢计算函数测试.py` 先改为打印停用迁移说明，后随临时脚本
  一并删除（见3.20）。
- 钢梁/檩条防火主流程与统一四角应力函数不调用这些冷弯探索函数；清理后既有防火
  自检及正式自动测试不等价于给冷弯公式背书。冷弯函数仍需后续按正式标准逐式复核。

### 3.19 钢梁耐火内核归并到唯一核心 steel.core

`steel/beam_fire/beam_core.py` 的全部计算实现已迁至 `steel/core/fire/beam.py`，
不再通过 `steel_bridge`、`table_723`、`appendix_d` 等外围适配入口间接取用共享公式，
而是直接调用 `steel.core.fire`、`steel.core.config`、`steel.core.material_properties`。
钢梁截面特性、荷载组合、φb、αb、保护层设计和 `verify_beam` 均在 `steel.core.fire.beam`。

`beam_report.py`、`gui_beam.py`、`main.py`、`selftest.py` 已改为直接引用统一核心；
旧 `steel/beam_fire/beam_core.py` 兼容包装随后一并删除。
报告排版、网页界面和命令行入口仍留在 `steel/beam_fire`，不属于第二套计算内核。

### 3.20 清理旧防火包装和临时测试

核对确认 `steel/core/fire` 已有唯一实现后，按维护决定彻底删除重复接口：

- `steel/core/steel_fire_protection.py` 和 `steel/core/high_space_fire_parameters.py`
  已删除。`steel_bridge.py` 不再导入旧保护模块；`validate.py` 改为直接调用
  `steel.core.fire.material.high_temperature_design_strength` 和
  `steel.core.fire.appendix_d.lookup`；`fire/temperature_plot.py` 直接调用
  `steel.core.fire.temperature.standard_fire_temperature`，不再使用旧舍入包装。
- 所有 `steel/test` 旧教学脚本和历史结果、根目录 19 个 `test_*.py` 临时探索脚本，
  以及已失效的 `steel/purlin_fire/tools/build_appendix_d.py` 数据生成脚本均已删除。
- 正式 `tests/` 回归套件保留；删除其中仅测试已移除旧包装的断言，保留并继续验证
  唯一核心、钢梁/檩条共享关系和计算数值。清理后自动测试共134项通过。
- `tools/check_env.py` 改为检查现存的 `steel.core` 模块，不再寻找已删除旧文件。
- 最后一轮目录归并又把散落在 `steel/core` 根目录和 `config` 的防火专用模块移入：
  `fire/beam.py`（原 `core/beam_fire.py`）、`fire/temperature_plot.py`（原
  `core/fire_temperature_plot.py`）、`fire/config.py`（原 `config/steel_fire.py`）、
  `fire/appendix_d.py`（原 `config/appendix_d.py`）。全仓导入同步更新，
  旧 `steel/core/beam_fire.py` 与 `steel/beam_fire/beam_core.py` 已删除。

## 4. 保留的兼容行为

- `steel/purlin_fire/steel_bridge.py` 保留旧名称及檩条截面/内力/应力适配逻辑，
  删除自有防火公式实现，改为引用共享库。
- 旧 `steel_fire_protection.py`、`high_space_fire_parameters.py` 及其临时测试已删除；
  新代码直接使用 `steel.core.fire`、`steel.core.config`。
- 共享积分器仍支持显式固定传热系数的 `protection={'kind':'alpha'}` 输入；
  裸钢默认每步重算传热系数，固定值仅用于指定工况。
- `steel/core/fire/temperature_plot.py` 是保留的绘图工具（不是第二套公式），
  已直接调用 `steel.core.fire.temperature.standard_fire_temperature`。

## 5. 自动化验证

```powershell
python -m unittest discover -s tests -t . -v
python steel\beam_fire\selftest.py
python steel\purlin_fire\validate.py
```

新增134项测试，覆盖：标准/烃类曲线基准值、高大空间时间与距离衰减、裸钢 GB 表10、保护层
四类 α、非轻质蓄热项、αb 插值、式7.1.4-2两分支及上限、钢梁三类侧向约束的集成回归、
βb无支承/单中点支承/多等距支承的规范表值、非等间距与人工βb处理、
截面形状系数默认/精确周长/人工优先、常温稳定适用性、檩条多拉条数弯矩及四角应力、
耐火钢5.1.4两段式及钢梁验算贯通、
GB50017附录D稳定系数与表值对照、GB51249表7.1.2 αc插值/φT、新旧截面接口与静矩塑性模量、
C型钢及带孔C型钢的静矩/塑性模量语义与几何值、
GB50017附录H圆管T/X、矩形管T节点刚度公式及刚接/半刚接阈值、
GB50017表4.4.1钢材强度指标逐行及Q420厚板校核、
停用冷弯探索接口的显式拒绝、
强度折减分段和边界、三个临界温度表及双线性插值、式7.2.8反算、异常输入、
旧入口兼容及“唯一函数”身份关系。

## 6. 尚未完成和风险边界

- 表 7.2.2/7.2.3 部分 OCR 原表存在识别噪声；本轮沿用库内既有数值并集中在配置层，
  已用测试锁定，仍需后续拿正式规范原表独立逐格复核。
- 旧教学/临时脚本已随旧包装一并删除（见3.20）；其历史结论不再作为任何验算依据。
- C 型钢截面快速路径与完整路径、H 型钢 φb/塑性发展系数/荷载组合等代码已归并到 steel.core，
  但仍需逐项独立校核。冷弯薄壁函数的旧调用已隔离，但新版公式本身仍需
  正式标准逐式复核，不能把其未停用的新签名函数当作已验算通过。
- 目标目录中的 `data_io`、`entrypoints` 迁移与打包验证尚未进行。

## 7. 阶段验收结论（第11轮）

本次目标范围内的工作已经形成可追溯、可回退的交付：

- **基线与隔离**：原完整工作区保存在 `cb9da21`，工作在 `refactor/steel-fire` 分支；
  `concrete`、`common`、`foundation` 相对基线无差异，未重构混凝土旧程序。
- **共享化**：现行钢梁/檩条防火公式已经集中到 `steel.core` 并保持唯一实现；
  旧入口由别名、薄包装或明确停用提示处理。共享范围还覆盖轴压稳定、C型钢内力与应力、
  截面静矩、节点刚度、常温钢材材料属性。
- **查错**：审计记录第3节列出公式、单位、插值口径、物理量语义、材料表录入和
  入口接口错误及修正依据；耐火钢、高温稳定、节点刚度等均用规范原式/原表核对。
- **自动回归**：`python -m unittest discover -s tests -t .` 共134项通过；
  `steel/beam_fire/selftest.py` 7项全部通过；`steel/purlin_fire/validate.py`
  正常结束且验证报告失败标记为0；修正后的轴压耐火示例正常退出。
- **边界**：本阶段不宣称所有历史钢结构模块已逐式复核。冷弯薄壁新公式仍属待核对的
  探索代码，旧的不兼容调用已明确停用；OCR表7.2.2/7.2.3仍需拿正式出版原表逐格复核；
  `data_io`、`entrypoints` 迁移未进行。这些限制已单列，不影响本次“防火共享化、
  关键错误修正、旧入口兼容与回归建立”的完成判定，但后续用于正式设计前必须关闭。
