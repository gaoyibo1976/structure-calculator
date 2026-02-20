"""
荷载组合计算类
依据 GB 50068-2018《建筑结构可靠性设计统一标准》
      GB 50009-2012《建筑结构荷载规范》
      GB 51249-2017《建筑钢结构防火技术规范》

本模块提供建筑结构荷载组合的统一计算功能，支持：
- 承载能力极限状态：基本组合
- 正常使用极限状态：标准组合、准永久组合
- 偶然组合：抗火组合
"""
from typing import Dict, List, Union, Optional, Tuple


class LoadCombination:
    """
    荷载组合计算器

    支持多种极限状态组合：承载能力（基本组合）、正常使用（标准组合、准永久组合）、
    偶然组合（抗火）。所有组合值系数均可自定义，并可通过 combine_LS 开关控制
    活载与雪载是否同时出现。

    荷载代码说明：
        D: 永久荷载（恒载）
        L: 楼面活荷载
        S: 雪荷载
        Wp: 正风压（风荷载，使结构受压力）
        Wn: 负风压（风荷载，使结构受吸力）
        Du: 屋面积灰荷载
        Mtn: 检修荷载
        Fl: 水浮力荷载
        Rf: 人防荷载

    组合系数说明：
        psi_c: 组合值系数，用于基本组合和标准组合中的伴随荷载
        psi_q: 准永久值系数，用于准永久组合
        gamma_G: 永久荷载分项系数
        gamma_Q: 可变荷载分项系数
    """

    def __init__(
        self,
        D: float, L: float, S: float, Wp: float, Wn: float, Du: float = 0.0, Mtn: float = 0.0, Fl: float = 0.0, Rf: float = 0.0,
        psi_c_L: float = 0.7,          # 活载组合值系数（风/雪主导时）
        psi_c_S: float = 0.5,           # 雪载组合值系数（风主导时）
        psi_c_W: float = 0.6,            # 风载组合值系数（活/雪主导时）
        psi_c_Du: float = 0.9,           # 积灰荷载组合值系数
        psi_q_L: float = 0.4,            # 活载准永久值系数
        psi_q_S: float = 0.5,            # 雪载准永久值系数
        psi_q_Du: float = 0.8,           # 积灰荷载准永久值系数
        combine_LS: bool = False,        # 是否考虑活载与雪载同时组合
        gamma_S: float = 1.0,            # 结构重要性系数
        gamma_G_bad: float = 1.3,        # 恒载不利时分项系数（GB 50068-2018）
        gamma_G_good: float = 1.0,       # 恒载有利时分项系数（GB 50068-2018）
        gamma_Q: float = 1.5,             # 可变荷载分项系数（GB 50068-2018）
        gamma_Fl: float = 1.35,           # 水浮力分项系数
        gamma_Rf: float = 1.0             # 人防荷载分项系数
    ):
        """
        初始化荷载组合计算器

        参数:
            D (float): 永久荷载效应值
            L (float): 楼面活荷载效应值
            S (float): 雪荷载效应值
            Wp (float): 正风压效应值
            Wn (float): 负风压效应值
            Du (float, optional): 屋面积灰荷载效应值，默认为 0.0
            Mtn (float, optional): 检修荷载效应值，默认为 0.0
            Fl (float, optional): 水浮力荷载效应值，默认为 0.0
            Rf (float, optional): 人防荷载效应值，默认为 0.0
            psi_c_L (float, optional): 活载组合值系数，默认为 0.7（GB 50009-2012）
            psi_c_S (float, optional): 雪载组合值系数，默认为 0.5（GB 50009-2012）
            psi_c_W (float, optional): 风载组合值系数，默认为 0.6（GB 50009-2012）
            psi_c_Du (float, optional): 积灰荷载组合值系数，默认为 0.9（GB 50009-2012）
            psi_q_L (float, optional): 活载准永久值系数，默认为 0.4（GB 50009-2012）
            psi_q_S (float, optional): 雪载准永久值系数，默认为 0.5（GB 50009-2012）
            psi_q_Du (float, optional): 积灰荷载准永久值系数，默认为 0.8（GB 50009-2012）
            combine_LS (bool, optional): 是否同时考虑活载与雪载组合，默认为 False
            gamma_S (float, optional): 结构重要性系数，默认为 1.0
            gamma_G_bad (float, optional): 恒载不利时分项系数，默认为 1.3（GB 50068-2018）
            gamma_G_good (float, optional): 恒载有利时分项系数，默认为 1.0（GB 50068-2018）
            gamma_Q (float, optional): 可变荷载分项系数，默认为 1.5（GB 50068-2018）
            gamma_Fl (float, optional): 水浮力分项系数，默认为 1.35
            gamma_Rf (float, optional): 人防荷载分项系数，默认为 1.0
        """
        self.loads = {
            'D': D, 'L': L, 'S': S, 'Wp': Wp, 'Wn': Wn, 'Du': Du, 'Mtn': Mtn, 'Fl': Fl, 'Rf': Rf
        }
        self.psi_c = {'L': psi_c_L, 'S': psi_c_S, 'W': psi_c_W, 'Du': psi_c_Du}
        self.psi_q = {'L': psi_q_L, 'S': psi_q_S, 'Du': psi_q_Du}
        self.combine_LS = combine_LS
        self.gamma_S = gamma_S
        self.gamma_G_bad = gamma_G_bad
        self.gamma_G_good = gamma_G_good
        self.gamma_Q = gamma_Q
        self.gamma_Fl = gamma_Fl
        self.gamma_Rf = gamma_Rf
        self._basic_rules = None
        self._standard_rules = None

    def _build_note_with_coefs(self, terms):
        """
        根据荷载项列表生成带系数的说明文字

        参数:
            terms: 荷载项列表，每个元素为 (荷载代码, 系数) 的元组

        返回:
            str: 统一格式的说明文字，例如"1.3恒+1.5活+0.9风(+)"
        """
        load_names = {
            'D': '恒', 'L': '活', 'S': '雪', 'Wp': '风(+)', 'Wn': '风(-)',
            'Du': '积灰', 'Mtn': '检修', 'Fl': '水浮', 'Rf': '人防'
        }
        parts = []
        for code, coef in terms:
            name = load_names.get(code, code)
            if coef == 1.0:
                coef_str = "1.0"
            elif coef == int(coef):
                coef_str = f"{int(coef)}"
            else:
                coef_str = f"{coef:.2f}".rstrip('0').rstrip('.') if '.' in f"{coef:.2f}" else f"{coef:.2f}"
            parts.append(f"{coef_str}{name}")
        return "+".join(parts)

    def _build_expr(self, terms):
        """
        根据系数项列表生成可读的荷载组合表达式字符串

        参数:
            terms: 荷载项列表，每个元素为 (荷载代码, 系数) 的元组
                例如: [('D', 1.3), ('L', 1.5), ('Wp', 0.9)]

        返回:
            str: 荷载组合表达式字符串
                例如: "1.3D + 1.5L + 0.9W(+)"
        """
        expr_parts = []
        for code, coef in terms:
            display_code = code
            if code == 'Wp':
                display_code = 'W(+)'
            elif code == 'Wn':
                display_code = 'W(-)'
            s = f"{coef:.2f}".rstrip('0')
            if s.endswith('.'):
                s += '0'
            expr_parts.append(f"{s}{display_code}")
        return ' + '.join(expr_parts)

    def _calc_value(self, terms):
        """
        根据系数项列表计算荷载组合的总效应值

        参数:
            terms: 荷载项列表，每个元素为 (荷载代码, 系数) 的元组

        返回:
            float: 荷载组合总效应值
                计算方法：sum(系数 × 荷载效应值)
        """
        return sum(coef * self.loads[code] for code, coef in terms)

    def _add_combination(self, items, combo_id, terms, note):
        """
        将一个荷载组合项添加到结果列表中

        参数:
            items: 要添加到的组合结果列表
            combo_id: 组合编号（可以是整数或字符串）
            terms: 荷载项列表
            note: 组合说明文字
        """
        items.append({
            "id": combo_id,
            "expr": self._build_expr(terms),
            "val": round(self._calc_value(terms), 2),
            "note": note
        })

    def _get_basic_rules(self):
        """
        生成基本组合的规则列表（用于承载能力极限状态）

        每个规则为一个元组：(主导荷载, 伴随荷载列表)
        注意：伴随荷载中的代码为荷载键名，组合值系数将在计算时自动乘以 psi_c

        基本组合的一般形式：
            S = γ_G × S_G + γ_Q1 × S_Q1 + Σ(γ_Qi × ψ_ci × S_Qi)
        其中：
            - γ_G: 永久荷载分项系数
            - γ_Q1: 第一可变荷载分项系数（主导荷载）
            - ψ_ci: 第 i 个可变荷载的组合值系数

        返回:
            基本组合规则列表
        """
        if self._basic_rules is not None:
            return self._basic_rules
        rules = [
            ('L', []), ('L', ['Wp']), ('L', ['Wn']), ('L', ['Du']),
            ('S', []), ('S', ['Wp']), ('S', ['Wn']), ('S', ['Du']),
            ('Wp', []), ('Wp', ['L']), ('Wp', ['S']), ('Wp', ['Du']),
            ('Wn', []), ('Wn', ['L']), ('Wn', ['S']), ('Wn', ['Du']),
            ('Du', []), ('Du', ['L']), ('Du', ['S']), ('Du', ['Wp']), ('Du', ['Wn']),
            ('Mtn', []), ('Fl', []), ('Fl', ['L']), ('Rf', []), ('Rf', ['Fl']),
        ]
        if self.combine_LS:
            rules.extend([('L', ['S']), ('S', ['L']), ('Wp', ['L', 'S']), ('Wn', ['L', 'S'])])
        self._basic_rules = rules
        return rules

    def _get_standard_rules(self):
        """
        生成标准组合的规则列表（用于正常使用极限状态）

        标准组合的一般形式：
            S = S_Gk + S_Q1k + Σ(ψ_ci × S_Qik)
        其中：
            - S_Gk: 永久荷载标准值
            - S_Q1k: 第一可变荷载标准值
            - ψ_ci: 第 i 个可变荷载的组合值系数

        返回:
            标准组合规则列表，格式同基本组合
        """
        if self._standard_rules is not None:
            return self._standard_rules
        rules = [
            ('L', []), ('L', ['Wp']), ('L', ['Wn']), ('L', ['Du']),
            ('S', []), ('S', ['Wp']), ('S', ['Wn']), ('S', ['Du']),
            ('Wp', []), ('Wp', ['L']), ('Wp', ['S']), ('Wp', ['Du']),
            ('Wn', []), ('Wn', ['L']), ('Wn', ['S']), ('Wn', ['Du']),
            ('Du', []), ('Du', ['L']), ('Du', ['S']), ('Du', ['Wp']), ('Du', ['Wn']),
            ('Mtn', []), ('Fl', []), ('Fl', ['L']),
        ]
        if self.combine_LS:
            rules.extend([('L', ['S']), ('S', ['L']), ('Wp', ['L', 'S']), ('Wn', ['L', 'S'])])
        self._standard_rules = rules
        return rules

    def basic_2012(self):
        """
        计算承载能力极限状态的基本组合（按 GB 50068-2012）

        分项系数：
            - 永久荷载控制（不利）：γ_G = 1.35
            - 可变荷载控制（不利）：γ_G = 1.2
            - 永久荷载有利：γ_G = 1.0
            - 可变荷载：γ_Q = 1.4

        公式：
            当永久荷载起控制作用时（不利）：
                S = 1.35×S_G + 1.4×Σ(ψ_ci×S_Qi)
            当可变荷载起控制作用时（不利）：
                S = 1.2×S_G + 1.4×S_Q1 + 1.4×Σ(ψ_ci×S_Qi)
            当永久荷载有利时：
                S = 1.0×S_G + 1.4×S_Q1 + 1.4×Σ(ψ_ci×S_Qi)

        返回:
            包含以下键的字典
                - 'list': 所有组合项的完整列表
                - 'max': 效应值最大的组合项
                - 'min': 效应值最小的组合项
        """
        items = []
        combo_id = 1
        rules = self._get_basic_rules()
        psi_c = self.psi_c
        gamma_G_2012_135 = 1.35
        gamma_G_2012_12 = 1.2
        gamma_G_good_2012 = 1.0
        gamma_Q_2012 = 1.4

        for lead, accompanies in rules:
            if self.loads[lead] == 0:
                continue
            terms = [('D', gamma_G_2012_135)]
            terms.append((lead, gamma_Q_2012 * psi_c.get(lead.replace('Wp','W').replace('Wn','W'), 1.0)))
            for acc in accompanies:
                if self.loads[acc] == 0:
                    continue
                if acc.startswith('W'):
                    psi = psi_c['W']
                else:
                    psi = psi_c.get(acc, 1.0)
                terms.append((acc, gamma_Q_2012 * psi))
            note = self._build_note_with_coefs(terms)
            self._add_combination(items, combo_id, terms, note)
            combo_id += 1

        for lead, accompanies in rules:
            if self.loads[lead] == 0:
                continue
            skip = False
            for acc in accompanies:
                if self.loads[acc] == 0:
                    skip = True
                    break
            if skip:
                continue
            terms = [('D', gamma_G_2012_12)]
            if lead == 'Fl':
                terms.append((lead, self.gamma_Fl))
            elif lead == 'Rf':
                terms.append((lead, self.gamma_Rf))
            else:
                terms.append((lead, gamma_Q_2012))
            for acc in accompanies:
                if acc.startswith('W'):
                    psi = psi_c['W']
                else:
                    psi = psi_c.get(acc, 1.0)
                terms.append((acc, gamma_Q_2012 * psi))
            note = self._build_note_with_coefs(terms)
            self._add_combination(items, combo_id, terms, note)
            combo_id += 1

        for lead, accompanies in rules:
            if self.loads[lead] == 0:
                continue
            skip = False
            for acc in accompanies:
                if self.loads[acc] == 0:
                    skip = True
                    break
            if skip:
                continue
            terms = [('D', gamma_G_good_2012)]
            if lead == 'Fl':
                terms.append((lead, self.gamma_Fl))
            elif lead == 'Rf':
                terms.append((lead, self.gamma_Rf))
            else:
                terms.append((lead, gamma_Q_2012))
            for acc in accompanies:
                if acc.startswith('W'):
                    psi = psi_c['W']
                else:
                    psi = psi_c.get(acc, 1.0)
                terms.append((acc, gamma_Q_2012 * psi))
            note = self._build_note_with_coefs(terms)
            self._add_combination(items, combo_id, terms, note)
            combo_id += 1

        if not items:
            return {"list": [], "max": None, "min": None}
        for item in items:
            item["val"] = round(item["val"] * self.gamma_S, 2)
        return {"list": items, "max": max(items, key=lambda x: x["val"]), "min": min(items, key=lambda x: x["val"])}

    def basic_2018(self):
        """
        计算承载能力极限状态的基本组合（按 GB 50068-2018）

        分项系数：
            - 永久荷载不利：γ_G = 1.3
            - 永久荷载有利：γ_G = 1.0
            - 可变荷载：γ_Q = 1.5

        公式：
            当永久荷载起控制作用时（不利）：
                S = 1.3×S_G + 1.5×S_Q1 + 1.5×Σ(ψ_ci×S_Qi)
            当永久荷载有利时：
                S = 1.0×S_G + 1.5×S_Q1 + 1.5×Σ(ψ_ci×S_Qi)

        返回:
            包含以下键的字典
                - 'list': 所有组合项的完整列表
                - 'max': 效应值最大的组合项
                - 'min': 效应值最小的组合项
        """
        items = []
        combo_id = 1
        rules = self._get_basic_rules()
        psi_c = self.psi_c

        for gamma_G, prefix in [(self.gamma_G_bad, "恒载不利"), (self.gamma_G_good, "恒载有利")]:
            for lead, accompanies in rules:
                if self.loads[lead] == 0:
                    continue
                skip = False
                for acc in accompanies:
                    if self.loads[acc] == 0:
                        skip = True
                        break
                if skip:
                    continue
                terms = [('D', gamma_G)]
                if lead == 'Fl':
                    terms.append((lead, self.gamma_Fl))
                elif lead == 'Rf':
                    terms.append((lead, self.gamma_Rf))
                else:
                    terms.append((lead, self.gamma_Q))
                for acc in accompanies:
                    if acc.startswith('W'):
                        psi = psi_c['W']
                    else:
                        psi = psi_c.get(acc, 1.0)
                    terms.append((acc, self.gamma_Q * psi))
                note = self._build_note_with_coefs(terms)
                self._add_combination(items, combo_id, terms, note)
                combo_id += 1

        if not items:
            return {"list": [], "max": None, "min": None}
        for item in items:
            item["val"] = round(item["val"] * self.gamma_S, 2)
        return {"list": items, "max": max(items, key=lambda x: x["val"]), "min": min(items, key=lambda x: x["val"])}

    def standard(self):
        """
        计算正常使用极限状态的标准组合（按 GB 50068-2018）

        标准组合用于验算结构的变形、裂缝等正常使用性能。
        所有荷载分项系数均为 1.0。

        公式：
            S = S_Gk + S_Q1k + Σ(ψ_ci × S_Qik)

        返回:
            同 basic
        """
        items = []
        combo_id = 1
        rules = self._get_standard_rules()
        psi_c = self.psi_c

        for lead, accompanies in rules:
            if self.loads[lead] == 0:
                continue
            skip = False
            for acc in accompanies:
                if self.loads[acc] == 0:
                    skip = True
                    break
            if skip:
                continue
            terms = [('D', 1.0)]
            terms.append((lead, 1.0))
            for acc in accompanies:
                if acc.startswith('W'):
                    psi = psi_c['W']
                else:
                    psi = psi_c.get(acc, 1.0)
                terms.append((acc, psi))
            note = self._build_note_with_coefs(terms)
            self._add_combination(items, combo_id, terms, note)
            combo_id += 1

        if not items:
            return {"list": [], "max": None, "min": None}
        return {"list": items, "max": max(items, key=lambda x: x["val"]), "min": min(items, key=lambda x: x["val"])}

    def quasi_permanent(self):
        """
        计算正常使用极限状态的准永久组合（按 GB 50068-2018）

        准永久组合用于长期效应组合，考虑荷载的长期作用。

        公式：
            S = S_Gk + Σ(ψ_qi × S_Qik)
        其中：
            - ψ_qi: 第 i 个可变荷载的准永久值系数

        返回:
            包含 'list' 键的字典
        """
        items = []
        combo_id = 1
        rules = [
            (['L'], "恒+活(准永久)"),
            (['S'], "恒+雪(准永久)"),
            (['Du'], "恒+积灰(准永久)"),
            (['L', 'S'], "恒+活+雪(准永久)"),
            (['L', 'Du'], "恒+活+积灰(准永久)"),
            (['S', 'Du'], "恒+雪+积灰(准永久)"),
            (['L', 'S', 'Du'], "恒+活+雪+积灰(准永久)"),
        ]

        for variable_loads, note in rules:
            skip = False
            for load in variable_loads:
                if self.loads[load] == 0:
                    skip = True
                    break
            if skip:
                continue
            terms = [('D', 1.0)]
            for load in variable_loads:
                terms.append((load, self.psi_q[load]))
            note = self._build_note_with_coefs(terms)
            self._add_combination(items, f"Q{combo_id}", terms, note)
            combo_id += 1
        return {"list": items}

    def fire_combination(self):
        """
        计算抗火组合（偶然组合，按 GB 51249-2017）

        依据 GB 51249-2017《建筑钢结构防火技术规范》式 4.1.3-1：
            S = 1.0×S_G + 0.5×S_L

        其中：
            - S_G: 永久荷载效应
            - S_L: 楼面活荷载效应

        返回:
            同 basic_2018
        """
        terms = [('D', 1.0), ('L', 0.5)]
        items = []
        note = self._build_note_with_coefs(terms)
        self._add_combination(items, 1, terms, note)
        item = items[0]
        return {"list": items, "max": item, "min": item}
