# -*- coding: utf-8 -*-
"""
梁抗弯承载力计算控制台版本
包含完整的计算流程和配置
"""
import sys
import os
import pandas as pd
from datetime import datetime

# 添加项目根目录到sys.path，确保能找到concrete模块
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(PROJECT_ROOT)

# 导入核心计算模块
from concrete.core import calculate_single_item
from concrete.core.beam_utils import (
    validate_file_exists,
    read_excel_data,
    prepare_calculation_data,
    save_excel_result_with_style
)

# 配置项（原config.py中的配置）
EXCEL_INPUT_PATH = os.path.join(PROJECT_ROOT, 'input', '梁抗弯承载力数据文件.xlsx')
OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'output')
EXCEL_OUTPUT_NAME = "梁抗弯承载力计算结果.xlsx"
EXCEL_OUTPUT_PATH = os.path.join(OUTPUT_DIR, EXCEL_OUTPUT_NAME)
GAMMA_RE = 0.75  # 抗震承载力调整系数

<<<<<<< HEAD
# Excel列定义（输出文件包含23列：18列输入数据+2列计算钢筋面积+3列计算结果）
OUTPUT_COLS = {
    "sec_num_col": "截面编号",
    "gamma0_col": "结构重要性系数γ0",
    "M_col": "弯矩设计值M",
    "is_seismic_col": "是否地震作用组合",
    "seismic_level_col": "抗震等级",
    "is_frame_col": "是否框架梁端",
    "sec_type_col": "截面类型",
    "b_col": "截面宽度b",
    "h_col": "梁高h",
    "bf_col": "受压翼缘宽度bf",
    "hf_col": "受压翼缘厚度hf",
    "concrete_col": "混凝土强度等级C",
    "fy_grade_col": "受拉钢筋强度设计值",
    "fyc_grade_col": "受压钢筋强度设计值",
    "Ast_col": "受拉钢筋面积As（原始）",
    "Ast_calc_col": "受拉钢筋面积As（计算）",
    "ast_col": "受拉钢筋as",
    "Asc_col": "受压钢筋面积As'（原始）",
    "Asc_calc_col": "受压钢筋面积As'（计算）",
    "asc_col": "受压钢筋as'",
    "rebar_pos_col": "受拉钢筋位置",
    "x_col": "受压区高度x",  # Q列
    "mu_col": "抗弯承载力Mu",  # R列
    "mue_col": "抗震承载力MuE",  # S列
    "rs_col": "抗力效应比R/S"  # T列
}

# 列索引映射（Excel列号从1开始）
COL_MAPPING = {
    "sec_num_col": 1,
    "gamma0_col": 2,
    "M_col": 3,
    "is_seismic_col": 4,
    "seismic_level_col": 5,
    "is_frame_col": 6,
    "sec_type_col": 7,
    "b_col": 8,
    "h_col": 9,
    "bf_col": 10,
    "hf_col": 11,
    "concrete_col": 12,
    "fy_grade_col": 13,
    "fyc_grade_col": 14,
    "Ast_col": 15,
    "Ast_calc_col": 16,
    "ast_col": 17,
    "Asc_col": 18,
    "Asc_calc_col": 19,
    "asc_col": 20,
    "rebar_pos_col": 21,
    "x_col": 22,  # Q列
    "mu_col": 23,  # R列
    "mue_col": 24,  # S列
    "rs_col": 25  # T列
}
=======
def calculate_single_item(item, index, total_count):
    """
    计算单个数据项
    :param item: 计算参数项
    :param index: 索引
    :param total_count: 总数量
    :return: tuple - (x, xb, Mu, M, rs_ratio, report, error_msg)
    """
    sec_num = item["sec_num"]
    # 处理sec_num，避免对非字符串类型调用strip方法
    if pd.isna(sec_num):
        sec_num = ""
    elif not isinstance(sec_num, str):
        sec_num = str(sec_num)
    gamma_0 = item["γ0"]
    M = item["M"]  # 弯矩设计值
    rebar_pos = item.get('rebar_pos', '梁底')
    sec_num_display = f"序号：{index + 1}  编号：{sec_num}  截面类型：{item['sec_type']}  受拉钢筋位置：{rebar_pos}"
    calc_p = item["calc_params"]

    try:
        # 处理截面类型：支持数字和文本两种形式
        sec_type = item["sec_type"]
        is_rect = False
        is_t = False
        
        if sec_type in [1, "1", "矩形"]:
            is_rect = True
        elif sec_type in [2, "2", "T形"]:
            is_t = True
        
        if is_rect:
            rect_calc_p = calc_p[0:2] + calc_p[4:]  # 跳过bf和hf
            result = beam_rect_fc(*rect_calc_p)
            x = result[0]
            xb = result[1]  # 界限受压区高度
            ξ = result[2]  # 相对受压区高度
            ξb = result[3]  # 界限相对受压区高度
            Mu = result[4]
            # 计算抗力效应比R/S：地震作用组合时使用MuE/M，否则使用Mu/M
            is_seismic = item["is_seismic"]
            MuE = Mu / GAMMA_RE
            rs_ratio = (MuE / M if is_seismic == 1 else Mu / M) if M > 0 else 0
            # 创建包含M和rs_ratio的扩展结果
            extended_result = result + (M, rs_ratio)
            # 将is_seismic和rebar_pos参数传递给报告生成函数
            report = report_beam_rect_fc(sec_num_display, rect_calc_p, extended_result, is_seismic, rebar_pos=item.get('rebar_pos', '梁底'))
            return x, xb, ξ, ξb, Mu, M, rs_ratio, report, None

        elif is_t:
            result = beam_t_fc(*calc_p)
            x = result[1]
            xb = result[2]  # 界限受压区高度
            ξ = result[3]  # 相对受压区高度
            ξb = result[4]  # 界限相对受压区高度
            Mu = result[5]
            # 计算抗力效应比R/S：地震作用组合时使用MuE/M，否则使用Mu/M
            is_seismic = item["is_seismic"]
            MuE = Mu / GAMMA_RE
            rs_ratio = (MuE / M if is_seismic == 1 else Mu / M) if M > 0 else 0
            # 创建包含M和rs_ratio的扩展结果
            extended_result = result + (M, rs_ratio)
            # 将is_seismic和rebar_pos参数传递给报告生成函数
            report = report_beam_t_fc(sec_num_display, calc_p, extended_result, is_seismic, rebar_pos=item.get('rebar_pos', '梁底'))
            return x, xb, ξ, ξb, Mu, M, rs_ratio, report, None

        else:
            error_msg = f"第{index + 1}行：截面类型'{sec_type}'不支持"
            report = f"【错误】{error_msg}"
            return 0, 0, 0, 0, 0, 0, 0, report, error_msg

    except Exception as e:
        error_msg = f"第{index + 1}行：{str(e)}"
        report = f"【错误】{error_msg}"
        return 0, 0, 0, 0, 0, 0, 0, report, error_msg
>>>>>>> 4e88e306a9a9c657bcab40f0273ecf88827fdcac


def main():
    """
    主函数
    """
    print("🚀 梁抗弯承载力计算程序启动...")
    start_time = datetime.now()

    # -------------------------- 读取Excel A-P列数据 --------------------------
    print("📖 正在读取Excel文件...")
    validate_file_exists(EXCEL_INPUT_PATH)
    df_input = read_excel_data(EXCEL_INPUT_PATH)

    # -------------------------- 准备计算数据 --------------------------
    param, result_data = prepare_calculation_data(df_input)

    if len(param) == 0:
        print("❌ 未找到有效计算数据，程序终止")
        sys.exit()

    print(f"📊 发现 {len(param)} 组待计算数据")

    # -------------------------- 生成OUT结果文件 --------------------------
    target_dir = OUTPUT_DIR
    os.makedirs(target_dir, exist_ok=True)
    file_name = "梁抗弯承载力计算结果.out"
    file_path = os.path.join(target_dir, file_name)

    local_time = start_time.strftime("%Y-%m-%d %H:%M:%S")

    print("🔄 开始计算...")
    error_count = 0

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(f"{'*' * 52}\n")
        f.write(f"计算时间：{local_time}\n")
        f.write(f"共{len(param)}组截面梁计算数据\n")
        f.write(f"{'*' * 52}\n")

        # 计算每行数据
        for idx, item in enumerate(param):
            # 计算单个数据项
            x, xb, xi, xib, Mu, M, rs_ratio, report, error_msg = calculate_single_item(item, idx, len(param))

            # 记录错误
            if error_msg:
                error_count += 1
                print(f"  ⚠️ {error_msg}")

            # 计算抗震承载力
            MuE = Mu / GAMMA_RE

            # 填充Q-T列结果
            result_data[idx][OUTPUT_COLS["x_col"]] = round(x, 3)
            result_data[idx][OUTPUT_COLS["mu_col"]] = round(Mu, 2)
            result_data[idx][OUTPUT_COLS["mue_col"]] = round(MuE, 2)
            result_data[idx][OUTPUT_COLS["rs_col"]] = round(rs_ratio, 2)

            # 写入out文件
            f.write(report + "\n")

        # 写入总结信息
        f.write(f"\n{'=' * 60}\n")
        f.write(f"计算完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"总计: {len(param)} 组数据，其中 {error_count} 组计算出错\n")
        f.write(f"结果文件: {file_path}\n")

    print(f"✅ 计算完成，生成报告文件: {file_path}")
    if error_count > 0:
        print(f"⚠️  注意: 有 {error_count} 组数据计算出错，请查看报告文件")

    # -------------------------- 生成Excel结果文件 --------------------------
    print("💾 正在保存Excel结果...")
    save_excel_result_with_style(result_data, EXCEL_OUTPUT_PATH, EXCEL_INPUT_PATH)
    print("💾 Excel结果文件保存完毕")
    # -------------------------- 程序结束 --------------------------
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    print(f"\n🎉 程序执行完毕!")
    print(f"⏱️  总耗时: {duration:.1f}秒")
    print(f"📈 数据处理: {len(param)} 行")
    print(f"📁 输出文件:")
    print(f"   📄 Excel结果: {EXCEL_OUTPUT_PATH}")
    print(f"   📄 详细报告: {file_path}")


if __name__ == "__main__":
    main()