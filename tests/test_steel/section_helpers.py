def shear_areas(section):
    """sectionproperties 不同版本的剪切面积接口。"""
    getter = getattr(section, 'get_as', None) or section.get_As
    return getter()
