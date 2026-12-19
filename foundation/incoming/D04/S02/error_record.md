# S02 PHC600B130 读数误差记录

- 图号/页码：图1-8，PDF 第31页，印刷第24页。
- 标定（逐页独立）：`x_px = 1118.3870 + 1.181819 * M_kNm`；`y_px = 2590.2060 + (-0.177285) * N_kN`。
- 训练残差：M RMSE 0.737px，N RMSE 2.066px；留出残差：M RMSE 0.744px/最大 0.84px，N RMSE 0.873px/最大 1.44px。
- 线宽实测（法向 gray<180 连续核半宽，5站点中位数）：lower_arc 5.95px（FWHM半宽 4.22px）；tension_arc 5.15px（FWHM半宽 4.98px）；采用最大半宽 6.0px。
- 误差包络（非统计置信区间）：normal 档 dn=±87.1 kN、dm=±12.6 kN·m；uncertain 档（heavy_overlap）dn=±115.3 kN、dm=±16.8 kN·m。
- 点数：48（normal 31，uncertain 17）；N 范围 -1745.2~4796.6 kN，M 范围 20.0~531.6 kN·m。
- 误差构成：留出最大残差 + 实测线宽半宽 + 人工选点半宽（normal 8px / heavy_overlap 13px），再除以相应轴斜率。
- 特殊读数说明：
  - 斜排标注区（N≈4730~2900）标 uncertain；峰区及下行弧、底平台标 normal。
  - N=2900 与 N=1100 为避开整千网格线选用的行；零轴附近用 N=-50 避开零轴横线。
  - 无不可辨留缺段。

## 可复算
```
cd tools
py -3.12 calibrate.py --sample S02
py -3.12 pick_points.py --sample S02 --spec ../S02/pick_spec.json
py -3.12 extract.py --sample S02
py -3.12 digitize_check.py --sample S02
```
