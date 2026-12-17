# tools —— 绿色包构建 / 自检工具（源码库内不参与运行）

本目录脚本来自原「檩条防火计算」绿色包形态：随包携带 `runtime/`（280 MB 便携
Python 3.7）与 `vendor/steel`（steel 库只读副本），双击 bat 免安装运行。
进入源码库后这两者都不再存在，因此下列脚本仅作留档，**不要在本库内直接运行**：

| 文件 | 原用途 | 入库后的状态 |
| --- | --- | --- |
| `check_env.py` | 自检 runtime/、vendor/steel、ui/index.html、output/ 可写性 | 会报 vendor/runtime 缺失，属预期 |
| `build_zip.py` | 打绿色包 zip（重编译 runtime 字节码） | 依赖 runtime/，不可用 |
| `make_portable.py` / `make_portable.bat` | 生成便携包 | 依赖 runtime/，不可用 |
| `start_ui.bat` / `start_ui_beam.bat` | 绿色包启动器（先跑 check_env 再起界面） | 依赖 runtime/ 与 check_env，不可用 |
| `scan_jgt.py` / `scan_radius.py` | 规范表列值 OCR 辅助扫描（一次性） | 工具脚本，按需阅读 |
| `build_appendix_d.py` | 补录附录D 数据（含重复校验） | 改 `appendix_d.py` 时可参考 |

在源码库内运行界面请用上级目录的 `启动界面.bat`，或直接：

```
python gui.py            # 檩条，默认 8765
python beam_fire\gui_beam.py   # 钢梁，默认 8766
```