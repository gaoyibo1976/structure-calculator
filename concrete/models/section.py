# -*- coding: utf-8 -*-
"""
截面数据模型
封装截面参数和计算结果
"""

import pandas as pd
from typing import Optional, Tuple, Dict, Any

# 抗震承载力调整系数
GAMMA_RE = 0.75


class Section:
    """
    截面数据模型类
    
    封装截面所有参数和计算结果，提供统一的数据管理和计算接口。
    """
    
    def __init__(self):
        """
        初始化截面对象
        """
        # ===== 截面参数 =====
        self.sec_num: str = ""  # 截面编号
        self.sec_type: int = 1  # 截面类型：1=矩形，2=T形
        self.gamma0: float = 1.0  # 结构重要性系数
        self.M: float = 0.0  # 弯矩设计值 (kN·m)
        self.is_seismic: int = 0  # 是否地震作用组合：0=否，1=是
        self.seismic_level: int = 5  # 抗震等级：1-5
        self.is_support: int = 0  # 是否支座截面：0=否，1=是
        self.rebar_pos: str = "梁底"  # 受拉钢筋位置："梁底"或"梁顶"
        
        # 几何参数
        self.b: float = 300.0  # 截面宽度 (mm)
        self.h: float = 600.0  # 梁高 (mm)
        self.bf: float = 0.0  # 受压翼缘宽度 (mm)
        self.hf: float = 0.0  # 受压翼缘厚度 (mm)
        
        # 材料参数
        self.fcuk: float = 30.0  # 混凝土强度等级
        self.fy: Any = 360.0  # 受拉钢筋强度设计值 (可以是字符串或数值)
        self.fyc: Any = 360.0  # 受压钢筋强度设计值 (可以是字符串或数值)
        
        # 钢筋参数
        self.ast: float = 1500.0  # 受拉钢筋面积 (mm²)
        self.as_t: float = 42.5  # 受拉钢筋as (mm)
        self.ast_original: str = ""  # 受拉钢筋面积原始输入（平法标注）
        self.asc: float = 0.0  # 受压钢筋面积 (mm²)
        self.as_c: float = 42.5  # 受压钢筋as' (mm)
        self.asc_original: str = ""  # 受压钢筋面积原始输入（平法标注）
        
        # 保护层和箍筋
        self.c: float = 20.0  # 保护层厚度 (mm)
        self.dv: float = 10.0  # 箍筋直径 (mm)
        
        # ===== 计算结果 =====
        self.x: float = 0.0  # 受压区高度 (mm)
        self.xb: float = 0.0  # 界限受压区高度 (mm)
        self.xi: float = 0.0  # 相对受压区高度
        self.xib: float = 0.0  # 界限相对受压区高度
        self.Mu: float = 0.0  # 抗弯承载力 (kN·m)
        self.rs_ratio: float = 0.0  # 抗力效应比 R/S
        self.report: str = ""  # 计算报告
        self.error_msg: Optional[str] = None  # 错误信息
        self.is_calculated: bool = False  # 是否已计算
    
    def get_sec_type_text(self) -> str:
        """获取截面类型文本"""
        return "矩形" if self.sec_type == 1 else "T形"
    
    def get_rebar_pos_display(self) -> str:
        """获取钢筋位置显示文本"""
        return "(T)" if self.rebar_pos == "梁顶" else "(B)"
    
    def get_mu_label(self) -> str:
        """获取抗弯承载力标签"""
        return "MuE" if self.is_seismic == 1 else "Mu"
    
    def get_mu_value(self) -> float:
        """获取抗弯承载力值（考虑地震作用）"""
        return self.Mu / GAMMA_RE if self.is_seismic == 1 else self.Mu
    
    def calculate(self, calc_func) -> bool:
        """
        执行截面计算
        
        :param calc_func: 计算函数，签名为 func(item, index, total_count)
        :return: 计算是否成功
        """
        try:
            # 构造计算参数
            # 处理受压钢筋强度等级的"自动"状态
            fyc_calc = self.fy if self.fyc == "自动" else self.fyc
            
            item = {
                "sec_num": self.sec_num,
                "sec_type": self.get_sec_type_text(),
                "γ0": self.gamma0,
                "M": self.M,
                "is_seismic": self.is_seismic,
                "rebar_pos": self.rebar_pos,
                "is_support": self.is_support,
                "seismic_level": self.seismic_level,
                "calc_params": [
                    self.b, self.h, self.bf, self.hf,
                    self.fcuk, self.fy, fyc_calc,
                    self.ast, self.as_t,
                    self.asc, self.as_c, self.gamma0
                ]
            }
            
            # 调用计算函数
            x, xb, xi, xib, Mu, M, rs_ratio, report, error_msg = calc_func(item, self.index, 1)
            
            # 保存计算结果
            self.x = x
            self.xb = xb
            self.xi = xi
            self.xib = xib
            self.Mu = Mu
            self.M = M
            self.rs_ratio = rs_ratio
            self.report = report
            self.error_msg = error_msg
            self.is_calculated = True
            
            return error_msg is None
            
        except Exception as e:
            self.error_msg = str(e)
            self.is_calculated = True
            return False
    
    def get_list_text(self) -> str:
        """
        获取列表显示文本
        
        :return: 格式化的列表文本，如 "L-1(B) Mu=100.0 | R/S=1.2"
        """
        mu_value = self.get_mu_value()
        mu_label = self.get_mu_label()
        rebar_pos_display = self.get_rebar_pos_display()
        
        return f"{self.sec_num}{rebar_pos_display} {mu_label}={mu_value:.1f} | R/S={self.rs_ratio:.2f}"
    
    def get_status_text(self) -> str:
        """
        获取状态栏显示文本
        
        :return: 格式化的状态文本，包含超限警告
        """
        mu_value = self.get_mu_value()
        mu_label = self.get_mu_label()
        
        if self.xi > self.xib:
            return (f"【警告】受压区高度超限！ξ={self.xi:.4f} > ξb={self.xib:.4f} | "
                    f"编号: {self.sec_num} | x={self.x:.2f}mm | {mu_label}={mu_value:.2f}kN·m | R/S={self.rs_ratio:.4f}")
        else:
            return f"编号: {self.sec_num} | x={self.x:.2f}mm | {mu_label}={mu_value:.2f}kN·m | R/S={self.rs_ratio:.4f}"
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典格式
        
        :return: 包含所有参数和结果的字典
        """
        return {
            # 截面参数
            "截面编号": self.sec_num,
            "结构重要性系数γ0": self.gamma0,
            "弯矩设计值M": self.M,
            "是否地震作用组合": self.is_seismic,
            "截面位置": self.seismic_level,
            "是否支座截面": self.is_support,
            "截面类型": self.sec_type,
            "截面宽度b": self.b,
            "梁高h": self.h,
            "受压翼缘宽度bf": self.bf,
            "受压翼缘厚度hf": self.hf,
            "混凝土强度等级C": self.fcuk,
            "受拉钢筋设计值fy": str(self.fy),
            "受压钢筋设计值fyc": str(self.fyc),
            "受拉钢筋面积As": self.ast,
            "受拉钢筋as": self.as_t,
            "受拉钢筋位置": self.rebar_pos,
            "受拉钢筋面积As_原始": self.ast_original,
            "受压钢筋面积As": self.asc,
            "受压钢筋as": self.as_c,
            "受压钢筋面积As_原始": self.asc_original,
            "保护层厚度c": self.c,
            "箍筋直径dv": self.dv,
            # 计算结果
            "受压区高度x": self.x,
            "抗弯承载力Mu": self.Mu,
            "抗震承载力MuE": self.Mu / GAMMA_RE if self.is_seismic == 1 else self.Mu,
            "抗力效应比R/S": self.rs_ratio
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Section':
        """
        从字典创建截面对象
        
        :param data: 包含截面参数的字典
        :return: Section对象
        """
        section = cls()
        
        # 截面参数
        section.sec_num = str(data.get("截面编号", data.get("sec_num", "")))
        section.sec_type = int(data.get("截面类型", data.get("sec_type", 1)))
        section.gamma0 = float(data.get("结构重要性系数γ0", data.get("γ0", 1.0)))
        section.M = float(data.get("弯矩设计值M", data.get("M", 0.0)))
        section.is_seismic = int(data.get("是否地震作用组合", data.get("is_seismic", 0)))
        section.seismic_level = int(data.get("截面位置", data.get("seismic_level", 5)))
        section.is_support = int(data.get("是否支座截面", data.get("is_support", 0)))
        section.rebar_pos = str(data.get("受拉钢筋位置", data.get("rebar_pos", "梁底")))
        
        # 几何参数
        section.b = float(data.get("截面宽度b", data.get("b", 300.0)))
        section.h = float(data.get("梁高h", data.get("h", 600.0)))
        section.bf = float(data.get("受压翼缘宽度bf", data.get("bf", 0.0)))
        section.hf = float(data.get("受压翼缘厚度hf", data.get("hf", 0.0)))
        
        # 材料参数
        section.fcuk = float(data.get("混凝土强度等级C", data.get("fcuk", 30.0)))
        section.fy = data.get("受拉钢筋设计值fy", data.get("fy", 360.0))
        # 处理受压钢筋设计值fyc，当为NaN时使用"自动"
        fyc_value = data.get("受压钢筋设计值fyc", data.get("fyc", "自动"))
        if pd.isna(fyc_value):
            fyc_value = "自动"
        section.fyc = fyc_value
        
        # 钢筋参数
        section.ast = float(data.get("受拉钢筋面积As", data.get("ast", 1500.0)))
        section.as_t = float(data.get("受拉钢筋as", data.get("as_t", 42.5)))
        section.ast_original = str(data.get("受拉钢筋面积As_原始", ""))
        section.asc = float(data.get("受压钢筋面积As", data.get("asc", 0.0)))
        section.as_c = float(data.get("受压钢筋as", data.get("as_c", 42.5)))
        section.asc_original = str(data.get("受压钢筋面积As_原始", ""))
        
        # 保护层和箍筋
        section.c = float(data.get("保护层厚度c", data.get("c", 20.0)))
        section.dv = float(data.get("箍筋直径dv", data.get("dv", 10.0)))
        
        # 计算结果（如果存在）
        if "受压区高度x" in data:
            section.x = float(data["受压区高度x"])
        if "抗弯承载力Mu" in data:
            section.Mu = float(data["抗弯承载力Mu"])
        if "抗力效应比R/S" in data:
            section.rs_ratio = float(data["抗力效应比R/S"])
        
        return section
    
    def update_from_gui(self, gui_data: Dict[str, Any]) -> None:
        """
        从GUI数据更新截面参数
        
        :param gui_data: 从GUI获取的参数字典
        """
        # 截面参数
        self.sec_num = gui_data.get("sec_num", self.sec_num)
        self.sec_type = gui_data.get("sec_type", self.sec_type)
        self.gamma0 = gui_data.get("gamma0", self.gamma0)
        self.M = gui_data.get("M", self.M)
        self.is_seismic = gui_data.get("is_seismic", self.is_seismic)
        self.seismic_level = gui_data.get("seismic_level", self.seismic_level)
        self.is_support = gui_data.get("is_support", self.is_support)
        self.rebar_pos = gui_data.get("rebar_pos", self.rebar_pos)
        
        # 几何参数
        self.b = gui_data.get("b", self.b)
        self.h = gui_data.get("h", self.h)
        self.bf = gui_data.get("bf", self.bf)
        self.hf = gui_data.get("hf", self.hf)
        
        # 材料参数
        self.fcuk = gui_data.get("fcuk", self.fcuk)
        self.fy = gui_data.get("fy", self.fy)
        self.fyc = gui_data.get("fyc", self.fyc)
        
        # 钢筋参数
        self.ast = gui_data.get("ast", self.ast)
        self.as_t = gui_data.get("as_t", self.as_t)
        self.ast_original = gui_data.get("ast_original", self.ast_original)
        self.asc = gui_data.get("asc", self.asc)
        self.as_c = gui_data.get("as_c", self.as_c)
        self.asc_original = gui_data.get("asc_original", self.asc_original)
        
        # 保护层和箍筋
        self.c = gui_data.get("c", self.c)
        self.dv = gui_data.get("dv", self.dv)
        
        # 重置计算状态
        self.is_calculated = False
    
    def to_gui_data(self) -> Dict[str, Any]:
        """
        转换为GUI数据格式
        
        :return: 适合GUI使用的参数字典
        """
        return {
            "sec_num": self.sec_num,
            "sec_type": self.sec_type,
            "gamma0": self.gamma0,
            "M": self.M,
            "is_seismic": self.is_seismic,
            "seismic_level": self.seismic_level,
            "is_support": self.is_support,
            "rebar_pos": self.rebar_pos,
            "b": self.b,
            "h": self.h,
            "bf": self.bf,
            "hf": self.hf,
            "fcuk": self.fcuk,
            "fy": self.fy,
            "fyc": self.fyc,
            "ast": self.ast,
            "as_t": self.as_t,
            "ast_original": self.ast_original,
            "asc": self.asc,
            "as_c": self.as_c,
            "asc_original": self.asc_original,
            "c": self.c,
            "dv": self.dv
        }
