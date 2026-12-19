# S01 PHC500AB120 读数误差记录

- 图号/页码：图1-7，PDF 第30页，印刷第23页。
- 标定（逐页独立）：`x_px = 955.1468 + 1.182205 * M_kNm`；`y_px = 2728.7177 + (-0.177737) * N_kN`。
- 训练残差：M RMSE 0.845px，N RMSE 0.979px；留出残差：M RMSE 0.809px/最大 1.02px，N RMSE 0.552px/最大 0.74px。
- 线宽实测（法向 gray<180 连续核半宽，5站点中位数）：upper_arc 4.4px（FWHM半宽 4.23px）；near_peak 6.15px（FWHM半宽 6.02px）；采用最大半宽 6.2px。
- 误差包络（非统计置信区间）：normal 档 dn=±84.1 kN、dm=±12.9 kN·m；uncertain 档（heavy_overlap）dn=±112.2 kN、dm=±17.1 kN·m。
- 点数：26（normal 12，uncertain 14）；N 范围 -920.5~3601.9 kN，M 范围 10.0~296.5 kN·m。
- 误差构成：留出最大残差 + 实测线宽半宽 + 人工选点半宽（normal 8px / heavy_overlap 13px），再除以相应轴斜率。
- 特殊读数说明：
  - 第30页轴线：`x_px=955.1468+1.182205*M`，`y_px=2728.7177-0.177737*N`（与S04同页但独立标定文件，未互借点列）。
  - 上弧/峰区 N≥2100 邻近斜排标注，标 uncertain；N=1950~848 及顶平台标 normal。
  - 左下蓝水印区（N≈-885与底平台列点）用 thr=105 分离浅灰水印与深色曲线，标 uncertain。
  - 下部与 PHC500AB100 合并的 N≈-842~814 区段留缺，详见 gaps.csv；未用合并暗带质心补点。

## 可复算
```
cd tools
py -3.12 calibrate.py --sample S01
py -3.12 pick_points.py --sample S01 --spec ../S01/pick_spec.json
py -3.12 extract.py --sample S01
py -3.12 digitize_check.py --sample S01
```
