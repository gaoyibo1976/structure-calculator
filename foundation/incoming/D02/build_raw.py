# -*- coding: utf-8 -*-
"""D02 全库独立复核：从原页重录数据生成 raw.csv 与 coverage.csv 并自检。

数据来源：23G409《先张法预应力混凝土管桩》PDF 第 24～28 页（印刷页 17～21，图号 1-1～1-5）。
本脚本只含独立重录结果，不读取 D01 回包、程序计算值或旧库。

用法（在任意目录）：
    python -B -X utf8 build_raw.py            # 生成 raw.csv、coverage.csv 并自检
    python -B -X utf8 build_raw.py --check    # 仅对已有 raw.csv/coverage.csv 做自检，不重写
"""
from __future__ import annotations

import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW_PATH = os.path.join(HERE, "raw.csv")
COV_PATH = os.path.join(HERE, "coverage.csv")

SOURCE = "23G409"
SUP_D = "\u1d30"   # ᴰ 上标 D（纵向预应力钢筋）
SUP_B = "\u1d47"   # ᵇ 上标 b（螺旋箍筋）
PHI = "\u03c6"     # φ

# 17 个字段（原表完整列名，含子标题）与单位，顺序沿用原表从左到右
FIELDS = [
    ("外径 D（mm）", "mm"),
    ("壁厚 t（mm）", "mm"),
    ("型号", ""),
    ("纵向预应力钢筋", ""),
    ("螺旋箍筋规格", ""),
    ("纵筋重心所在圆的直径 Dp（mm）", "mm"),
    ("混凝土有效预压应力 σpc（N/mm²）", "N/mm²"),
    ("受弯承载力设计值 MR（kN·m）", "kN·m"),
    ("桩身抗裂弯矩 Mcr（kN·m） 一级裂缝控制等级", "kN·m"),
    ("桩身抗裂弯矩 Mcr（kN·m） 二级裂缝控制等级", "kN·m"),
    ("受剪承载力设计值 VR（kN）", "kN"),
    ("轴心受拉承载力设计值 NT（kN）", "kN"),
    ("桩身抗裂拉力 Ncr（kN） 一级裂缝控制等级", "kN"),
    ("桩身抗裂拉力 Ncr（kN） 二级裂缝控制等级", "kN"),
    ("轴心受压承载力设计值 NR（kN） 抱压式锤击式", "kN"),
    ("轴心受压承载力设计值 NR（kN） 顶压式", "kN"),
    ("两端钩吊最大长度（m）", "m"),
]
FIELD_NAMES = [f[0] for f in FIELDS]
FIELD_UNITS = [f[1] for f in FIELDS]

# 每行 9 个逐行数值字段的键：σpc, MR, Mcr一级, Mcr二级, VR, NT, Ncr一级, Ncr二级, 长度
ROW_VALUE_KEYS = ["spc", "mr", "mcr1", "mcr2", "vr", "nt", "ncr1", "ncr2", "length"]

# 逐页重录数据。
# group: D, t, stirrup（默认整组合并；stirrup_split 时按行给出）, Dp, nk_hold, nk_top
# row:  model, rebar（原样，带括号表示备选配筋）, values（9 个字符串，按 ROW_VALUE_KEYS）
PAGES = [
    {
        "pdf_page": 24, "printed_page": 17, "table_id": "1-1", "title": "PHC桩桩身承载力表",
        "notes": "表题无“（续）”；表下注1～注4齐全；左侧PHC/PRC索引竖排可见PHC桩、PRC桩。",
        "groups": [
            {"D": "300", "t": "70", "stirrup": f"{PHI}{SUP_B}4", "Dp": "230",
             "nk_hold": "1271", "nk_top": "1453", "rows": [
                {"model": "A",  "rebar": f"6{PHI}{SUP_D}7.1",  "values": ["4.07", "26", "10", "25", "79", "204", "210", "371", "10.0"]},
                {"model": "AB", "rebar": f"6{PHI}{SUP_D}9.0",  "values": ["6.25", "40", "16", "31", "93", "326", "326", "489", "11.0"]},
                {"model": "B",  "rebar": f"8{PHI}{SUP_D}9.0",  "values": ["8.04", "51", "20", "35", "103", "435", "424", "588", "11.0"]},
                {"model": "C",  "rebar": f"8{PHI}{SUP_D}10.7", "values": ["10.66", "65", "27", "43", "117", "612", "572", "739", "11.0"]},
             ]},
            {"D": "400", "t": "95", "stirrup": f"{PHI}{SUP_B}4", "Dp": "308",
             "nk_hold": "2288", "nk_top": "2614", "rows": [
                {"model": "A",  "rebar": f"7{PHI}{SUP_D}9.0",  "values": ["4.21", "64", "25", "60", "145", "381", "392", "681", "11.0"]},
                {"model": "AB", "rebar": f"7{PHI}{SUP_D}10.7", "values": ["5.75", "88", "34", "70", "163", "536", "539", "831", "12.0"]},
                {"model": "AB", "rebar": f"({10}{PHI}{SUP_D}9.0)",  "values": ["5.84", "89", "35", "70", "164", "544", "547", "839", "12.0"]},
                {"model": "B",  "rebar": f"10{PHI}{SUP_D}10.7", "values": ["7.87", "118", "48", "83", "185", "765", "747", "1042", "13.0"]},
                {"model": "C",  "rebar": f"13{PHI}{SUP_D}10.7", "values": ["9.82", "145", "60", "96", "203", "995", "943", "1241", "13.0"]},
                {"model": "C",  "rebar": f"({10}{PHI}{SUP_D}12.6)", "values": ["10.36", "152", "63", "100", "208", "1063", "998", "1298", "13.0"]},
             ]},
            {"D": "500", "t": "100", "stirrup": f"{PHI}{SUP_B}5", "Dp": "406",
             "nk_hold": "3158", "nk_top": "3609", "rows": [
                {"model": "A",  "rebar": f"11{PHI}{SUP_D}9.0",  "values": ["4.75", "131", "52", "116", "205", "598", "611", "1011", "13.0"]},
                {"model": "AB", "rebar": f"11{PHI}{SUP_D}10.7", "values": ["6.46", "178", "71", "136", "231", "842", "839", "1243", "14.0"]},
                {"model": "B",  "rebar": f"11{PHI}{SUP_D}12.6", "values": ["8.59", "233", "96", "162", "260", "1169", "1129", "1538", "15.0"]},
                {"model": "C",  "rebar": f"13{PHI}{SUP_D}12.6", "values": ["9.87", "264", "111", "177", "275", "1381", "1308", "1720", "15.0"]},
                {"model": "C",  "rebar": f"({11}{PHI}{SUP_D}14.0)", "values": ["10.21", "271", "115", "182", "280", "1440", "1356", "1769", "15.0"]},
             ]},
        ],
    },
    {
        "pdf_page": 25, "printed_page": 18, "table_id": "1-2", "title": "PHC桩桩身承载力表（续）",
        "notes": "表题带“（续）”；表下注1～注4齐全。",
        "groups": [
            {"D": "500", "t": "120", "stirrup": f"{PHI}{SUP_B}5", "Dp": "406",
             "nk_hold": "3600", "nk_top": "4114", "rows": [
                {"model": "A",  "rebar": f"12{PHI}{SUP_D}9.0",  "values": ["4.56", "137", "53", "122", "235", "653", "668", "1124", "13.0"]},
                {"model": "AB", "rebar": f"12{PHI}{SUP_D}10.7", "values": ["6.21", "186", "73", "142", "265", "918", "918", "1378", "14.0"]},
                {"model": "B",  "rebar": f"12{PHI}{SUP_D}12.6", "values": ["8.27", "245", "98", "169", "298", "1275", "1238", "1703", "15.0"]},
                {"model": "C",  "rebar": f"15{PHI}{SUP_D}12.6", "values": ["9.96", "291", "120", "191", "323", "1594", "1507", "1977", "15.0"]},
                {"model": "C",  "rebar": f"({13}{PHI}{SUP_D}14.0)", "values": ["10.51", "305", "127", "198", "330", "1702", "1595", "2067", "15.0"]},
             ]},
            {"D": "600", "t": "110", "stirrup": f"{PHI}{SUP_B}5", "Dp": "506",
             "nk_hold": "4255", "nk_top": "4863", "rows": [
                {"model": "A",  "rebar": f"14{PHI}{SUP_D}9.0",  "values": ["4.51", "206", "82", "190", "268", "762", "780", "1319", "15.0"]},
                {"model": "AB", "rebar": f"14{PHI}{SUP_D}10.7", "values": ["6.14", "280", "113", "221", "302", "1071", "1073", "1616", "15.0"]},
                {"model": "B",  "rebar": f"14{PHI}{SUP_D}12.6", "values": ["8.18", "368", "152", "262", "340", "1488", "1446", "1996", "15.0"]},
                {"model": "C",  "rebar": f"17{PHI}{SUP_D}12.6", "values": ["9.63", "427", "181", "291", "365", "1806", "1717", "2272", "15.0"]},
                {"model": "C",  "rebar": f"({15}{PHI}{SUP_D}14.0)", "values": ["10.30", "453", "194", "306", "375", "1964", "1846", "2404", "15.0"]},
             ]},
            {"D": "600", "t": "130", "stirrup": f"{PHI}{SUP_B}5", "Dp": "506",
             "nk_hold": "4824", "nk_top": "5513", "rows": [
                {"model": "A",  "rebar": f"16{PHI}{SUP_D}9.0",  "values": ["4.54", "226", "88", "204", "310", "870", "891", "1502", "14.0"]},
                {"model": "AB", "rebar": f"16{PHI}{SUP_D}10.7", "values": ["6.18", "308", "122", "238", "349", "1224", "1225", "1841", "15.0"]},
                {"model": "B",  "rebar": f"16{PHI}{SUP_D}12.6", "values": ["8.24", "406", "164", "282", "393", "1700", "1651", "2275", "15.0"]},
                {"model": "C",  "rebar": f"20{PHI}{SUP_D}12.6", "values": ["9.92", "481", "200", "319", "425", "2125", "2011", "2641", "15.0"]},
                {"model": "C",  "rebar": f"({17}{PHI}{SUP_D}14.0)", "values": ["10.30", "497", "208", "328", "432", "2225", "2093", "2724", "15.0"]},
             ]},
        ],
    },
    {
        "pdf_page": 26, "printed_page": 19, "table_id": "1-3", "title": "PHC桩桩身承载力表（续）",
        "notes": "表题带“（续）”；表下注1～注4齐全；左下蓝色水印叠加于700-130组型号B/C与纵筋栏、注1～2附近，字迹可辨。",
        "groups": [
            {"D": "700", "t": "110", "stirrup": f"{PHI}{SUP_B}6", "Dp": "590",
             "nk_hold": "5124", "nk_top": "5856", "rows": [
                {"model": "A",  "rebar": f"12{PHI}{SUP_D}10.7", "values": ["4.51", "297", "121", "279", "320", "918", "940", "1589", "15.0"]},
                {"model": "A",  "rebar": f"({18}{PHI}{SUP_D}9.0)",  "values": ["4.79", "316", "128", "287", "327", "979", "999", "1649", "15.0"]},
                {"model": "AB", "rebar": f"24{PHI}{SUP_D}9.0",  "values": ["6.21", "408", "168", "328", "362", "1306", "1306", "1961", "15.0"]},
                {"model": "AB", "rebar": f"({18}{PHI}{SUP_D}10.7)", "values": ["6.51", "427", "176", "336", "369", "1377", "1372", "2027", "15.0"]},
                {"model": "B",  "rebar": f"24{PHI}{SUP_D}10.7", "values": ["8.35", "541", "229", "390", "409", "1836", "1780", "2443", "15.0"]},
                {"model": "B",  "rebar": f"({18}{PHI}{SUP_D}12.6)", "values": ["8.65", "559", "237", "399", "415", "1913", "1846", "2510", "15.0"]},
                {"model": "C",  "rebar": f"24{PHI}{SUP_D}12.6", "values": ["10.95", "688", "305", "469", "460", "2550", "2373", "3047", "15.0"]},
                {"model": "C",  "rebar": f"({20}{PHI}{SUP_D}14.0)", "values": ["11.18", "700", "312", "476", "464", "2618", "2427", "3101", "15.0"]},
             ]},
            {"D": "700", "t": "130", "stirrup": f"{PHI}{SUP_B}6", "Dp": "590",
             "nk_hold": "5850", "nk_top": "6686", "rows": [
                {"model": "A",  "rebar": f"13{PHI}{SUP_D}10.7", "values": ["4.30", "314", "125", "296", "363", "995", "1022", "1761", "15.0"]},
                {"model": "A",  "rebar": f"({20}{PHI}{SUP_D}9.0)",  "values": ["4.67", "341", "136", "308", "374", "1088", "1112", "1853", "15.0"]},
                {"model": "AB", "rebar": f"26{PHI}{SUP_D}9.0",  "values": ["5.92", "432", "174", "347", "410", "1414", "1421", "2167", "15.0"]},
                {"model": "AB", "rebar": f"({20}{PHI}{SUP_D}10.7)", "values": ["6.35", "462", "187", "360", "422", "1530", "1528", "2275", "15.0"]},
                {"model": "B",  "rebar": f"26{PHI}{SUP_D}10.7", "values": ["7.99", "576", "237", "412", "463", "1989", "1939", "2694", "15.0"]},
                {"model": "B",  "rebar": f"({20}{PHI}{SUP_D}12.6)", "values": ["8.45", "607", "251", "427", "475", "2125", "2057", "2814", "15.0"]},
                {"model": "C",  "rebar": f"26{PHI}{SUP_D}12.6", "values": ["10.50", "737", "316", "495", "521", "2763", "2590", "3357", "15.0"]},
                {"model": "C",  "rebar": f"({22}{PHI}{SUP_D}14.0)", "values": ["10.85", "758", "328", "506", "529", "2880", "2684", "3453", "15.0"]},
             ]},
        ],
    },
    {
        "pdf_page": 27, "printed_page": 20, "table_id": "1-4", "title": "PHC桩桩身承载力表（续）",
        "notes": "表题带“（续）”；表下注1～注4齐全。",
        "groups": [
            {"D": "800", "t": "110", "stirrup": f"{PHI}{SUP_B}6", "Dp": "690",
             "nk_hold": "5992", "nk_top": "6848", "rows": [
                {"model": "A",  "rebar": f"15{PHI}{SUP_D}10.7", "values": ["4.79", "432", "179", "399", "381", "1148", "1171", "1930", "18.0"]},
                {"model": "A",  "rebar": f"({22}{PHI}{SUP_D}9.0)",  "values": ["4.98", "449", "186", "406", "386", "1197", "1218", "1978", "18.0"]},
                {"model": "AB", "rebar": f"15{PHI}{SUP_D}12.6", "values": ["6.45", "579", "242", "464", "427", "1594", "1589", "2356", "19.0"]},
                {"model": "AB", "rebar": f"({22}{PHI}{SUP_D}10.7)", "values": ["6.77", "607", "255", "477", "436", "1683", "1670", "2438", "20.0"]},
                {"model": "B",  "rebar": f"30{PHI}{SUP_D}10.7", "values": ["8.84", "780", "337", "562", "487", "2295", "2209", "2986", "21.0"]},
                {"model": "B",  "rebar": f"({22}{PHI}{SUP_D}12.6)", "values": ["8.97", "791", "342", "567", "490", "2338", "2245", "3023", "22.0"]},
                {"model": "C",  "rebar": f"30{PHI}{SUP_D}12.6", "values": ["11.54", "982", "447", "676", "547", "3188", "2937", "3728", "24.0"]},
                {"model": "C",  "rebar": f"({25}{PHI}{SUP_D}14.0)", "values": ["11.78", "998", "457", "687", "552", "3273", "3003", "3795", "24.0"]},
             ]},
            {"D": "800", "t": "130", "stirrup": f"{PHI}{SUP_B}6", "Dp": "690",
             "nk_hold": "6876", "nk_top": "7859", "rows": [
                {"model": "A",  "rebar": f"16{PHI}{SUP_D}10.7", "values": ["4.48", "452", "183", "423", "429", "1224", "1254", "2124", "17.0"]},
                {"model": "A",  "rebar": f"({24}{PHI}{SUP_D}9.0)",  "values": ["4.76", "480", "194", "435", "439", "1306", "1333", "2204", "18.0"]},
                {"model": "AB", "rebar": f"16{PHI}{SUP_D}12.6", "values": ["6.04", "608", "248", "491", "482", "1700", "1705", "2582", "19.0"]},
                {"model": "AB", "rebar": f"({24}{PHI}{SUP_D}10.7)", "values": ["6.47", "650", "267", "510", "495", "1836", "1830", "2710", "19.0"]},
                {"model": "B",  "rebar": f"32{PHI}{SUP_D}10.7", "values": ["8.31", "825", "346", "592", "549", "2448", "2375", "3264", "21.0"]},
                {"model": "B",  "rebar": f"({24}{PHI}{SUP_D}12.6)", "values": ["8.60", "852", "359", "605", "557", "2550", "2463", "3354", "21.0"]},
                {"model": "C",  "rebar": f"32{PHI}{SUP_D}12.6", "values": ["10.89", "1050", "462", "712", "617", "3400", "3167", "4071", "23.0"]},
                {"model": "C",  "rebar": f"({26}{PHI}{SUP_D}14.0)", "values": ["10.90", "1050", "462", "712", "617", "3403", "3169", "4073", "23.0"]},
             ]},
        ],
    },
    {
        "pdf_page": 28, "printed_page": 21, "table_id": "1-5", "title": "PHC桩桩身承载力表（续）",
        "notes": "表题带“（续）”；表下注仅3条且重新编号（无“带括号备选配筋”注1，原注2～4改为1～3）；1000-130组C行箍筋为φᵇ8（其余为φᵇ6）；本页无带括号备选配筋行；左下水印位于空白区，不遮数据。",
        "groups": [
            {"D": "1000", "t": "130", "stirrup": f"{PHI}{SUP_B}6",
             "stirrup_split": [(1, 3, f"{PHI}{SUP_B}6"), (4, 4, f"{PHI}{SUP_B}8")],
             "Dp": "880", "nk_hold": "8929", "nk_top": "10205", "rows": [
                {"model": "A",  "rebar": f"32{PHI}{SUP_D}9.0",  "values": ["4.87", "827", "343", "759", "570", "1741", "1774", "2906", "20.0"]},
                {"model": "AB", "rebar": f"32{PHI}{SUP_D}10.7", "values": ["6.62", "1119", "471", "891", "643", "2448", "2435", "3578", "22.0"]},
                {"model": "B",  "rebar": f"32{PHI}{SUP_D}12.6", "values": ["8.79", "1461", "633", "1059", "723", "3400", "3274", "4432", "24.0"]},
                {"model": "C",  "rebar": f"32{PHI}{SUP_D}14.0", "values": ["10.44", "1702", "760", "1190", "778", "4189", "3930", "5100", "26.0"]},
             ]},
            {"D": "1200", "t": "150", "stirrup": f"{PHI}{SUP_B}6", "Dp": "1060",
             "nk_hold": "12434", "nk_top": "14211", "rows": [
                {"model": "A",  "rebar": f"30{PHI}{SUP_D}10.7", "values": ["4.63", "1321", "550", "1251", "778", "2295", "2347", "3921", "22.0"]},
                {"model": "AB", "rebar": f"30{PHI}{SUP_D}12.6", "values": ["6.24", "1774", "747", "1454", "873", "3188", "3188", "4776", "24.0"]},
                {"model": "B",  "rebar": f"36{PHI}{SUP_D}14.0", "values": ["8.76", "2446", "1064", "1782", "1004", "4712", "4541", "6153", "27.0"]},
             ]},
        ],
    },
]

# 蓝色水印叠加但字迹可辨的单元格：(pdf_page, row_no, field_index) -> 备注
WATERMARK_CELLS = set()
for _r in (13, 14, 15):
    WATERMARK_CELLS.add((24, _r, 3))   # 纵筋
for _r in (14, 15):
    WATERMARK_CELLS.add((24, _r, 2))   # 型号
for _r in (13, 14, 15, 16):
    WATERMARK_CELLS.add((26, _r, 3))   # 纵筋
    WATERMARK_CELLS.add((26, _r, 2))   # 型号

REBAR_RE = re.compile(r"^\(?(\d+)" + PHI + SUP_D + r"(\d+(?:\.\d+)?)\)?$")


def variant_of(rebar: str) -> str:
    m = REBAR_RE.match(rebar)
    if not m:
        raise ValueError(f"无法解析纵向预应力钢筋: {rebar!r}")
    return f"{m.group(1)}x{m.group(2)}"


def build():
    """返回 (records, coverage_rows, page_meta)。"""
    records = []
    cov_rows = []
    meta = []
    total_rows = 0
    for page in PAGES:
        pno = page["pdf_page"]
        row_no = 0
        page_records = []
        merged_blocks = 0
        all_rows_vals = []
        for gi, g in enumerate(page["groups"]):
            n = len(g["rows"])
            start = row_no + 1
            end = row_no + n
            # 每行的 17 个字段值
            rows_vals = []
            for i, r in enumerate(g["rows"]):
                abs_row = start + i
                vals = [g["D"], g["t"], r["model"], r["rebar"], None, g["Dp"],
                        r["values"][0], r["values"][1], r["values"][2], r["values"][3],
                        r["values"][4], r["values"][5], r["values"][6], r["values"][7],
                        g["nk_hold"], g["nk_top"], r["values"][8]]
                # 箍筋：支持 stirrup_split（按页内行号）
                if "stirrup_split" in g:
                    for a, b, sv in g["stirrup_split"]:
                        if a <= abs_row <= b:
                            vals[4] = sv
                            break
                    else:
                        raise ValueError(f"p{pno} 行 {abs_row} 未找到箍筋")
                else:
                    vals[4] = g["stirrup"]
                rows_vals.append(vals)

            # 定义合并块：(field_index, 起始页内行, 结束页内行, 值)
            def add_block(fi, a, b, val):
                nonlocal merged_blocks
                if b > a:
                    merged_blocks += 1
                for rr in range(a, b + 1):
                    rows_vals[rr - start][fi] = (val, a, b)

            add_block(0, start, end, g["D"])
            add_block(1, start, end, g["t"])
            add_block(5, start, end, g["Dp"])
            add_block(14, start, end, g["nk_hold"])
            add_block(15, start, end, g["nk_top"])
            if "stirrup_split" in g:
                for a, b, sv in g["stirrup_split"]:
                    add_block(4, a, b, sv)
            else:
                add_block(4, start, end, g["stirrup"])
            # 型号：连续同型号合并
            i = 0
            while i < n:
                j = i
                while j + 1 < n and g["rows"][j + 1]["model"] == g["rows"][i]["model"]:
                    j += 1
                add_block(2, start + i, start + j, g["rows"][i]["model"])
                i = j + 1

            all_rows_vals.extend(rows_vals)
            row_no = end

        # 展开为长表
        for ri, vals in enumerate(all_rows_vals):
            rno = ri + 1
            rebar = vals[3]
            variant = variant_of(rebar)
            for fi in range(17):
                cell = vals[fi]
                field_name = FIELD_NAMES[fi]
                unit = FIELD_UNITS[fi]
                is_alt = rebar.startswith("(") and rebar.endswith(")")
                if isinstance(cell, tuple):
                    val, a, b = cell
                    span = f"{a}-{b}"
                    if b == a:
                        span = "1"
                        quality = "clear"
                        note = ""
                    elif rno == a:
                        quality = "clear"
                        note = f"合并单元格跨行{a}-{b}（首行）"
                    else:
                        quality = "shared"
                        note = f"合并单元格跨行{a}-{b}，共享自第{a}行"
                else:
                    val = cell
                    span = "1"
                    quality = "clear"
                    note = ""
                extra = []
                if fi == 3 and is_alt:
                    extra.append("原表带括号，为备选配筋规格（见注1）")
                if (pno, rno, fi) in WATERMARK_CELLS:
                    extra.append("蓝色水印叠加，字迹可辨")
                if extra:
                    note = "；".join(([note] if note else []) + extra)
                page_records.append({
                    "source": SOURCE,
                    "pdf_page": pno,
                    "printed_page": page["printed_page"],
                    "table_id": page["table_id"],
                    "row_no": rno,
                    "variant": variant,
                    "field": field_name,
                    "raw_value": val,
                    "unit": unit,
                    "span": span,
                    "quality": quality,
                    "note": note,
                    "_fi": fi,
                })
        records.extend(page_records)

        # 覆盖统计
        n_rows = row_no
        exp = n_rows * len(FIELDS)
        rec = len(page_records)
        q = {"clear": 0, "shared": 0, "uncertain": 0, "missing": 0}
        for r in page_records:
            q[r["quality"]] += 1
        keys = [(r["pdf_page"], r["row_no"], r["field"]) for r in page_records]
        uniq = len(set(keys))
        dup = len(keys) - uniq
        vkeys = [(r["pdf_page"], r["variant"], r["field"]) for r in page_records]
        vdup = len(vkeys) - len(set(vkeys))
        cov_rows.append({
            "pdf_page": pno,
            "printed_page": page["printed_page"],
            "table_id": page["table_id"],
            "title": page["title"],
            "groups": len(page["groups"]),
            "data_rows": n_rows,
            "row_range": f"1-{n_rows}",
            "fields": len(FIELDS),
            "expected_cells": exp,
            "recorded_cells": rec,
            "clear": q["clear"],
            "shared": q["shared"],
            "uncertain": q["uncertain"],
            "missing": q["missing"],
            "unique_keys": uniq,
            "duplicate_keys": dup,
            "variant_duplicate_keys": vdup,
            "merge_blocks": merged_blocks,
            "note": page["notes"],
        })
        total_rows += n_rows
        meta.append({"page": page, "rows": n_rows})
    return records, cov_rows, meta


RAW_COLS = ["source", "pdf_page", "printed_page", "table_id", "row_no", "variant",
            "field", "raw_value", "unit", "span", "quality", "note"]
COV_COLS = ["pdf_page", "printed_page", "table_id", "title", "groups", "data_rows",
            "row_range", "fields", "expected_cells", "recorded_cells", "clear",
            "shared", "uncertain", "missing", "unique_keys", "duplicate_keys",
            "variant_duplicate_keys", "merge_blocks", "note"]


def write_files(records, cov_rows):
    with open(RAW_PATH, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=RAW_COLS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    with open(COV_PATH, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COV_COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(cov_rows)


def check(records=None, cov_rows=None):
    """自检：读取已写出的 CSV 并检查唯一性、页覆盖、字段覆盖、合并共享一致性。"""
    errors = []
    with open(RAW_PATH, "r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    with open(COV_PATH, "r", encoding="utf-8", newline="") as f:
        cov = list(csv.DictReader(f))

    # 1. 表头
    if list(rows[0].keys()) != RAW_COLS:
        errors.append(f"raw.csv 表头不符: {list(rows[0].keys())}")
    # 2. 页覆盖
    pages = sorted({int(r["pdf_page"]) for r in rows})
    if pages != [24, 25, 26, 27, 28]:
        errors.append(f"页覆盖异常: {pages}")
    # 3. 唯一性
    keys = [(r["pdf_page"], r["row_no"], r["field"]) for r in rows]
    if len(keys) != len(set(keys)):
        errors.append("存在重复键 (pdf_page,row_no,field)")
    vkeys = [(r["pdf_page"], r["variant"], r["field"]) for r in rows]
    if len(vkeys) != len(set(vkeys)):
        errors.append("存在重复键 (pdf_page,variant,field)")
    # 4. 每行字段齐全且顺序一致
    by_page = {}
    for r in rows:
        by_page.setdefault(int(r["pdf_page"]), []).append(r)
    for p, rs in by_page.items():
        rownos = sorted({int(r["row_no"]) for r in rs})
        if rownos != list(range(1, len(rownos) + 1)):
            errors.append(f"p{p}: row_no 不连续 {rownos}")
        for rn in rownos:
            flds = [r["field"] for r in rs if int(r["row_no"]) == rn]
            if flds != FIELD_NAMES:
                errors.append(f"p{p} 行{rn}: 字段不齐/顺序异常 {len(flds)}")
        # 每行同一 variant
        for rn in rownos:
            vs = {r["variant"] for r in rs if int(r["row_no"]) == rn}
            if len(vs) != 1:
                errors.append(f"p{p} 行{rn}: variant 不一致 {vs}")
    # 5. quality 取值合法；缺失项检查
    allowed_q = {"clear", "shared", "uncertain", "missing"}
    bad_q = sorted({r["quality"] for r in rows} - allowed_q)
    if bad_q:
        errors.append(f"非法 quality: {bad_q}")
    empty = [r for r in rows if r["raw_value"] == ""]
    # 6. 共享/合并一致性：span=a-b 的块，块内各行应有相同 raw_value、且 a 行 clear、其余 shared
    blocks = {}
    for r in rows:
        if r["span"] != "1":
            a, b = map(int, r["span"].split("-"))
            blocks.setdefault((r["pdf_page"], r["field"], a, b), []).append(r)
    for k, rs in blocks.items():
        p, fld, a, b = k
        if len(rs) != (b - a + 1):
            errors.append(f"合并块 {k} 行数不符: {len(rs)}")
        if len({r["raw_value"] for r in rs}) != 1:
            errors.append(f"合并块 {k} 值不一致")
        for r in rs:
            exp_q = "clear" if int(r["row_no"]) == a else "shared"
            if r["quality"] != exp_q:
                errors.append(f"合并块 {k} 行{r['row_no']} quality={r['quality']} 期望 {exp_q}")
    # 7. coverage.csv 与 raw 一致
    cov_map = {int(c["pdf_page"]): c for c in cov}
    if sorted(cov_map) != [24, 25, 26, 27, 28]:
        errors.append(f"coverage 页覆盖异常: {sorted(cov_map)}")
    for p, rs in by_page.items():
        c = cov_map.get(p)
        if not c:
            errors.append(f"coverage 缺 p{p}")
            continue
        n_rows = len({r["row_no"] for r in rs})
        if int(c["data_rows"]) != n_rows:
            errors.append(f"p{p} data_rows 不符")
        if int(c["recorded_cells"]) != len(rs) or len(rs) != int(c["expected_cells"]):
            errors.append(f"p{p} 记录数/期望数不符: {len(rs)} vs {c['expected_cells']}")
        if int(c["unique_keys"]) != len(rs) or int(c["duplicate_keys"]) != 0:
            errors.append(f"p{p} 唯一性统计不符")
        q = {"clear": 0, "shared": 0, "uncertain": 0, "missing": 0}
        for r in rs:
            q[r["quality"]] += 1
        for k in q:
            if int(c[k]) != q[k]:
                errors.append(f"p{p} {k} 统计不符")
    # 8. 汇总
    total_rows = len(rows)
    total_rowcount = sum(len({r["row_no"] for r in rs}) for rs in by_page.values())
    summary = {
        "pages": len(by_page),
        "data_rows": total_rowcount,
        "records": total_rows,
        "expected_cells": total_rowcount * len(FIELDS),
        "clear": sum(1 for r in rows if r["quality"] == "clear"),
        "shared": sum(1 for r in rows if r["quality"] == "shared"),
        "uncertain": sum(1 for r in rows if r["quality"] == "uncertain"),
        "missing": sum(1 for r in rows if r["quality"] == "missing"),
        "empty_values": len(empty),
    }
    return errors, summary


def main():
    if "--check" in sys.argv:
        errors, summary = check()
    else:
        records, cov_rows, meta = build()
        write_files(records, cov_rows)
        errors, summary = check(records, cov_rows)
    print("summary:", summary)
    if errors:
        print("ERRORS:")
        for e in errors:
            print(" -", e)
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())