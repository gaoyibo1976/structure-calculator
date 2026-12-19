# S04 PHC1200AB150 读数误差记录

- 图号/页码：图1-7，PDF 第30页，印刷第23页。
- 标定（逐页独立）：`x_px = 955.1468 + 1.182205 * M_kNm`；`y_px = 2728.7177 + (-0.177737) * N_kN`。
- 训练残差：M RMSE 0.845px，N RMSE 0.979px；留出残差：M RMSE 0.809px/最大 1.02px，N RMSE 0.552px/最大 0.74px。
- 线宽实测（法向 gray<180 连续核半宽，5站点中位数）：upper_arc 5.8px（FWHM半宽 4.21px）；lower_arc 5.3px（FWHM半宽 5.19px）；采用最大半宽 5.8px。
- 误差包络（非统计置信区间）：normal 档 dn=±81.8 kN、dm=±12.5 kN·m；uncertain 档（heavy_overlap）dn=±109.9 kN、dm=±16.8 kN·m。
- 点数：50（normal 26，uncertain 24）；N 范围 -3184.0~12436.2 kN，M 范围 20.2~2879.6 kN·m。
- 误差构成：留出最大残差 + 实测线宽半宽 + 人工选点半宽（normal 8px / heavy_overlap 13px），再除以相应轴斜率。
- 特殊读数说明：
  - 上弧 N≈12150~8500 邻近 PHC1200AB150 斜排标注，标 uncertain；峰区/下行弧标 normal。
  - 蓝水印区（N≤-300 与底部平台/弯角）统一 thr=105，标 uncertain；平台/弯角点与行扫互验。
  - 顶平台存在约4px（约22kN）块量化台阶（M≤120与M≥400处），按实测像素记录并在 note 说明。
  - 无不可辨留缺段。

## 可复算
```
cd tools
py -3.12 calibrate.py --sample S04
py -3.12 pick_points.py --sample S04 --spec ../S04/pick_spec.json
py -3.12 extract.py --sample S04
py -3.12 digitize_check.py --sample S04
```
