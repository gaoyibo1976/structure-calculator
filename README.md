# 工程结构计算平台

日常开发统一使用 `develop`，稳定版本使用 `main`。先读[开发技术规范](开发技术规范.md)，再进入[檩条防火](steel/purlin_fire/协作/README.md)或[管桩](foundation/README.md)。

单位和家里统一在 `D:\My Python\结构计算程序` 就地开发。换机先看[每日同步清单](项目工作记录/每日同步.md)和[当前进度](项目工作记录/当前进度.md)。

本仓库包含混凝土、钢结构和防火计算程序。当前维护重点是钢结构库，混凝土旧程序
冻结保留作参考资料，不再新增功能。

## 当前钢结构公共库

唯一共享计算核心是 `steel/core`（Python 包 `steel.core`）。防火计算位于
`steel/core/fire`，防火专用参数表、附录D、钢梁内核和绘图也都在该目录。檩条防火和钢梁防火共用同一套升温、传热、高温材性、
临界温度和保护层反算函数。

同属 `steel.core` 的共享基础还包括：轴压稳定（常温/高温）、C型钢内力和四角应力、
截面静矩、圆管与矩管节点刚度、钢材常温设计指标查询、钢梁耐火验算全流程
（`steel.core.fire.beam`）。`steel/core` 内仍保留的旧模块名
只是薄包装，实际实现只有一份。冷弯薄壁探索函数尚未完成新版标准逐式复核，旧的不兼容调用已明确停用，
不能作为正式设计依据。

旧 `steel_fire_protection.py`、`high_space_fire_parameters.py` 及其依赖的临时测试脚本
已删除；所有防火调用统一进入 `steel.core.fire`。正式回归测试保留在
`tests/`，旧钢梁 `beam_core.py` 兼容包装也已删除。

详见 `docs/steel_fire_audit.md`。

## 验证命令

在本目录执行：

```powershell
python -m unittest discover -s tests -t . -v
python steel\beam_fire\selftest.py
python steel\purlin_fire\validate.py
```

旧入口仍可运行；新开发统一从 `steel.core` 导入，不要在应用模块中复制公式。
