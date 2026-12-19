# D02 全库独立复核 · 交付说明（待审）

- **任务号**：D02（PHC 管桩项目第 4 批，全库独立复核）
- **模块**：foundation（管桩）
- **交付状态**：待审（最终判定由主审完成）
- **交付目录**：`D:\My Python\结构计算程序\foundation\incoming\D02\`

## 输入版本与页码

| 输入 | 版本 / 内容 |
|---|---|
| 原始图集 | 23G409《先张法预应力混凝土管桩》PDF：`E:\Zotero\storage\9QSZRQE2\23G409 先张法预应力混凝土管桩.pdf`，12,014,666 字节，SHA-256 `9b407fe2bce630bb54fc0e5eddfbfb5f3ab627bad987f393ffa478e8ba5fbfca`（与派单冻结基准一致） |
| 页码 | PDF 物理页 24～28（印刷页 17～21），图号 1-1～1-5（PHC 桩桩身承载力表） |
| 字段字典 | `foundation/协作/签发/G1/数据字典.md`（PHC-G1.1）、`foundation/协作/签发/G1/技术裁决.md`（Q01～Q17） |
| 任务卡 / 派单 | `foundation/协作/任务卡/D02.md`；`foundation/协作/派单/第4批D02-D04.md`（冻结基准 develop `428fc10`） |

独立性：本次未打开 D01 回包、D01 审核记录或 `review_d01.py`，未参考程序计算值或旧库补值，全部 1173 格均由原页扫描图独立重录。

## 文件清单

| 文件 | 内容 |
|---|---|
| `raw.csv` | 原始重录长表，69 行 × 17 字段 = 1173 条记录；表头 `source,pdf_page,printed_page,table_id,row_no,variant,field,raw_value,unit,span,quality,note` |
| `coverage.csv` | 逐页覆盖与唯一性统计（5 页；含 groups/data_rows/expected_cells/recorded_cells/clear/shared/uncertain/missing/unique_keys/duplicate_keys/variant_duplicate_keys/merge_blocks/note） |
| `notes.md` | 重录说明：输入核对、页面与行覆盖、17 字段与单位、记录约定、逐页脚注转录、逐页注意点、自检、未验证项与疑点 |
| `build_raw.py` | 重录数据与生成/自检脚本（生成 raw.csv、coverage.csv 并执行唯一性与覆盖自检） |
| `README.md` | 本文件 |

## 复现命令

在项目根目录或本目录执行（Windows，UTF-8）：

```powershell
python -B -X utf8 "D:\My Python\结构计算程序\foundation\incoming\D02\build_raw.py"
python -B -X utf8 "D:\My Python\结构计算程序\foundation\incoming\D02\build_raw.py" --check
```

第一条按脚本内嵌重录数据重写 `raw.csv`、`coverage.csv` 并自检；第二条仅对现有文件做自检、不重写。

## 实际结果与数量

- 页覆盖：PDF 第 24、25、26、27、28 页（印刷页 17～21，图号 1-1～1-5），无缺页、无多页。
- 数据行：15 + 15 + 16 + 16 + 7 = **69 行**；每行 17 字段；记录 **1173 条**。
- quality：clear 810、shared 363、uncertain 0、missing 0；空 raw_value 0。
- 唯一性：`(pdf_page,row_no,field)` 重复 0；`(pdf_page,variant,field)` 重复 0。
- 合并块：逐页 21、21、20、20、12，共 94 个跨行合并块（外径/壁厚/Dp/箍筋/两列轴压 NR/型号），每个块内值一致、首行 clear、其余 shared。
- 自检输出：`summary: {'pages': 5, 'data_rows': 69, 'records': 1173, 'expected_cells': 1173, 'clear': 810, 'shared': 363, 'uncertain': 0, 'missing': 0, 'empty_values': 0}` → `all checks passed`。
- 重录方式：300 dpi 整页定位 + 480 dpi 分区裁图逐格识读，生成后再做第二遍逐页对照，69 行×17 字段一致。

## 未验证项与具体疑点

- 未验证项：无 uncertain / missing 单元格；未做程序计算值/旧库对照及 D01 差异比对（按要求由主审执行）。
- 约定性疑点（非数据冲突，供主审在 D01/D02 差异比对前统一口径）：
  1. 合并单元格按“覆盖行重复填值、span=a-b、首行 clear 且其余 shared、note 写明共享自第 a 行”记录；若 D01 采用“仅首行填值、其余留空”等约定，比对前需对齐。
  2. 原表上标以 Unicode 记录：钢筋 `φᴰ`（U+1D30，如 `6φᴰ7.1`）、箍筋 `φᵇ`（U+1D47，如 `φᵇ4`，与数据字典写法一致）；与纯 ASCII `φD`/`φb` 属同义转写。
  3. 字段名为原表完整列名含子标题（下标 MR/VR/NT/Mcr/Ncr/NR/Dp/σpc 以普通字符书写，子标题用空格连接）。
  4. 第 28 页页顶表题带“（续）”、页底标题栏不带“（续）”；`title` 取页顶表题。
- 原页特殊处（已复核）：第 28 页脚注仅 3 条且重新编号（无“带括号备选配筋”注），该页无括号备选配筋行，且 1000×130 的 C 行箍筋为 φᵇ8；第 24 页行13–15、第 26 页行13–16 有蓝色水印叠加（字迹可辨，已在 note 标注）；1200×150 组无 C 型号行。详见 `notes.md` 第 6～9 节。