import os
import sqlite3

def read_pkpm_beam_data():
    """读取PKPM模型梁数据"""
    print("🚀 开始读取PKPM模型梁数据")
    print("=" * 60)
    
    # 模型路径
    model_path = r"E:\2025\34-青怡坊审核\04-加固设计图纸\田忠义\模型\G1改A1安全性加固（合模1）"
    print(f"📂 模型路径: {model_path}")
    
    # 检查模型路径
    if not os.path.exists(model_path):
        print(f"❌ 模型路径不存在: {model_path}")
        return
    
    # 从模型数据库中读取梁数据
    print("\n🔍 从模型数据库中读取梁数据...")
    
    # 检查是否存在BeamReinS.DB文件
    beam_db_path = os.path.join(model_path, "BeamReinS.DB")
    if os.path.exists(beam_db_path):
        print(f"✅ 发现BeamReinS.DB文件: {beam_db_path}")
        
        try:
            # 连接数据库
            conn = sqlite3.connect(beam_db_path)
            cursor = conn.cursor()
            
            # 读取梁信息
            cursor.execute("SELECT COUNT(*) FROM ReinCBMap;")
            beam_count = cursor.fetchone()[0]
            print(f"梁数量: {beam_count}")
            
            # 读取所有梁数据
            cursor.execute("SELECT * FROM ReinCBMap WHERE Name IS NOT NULL ORDER BY FloorID, ReinCBID;")
            beam_data = cursor.fetchall()
            
            if beam_data:
                print(f"\n📊 读取到 {len(beam_data)} 根梁的基本信息")
                print("=" * 60)
                
                # 统计每层的梁数量
                floor_beam_count = {}
                for beam in beam_data:
                    floor_id = beam[0]
                    if floor_id not in floor_beam_count:
                        floor_beam_count[floor_id] = 0
                    floor_beam_count[floor_id] += 1
                
                print("每层梁数量统计:")
                for floor_id, count in sorted(floor_beam_count.items()):
                    print(f"楼层 {floor_id}: {count} 根梁")
                
                # 输出前10根梁的详细信息
                print(f"\n=== 前10根梁的详细信息 ===")
                for i, beam in enumerate(beam_data[:10]):
                    floor_id, beam_id, beam_name, span_num = beam
                    print(f"梁 {i+1}:")
                    print(f"  楼层ID: {floor_id}")
                    print(f"  梁ID: {beam_id}")
                    print(f"  梁名称: {beam_name}")
                    print(f"  跨数: {span_num}")
                    
                    # 读取梁的跨信息
                    cursor.execute("SELECT SpanNo, ReinBSpanID FROM ReinBSpanMap WHERE ReinCBID = ? ORDER BY SpanNo;", (beam_id,))
                    spans = cursor.fetchall()
                    if spans:
                        print(f"  跨信息:")
                        for span in spans:
                            span_no, span_id = span
                            print(f"    跨号: {span_no}, 跨ID: {span_id}")
                    
                    print()
                
                # 读取楼层信息
                cursor.execute("SELECT * FROM ReinFlrMap WHERE FloorID > 0;")
                floor_data = cursor.fetchall()
                if floor_data:
                    print(f"\n=== 楼层信息 ===")
                    for floor in floor_data:
                        print(f"楼层ID: {floor[0]}, 楼层名称: {floor[1]}")
            
            conn.close()
            
            # 统计信息
            print("\n📋 统计信息")
            print("=" * 60)
            print(f"总梁数: {len(beam_data)}")
            print(f"成功读取: {len(beam_data)}")
            print(f"读取失败: 0")
            
        except Exception as e:
            print(f"❌ 读取数据库失败: {e}")
            import traceback
            traceback.print_exc()
    else:
        print(f"❌ 未找到BeamReinS.DB文件")
        print("请检查模型是否完整或使用了正确的PKPM版本")
    
    print("\n✅ 梁数据读取完成！")

if __name__ == "__main__":
    try:
        read_pkpm_beam_data()
    except Exception as e:
        print(f"❌ 程序执行出错: {e}")
        import traceback
        traceback.print_exc()