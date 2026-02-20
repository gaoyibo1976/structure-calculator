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
        # 将所有荷载存入字典，便于扩展管理
        self.loads = {
            'D': D, 'L': L, 'S': S, 'Wp': Wp, 'Wn': Wn, 'Du': Du, 'Mtn': Mtn, 'Fl': Fl, 'Rf': Rf
        }
        # 组合值系数（psi_c）存入字典，用于基本组合和标准组合中的伴随荷载
        self.psi_c = {'L': psi_c_L, 'S': psi_c_S, 'W': psi_c_W, 'Du': psi_c_Du}
        # 准永久值系数（psi_q）存入字典，用于准永久组合
        self.psi_q = {'L': psi_q_L, 'S': psi_q_S, 'Du': psi_q_Du}
        # 其他配置参数
        self.combine_LS = combine_LS
        self.gamma_S = gamma_S
        self.gamma_G_bad = gamma_G_bad
        self.gamma_G_good = gamma_G_good
        self.gamma_Q = gamma_Q
        self.gamma_Fl = gamma_Fl
        self.gamma_Rf = gamma_Rf
        # 内部缓存，避免重复构建组合规则（提高性能）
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
        # 荷载代码映射到显示名称
        load_names = {
            'D': '恒', 'L': '活', 'S': '雪', 'Wp': '风（+）', 'Wn': '风（-）',
            'Du': '积灰', 'Mtn': '检修', 'Fl': '水', 'Rf': '人防'
        }
        parts = []
        # 遍历所有荷载项，生成带系数的说明文字
        for code, coef in terms:
            name = load_names.get(code, code)
            # 格式化系数：整数显示为整数，小数保留2位并去掉尾部的.0
            if coef == 1.0:
                coef_str = "1.0"
            elif coef == int(coef):
                coef_str = f"{int(coef)}"
            else:
                coef_str = f"{coef:.2f}".rstrip('0').rstrip('.') if '.' in f"{coef:.2f}" else f"{coef:.2f}"
            parts.append(f"{coef_str}{name}")
        # 用加号连接所有荷载项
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
            # 处理风荷载的显示格式，Wp->W（+）, Wn->W（-）
            display_code = code
            if code == 'Wp':
                display_code = 'W（+）'
            elif code == 'Wn':
                display_code = 'W（-）'
            # 格式化系数：保留2位小数并去掉尾部的0
            s = f"{coef:.2f}".rstrip('0')
            # 如果只剩小数点，补0使其保持一位小数（如1.0）
            if s.endswith('.'):
                s += '0'
            expr_parts.append(f"{s}{display_code}")
        # 用 " + " 连接所有表达式部分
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
        # 累加每个荷载的效应：系数 × 荷载值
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
        # 构建组合结果字典
        items.append({
            "id": combo_id,                    # 组合编号
            "expr": self._build_expr(terms),   # 组合表达式
            "val": round(self._calc_value(terms), 2),  # 组合值（保留2位小数）
            "note": note                       # 说明文字
        })

    # ----------------------------------------------------------------------
    # 规则定义（组合元数据）
    # ----------------------------------------------------------------------

    def _get_basic_rules(self):
        """
        生成基本组合的规则列表（每个规则为 (主导荷载, 伴随荷载列表, 基础备注)）
        注意：伴随荷载中的代码为荷载键名，组合值系数将自动乘以 psi_c
        """
        # 如果缓存已存在，直接返回缓存（避免重复计算）
        if self._basic_rules is not None:
            return self._basic_rules

        # 定义基本组合规则，格式为 (主导荷载, 伴随荷载列表, 完整备注)
        rules = [
            # 活载主导的组合
            ('L', [], '恒+活'),
            ('L', ['Wp'], '恒+活+风（+）'),
            ('L', ['Wn'], '恒+活+风（-）'),
            ('L', ['Du'], '恒+活+积灰'),
            
            # 雪载主导的组合
            ('S', [], '恒+雪'),
            ('S', ['Wp'], '恒+雪+风（+）'),
            ('S', ['Wn'], '恒+雪+风（-）'),
            ('S', ['Du'], '恒+雪+积灰'),
            
            # 风荷载主导（Wp，正风压）的组合
            ('Wp', [], '恒+风（+）'),
            ('Wp', ['L'], '恒+风（+）+活'),
            ('Wp', ['S'], '恒+风（+）+雪'),
            ('Wp', ['Du'], '恒+风（+）+积灰'),
            
            # 风荷载主导（Wn，负风压）的组合
            ('Wn', [], '恒+风（-）'),
            ('Wn', ['L'], '恒+风（-）+活'),
            ('Wn', ['S'], '恒+风（-）+雪'),
            ('Wn', ['Du'], '恒+风（-）+积灰'),
            
            # 积灰荷载主导的组合
            ('Du', [], '恒+积灰'),
            ('Du', ['L'], '恒+积灰+活'),
            ('Du', ['S'], '恒+积灰+雪'),
            ('Du', ['Wp'], '恒+积灰+风（+）'),
            ('Du', ['Wn'], '恒+积灰+风（-）'),
            
            # 检修荷载单独的组合
            ('Mtn', [], '恒+检修'),
            
            # 水浮力荷载的组合
            ('Fl', [], '恒+水'),
            ('Fl', ['L'], '恒+水+活'),
            
            # 人防荷载的组合（只与恒、水浮力组合）
            ('Rf', [], '恒+人防'),
            ('Rf', ['Fl'], '恒+人防+水'),
        ]

        # 如果允许活载与雪载同时出现，增加相关规则
        if self.combine_LS:
            # 在活载主导基础上增加伴随雪
            rules.extend([
                ('L', ['S'], '恒+活+雪'),
                ('S', ['L'], '恒+雪+活'),
                ('Wp', ['L', 'S'], '恒+风（+）+活+雪'),
                ('Wn', ['L', 'S'], '恒+风（-）+活+雪'),
            ])

        # 缓存规则，下次调用直接返回
        self._basic_rules = rules
        return rules

    def _get_standard_rules(self):
        """生成标准组合的规则列表（格式同基本组合）"""
        # 如果缓存已存在，直接返回缓存
        if self._standard_rules is not None:
            return self._standard_rules

        # 定义标准组合规则
        rules = [
            # 活载主导
            ('L', [], '恒+活'),
            ('L', ['Wp'], '恒+活+风（+）'),
            ('L', ['Wn'], '恒+活+风（-）'),
            ('L', ['Du'], '恒+活+积灰'),
            
            # 雪载主导
            ('S', [], '恒+雪'),
            ('S', ['Wp'], '恒+雪+风（+）'),
            ('S', ['Wn'], '恒+雪+风（-）'),
            ('S', ['Du'], '恒+雪+积灰'),
            
            # 风荷载主导（Wp）
            ('Wp', [], '恒+风（+）'),
            ('Wp', ['L'], '恒+风（+）+活'),
            ('Wp', ['S'], '恒+风（+）+雪'),
            ('Wp', ['Du'], '恒+风（+）+积灰'),
            
            # 风荷载主导（Wn）
            ('Wn', [], '恒+风（-）'),
            ('Wn', ['L'], '恒+风（-）+活'),
            ('Wn', ['S'], '恒+风（-）+雪'),
            ('Wn', ['Du'], '恒+风（-）+积灰'),
            
            # 积灰荷载主导
            ('Du', [], '恒+积灰'),
            ('Du', ['L'], '恒+积灰+活'),
            ('Du', ['S'], '恒+积灰+雪'),
            ('Du', ['Wp'], '恒+积灰+风（+）'),
            ('Du', ['Wn'], '恒+积灰+风（-）'),
            
            # 检修荷载
            ('Mtn', [], '恒+检修'),
            
            # 水浮力
            ('Fl', [], '恒+水'),
            ('Fl', ['L'], '恒+水+活'),
        ]

        # 如果允许活载与雪载同时出现，增加相关组合
        if self.combine_LS:
            rules.extend([
                ('L', ['S'], '恒+活+雪'),
                ('S', ['L'], '恒+雪+活'),
                ('Wp', ['L', 'S'], '恒+风（+）+活+雪'),
                ('Wn', ['L', 'S'], '恒+风（-）+活+雪'),
            ])

        # 缓存规则
        self._standard_rules = rules
        return rules

    # ----------------------------------------------------------------------
    # 基本组合（承载能力极限状态）
    # ----------------------------------------------------------------------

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
        items = []  # 存储所有组合结果
        combo_id = 1  # 组合编号从 1 开始
        rules = self._get_basic_rules()  # 获取基本组合规则
        psi_c = self.psi_c  # 组合值系数字典
        # 2012版本的分项系数
        gamma_G_2012_135 = 1.35  # 永久荷载控制（不利）
        gamma_G_2012_12 = 1.2  # 可变荷载控制（不利）
        gamma_G_good_2012 = 1.0  # 永久荷载有利
        gamma_Q_2012 = 1.4  # 可变荷载

        # 1. 永久荷载控制的组合（只考虑永久荷载+可变荷载组合值）
        for lead, accompanies, note in rules:
            # 如果主导荷载为0，跳过该组合
            if self.loads[lead] == 0:
                continue
            # 构建荷载项列表
            terms = [('D', gamma_G_2012_135)]
            # 添加主导可变荷载（乘以组合值系数）
            terms.append((lead, gamma_Q_2012 * psi_c.get(lead.replace('Wp','W').replace('Wn','W'), 1.0)))
            # 添加伴随可变荷载
            for acc in accompanies:
                if self.loads[acc] == 0:
                    continue
                # 风荷载统一使用 psi_c['W']
                if acc.startswith('W'):
                    psi = psi_c['W']
                else:
                    psi = psi_c.get(acc, 1.0)
                terms.append((acc, gamma_Q_2012 * psi))
            # 添加到结果列表
            note = self._build_note_with_coefs(terms)
            self._add_combination(items, combo_id, terms, note)
            combo_id += 1

        # 2. 可变荷载控制的组合
        for lead, accompanies, note in rules:
            if self.loads[lead] == 0:
                continue
            # 如果任意伴随荷载为0，跳过该组合
            skip = False
            for acc in accompanies:
                if self.loads[acc] == 0:
                    skip = True
                    break
            if skip:
                continue
            # 构建荷载项列表
            terms = [('D', gamma_G_2012_12)]
            # 添加主导可变荷载（不乘以组合值系数）
            if lead == 'Fl':
                terms.append((lead, self.gamma_Fl))
            elif lead == 'Rf':
                terms.append((lead, self.gamma_Rf))
            else:
                terms.append((lead, gamma_Q_2012))
            # 添加伴随可变荷载（乘以组合值系数）
            for acc in accompanies:
                if acc.startswith('W'):
                    psi = psi_c['W']
                else:
                    psi = psi_c.get(acc, 1.0)
                terms.append((acc, gamma_Q_2012 * psi))
            # 添加到结果列表
            note = self._build_note_with_coefs(terms)
            self._add_combination(items, combo_id, terms, note)
            combo_id += 1

        # 3. 永久荷载有利的组合
        for lead, accompanies, note in rules:
            if self.loads[lead] == 0:
                continue
            # 如果任意伴随荷载为0，跳过该组合
            skip = False
            for acc in accompanies:
                if self.loads[acc] == 0:
                    skip = True
                    break
            if skip:
                continue
            # 构建荷载项列表
            terms = [('D', gamma_G_good_2012)]
            # 添加主导可变荷载
            if lead == 'Fl':
                terms.append((lead, self.gamma_Fl))
            elif lead == 'Rf':
                terms.append((lead, self.gamma_Rf))
            else:
                terms.append((lead, gamma_Q_2012))
            # 添加伴随可变荷载
            for acc in accompanies:
                if acc.startswith('W'):
                    psi = psi_c['W']
                else:
                    psi = psi_c.get(acc, 1.0)
                terms.append((acc, gamma_Q_2012 * psi))
            # 添加到结果列表
            note = self._build_note_with_coefs(terms)
            self._add_combination(items, combo_id, terms, note)
            combo_id += 1

        # 如果没有组合项（理论上不会发生），返回空结果
        if not items:
            return {"list": [], "max": None, "min": None}
        # 应用结构重要性系数
        for item in items:
            item["val"] = round(item["val"] * self.gamma_S, 2)
        # 返回完整结果，包括所有组合、最大值和最小值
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
        items = []  # 存储所有组合结果
        combo_id = 1  # 组合编号从 1 开始
        rules = self._get_basic_rules()  # 获取基本组合规则
        psi_c = self.psi_c  # 组合值系数字典

        # 遍历两种情况：恒载不利和恒载有利
        for gamma_G, prefix in [(self.gamma_G_bad, "恒不利"), (self.gamma_G_good, "恒有利")]:
            # 遍历每一条组合规则
            for lead, accompanies, note in rules:
                # 如果主导荷载为0，跳过该组合
                if self.loads[lead] == 0:
                    continue
                # 如果任意伴随荷载为0，跳过该组合
                skip = False
                for acc in accompanies:
                    if self.loads[acc] == 0:
                        skip = True
                        break
                if skip:
                    continue
                # 构建荷载项列表
                terms = [('D', gamma_G)]  # 首先添加永久荷载
                # 添加主导可变荷载
                if lead == 'Fl':
                    terms.append((lead, self.gamma_Fl))
                elif lead == 'Rf':
                    terms.append((lead, self.gamma_Rf))
                else:
                    terms.append((lead, self.gamma_Q))
                # 添加伴随可变荷载（乘以分项系数 gamma_Q × 组合值系数 psi_c）
                for acc in accompanies:
                    # 注意：风荷载（Wp/Wn）统一使用 psi_c['W']
                    if acc.startswith('W'):
                        psi = psi_c['W']
                    else:
                        psi = psi_c.get(acc, 1.0)  # 默认值 1.0（一般不会触发）
                    terms.append((acc, self.gamma_Q * psi))
                # 添加到结果列表
                note = self._build_note_with_coefs(terms)
                self._add_combination(items, combo_id, terms, note)
                combo_id += 1

        # 如果没有组合项（理论上不会发生），返回空结果
        if not items:
            return {"list": [], "max": None, "min": None}
        # 应用结构重要性系数
        for item in items:
            item["val"] = round(item["val"] * self.gamma_S, 2)
        # 返回完整结果，包括所有组合、最大值和最小值
        return {"list": items, "max": max(items, key=lambda x: x["val"]), "min": min(items, key=lambda x: x["val"])}

    # ----------------------------------------------------------------------
    # 标准组合（正常使用极限状态）
    # ----------------------------------------------------------------------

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
        rules = self._get_standard_rules()  # 获取标准组合规则
        psi_c = self.psi_c

        # 遍历每一条组合规则
        for lead, accompanies, note in rules:
            # 如果主导荷载为0，跳过该组合
            if self.loads[lead] == 0:
                continue
            # 如果任意伴随荷载为0，跳过该组合
            skip = False
            for acc in accompanies:
                if self.loads[acc] == 0:
                    skip = True
                    break
            if skip:
                continue
            # 构建荷载项列表
            terms = [('D', 1.0)]  # 永久荷载，系数 1.0
            # 添加主导可变荷载，系数 1.0
            terms.append((lead, 1.0))
            # 添加伴随可变荷载，系数为组合值系数 psi_c
            for acc in accompanies:
                if acc.startswith('W'):
                    psi = psi_c['W']
                else:
                    psi = psi_c.get(acc, 1.0)
                terms.append((acc, psi))
            # 添加到结果列表
            note = self._build_note_with_coefs(terms)
            self._add_combination(items, combo_id, terms, note)
            combo_id += 1

        if not items:
            return {"list": [], "max": None, "min": None}
        return {"list": items, "max": max(items, key=lambda x: x["val"]), "min": min(items, key=lambda x: x["val"])}

    # ----------------------------------------------------------------------
    # 准永久组合
    # ----------------------------------------------------------------------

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
        # 定义准永久组合规则：(可变荷载列表, 备注)
        rules = [
            (['L'], "恒+活(准永久)"),
            (['S'], "恒+雪(准永久)"),
            (['Du'], "恒+积灰(准永久)"),
            (['L', 'S'], "恒+活+雪(准永久)"),
            (['L', 'Du'], "恒+活+积灰(准永久)"),
            (['S', 'Du'], "恒+雪+积灰(准永久)"),
            (['L', 'S', 'Du'], "恒+活+雪+积灰(准永久)"),
        ]

        # 遍历所有规则
        for variable_loads, note in rules:
            # 检查所有可变荷载是否都不为0
            skip = False
            for load in variable_loads:
                if self.loads[load] == 0:
                    skip = True
                    break
            if skip:
                continue
            # 构建荷载项列表
            terms = [('D', 1.0)]
            for load in variable_loads:
                terms.append((load, self.psi_q[load]))
            # 构建说明并添加到结果列表
            note = self._build_note_with_coefs(terms)
            self._add_combination(items, f"Q{combo_id}", terms, note)
            combo_id += 1
        return {"list": items}

    # ----------------------------------------------------------------------
    # 抗火组合（偶然组合示例）
    # ----------------------------------------------------------------------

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
        # 构建抗火组合荷载项
        terms = [('D', 1.0), ('L', 0.5)]
        items = []
        note = self._build_note_with_coefs(terms)
        self._add_combination(items, 1, terms, note)
        # 抗火组合只有一种情况，最大值和最小值都是它
        item = items[0]
        return {"list": items, "max": item, "min": item}
