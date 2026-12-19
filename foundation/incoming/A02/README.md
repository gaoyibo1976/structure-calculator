# A02｜双配筋独立录入乙 · 交接说明

- **任务号**：A02（PHC 管桩第 1 批，双配筋独立录入乙）
- **交付状态**：待审（最终判定由主审完成）
- **交付日期**：2026-12-18
- **交付目录**：`D:\My Python\结构计算程序\foundation\incoming\A02\`

## 1. 输入版本与页码

- **图集**：23G409《先张法预应力混凝土管桩》PDF（PDF 1.7，103 页）
- **本机原件路径**：`E:\Zotero\storage\9QSZRQE2\23G409 先张法预应力混凝土管桩.pdf`
- **原件大小**：12,014,666 字节
- **原件 SHA-256**：`9b407fe2bce630bb54fc0e5eddfbfb5f3ab627bad987f393ffa478e8ba5fbfca`
- **读取页（PDF 页从 1 起算）**：
  - PDF 第 24 页 → 页脚印刷页码 17，图集页 1-1，《PHC桩桩身承载力表》
  - PDF 第 38 页 → 页脚印刷页码 31，图集页 1-15，《PHC桩配筋图》PHC400×95
- 两页均为扫描图像、无文字层，以 PyMuPDF 400 dpi 灰度渲染并裁切放大后人工核读。

## 2. 独立性声明

- 独立新会话执行，只读取上述 2 页原页图像。
- 未查看 A01 回包（`incoming\A01\`）、审核记录、项目代码、历史数值或任何历史对话中的表值；未联网补造数据；未修改正式代码、其他任务包、原件或公共进度表；未切分支、未提交、未推送。

## 3. 文件清单（UTF-8）

| 文件 | 内容 |
|---|---|
| `raw.csv` | 长表逐格记录，表头 `source,pdf_page,printed_page,table_id,row_no,variant,field,raw_value,unit,span,quality,note`，共 56 条数据记录 |
| `notes.md` | 反向匹配依据、表头逐列原文与单位、符号转写约定、合并格结构、脚注与图注原文、缺项与疑点 |
| `README.md` | 本文件 |

## 4. 实际结果与数量

- `raw.csv` 数据行：**56 行**（不含表头）。
  - 第 24 页（表格）：34 行 = 2 个配筋变体 × 17 个字段（row_no 1 = `7x10.7`，row_no 2 = `10x9.0`）。
  - 第 38 页（配筋图）：22 行 = 2 个配筋变体 × 11 个图面标注字段。
- `quality` 统计：`shared` 34、`clear` 22、`uncertain` 0、`missing` 0。
  - 第 24 页：每变体 shared 7（外径、壁厚、型号、螺旋箍筋、Dp、NR 抱压式、NR 顶压式）、clear 10。
  - 第 38 页：每变体 shared 10、clear 1（标题栏图名及规格）。
- 核心表值（PHC400AB95，第 24 页）：

| 字段 | 7x10.7（行1，主配筋） | 10x9.0（行2，括号备选） |
|---|---|---|
| 混凝土有效预压应力 σpc（N/mm²） | 5.75 | 5.84 |
| 受弯承载力设计值 MR（kN·m） | 88 | 89 |
| 桩身抗裂弯矩 Mcr 一级 / 二级（kN·m） | 34 / 70 | 35 / 70 |
| 受剪承载力设计值 VR（kN） | 163 | 164 |
| 轴心受拉承载力设计值 NT（kN） | 536 | 544 |
| 桩身抗裂拉力 Ncr 一级 / 二级（kN） | 539 / 831 | 547 / 839 |
| 轴心受压承载力设计值 NR 抱压式锤击式 / 顶压式（kN） | 2288 / 2614（400/95组共享） | 2288 / 2614（400/95组共享） |
| 两端钩吊最大长度（m） | 12.0 | 12.0 |

- 配筋图归属：第 38 页 1-1（AB型桩）标注 `7φᴰ10.7（或10φᴰ9.0）`、`φᵇ4`、`Dp=308`、外径 400、壁厚 95，与第 24 页 400/95 组 AB 型号合并格下两行逐一对应（表注 1 明确括号为备选配筋）。

## 5. 复现命令

在本机 PowerShell（仓库根目录 `D:\My Python\结构计算程序`，系统 Python 已装 PyMuPDF 与 Pillow）执行：

```powershell
# 1) 渲染两页原图到临时目录（不进交付包）
python -c "import fitz,os;d=fitz.open(r'E:\Zotero\storage\9QSZRQE2\23G409 先张法预应力混凝土管桩.pdf');o=os.path.join(os.environ['TEMP'],'A02_render');os.makedirs(o,exist_ok=True);[d[n-1].get_pixmap(dpi=400,colorspace=fitz.csGRAY).save(os.path.join(o,f'p{n}_400.png')) for n in (24,38)];print('ok')"

# 2) 校验 raw.csv 结构、列数、取值与统计
python -c "import csv,collections;r=list(csv.reader(open(r'foundation\incoming\A02\raw.csv',encoding='utf-8',newline='')));h=r[0];d=r[1:];print('header',h);print('rows',len(d));assert h==['source','pdf_page','printed_page','table_id','row_no','variant','field','raw_value','unit','span','quality','note'];assert all(len(x)==12 for x in d);q=collections.Counter(x[10] for x in d);print('quality',dict(q));assert set(x[10] for x in d)<={'clear','shared','uncertain','missing'};assert set(x[5] for x in d)=={'7x10.7','10x9.0'};print('ok')"
```

本次实际运行结果：步骤 1 返回 `ok`；步骤 2 输出表头 12 列、`rows 56`、`quality {'shared': 34, 'clear': 22}`、`ok`，退出码 0。

## 6. 未验证项

- 未与 A01 结果或主审底稿比对（盲录独立录入，留待主审计差异）。
- 未复算表值公式（总说明 7.3-1、7.5-1）及成桩工艺系数 ψc。
- 未核对 PRC 备选配筋对应关系（不在本次输入页内）。
- 第 38 页 `L1=2000`、箍筋净间距 `50/80` 原页未注单位，raw.csv 中 `unit` 记 `—`，未擅自补齐。
- 仅读取 PDF 第 24、38 页，未核其他桩型、型号及图集其他页。
- 未在另一台电脑验证路径与文件同步（回包目录被 .gitignore 隔离，需单独同步）。

## 7. 具体疑点（详见 notes.md 第 7 节）

1. 图 38 加密区长度与箍筋净间距未注单位；`桩长L` 无数值。
2. 括号备选配筋行无独立型号文字（型号格与主配筋行合并为 AB），其数据键命名待主审在 G1 数据字典中确定。
3. 表注 1 中 PHC 备选配筋与同截面同型号 PRC 桩配筋相同的对应关系未核。
4. 图 38 AB 型桩仅一个 1-1 剖面，未分别绘制 7 根与 10 根的点位布置。
5. `row_no` 为本任务记录的数据行序号（对应原表全表第 5、6 数据行）。