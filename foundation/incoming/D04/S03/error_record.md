# S03 PHC1000C130 读数误差记录

- 图号/页码：图1-9，PDF 第32页，印刷第25页。
- 标定（逐页独立）：`x_px = 1346.1638 + 1.260583 * M_kNm`；`y_px = 2386.6986 + (-0.189494) * N_kN`。
- 训练残差：M RMSE 0.609px，N RMSE 0.583px；留出残差：M RMSE 0.531px/最大 1.01px，N RMSE 0.615px/最大 0.73px。
- 线宽实测（法向 gray<180 连续核半宽，5站点中位数）：upper_arc 5.65px（FWHM半宽 4.4px）；tension_arc 4.65px（FWHM半宽 4.54px）；采用最大半宽 5.7px。
- 误差包络（非统计置信区间）：normal 档 dn=±76.2 kN、dm=±11.7 kN·m；uncertain 档（heavy_overlap）dn=±102.5 kN、dm=±15.6 kN·m。
- 点数：42（normal 33，uncertain 9）；N 范围 -4204.7~8912.0 kN，M 范围 40.3~1935.0 kN·m。
- 误差构成：留出最大残差 + 实测线宽半宽 + 人工选点半宽（normal 8px / heavy_overlap 13px），再除以相应轴斜率。
- 特殊读数说明：
  - 斜排标注区 N=6400~5400 及底部水印区 N≤-3400、上下弯角标 uncertain；其余 normal。
  - 底平台 M=170（避开 M=150 竖网格线）与 M=220/60/40/90 各列点互验平台高度。
  - 无不可辨留缺段。

## 可复算
```
cd tools
py -3.12 calibrate.py --sample S03
py -3.12 pick_points.py --sample S03 --spec ../S03/pick_spec.json
py -3.12 extract.py --sample S03
py -3.12 digitize_check.py --sample S03
```
