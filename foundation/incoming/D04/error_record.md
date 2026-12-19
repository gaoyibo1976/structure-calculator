# D04 读数误差记录（汇总）

误差为读图包络（留出最大残差+线宽半宽+人工选点半宽），不是统计置信区间。各样本独立标定；同页 S01/S04 使用各自标定文件。

## S01 PHC500AB120 读数误差记录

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

## S02 PHC600B130 读数误差记录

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

## S03 PHC1000C130 读数误差记录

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

## S04 PHC1200AB150 读数误差记录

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
