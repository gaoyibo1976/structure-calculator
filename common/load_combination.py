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
        Con: 施工荷载

    组合系数说明：
        psi_c: 组合值系数，用于基本组合和标准组合中的伴随荷载
        psi_q: 准永久值系数，用于准永久组合
        gamma_G: 永久荷载分项系数
        gamma_Q: 可变荷载分项系数
    """

    def __init__(
        self,
        D: float, L: float, S: float, Wp: float, Wn: float, Con: float = 0.0,
        psi_c_L: float = 0.7,          # 活载组合值系数（风/雪主导时）
        psi_c_S: float = 0.5,           # 雪载组合值系数（风主导时）
        psi_c_W: float = 0.6,            # 风载组合值系数（活/雪主导时）
        psi_q_L: float = 0.4,            # 活载准永久值系数
        psi_q_S: float = 0.5,            # 雪载准永久值系数
        combine_LS: bool = False,        # 是否考虑活载与雪载同时组合
        gamma_G_bad: float = 1.3,        # 恒载不利时分项系数（GB 50068-2018）
        gamma_G_good: float = 1.0,       # 恒载有利时分项系数（GB 50068-2018）
        gamma_Q: float = 1.5              # 可变荷载分项系数（GB 50068-2018）
    ):
        """
        初始化荷载组合计算器

        参数:
            D (float): 永久荷载效应值
            L (float): 楼面活荷载效应值
            S (float): 雪荷载效应值
            Wp (float): 正风压效应值
            Wn (float): 负风压效应值
            Con (float, optional): 施工荷载效应值，默认为 0.0
            psi_c_L (float, optional): 活载组合值系数，默认为 0.7（GB 50009-2012）
            psi_c_S (float, optional): 雪载组合值系数，默认为 0.5（GB 50009-2012）
            psi_c_W (float, optional): 风载组合值系数，默认为 0.6（GB 50009-2012）
            psi_q_L (float, optional): 活载准永久值系数，默认为 0.4（GB 50009-2012）
            psi_q_S (float, optional): 雪载准永久值系数，默认为 0.5（GB 50009-2012）
            combine_LS (bool, optional): 是否同时考虑活载与雪载组合，默认为 False
            gamma_G_bad (float, optional): 恒载不利时分项系数，默认为 1.3（GB 50068-2018）
            gamma_G_good (float, optional): 恒载有利时分项系数，默认为 1.0（GB 50068-2018）
            gamma_Q (float, optional): 可变荷载分项系数，默认为 1.5（GB 50068-2018）
        """
        # 将所有荷载存入字典，便于扩展管理
        self.loads: Dict[str, float] = {
            'D': D,      # 永久荷载
            'L': L,      # 楼面活荷载
            'S': S,      # 雪荷载
            'Wp': Wp,    # 正风压
            'Wn': Wn,    # 负风压
            'Con': Con   # 施工荷载
        }

        # 组合值系数（psi_c）存入字典，用于基本组合和标准组合中的伴随荷载
        self.psi_c: Dict[str, float] = {
            'L': psi_c_L,    # 活载组合值系数
            'S': psi_c_S,    # 雪载组合值系数
            'W': psi_c_W     # 风载组合值系数（注意：风荷载统一用 'W' 表示，不分正负）
        }

        # 准永久值系数（psi_q）存入字典，用于准永久组合
        self.psi_q: Dict[str, float] = {
            'L': psi_q_L,    # 活载准永久值系数
            'S': psi_q_S     # 雪载准永久值系数
        }

        # 其他配置参数
        self.combine_LS = combine_LS        # 是否同时考虑活载与雪载
        self.gamma_G_bad = gamma_G_bad      # 恒载不利时分项系数
        self.gamma_G_good = gamma_G_good    # 恒载有利时分项系数
        self.gamma_Q = gamma_Q              # 可变荷载分项系数

        # 内部缓存，避免重复构建组合规则（提高性能）
        self._basic_rules: Optional[List[Tuple]] = None      # 基本组合规则缓存
        self._standard_rules: Optional[List[Tuple]] = None   # 标准组合规则缓存

    # ----------------------------------------------------------------------
    # 私有辅助方法
    # ----------------------------------------------------------------------

    def _build_expr(self, terms: List[Tuple[str, float]]) -> str:
        """
        根据系数项列表生成可读的荷载组合表达式字符串

        参数:
            terms (List[Tuple[str, float]]): 荷载项列表，每个元素为 (荷载代码, 系数) 的元组
                例如: [('D', 1.3), ('L', 1.5), ('Wp', 0.9)]

        返回:
            str: 荷载组合表达式字符串
                例如: "1.3D + 1.5L + 0.9Wp"
        """
        # 使用 join 方法拼接所有荷载项，格式为 "系数荷载代码"
        return ' + '.join(f"{coef}{code}" for code, coef in terms)

    def _calc_value(self, terms: List[Tuple[str, float]]) -> float:
        """
        根据系数项列表计算荷载组合的总效应值

        参数:
            terms (List[Tuple[str, float]]): 荷载项列表，每个元素为 (荷载代码, 系数) 的元组

        返回:
            float: 荷载组合总效应值
                计算方法：sum(系数 × 荷载效应值)
        """
        # 累加每个荷载的效应：系数 × 荷载值
        return sum(coef * self.loads[code] for code, coef in terms)

    def _add_combination(
        self,
        items: List[Dict],
        combo_id: Union[int, str],
        terms: List[Tuple[str, float]],
        note: str
    ) -> None:
        """
        将一个荷载组合项添加到结果列表中

        参数:
            items (List[Dict]): 要添加到的组合结果列表
            combo_id (Union[int, str]): 组合编号（可以是整数或字符串）
            terms (List[Tuple[str, float]]): 荷载项列表
            note (str): 组合说明文字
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

    def _get_basic_rules(self) -> List[Tuple]:
        """
        生成基本组合的规则列表（用于承载能力极限状态）

        每个规则为一个元组：(主导荷载, 伴随荷载列表, 基础备注)
        注意：伴随荷载中的代码为荷载键名，组合值系数将在计算时自动乘以 psi_c

        基本组合的一般形式：
            S = γ_G × S_G + γ_Q1 × S_Q1 + Σ(γ_Qi × ψ_ci × S_Qi)
        其中：
            - γ_G: 永久荷载分项系数
            - γ_Q1: 第一可变荷载分项系数（主导荷载）
            - ψ_ci: 第 i 个可变荷载的组合值系数

        返回:
            List[Tuple]: 基本组合规则列表
        """
        # 如果缓存已存在，直接返回缓存（避免重复计算）
        if self._basic_rules is not None:
            return self._basic_rules

        # 定义基本组合规则
        # 格式：(主导荷载代码, [伴随荷载代码列表], 备注后缀)
        rules = [
            # 活载 L 主导的组合
            ('L', [], ''),                          # 恒 + 活
            ('L', ['Wp'], ''),                     # 恒 + 活 + 正风
            ('L', ['Wn'], ''),                     # 恒 + 活 + 负风
            
            # 雪载 S 主导的组合
            ('S', [], ''),                          # 恒 + 雪
            ('S', ['Wp'], ''),                     # 恒 + 雪 + 正风
            ('S', ['Wn'], ''),                     # 恒 + 雪 + 负风
            
            # 正风压 Wp 主导的组合
            ('Wp', [], ''),                         # 恒 + 正风
            ('Wp', ['L'], '（风+活）'),            # 恒 + 正风 + 活
            ('Wp', ['S'], '（风+雪）'),            # 恒 + 正风 + 雪
            
            # 负风压 Wn 主导的组合
            ('Wn', [], ''),                         # 恒 + 负风
            ('Wn', ['L'], '（风+活）'),            # 恒 + 负风 + 活
            ('Wn', ['S'], '（风+雪）'),            # 恒 + 负风 + 雪
            
            # 施工荷载 Con 单独的组合
            ('Con', [], '（施工）'),               # 恒 + 施工
        ]

        # 如果允许活载与雪载同时出现，增加相关组合规则
        if self.combine_LS:
            # 在活载主导基础上增加伴随雪
            rules.extend([
                ('L', ['S'], '（活+雪）'),                   # 恒 + 活 + 雪
                ('S', ['L'], '（雪+活）'),                   # 恒 + 雪 + 活
                ('Wp', ['L', 'S'], '（风+活+雪）'),         # 恒 + 正风 + 活 + 雪
                ('Wn', ['L', 'S'], '（风+活+雪）'),         # 恒 + 负风 + 活 + 雪
            ])

        # 缓存规则，下次调用直接返回
        self._basic_rules = rules
        return rules

    def _get_standard_rules(self) -> List[Tuple]:
        """
        生成标准组合的规则列表（用于正常使用极限状态）

        标准组合的一般形式：
            S = S_Gk + S_Q1k + Σ(ψ_ci × S_Qik)
        其中：
            - S_Gk: 永久荷载标准值
            - S_Q1k: 第一可变荷载标准值
            - ψ_ci: 第 i 个可变荷载的组合值系数

        返回:
            List[Tuple]: 标准组合规则列表，格式同基本组合
        """
        # 如果缓存已存在，直接返回缓存
        if self._standard_rules is not None:
            return self._standard_rules

        # 定义标准组合规则
        rules = [
            # 活载 L 主导
            ('L', [], '恒+活'),
            ('L', ['Wp'], '恒+活+风(Wp)'),
            ('L', ['Wn'], '恒+活+风(Wn)'),
            
            # 雪载 S 主导
            ('S', [], '恒+雪'),
            ('S', ['Wp'], '恒+雪+风(Wp)'),
            ('S', ['Wn'], '恒+雪+风(Wn)'),
            
            # 正风压 Wp 主导
            ('Wp', [], '恒+风(Wp)'),
            ('Wp', ['L'], '恒+风(Wp)+活'),
            ('Wp', ['S'], '恒+风(Wp)+雪'),
            
            # 负风压 Wn 主导
            ('Wn', [], '恒+风(Wn)'),
            ('Wn', ['L'], '恒+风(Wn)+活'),
            ('Wn', ['S'], '恒+风(Wn)+雪'),
            
            # 施工荷载
            ('Con', [], '恒+施工'),
        ]

        # 如果允许活载与雪载同时出现，增加相关组合
        if self.combine_LS:
            rules.extend([
                ('L', ['S'], '恒+活+雪'),
                ('S', ['L'], '恒+雪+活'),
                ('Wp', ['L', 'S'], '恒+风+活+雪'),
                ('Wn', ['L', 'S'], '恒+风+活+雪'),
            ])

        # 缓存规则
        self._standard_rules = rules
        return rules

    # ----------------------------------------------------------------------
    # 基本组合（承载能力极限状态）
    # ----------------------------------------------------------------------

    def basic_2018(self) -> Dict[str, Union[List[Dict], Optional[Dict]]]:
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
            Dict[str, Union[List[Dict], Optional[Dict]]]: 包含以下键的字典
                - 'list': 所有组合项的完整列表
                - 'max': 效应值最大的组合项
                - 'min': 效应值最小的组合项
        """
        items: List[Dict] = []  # 存储所有组合结果
        combo_id = 1             # 组合编号从 1 开始
        rules = self._get_basic_rules()  # 获取基本组合规则
        psi_c = self.psi_c       # 组合值系数字典

        # 遍历两种情况：恒载不利和恒载有利
        for gamma_G, prefix in [(self.gamma_G_bad, "恒载不利"), (self.gamma_G_good, "恒载有利")]:
            # 遍历每一条组合规则
            for lead, accompanies, note_suffix in rules:
                # 构建荷载项列表
                terms = [('D', gamma_G)]  # 首先添加永久荷载
                
                # 添加主导可变荷载（乘以分项系数 gamma_Q）
                terms.append((lead, self.gamma_Q))
                
                # 添加伴随可变荷载（乘以分项系数 gamma_Q × 组合值系数 psi_c）
                for acc in accompanies:
                    # 注意：风荷载（Wp/Wn）统一使用 psi_c['W']
                    if acc.startswith('W'):
                        psi = psi_c['W']
                    else:
                        psi = psi_c.get(acc, 1.0)   # 默认值 1.0（一般不会触发）
                    terms.append((acc, self.gamma_Q * psi))

                # 构建完整备注并添加到结果列表
                note = prefix + note_suffix
                self._add_combination(items, combo_id, terms, note)
                combo_id += 1

        # 如果没有组合项（理论上不会发生），返回空结果
        if not items:
            return {"list": [], "max": None, "min": None}

        # 返回完整结果，包括所有组合、最大值和最小值
        return {
            "list": items,
            "max": max(items, key=lambda x: x["val"]),  # 按值找最大值
            "min": min(items, key=lambda x: x["val"])   # 按值找最小值
        }

    # ----------------------------------------------------------------------
    # 标准组合（正常使用极限状态）
    # ----------------------------------------------------------------------

    def standard_2018(self) -> Dict[str, Union[List[Dict], Optional[Dict]]]:
        """
        计算正常使用极限状态的标准组合（按 GB 50068-2018）

        标准组合用于验算结构的变形、裂缝等正常使用性能。
        所有荷载分项系数均为 1.0。

        公式：
            S = S_Gk + S_Q1k + Σ(ψ_ci × S_Qik)

        返回:
            Dict[str, Union[List[Dict], Optional[Dict]]]: 同 basic_2018
        """
        items: List[Dict] = []
        combo_id = 1
        rules = self._get_standard_rules()  # 获取标准组合规则
        psi_c = self.psi_c

        # 遍历每一条组合规则
        for lead, accompanies, note in rules:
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
            self._add_combination(items, combo_id, terms, note)
            combo_id += 1

        if not items:
            return {"list": [], "max": None, "min": None}

        return {
            "list": items,
            "max": max(items, key=lambda x: x["val"]),
            "min": min(items, key=lambda x: x["val"])
        }

    # ----------------------------------------------------------------------
    # 准永久组合
    # ----------------------------------------------------------------------

    def quasi_permanent_2018(self) -> Dict[str, List[Dict]]:
        """
        计算正常使用极限状态的准永久组合（按 GB 50068-2018）

        准永久组合用于长期效应组合，考虑荷载的长期作用。

        公式：
            S = S_Gk + Σ(ψ_qi × S_Qik)
        其中：
            - ψ_qi: 第 i 个可变荷载的准永久值系数

        返回:
            Dict[str, List[Dict]]: 包含 'list' 键的字典
        """
        items: List[Dict] = []
        D = self.loads['D']
        L = self.loads['L']
        S = self.loads['S']
        psi_qL = self.psi_q['L']
        psi_qS = self.psi_q['S']

        # 组合 1：恒 + 活（准永久值）
        terms1 = [('D', 1.0), ('L', psi_qL)]
        self._add_combination(items, "Q1", terms1, "恒+活(准永久)")

        # 组合 2：恒 + 雪（准永久值）
        terms2 = [('D', 1.0), ('S', psi_qS)]
        self._add_combination(items, "Q2", terms2, "恒+雪(准永久)")

        # 组合 3：恒 + 活 + 雪（准永久值）
        terms3 = [('D', 1.0), ('L', psi_qL), ('S', psi_qS)]
        self._add_combination(items, "Q3", terms3, "恒+活+雪(准永久)")

        return {"list": items}

    # ----------------------------------------------------------------------
    # 抗火组合（偶然组合示例）
    # ----------------------------------------------------------------------

    def fire_combination(self) -> Dict[str, Union[List[Dict], Optional[Dict]]]:
        """
        计算抗火组合（偶然组合，按 GB 51249-2017）

        依据 GB 51249-2017《建筑钢结构防火技术规范》式 4.1.3-1：
            S = 1.0×S_G + 0.5×S_L

        其中：
            - S_G: 永久荷载效应
            - S_L: 楼面活荷载效应

        返回:
            Dict[str, Union[List[Dict], Optional[Dict]]]: 同 basic_2018
        """
        D = self.loads['D']
        L = self.loads['L']
        
        # 构建抗火组合荷载项
        terms = [('D', 1.0), ('L', 0.5)]
        
        items: List[Dict] = []
        self._add_combination(items, 1, terms, "抗火组合(GB 51249-2017)")

        # 抗火组合只有一种情况，最大值和最小值都是它
        item = items[0]
        return {"list": items, "max": item, "min": item}
