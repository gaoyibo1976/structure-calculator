import sqlite3
import pandas as pd
import os
import sys
from datetime import datetime

# 错误码定义
ERROR_CODES = {
    0: "成功",
    1: "数据库连接失败",
    2: "楼层信息读取失败",
    3: "梁信息读取失败",
    4: "跨信息读取失败",
    5: "配筋信息读取失败",
    6: "Excel文件创建失败",
    7: "数据写入失败",
    8: "文件路径不存在"
}

def read_floor_beam_info(db_path, floor_id):
    """
    读取指定楼层的梁信息
    
    参数:
    db_path: 数据库文件路径
    floor_id: 楼层ID
    
    返回:
    (错误码, 数据列表)
    """
    try:
        # 连接数据库
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 读取楼层名称
        floor_name_query = """
        SELECT 
            ReinFlrName
        FROM 
            ReinFlrMap
        WHERE 
            FloorID = ?
        """
        cursor.execute(floor_name_query, (floor_id,))
        floor_name_result = cursor.fetchone()
        if not floor_name_result:
            floor_name = f"楼层{floor_id}"
        else:
            floor_name = floor_name_result[0]
        
        # 读取该楼层的梁信息
        beam_query = """
        SELECT 
            r.ReinCBID, 
            r.Name, 
            r.SpanNum
        FROM 
            ReinCBMap r
        WHERE 
            r.FloorID = ?
        ORDER BY 
            r.ReinCBID
        """
        cursor.execute(beam_query, (floor_id,))
        beam_rows = cursor.fetchall()
        
        floor_data = []
        
        for row in beam_rows:
            rein_cb_id, name, span_num = row
            
            # 读取跨信息
            span_query = """
            SELECT 
                SpanNo, ReinBSpanID
            FROM 
                ReinBSpanMap
            WHERE 
                ReinCBID = ?
            ORDER BY 
                SpanNo
            """
            cursor.execute(span_query, (rein_cb_id,))
            spans = cursor.fetchall()
            
            if not spans:
                # 没有跨信息，添加梁的基本信息
                record = {
                    '楼层ID': floor_id,
                    '楼层名称': floor_name,
                    '梁ID': rein_cb_id,
                    '梁名称': name,
                    '跨数': span_num,
                    '跨号': 0,
                    '跨ID': 0,
                    '配筋类型': '',
                    '配筋信息': ''
                }
                floor_data.append(record)
            else:
                for span_no, span_id in spans:
                    # 读取主筋信息
                    main_bar_query = """
                    SELECT 
                        Kind, MainBar
                    FROM 
                        MainBarMap
                    WHERE 
                        ReinBSpanID = ?
                    """
                    cursor.execute(main_bar_query, (span_id,))
                    main_bars = cursor.fetchall()
                    
                    # 读取箍筋信息
                    hoop_bar_query = """
                    SELECT 
                        Kind, HoopBar
                    FROM 
                        HoopBarMap
                    WHERE 
                        ReinBSpanID = ?
                    """
                    cursor.execute(hoop_bar_query, (span_id,))
                    hoop_bars = cursor.fetchall()
                    
                    if not main_bars and not hoop_bars:
                        # 没有配筋信息，添加跨的基本信息
                        record = {
                            '楼层ID': floor_id,
                            '楼层名称': floor_name,
                            '梁ID': rein_cb_id,
                            '梁名称': name,
                            '跨数': span_num,
                            '跨号': span_no,
                            '跨ID': span_id,
                            '配筋类型': '',
                            '配筋信息': ''
                        }
                        floor_data.append(record)
                    else:
                        # 保存配筋信息
                        for kind, main_bar in main_bars:
                            record = {
                                '楼层ID': floor_id,
                                '楼层名称': floor_name,
                                '梁ID': rein_cb_id,
                                '梁名称': name,
                                '跨数': span_num,
                                '跨号': span_no,
                                '跨ID': span_id,
                                '配筋类型': '主筋' if kind == 0 else '支座筋' if kind == 1 else '其他筋',
                                '配筋信息': main_bar
                            }
                            floor_data.append(record)
                        
                        for kind, hoop_bar in hoop_bars:
                            record = {
                                '楼层ID': floor_id,
                                '楼层名称': floor_name,
                                '梁ID': rein_cb_id,
                                '梁名称': name,
                                '跨数': span_num,
                                '跨号': span_no,
                                '跨ID': span_id,
                                '配筋类型': '箍筋',
                                '配筋信息': hoop_bar
                            }
                            floor_data.append(record)
        
        # 关闭数据库连接
        conn.close()
        
        return 0, floor_data
        
    except sqlite3.Error as e:
        print(f"楼层 {floor_id} 数据库操作失败: {e}")
        return 1, []
    except Exception as e:
        print(f"楼层 {floor_id} 处理失败: {e}")
        import traceback
        traceback.print_exc()
        return 2, []

def get_all_floors(db_path):
    """
    获取所有楼层信息
    
    参数:
    db_path: 数据库文件路径
    
    返回:
    (错误码, 楼层列表)
    """
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        floor_query = """
        SELECT 
            FloorID, 
            ReinFlrName
        FROM 
            ReinFlrMap
        ORDER BY 
            FloorID
        """
        
        cursor.execute(floor_query)
        floors = cursor.fetchall()
        
        conn.close()
        
        return 0, floors
        
    except Exception as e:
        print(f"获取楼层列表失败: {e}")
        return 2, []

def main():
    """主函数 - 采用读一层写一层的策略"""
    print("=== 梁信息读取与导出程序 ===")
    
    # 设置工作目录
    working_dir = r"E:\2025\34-青怡坊审核\04-加固设计图纸\田忠义\模型\G1改A1安全性加固（合模1）"
    
    # BeamReinS.DB数据库文件路径
    beam_rein_db_path = os.path.join(working_dir, "BeamReinS.DB")
    
    # 检查数据库文件是否存在
    if not os.path.exists(beam_rein_db_path):
        print("错误码 8: 未找到BeamReinS.DB数据库文件！")
        return
    
    # 获取所有楼层
    floor_error, floors = get_all_floors(beam_rein_db_path)
    if floor_error != 0:
        print(f"错误码 {floor_error}: {ERROR_CODES.get(floor_error, '未知错误')}")
        return
    
    print(f"找到 {len(floors)} 个楼层: {[f[0] for f in floors]}")
    
    # 设置输出文件路径
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(working_dir, f"梁信息_{timestamp}.xlsx")
    
    # 准备所有数据
    all_data = []
    
    # 逐个楼层处理
    for floor_id, floor_name in floors:
        print(f"\n处理楼层 {floor_id} - {floor_name}")
        
        # 读取该楼层数据
        read_error, floor_data = read_floor_beam_info(beam_rein_db_path, floor_id)
        
        if read_error != 0:
            print(f"错误码 {read_error}: {ERROR_CODES.get(read_error, '未知错误')}")
            # 即使读取失败，也添加空记录
            empty_record = {
                '楼层ID': floor_id,
                '楼层名称': floor_name,
                '梁ID': '',
                '梁名称': '',
                '跨数': 0,
                '跨号': 0,
                '跨ID': 0,
                '配筋类型': '',
                '配筋信息': ''
            }
            all_data.append(empty_record)
            continue
        
        if floor_data:
            print(f"  成功读取 {len(floor_data)} 条数据")
            all_data.extend(floor_data)
        else:
            print(f"  该楼层无数据，添加空记录")
            # 添加空记录
            empty_record = {
                '楼层ID': floor_id,
                '楼层名称': floor_name,
                '梁ID': '',
                '梁名称': '',
                '跨数': 0,
                '跨号': 0,
                '跨ID': 0,
                '配筋类型': '',
                '配筋信息': ''
            }
            all_data.append(empty_record)
    
    # 保存到Excel
    try:
        if all_data:
            df = pd.DataFrame(all_data)
            # 按楼层ID、梁ID、跨号排序
            df = df.sort_values(by=['楼层ID', '梁ID', '跨号'])
            
            # 保存到Excel
            df.to_excel(output_file, sheet_name='梁信息', index=False)
            print(f"\n成功保存 {len(df)} 条记录到: {output_file}")
            
            # 打印统计信息
            unique_floors = sorted(df['楼层ID'].unique())
            print(f"导出的楼层: {unique_floors}")
            print(f"导出的楼层数量: {len(unique_floors)}")
        else:
            print("\n错误码 7: 无数据可保存")
            
    except Exception as e:
        print(f"错误码 6: 保存Excel文件失败: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n任务完成！")

if __name__ == "__main__":
    main()