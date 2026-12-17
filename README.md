# 工程结构计算平台

本仓库包含混凝土、钢结构和防火计算程序。当前维护重点是钢结构库，混凝土旧程序
冻结保留作参考资料，不再新增功能。

## 当前钢结构公共库

可复用、已结构化的防火计算位于 `structure_calc/modules/steel/fire`，规范参数表位于
`structure_calc/config`。檩条防火和钢梁防火共用同一套升温、传热、高温材性、
临界温度和保护层反算函数。

同属 `structure_calc` 的共享基础还包括：轴压稳定（常温/高温）、C型钢内力和四角应力、
截面静矩、圆管与矩管节点刚度、钢材常温设计指标查询。旧 `steel/core` 名称保留为
薄包装。冷弯薄壁探索函数尚未完成新版标准逐式复核，旧的不兼容调用已明确停用，
不能作为正式设计依据。

详见 `docs/steel_fire_audit.md`。

## 验证命令

在本目录执行：

```powershell
python -m unittest discover -s tests -t . -v
python steel\beam_fire\selftest.py
python steel\purlin_fire\validate.py
```

旧入口仍可运行；新开发应优先导入 `structure_calc`，不要在应用模块中复制公式。
