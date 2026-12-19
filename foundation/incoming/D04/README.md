# D04 分层抽样读图交付说明

## 1. 任务与范围

- **任务**：管桩项目第 4 批 D04 分层抽样读图（23G409《先张法预应力混凝土管桩》图 1-7～1-9）。
- **状态**：待审。仅写入本任务目录 `foundation/incoming/D04/`，未修改正式代码、其他任务包或公共进度表；未切分支、未提交、未推送。
- **样本**（固定名单，未替换增删；每样本独立 `calibration.json`，同页 S01/S04 也不互借点列或补点）：

| 样本 | 图号/标签 | PDF页/印刷页 | 类型/规格 | 配筋 | 点数 | normal | uncertain | N 范围 (kN) | M 范围 (kN·m) | 留缺口 |
|---|---|---|---|---|---|---:|---:|---:|---|---|---|
| S01 | 图1-7 PHC500AB120 | 30 / 23 | AB 500×120 | 12φ^D10.7 | 26 | 12 | 14 | -920.5～3601.9 | 10.0～296.5 | 有（见 S01/gaps.csv） |
| S02 | 图1-8 PHC600B130 | 31 / 24 | B 600×130 | 16φ^D12.6 | 48 | 31 | 17 | -1745.2～4796.6 | 20.0～531.6 | 无 |
| S03 | 图1-9 PHC1000C130 | 32 / 25 | C 1000×130 | 32φ^D14.0 | 42 | 33 | 9 | -4204.7～8912.0 | 40.3～1935.0 | 无 |
| S04 | 图1-7 PHC1200AB150 | 30 / 23 | AB 1200×150 | 30φ^D12.6 | 50 | 26 | 24 | -3184.0～12436.2 | 20.2～2879.6 | 无 |

合计 **166 点**。样本覆盖汇总见 `coverage.csv`（各样本目录另存同名 `coverage.csv`）。

## 2. 原图与坐标

- 原 PDF：`E:\Zotero\storage\9QSZRQE2\23G409 先张法预应力混凝土管桩.pdf`（12,014,666 字节，SHA-256 `9b407fe2bce630bb54fc0e5eddfbfb5f3ab627bad987f393ffa478e8ba5fbfca`）。
- 渲染：PyMuPDF 600 DPI、`colorspace=csGRAY`，左上原点，最近整数像素。三页 600 DPI 页图均由约 150 DPI 嵌图 **4×4 等值像素块**放大而来；灰度峰位必须对超阈值整段连续平台做 `(255-gray)` 强度加权质心，否则会偏在块左缘。
- 线宽实测表明单线暗核约 8～12 px；4 px 块量化使平台/近水平段存在约 4 px（约 22 kN）台阶，均按实测像素记录，不人为拉平。

## 3. 逐页独立标定

`detect_grid.py` 在每页独立投影检测 M/N 网格线中心；`calibrate.py` 用预先划分的实测网格交点做最小二乘，留出点不参与拟合。实测结果：

| 样本 | 标定公式（x→M，y→N） | M 留出 RMSE/最大 (px) | N 留出 RMSE/最大 (px) |
|---|---|---|---|
| S01（第30页） | `x=955.1468+1.182205M`；`y=2728.7177-0.177737N` | 0.809 / 1.02 | 0.552 / 0.74 |
| S02（第31页） | `x=1118.3870+1.181819M`；`y=2590.2060-0.177285N` | 0.744 / 0.84 | 0.873 / 1.44 |
| S03（第32页） | `x=1346.1638+1.260583M`；`y=2386.6986-0.189494N` | 0.531 / 1.01 | 0.615 / 0.73 |
| S04（第30页） | 同页独立文件，系数同上页但未引用 S01 点列 | 0.809 / 1.02 | 0.552 / 0.74 |

线宽按 C01 v2 方法实测（沿曲线局部法向 0.1 px 步长双线性剖面，gray<180 连续核与 FWHM）：`measure_width.py` 输出各样本 `line_width.json`；`calibrate.py` 取各样本实测段阈值核半宽最大值写入误差预算（S01 6.2 px、S02 6.0 px、S03 5.7 px、S04 5.8 px）。误差包络 = 留出最大残差 + 线宽半宽 + 人工选点半宽（normal 8 px / heavy_overlap 13 px），再除以轴斜率；是读图包络，不是统计置信区间。详见 `error_record.md` 及各样本 `error_record.md`。

## 4. 读点方法、质量口径与判读假定

- **逐样本独立取点**：`pick_points.py` 读取人工规格 `Sxx/pick_spec.json`，把给定数据坐标换算为整数扫描线，在扫描线上选距初值最近的连续暗段，用 `(255-gray)` 加权质心定心。默认阈值 150；`spec` 可用 `threshold` 覆盖，第 30 页蓝水印区（S01 下部、S04 下部）用 `thr=105` 分离浅灰水印与深色曲线并在 note/error_record 注明。避开整千 N 行、零轴与 M=150 倍数列网格线（S02 改用 N=2900/1100，S03 底平台改用 M=170）。
- **`quality` 口径**（本任务自定义，输出字段沿用 C01 v2）：
  - `normal`：扫描线暗段为清晰单线、周围无紧邻斜排文字/网格交点/水印/邻线合并干扰，质心可直接代表线中心；
  - `uncertain`：位于斜排标注邻近、网格/零轴邻近、蓝水印区、上下弯角、4 px 块量化平台/邻线临界分离处，需谨慎使用。
  - 误差换算：`normal` 取 `uncertainty_budget.normal`，`uncertain` 取 `uncertainty_budget.heavy_overlap`（保守口径）。
- **归属判读假定**：图中标签无引线，沿曲线斜排。曲线归属依据“标签压靠曲线 + 直径/壁厚顺序一致性 + 同页曲线由内向外单调排列”综合判定；第 30 页底平台按 M=10/20 列扫描与单调顺序配对。未使用程序曲线、D01 表值或 C01 已有标定系数定标、选点或补点。C01 README 因无引线将其 19 点全标 uncertain；D04 的超参数仍待审查确认，quality 仅表示可辨性，不改变归属属判读假定的事实。
- **留缺原则**：不可辨区段留缺不补画。S01 下部 N≈-842～814 与 PHC500AB100 并行且间距小于线宽，在 150 DPI 源图量化下合并为单一暗带（宽约 20～28 px，单线约 12 px），故不取合并质心充当 S01 点；仅保留上端 N≈848 可分点与 N≈-885 单线端点，并在 `S01/gaps.csv` 记录 S01-G1；底部弯角 S01-G2 仅保留端点标 uncertain。其余样本无不可辨留缺段，水印/标注/弯角区以 uncertain 保留，`gaps.csv` 仅有表头。

## 5. 目录与文件

```
D04/
  README.md                 本说明
  coverage.csv              四样本覆盖汇总
  error_record.md           四样本误差记录汇总
  tools/
    d04_config.py           固定样本/页面配置/线宽取样段
    detect_grid.py          逐页网格检测 -> grid_observations.csv
    measure_width.py        法向线宽实测 -> line_width.json
    calibrate.py            逐页独立标定 -> calibration.json
    pick_points.py          按 pick_spec 取暗段质心 -> raw_points_px.csv
    extract.py              像素->数据坐标及误差 -> points.csv
    digitize_check.py       暗核灰度/反算/叠图自检 -> selfcheck.csv, overlay.jpg
    test_d04.py             标准库 unittest（14 项）
  S01/ S02/ S03/ S04/
    grid_observations.csv   实测网格线像素与强度/宽度
    calibration.json        标定系数、训练/留出评估、尺度检查、误差预算
    line_width.json         线宽实测各段/各站点明细
    pick_spec.json          人工选点规格（含可选 threshold）
    raw_points_px.csv       像素点表（含暗段宽、最小灰度、质量、备注）
    points.csv              C01 v2 八列：x_px,y_px,n_kn,m_knm,dn_kn,dm_knm,segment,quality
    selfcheck.csv           逐点暗核核查
    overlay.jpg             半幅叠图（红 normal / 橙 uncertain）
    gaps.csv                不可辨留缺区段（无缺口则仅表头）
    coverage.csv            该样本覆盖表
    error_record.md         该样本误差记录
```

## 6. 复算命令与实际结果

依赖：Python 3.12、numpy 2.3.5、PyMuPDF 2.1（MuPDF 1.28.6）、Pillow 12.0.0；其余脚本（`calibrate.py`、`extract.py`、`test_d04.py`）仅用标准库。`detect_grid.py` 另需 PyMuPDF+numpy。未引入额外新依赖。

```powershell
cd foundation\incoming\D04\tools
foreach ($s in "S01","S02","S03","S04") {
  py -3.12 detect_grid.py --sample $s --outdir ..\$s
  py -3.12 measure_width.py --sample $s
  py -3.12 calibrate.py --sample $s
  py -3.12 pick_points.py --sample $s --spec ..\$s\pick_spec.json
  py -3.12 extract.py --sample $s
  py -3.12 digitize_check.py --sample $s
}
py -3.12 -m unittest test_d04 -v
```

本次实际结果：四样本 166 点全部通过 `digitize_check.py`（0 fail，7×7 邻域最暗灰度均 <150，最大暗像素偏移 4.58 px，属线宽约 8～12 px 的暗带内）；单元测试 14 项全部 OK；留出最大残差 M 1.02 px、N 1.44 px。

## 7. 未决与审查关注点

1. **S01 下部大段留缺**（S01-G1）：这是 150 DPI 源图两线合并的客观限制；若审查要求补齐该段，需提供更高分辨率原图/矢量源或明确允许基于外侧边缘/模型假设外推（本任务未采用）。
2. **S01/S04 同页同标定系数**：两样本各自生成独立 `calibration.json` 并独立取点，但页面相同故数值相同；是否符合“同页各自独立标定”的审查口径请确认。
3. **质量标记口径**：D04 使用 normal/uncertain 区分可辨性，与 C01 全 uncertain 不同；归属无引线属判读假定，需主审确认。
4. **线宽取样**：每样本取两段较直线段、每段 5 站点中位数；S01 近峰段因切线近竖直，法向水平剖得半宽 6.15 px，较上弧段 4.4 px 大，已取最大值进入预算。
5. 第30页顶平台 4 px 块量化台阶（S04）和底部水印区阈值 105 的读数已在 note/error_record 标注，正式使用时按 uncertain 保守处理。
