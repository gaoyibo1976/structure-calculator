# -*- coding: utf-8 -*-
"""D04 固定样本与逐页标定配置（仅标准库）。

样本名单来源：foundation/协作/派单/D04样本名单.csv（主审固定，不得替换增删）。
坐标系：23G409 原 PDF 以 PyMuPDF 600 DPI、csGRAY 渲染，左上角为原点，
最近整数像素；像素坐标与 C01 v2 相同。
"""
from __future__ import annotations

from pathlib import Path

PDF_PATH = Path(r"E:\Zotero\storage\9QSZRQE2\23G409 先张法预应力混凝土管桩.pdf")
PDF_SHA256 = "9b407fe2bce630bb54fc0e5eddfbfb5f3ab627bad987f393ffa478e8ba5fbfca"
PDF_BYTES = 12014666

# 每页独立的网格检测窗口、阈值与名义刻度（均已对照刻度文字与实测线数）。
PAGE_CONFIG = {
    30: {
        "figure_id": "1-7",
        "printed_page": "23",
        "drawing_title": "PHC桩N-M曲线（AB型桩）",
        "image_size_px": (5975, 4230),
        "m": {
            "values": list(range(0, 2850 + 1, 150)),       # 20 条，M=0 为 N 轴
            "band_y": (500, 3450),
            "scan_x": (850, 4450),
            "threshold": 1100,
            "window": "y[500,3450),x[850,4450),gray<180,count>=1100",
        },
        "n": {
            "values": list(range(12000, -4000 - 1, -1000)),  # 17 条
            "band_x": (1000, 4300),
            "scan_y": (540, 3500),
            "threshold": 594,
            "window": "x[1000,4300),y[540,3500),gray<180,count>=594",
        },
        "train": [(0, 12000), (450, 8000), (900, 4000),
                  (1500, 0), (2250, -3000), (2850, -4000)],
        "holdout": [(150, 2000), (300, -1000),
                    (1050, 6000), (1800, -2000)],
    },
    31: {
        "figure_id": "1-8",
        "printed_page": "24",
        "drawing_title": "PHC桩N-M曲线（B型桩）",
        "image_size_px": (5970, 4259),
        "m": {
            "values": list(range(0, 3000 + 1, 150)),       # 21 条
            "band_y": (450, 3480),
            "scan_x": (1050, 4720),
            "threshold": 545,
            "window": "y[450,3480),x[1050,4720),gray<180,count>=545",
        },
        "n": {
            "values": list(range(12000, -5000 - 1, -1000)),  # 18 条
            "band_x": (1150, 4640),
            "scan_y": (410, 3520),
            "threshold": 628,
            "window": "x[1150,4640),y[410,3520),gray<180,count>=628",
        },
        "train": [(0, 12000), (450, 8000), (900, 4000),
                  (1500, 0), (2250, -3000), (3000, -5000)],
        "holdout": [(150, 2000), (300, -1000),
                    (1050, 6000), (1800, -2000)],
    },
    32: {
        "figure_id": "1-9",
        "printed_page": "25",
        "drawing_title": "PHC桩N-M曲线（C型桩）",
        "image_size_px": (5987, 4279),
        "m": {
            "values": list(range(0, 1950 + 1, 150)),       # 14 条
            "band_y": (660, 3340),
            "scan_x": (1300, 3850),
            "threshold": 482,
            "window": "y[660,3340),x[1300,3850),gray<180,count>=482",
        },
        "n": {
            "values": list(range(9000, -5000 - 1, -1000)),   # 15 条
            "band_x": (1350, 3790),
            "scan_y": (640, 3370),
            "threshold": 439,
            "window": "x[1350,3790),y[640,3370),gray<180,count>=439",
        },
        "train": [(0, 9000), (300, 6000), (600, 3000),
                  (900, 0), (1200, -3000), (1950, -5000)],
        "holdout": [(150, 2000), (450, -1000),
                    (600, 7000), (1050, -2000)],
    },
}

# 固定样本（与 D04样本名单.csv 逐字段一致）。
SAMPLES = {
    "S01": {
        "chart_label": "PHC500AB120",
        "figure_id": "1-7", "figure_pdf_page": 30, "figure_printed_page": "23",
        "pile_type": "AB", "diameter_mm": 500, "wall_thickness_mm": 120,
        "reinforcement_raw": "12φ^D10.7", "reinforcement_key": "12x10.7",
        "bar_count": 12, "bar_diameter_mm": 10.7,
        "d01_table_id": "1-2", "d01_row_no": 2,
    },
    "S02": {
        "chart_label": "PHC600B130",
        "figure_id": "1-8", "figure_pdf_page": 31, "figure_printed_page": "24",
        "pile_type": "B", "diameter_mm": 600, "wall_thickness_mm": 130,
        "reinforcement_raw": "16φ^D12.6", "reinforcement_key": "16x12.6",
        "bar_count": 16, "bar_diameter_mm": 12.6,
        "d01_table_id": "1-2", "d01_row_no": 13,
    },
    "S03": {
        "chart_label": "PHC1000C130",
        "figure_id": "1-9", "figure_pdf_page": 32, "figure_printed_page": "25",
        "pile_type": "C", "diameter_mm": 1000, "wall_thickness_mm": 130,
        "reinforcement_raw": "32φ^D14.0", "reinforcement_key": "32x14.0",
        "bar_count": 32, "bar_diameter_mm": 14.0,
        "d01_table_id": "1-5", "d01_row_no": 4,
    },
    "S04": {
        "chart_label": "PHC1200AB150",
        "figure_id": "1-7", "figure_pdf_page": 30, "figure_printed_page": "23",
        "pile_type": "AB", "diameter_mm": 1200, "wall_thickness_mm": 150,
        "reinforcement_raw": "30φ^D12.6", "reinforcement_key": "30x12.6",
        "bar_count": 30, "bar_diameter_mm": 12.6,
        "d01_table_id": "1-5", "d01_row_no": 6,
    },
}

# 人工选点半宽（600DPI 像素，读图包络估计，沿用 C01 v2 口径）。
PICK_HALF_PX = {"normal": 8.0, "heavy_overlap": 13.0}

# 每条样本的墨线宽度测量位置（像素线段，沿目标曲线较直且避开网格/文字的局部段）。
# 最终值在 measure_width.py 中实测，以此处指定取样段；坐标由描点阶段核定。
LINE_WIDTH_SEGMENTS = {
    "S01": [("upper_arc", (1288.0, 2382.0), (1297.5, 2409.0)),
            ("near_peak", (1305.6, 2462.0), (1305.6, 2489.0))],
    "S02": [("lower_arc", (1740.8, 2360.0), (1732.6, 2395.0)),
            ("tension_arc", (1506.3, 2679.0), (1470.6, 2705.0))],
    "S03": [("upper_arc", (3573.6, 1591.0), (3693.9, 1723.0)),
            ("tension_arc", (2959.3, 2671.0), (2776.1, 2747.0))],
    "S04": [("upper_arc", (4028.3, 1342.0), (4103.7, 1396.0)),
            ("lower_arc", (4205.6, 2107.0), (4058.0, 2231.0))],
}
D04_DIR = Path(__file__).resolve().parent.parent