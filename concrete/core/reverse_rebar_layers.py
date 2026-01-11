def reverse_rebar_layers(rebar_str):
    """
    将平法标注中的各排钢筋倒序排列
    
    Args:
        rebar_str: 平法标注字符串，如 "2d22/2d25" 或 "6d20 2/4"
        
    Returns:
        str: 倒序后的平法标注
        
    Examples:
        >>> reverse_rebar_layers("2d22/2d25")
        "2d25/2d22"
        >>> reverse_rebar_layers("6d20 2/4")
        "6d20 4/2"
        >>> reverse_rebar_layers("2d22/2d25/2d28")
        "2d28/2d25/2d22"
        >>> reverse_rebar_layers("8d20 2/3/3")
        "8d20 3/3/2"
    """
    if not rebar_str or not isinstance(rebar_str, str):
        return rebar_str
    
    rebar_str = rebar_str.strip()
    
    # 判断格式类型
    if " " in rebar_str and "/" in rebar_str:
        # 格式1: "6d20 2/4" - 同一直径，不同排数
        parts = rebar_str.split(" ")
        if len(parts) != 2:
            return rebar_str
        
        rebar_info = parts[0]  # "6d20"
        layer_counts = parts[1].split("/")  # ["2", "4"]
        
        if len(layer_counts) < 2 or len(layer_counts) > 4:
            return rebar_str
        
        # 倒序排数
        reversed_counts = layer_counts[::-1]
        result = f"{rebar_info} {'/'.join(reversed_counts)}"
        
    elif "/" in rebar_str:
        # 格式2: "2d22/2d25" - 不同直径
        layers = rebar_str.split("/")
        
        if len(layers) < 2 or len(layers) > 4:
            return rebar_str
        
        # 倒序各排
        reversed_layers = layers[::-1]
        result = "/".join(reversed_layers)
        
    else:
        # 单排钢筋，无需倒序
        result = rebar_str
    
    return result


if __name__ == "__main__":
    # 测试用例
    test_cases = [
        "2d22/2d25",
        "6d20 2/4",
        "2d22/2d25/2d28",
        "8d20 2/3/3",
        "2d22/2d25/2d28/2d32",
        "10d20 2/3/3/2",
        "3d22",  # 单排
        "2d22/2d22",  # 相同直径
        "6d20 3/3",  # 相同排数
    ]
    
    print("平法标注倒序测试：")
    print("=" * 50)
    for test in test_cases:
        result = reverse_rebar_layers(test)
        print(f"{test:25} -> {result}")
