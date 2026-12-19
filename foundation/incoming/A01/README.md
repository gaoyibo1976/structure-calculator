# A01 交付说明｜PHC400 AB95 双配筋盲录（甲）

- 任务号：A01（双配筋独立录入甲），难度 2/5
- 交付状态：**待审**，最终判定由主审（Codex）完成；本包不代表审核通过。
- 完成日期：2026-12-18
- 执行人：豆包（独立盲录会话）

## 1. 输入版本与页码

- 图集：**23G409《先张法预应力混凝土管桩》**（图签图集号 23G409）。
- 源文件：`E:\Zotero\storage\9QSZRQE2\23G409 先张法预应力混凝土管桩.pdf`（本机 Zotero 副本，约 11.5 MB；未修改原件）。
- 物理页（PDF 从 1 起算）：**第 24、38 页**。
- 印刷页码／图号：
  - 第 24 页：页脚印刷页 **17**，图签图号 **1-1**，图名“PHC桩桩身承载力表”。
  - 第 38 页：页脚印刷页 **31**，图签图号 **1-15**，图名“PHC桩配筋图”，图签桩型 PHC400×95。
- 录入对象：PHC400、壁厚 95、型号 AB 的两种配筋——主配筋 `7φ^D10.7`（variant `7x10.7`）与括号备选 `（10φ^D9.0）`（variant `10x9.0`）。

## 2. 文件清单

目录 `foundation/incoming/A01/`：

| 文件 | 内容 |
|---|---|
| `raw.csv` | 长表，每格一行；表头 12 列：`source,pdf_page,printed_page,table_id,row_no,variant,field,raw_value,unit,span,quality,note`。UTF-8 无 BOM，标准 `csv` 模块写入。 |
| `notes.md` | 表头逐列名称/单位/跨行范围、AB 两行定位、共享单元格与括号对应、配筋图 1-15 关联、脚注全文、转写约定与疑点。 |
| `README.md` | 本文件。 |

`raw.csv` 中 `pdf_page=24`、`printed_page=17`、`table_id=1-1`；配筋图（第 38 页）的关联信息按任务卡“先录表、再关联图”的顺序记录在 `notes.md`，未混入承载力表长表。

## 3. 实际结果与数量

- 数据格 **34** 行 = 2 个 variant × 17 个字段；`row_no` 1=`7x10.7`、2=`10x9.0`。
- `quality` 计数：**shared 14、clear 20、uncertain 0、missing 0**。
  - 每行 7 个共享格：外径 400、壁厚 95、型号 AB、螺旋箍 `φ^b4`、Dp 308、NR 抱压/锤击 2288、NR 顶压 2614。
  - 其余 10 格为各行专属（含配筋原文、σpc、MR、Mcr 两级、VR、NT、Ncr 两级、钩吊长度）。
- 两行关键值：σpc 5.75/5.84；MR 88/89；Mcr 34/70、35/70（二级均 70）；VR 163/164；NT 536/544；Ncr 539/547、831/839；钩吊均 12.0 m。
- 合并跨度：D/t/螺旋箍/Dp/NR 为 400/95 规格组跨 6 个数据行的合并格；型号 AB 跨本两行；钩吊 12.0 在 AB 两行为两个独立格（未纵向合并）。详见 `notes.md`。

## 4. 自检与复现命令

### 4.1 实际执行

- 页面为纯扫描图（无文本层），使用 PyMuPDF 2.2 以 420～520 DPI 分区渲染并叠加坐标网格核对行界；该库仅安装在系统临时目录（`%TEMP%\a01_libs`），未写入项目环境或仓库。
- 使用独立 Python 脚本对 `raw.csv` 做编码、表头、列数、必填项、枚举、主键/整行重复、数值可解析、共享一致性及关键值断言，实际输出：

```text
编码: utf-8(无BOM)
表头列数: 12
数据格数: 34（期望34）
row1 字段数: 17, row2 字段数: 17
quality 计数: {'shared': 14, 'clear': 20}
主键数: 34; 完全重复行: 0

ALL CHECKS PASSED
exit=0
```

校验脚本位于本机临时目录（`%TEMP%\a01_render\check_a01.py`），未随包放入交付目录；下列命令可做最小复现（仅需 Python 3 标准库，在项目根 `D:\My Python\结构计算程序` 执行）：

```powershell
python -c "import csv,io; p=r'foundation/incoming/A01/raw.csv'; b=open(p,'rb').read(); t=b.decode('utf-8'); rows=list(csv.reader(io.StringIO(t))); h,d=rows[0],rows[1:]; exp=['source','pdf_page','printed_page','table_id','row_no','variant','field','raw_value','unit','span','quality','note']; assert h==exp, h; assert all(len(r)==12 for r in d); keys=[(r[4],r[6]) for r in d]; assert len(keys)==len(set(keys)); assert all(r[10] in {'clear','shared','uncertain','missing'} for r in d); print('OK rows=',len(d),'BOM=',b.startswith(b'\xef\xbb\xbf'))"
```

预期输出：`OK rows= 34 BOM= False`。

### 4.2 未运行项

- 未运行任何结构计算、公式复算或与旧库/程序输出的比对（本卡为盲录，且 G1 尚未签发）。
- 未执行 Git 提交、推送、分支切换；未修改正式代码、任务总表、其他任务卡或其他 `incoming` 目录。

## 5. 未验证项与具体疑点

1. 脚注引用的总说明公式（7.3-1）、（7.5-1）不在指定两页，未翻页核对；ψc=0.7/0.8 仅按本页脚注 3 原文记录。
2. 钢筋符号上标 `D`、`b` 的专业含义本两页未定义；CSV 以 `φ^D`、`φ^b` 表示上标版式。
3. 承载力表括号 `（10φ^D9.0）` 与配筋图 `（或10φ^D9.0）` 用字差异（“或”）已记录；括号全角/半角因扫描间隙无法绝对判定，按中文全角转写，结构对应确定。
4. `308`、`2288`、`2614` 及部分脚注墨迹较浅，高倍放大下可辨，未标 `uncertain`，建议主审原件优先复核。
5. 配筋图 AB 截面圆点为示意，未据圆点数量反推 7/10 根；根数一律以文字标注为准。
6. 无完全无法辨认的目标格，故无 `missing`；如主审发现误读，按格退回即可。

## 6. 盲录声明

本包仅依据 23G409 第 24、38 页原页及图签、脚注录入；未查看 A02 或其他模型录入、旧数据库、本项目程序输出或历史计算结论，未联网补造原表数据。
