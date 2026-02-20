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
from typing import Dict, List, Union, Optional, Tuple, Callable, Any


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
        psi_c_L: float = 0.7,
        psi_c_S: float = 0.5,
        psi_c_W: float = 0.6,
        psi_c_Du: float = 0.9,
        psi_q_L: float = 0.4,
        psi_q_S: float = 0.5,
        psi_q_Du: float = 0.8,
        combine_LS: bool = False,
        gamma_S: float = 1.0,
        gamma_G_bad: float = 1.3,
        gamma_G_good: float = 1.0,
        gamma_Q: float = 1.5,
        gamma_Fl: float = 1.35,
        gamma_Rf: float = 1.0
    ):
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
        return sum(coef * self.loads[code] for code, coef in terms)

    def _add_combination(self, items, combo_id, terms, note):
        items.append({
            "id": combo_id,
            "expr": self._build_expr(terms),
            "val": round(self._calc_value(terms), 2),
            "note": note
        })

    def _get_basic_rules(self):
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
        terms = [('D', 1.0), ('L', 0.5)]
        items = []
        note = self._build_note_with_coefs(terms)
        self._add_combination(items, 1, terms, note)
        item = items[0]
        return {"list": items, "max": item, "min": item}
