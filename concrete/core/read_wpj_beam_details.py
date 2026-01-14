import os
import pandas as pd
import re
from datetime import datetime

def read_wpj_beam_details(model_dir):
    """
    读取模型目录中所有WPJ*.out文件的梁详细信息
    
    参数:
    model_dir: 模型文件所在目录
    
    返回:
    包含所有梁详细信息的列表
    """
    print("=== 读取WPJ相关文件中的梁详细信息 ===")
    
    all_beams = []
    
    # 获取所有WPJ相关文件
    wpj_files = []
    for root, dirs, files in os.walk(model_dir):
        for file in files:
            if file.startswith('WPJ'):
                wpj_files.append(os.path.join(root, file))
    
    # 按楼层编号排序WPJ文件（例如WPJ1在WPJ10之前）
    def get_wpj_number(file_path):
        match = re.search(r'WPJ(\d+)', os.path.basename(file_path))
        if match:
            return int(match.group(1))
        return float('inf')  # 非数字后缀的文件放到最后
    
    wpj_files.sort(key=get_wpj_number)
    
    print(f"找到 {len(wpj_files)} 个WPJ相关文件")
    
    # 分析每个WPJ相关文件
    for file_path in wpj_files:
        print(f"\n分析文件: {os.path.basename(file_path)}")
        
        try:
            # 尝试不同的编码读取文件
            encodings = ['utf-8', 'gbk', 'ansi', 'utf-16']
            content = None
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
                        content = f.read()
                    break
                except:
                    continue
            
            if content is None:
                print("  无法读取文件内容")
                continue
            
            lines = content.splitlines()
            print(f"文件共 {len(lines)} 行")
            
            # 搜索包含梁信息的部分
            current_beam = {}
            in_beam_section = False
            beam_lines = []
            
            # 统计找到的梁数量
            beam_count = 0
            
            for i, line in enumerate(lines):
                # 跳过空行
                if not line.strip():
                    continue
                
                # 检查是否是梁的开始行（N-B= 格式）
                if 'N-B=' in line:
                    # 保存之前的梁信息
                    if current_beam and beam_lines:
                        # 解析梁的详细信息
                        beam_sections = parse_beam_details(current_beam, beam_lines, os.path.basename(file_path))
                        if beam_sections:
                            all_beams.extend(beam_sections)
                            beam_count += 1
                            print(f"  解析完成梁: {current_beam.get('full_member_id')}，共 {len(beam_sections)} 个截面")
                    
                    # 开始新的梁信息
                    # 直接从文件中读取完整的杆件编号
                    full_member_id = line.strip().split('=')[1].strip()
                    # 提取数字部分作为编号
                    beam_num_match = re.search(r'(\d+)', full_member_id)
                    beam_num = beam_num_match.group(1) if beam_num_match else ''
                    current_beam = {
                        'number': beam_num,
                        'full_member_id': full_member_id,
                        'file_name': os.path.basename(file_path)
                    }
                    beam_lines = [line]
                    in_beam_section = True
                        
                # 收集梁的详细信息行
                elif in_beam_section:
                    beam_lines.append(line)
                        
                    # 检查是否是梁信息的结束（下一个梁的开始或文件结束）
                    if i+1 < len(lines):
                        next_line = lines[i+1].strip()
                        if 'N-B=' in next_line:
                            # 解析当前梁的详细信息
                            beam_sections = parse_beam_details(current_beam, beam_lines, os.path.basename(file_path))
                            if beam_sections:
                                all_beams.extend(beam_sections)
                                beam_count += 1
                                print(f"  解析完成梁: {current_beam.get('full_member_id')}，共 {len(beam_sections)} 个截面")
                            
                            # 重置状态
                            current_beam = {}
                            beam_lines = []
                            in_beam_section = False
                # 检查文件结束
                if i == len(lines) - 1 and current_beam and beam_lines:
                    # 解析最后一个梁的详细信息
                    beam_sections = parse_beam_details(current_beam, beam_lines, os.path.basename(file_path))
                    if beam_sections:
                        all_beams.extend(beam_sections)
                        beam_count += 1
                        print(f"  解析完成梁: {current_beam.get('full_member_id')}，共 {len(beam_sections)} 个截面")
            
            print(f"  共找到 {beam_count} 根梁")
            

            
        except Exception as e:
            print(f"  读取文件失败: {e}")
            import traceback
            traceback.print_exc()
    
    print(f"\n总共解析了 {len(all_beams)} 根梁的详细信息")
    
    return all_beams

def parse_beam_details(beam_data, beam_lines, file_name):
    """
    解析梁的详细信息
    
    参数:
    beam_data: 包含梁基本信息的字典
    beam_lines: 包含梁详细信息的行列表
    file_name: 文件名
    
    返回:
    包含完整梁信息的列表，每个元素代表梁的一个截面
    """
    beam_sections = []
    
    # 提取梁的基本信息
    basic_info = {
        '文件名称': file_name,
        '杆件编号': beam_data.get('full_member_id', f"N-B-{beam_data.get('number')}"),
        '节点I': None,
        '节点J': None,
        'b(mm)': None,
        'h(mm)': None,
        '跨度(m)': None,
        '保护层厚度(mm)': None,
        '混凝土强度': None,
        '纵筋强度': None,
        '箍筋强度': None,
        '调幅系数': None,
        '扭矩折减系数': None,
        '刚度系数': None,
        '属性1': None,
        '属性2': None,
        '属性3': None,
        '属性4': None,
        '属性5': None,
        '损伤系数': None,
        '局部影响系数': None,
        '地震组合剪力调整系数': None,
        '原截面b(mm)': None,
        '原截面h(mm)': None,
        '新增混凝土强度': None,
        '加固后承载力提高百分比': None,
        '非加密区箍筋面积': None
    }
    
    # 解析梁的基本信息
    section_data = {
        '截面位置': [],
        '负弯矩': [],
        '负弯矩工况': [],
        '正弯矩': [],
        '正弯矩工况': [],
        '剪力': [],
        '剪力工况': [],
        '上部配筋': [],
        '上部配筋率': [],
        '下部配筋': [],
        '下部配筋率': [],
        '箍筋面积': [],
        '箍筋配箍率': []
    }
    
    # 解析梁的基本信息
    for line in beam_lines:
        # 解析节点信息
        node_match = re.search(r'I=\s*(\d+),\s*J=\s*(\d+)', line)
        if node_match:
            basic_info['节点I'] = node_match.group(1)
            basic_info['节点J'] = node_match.group(2)
        
        # 解析截面尺寸
        section_match = re.search(r'B\*H\(mm\)=\s*(\d+)\*\s*(\d+)', line)
        if section_match:
            b = section_match.group(1)
            h = section_match.group(2)
            basic_info['b(mm)'] = b
            basic_info['h(mm)'] = h
        elif 'B*H(mm)=' in line:
            # 尝试更宽松的匹配
            section_match = re.search(r'B\*H\(mm\)=\s*(\d+)\s*\*\s*(\d+)', line)
            if section_match:
                b = section_match.group(1)
                h = section_match.group(2)
                basic_info['b(mm)'] = b
                basic_info['h(mm)'] = h
        
        # 解析跨度
        span_match = re.search(r'Lb=\s*(\d+\.\d+)', line)
        if span_match:
            basic_info['跨度(m)'] = span_match.group(1)
        
        # 解析保护层厚度
        cover_match = re.search(r'Cover=\s*(\d+)', line)
        if cover_match:
            basic_info['保护层厚度(mm)'] = cover_match.group(1)
        
        # 解析材料强度
        rcb_match = re.search(r'Rcb=\s*(\d+\.\d+)', line)
        if rcb_match:
            basic_info['混凝土强度'] = rcb_match.group(1)
        
        fy_match = re.search(r'Fy=\s*(\d+\.\d+)', line)
        if fy_match:
            basic_info['纵筋强度'] = fy_match.group(1)
        
        fyv_match = re.search(r'Fyv=\s*(\d+\.\d+)', line)
        if fyv_match:
            basic_info['箍筋强度'] = fyv_match.group(1)
        
        # 解析各种系数
        if '调幅系数' in line:
            coef_match = re.search(r'调幅系数：(\d+\.\d+)', line)
            if coef_match:
                basic_info['调幅系数'] = coef_match.group(1)
            else:
                basic_info['调幅系数'] = '0.75'  # 默认值
            
            torque_match = re.search(r'扭矩折减系数：(\d+\.\d+)', line)
            if torque_match:
                basic_info['扭矩折减系数'] = torque_match.group(1)
            else:
                basic_info['扭矩折减系数'] = '0.40'  # 默认值
            
            stiffness_match = re.search(r'刚度系数：(\d+\.\d+)', line)
            if stiffness_match:
                basic_info['刚度系数'] = stiffness_match.group(1)
            else:
                basic_info['刚度系数'] = '1.00'  # 默认值
        
        # 解析梁属性
        if '梁属性：' in line:
            attr_match = re.search(r'梁属性：(.+)', line)
            if attr_match:
                # 分割属性值，处理可能的空格分隔
                properties = attr_match.group(1).split()
                # 确保有5个属性，不足的用空值填充
                properties = properties[:5] + [''] * (5 - len(properties))
                basic_info['属性1'] = properties[0] if len(properties) > 0 else ''
                basic_info['属性2'] = properties[1] if len(properties) > 1 else ''
                basic_info['属性3'] = properties[2] if len(properties) > 2 else ''
                basic_info['属性4'] = properties[3] if len(properties) > 3 else ''
                basic_info['属性5'] = properties[4] if len(properties) > 4 else ''
            else:
                # 默认值
                basic_info['属性1'] = '混凝土梁'
                basic_info['属性2'] = '框架梁'
                basic_info['属性3'] = '调幅梁'
                basic_info['属性4'] = '无加固做法'
                basic_info['属性5'] = '无实配钢筋'
        
        # 解析损伤系数和局部影响系数
        if '损伤系数' in line:
            damage_match = re.search(r'损伤系数:\s*(\d+\.\d+)', line)
            if damage_match:
                basic_info['损伤系数'] = damage_match.group(1)
            else:
                basic_info['损伤系数'] = '1.00'  # 默认值
            
            local_match = re.search(r'局部影响系数:\s*(\d+\.\d+)', line)
            if local_match:
                basic_info['局部影响系数'] = local_match.group(1)
            else:
                basic_info['局部影响系数'] = '1.00'  # 默认值
        
        # 解析地震组合剪力调整系数
        if '梁地震组合剪力调整系数' in line:
            seismic_match = re.search(r'梁地震组合剪力调整系数：\s*(\d+\.\d+)', line)
            if seismic_match:
                basic_info['地震组合剪力调整系数'] = seismic_match.group(1)
            else:
                basic_info['地震组合剪力调整系数'] = '1.00'  # 默认值
        
        # 解析内力值
        if '-M(kNm)' in line:
            moment_values = re.findall(r'(-?\d+\.\d+|-?\d+)', line)
            if moment_values:
                section_data['负弯矩'] = moment_values
        
        if 'LoadCase' in line and '-M(kNm)' in beam_lines[beam_lines.index(line)-1]:
            case_values = re.findall(r'\(\s*(\d+)\s*\)', line)
            if case_values:
                section_data['负弯矩工况'] = case_values
        
        if '+M(kNm)' in line:
            moment_values = re.findall(r'(-?\d+\.\d+|-?\d+)', line)
            if moment_values:
                section_data['正弯矩'] = moment_values
        
        if 'LoadCase' in line and '+M(kNm)' in beam_lines[beam_lines.index(line)-1]:
            case_values = re.findall(r'\(\s*(\d+)\s*\)', line)
            if case_values:
                section_data['正弯矩工况'] = case_values
        
        if 'Shear' in line and not 'Tmax/Shear' in line:
            # 剪力值行，需要精确匹配
            shear_values = re.findall(r'(-?\d+\.\d+|-?\d+)', line)
            if shear_values:
                section_data['剪力'] = shear_values
        
        if 'LoadCase' in line and beam_lines.index(line) > 0:
            prev_line = beam_lines[beam_lines.index(line) - 1]
            if 'Shear' in prev_line:
                case_values = re.findall(r'\(\s*(\d+)\s*\)', line)
                if case_values:
                    section_data['剪力工况'] = case_values
        
        # 解析配筋信息
        if 'Top Ast' in line:
            rebar_values = re.findall(r'(\d+\.\d+|\d+)', line)
            if rebar_values:
                section_data['上部配筋'] = rebar_values
        
        if '% Steel' in line and 'Top Ast' in beam_lines[beam_lines.index(line)-1]:
            steel_values = re.findall(r'(\d+\.\d+|\d+)', line)
            if steel_values:
                section_data['上部配筋率'] = steel_values
        
        if 'Btm Ast' in line:
            rebar_values = re.findall(r'(\d+\.\d+|\d+)', line)
            if rebar_values:
                section_data['下部配筋'] = rebar_values
        
        if '% Steel' in line and 'Btm Ast' in beam_lines[beam_lines.index(line)-1]:
            steel_values = re.findall(r'(\d+\.\d+|\d+)', line)
            if steel_values:
                section_data['下部配筋率'] = steel_values
        
        if 'Asv ' in line and 'Rsv' not in line:
            # 箍筋面积行，需要精确匹配（确保只匹配Asv行，不匹配Astv行）
            rebar_values = re.findall(r'(\d+\.\d+|\d+)', line)
            if rebar_values:
                section_data['箍筋面积'] = rebar_values
        
        if 'Rsv' in line:
            rsv_values = re.findall(r'(\d+\.\d+|\d+)', line)
            if rsv_values:
                section_data['箍筋配箍率'] = rsv_values
        
        # 解析剪压比 (Tmax/Shear) 信息不再需要，已移除
        
        # 解析非加密区箍筋面积
        if '非加密区箍筋面积' in line and 'Asvm=' in line:
            asvm_match = re.search(r'Asvm=\s*(\d+\.\d+|\d+)', line)
            if asvm_match:
                basic_info['非加密区箍筋面积'] = asvm_match.group(1)
            else:
                basic_info['非加密区箍筋面积'] = '0'
        
        # 解析加固信息
        if '加固做法：' in line:
            method_match = re.search(r'加固做法：(.+)', line)
            if method_match:
                basic_info['加固做法'] = method_match.group(1)
            else:
                basic_info['加固做法'] = '无'  # 默认值
        
        if '原截面尺寸B*H=' in line:
            original_match = re.search(r'原截面尺寸B\*H=\s*(\d+)\s*\*\s*(\d+)', line)
            if original_match:
                b = original_match.group(1)
                h = original_match.group(2)
                basic_info['原截面b(mm)'] = b
                basic_info['原截面h(mm)'] = h
            else:
                # 尝试更宽松的匹配
                original_match = re.search(r'原截面尺寸B\*H=\s*(\d+\*\d+)', line)
                if original_match:
                    # 尝试从字符串中提取b和h
                    dim_match = re.search(r'(\d+)\*(\d+)', original_match.group(1))
                    if dim_match:
                        basic_info['原截面b(mm)'] = dim_match.group(1)
                        basic_info['原截面h(mm)'] = dim_match.group(2)
                    else:
                        basic_info['原截面b(mm)'] = '0'
                        basic_info['原截面h(mm)'] = '0'
                else:
                    basic_info['原截面b(mm)'] = basic_info.get('b(mm)', '0')
                    basic_info['原截面h(mm)'] = basic_info.get('h(mm)', '0')
        
        if '新增混凝土强度Rcc_New=' in line:
            new_concrete_match = re.search(r'新增混凝土强度Rcc_New=\s*(\d+\.\d+)', line)
            if new_concrete_match:
                basic_info['新增混凝土强度'] = new_concrete_match.group(1)
            else:
                basic_info['新增混凝土强度'] = basic_info.get('混凝土强度', '未知')  # 默认值
        
        if '加固后承载力提高百分比：' in line:
            increase_match = re.search(r'加固后承载力提高百分比：\s*(\d+\.\d+)', line)
            if increase_match:
                basic_info['加固后承载力提高百分比'] = increase_match.group(1)
            else:
                basic_info['加固后承载力提高百分比'] = '0.000'  # 默认值
        

    
    # 确保所有基本信息都有值
    default_values = {
        '文件名称': file_name,
        '杆件编号': beam_data.get('full_member_id', f"N-B-{beam_data.get('number', '未知')}"),
        '节点I': '0',
        '节点J': '0',
        'b(mm)': '250',
        'h(mm)': '500',
        '跨度(m)': '0.0',
        '保护层厚度(mm)': '20',
        '混凝土强度': '30.0',
        '纵筋强度': '300.0',
        '箍筋强度': '300.0',
        '调幅系数': '0.75',
        '扭矩折减系数': '0.40',
        '刚度系数': '1.00',
        '属性1': '混凝土梁',
        '属性2': '框架梁',
        '属性3': '调幅梁',
        '属性4': '无加固做法',
        '属性5': '无实配钢筋',
        '损伤系数': '1.00',
        '局部影响系数': '1.00',
        '地震组合剪力调整系数': '1.00',
        '原截面b(mm)': basic_info.get('b(mm)', '250'),
        '原截面h(mm)': basic_info.get('h(mm)', '500'),
        '新增混凝土强度': basic_info.get('混凝土强度', '30.0'),
        '加固后承载力提高百分比': '0.000',
        '非加密区箍筋面积': '0'
    }
    
    for key, value in basic_info.items():
        if value is None:
            basic_info[key] = default_values.get(key, '0')
    
    # 确定截面数量（默认9个截面，对应-I-到-J-的9个位置）
    max_sections = 9
    
    # 生成截面位置标签
    section_positions = ['-I-', '-1-', '-2-', '-3-', '-4-', '-5-', '-6-', '-7-', '-J-']
    
    # 生成每个截面的信息
    for i in range(max_sections):
        section_info = basic_info.copy()
        section_info['截面位置'] = section_positions[i] if i < len(section_positions) else f'-{i+1}-'
        
        # 添加截面特定信息
        section_info['负弯矩'] = section_data['负弯矩'][i] if i < len(section_data['负弯矩']) else '0'
        section_info['负弯矩工况'] = section_data['负弯矩工况'][i] if i < len(section_data['负弯矩工况']) else '0'
        section_info['正弯矩'] = section_data['正弯矩'][i] if i < len(section_data['正弯矩']) else '0'
        section_info['正弯矩工况'] = section_data['正弯矩工况'][i] if i < len(section_data['正弯矩工况']) else '0'
        section_info['剪力'] = section_data['剪力'][i] if i < len(section_data['剪力']) else '0'
        section_info['剪力工况'] = section_data['剪力工况'][i] if i < len(section_data['剪力工况']) else '0'
        section_info['上部配筋'] = section_data['上部配筋'][i] if i < len(section_data['上部配筋']) else '0'
        section_info['上部配筋率'] = section_data['上部配筋率'][i] if i < len(section_data['上部配筋率']) else '0'
        section_info['下部配筋'] = section_data['下部配筋'][i] if i < len(section_data['下部配筋']) else '0'
        section_info['下部配筋率'] = section_data['下部配筋率'][i] if i < len(section_data['下部配筋率']) else '0'
        section_info['箍筋面积'] = section_data['箍筋面积'][i] if i < len(section_data['箍筋面积']) else '0'
        section_info['箍筋配箍率'] = section_data['箍筋配箍率'][i] if i < len(section_data['箍筋配箍率']) else '0'
        
        beam_sections.append(section_info)
    
    return beam_sections

def save_beam_details_to_excel(beam_details, output_path):
    """
    将梁的详细信息保存到Excel文件中
    
    参数:
    beam_details: 包含梁详细信息的列表
    output_path: 输出文件路径
    
    返回:
    None
    """
    print(f"\n=== 将梁详细信息保存到Excel文件 ===")
    
    try:
        # 转换为DataFrame
        df = pd.DataFrame(beam_details)
        
        # 保存到Excel文件，使用ExcelWriter以设置单元格格式
        with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
            df.to_excel(writer, sheet_name='sheet1', index=False)
            
            # 获取工作簿和工作表对象
            workbook = writer.book
            worksheet = writer.sheets['sheet1']
            
            # 设置第一行自动换行
            header_format = workbook.add_format({
                'text_wrap': True,
                'valign': 'vcenter',
                'align': 'center',
                'bold': True,
                'border': 1
            })
            
            # 应用格式到第一行
            for col_num, value in enumerate(df.columns.values):
                worksheet.write(0, col_num, value, header_format)
            
            # 自动调整列宽
            for i, col in enumerate(df.columns):
                max_len = max(df[col].astype(str).apply(len).max(), len(col))
                worksheet.set_column(i, i, max_len + 2)
        
        print(f"成功保存 {len(beam_details)} 根梁的详细信息到: {output_path}")
        
    except Exception as e:
        print(f"保存Excel文件失败: {e}")
        import traceback
        traceback.print_exc()



def main():
    """主函数"""
    # 设置工作目录
    working_dir = r"D:\My Python\结构计算程序"
    
    # 读取WPJ文件中的梁详细信息
    beam_details = read_wpj_beam_details(working_dir)
    
    # 测试模式：只取前100条数据
    test_mode = False
    if test_mode and len(beam_details) > 100:
        print(f"\n测试模式：只保存前100条数据（共 {len(beam_details)} 条）")
        beam_details = beam_details[:100]
    
    # 设置输出文件路径
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(working_dir, f"梁详细信息_{timestamp}.xlsx")
    
    print(f"\n准备保存到文件: {output_file}")
    print(f"数据量: {len(beam_details)} 条记录")
    
    # 检查工作目录是否存在
    if not os.path.exists(working_dir):
        print(f"错误: 工作目录不存在: {working_dir}")
        return
    
    # 将梁详细信息保存到Excel文件
    save_beam_details_to_excel(beam_details, output_file)
    
    # 检查文件是否成功生成
    if os.path.exists(output_file):
        print(f"文件已成功生成: {output_file}")
        print(f"文件大小: {os.path.getsize(output_file)} 字节")
    else:
        print(f"错误: 文件未生成: {output_file}")
    
    print("\n任务完成！")

if __name__ == "__main__":
    main()