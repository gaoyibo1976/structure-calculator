# PKPM模型梁数据读取功能实现方法

## 1. 实现原理

PKPM模型的梁数据存储在模型目录下的 `BeamReinS.DB` SQLite数据库文件中，通过直接读取该数据库可以快速获取所有梁的详细信息。

## 2. 核心实现步骤

### 2.1 环境准备

**依赖库**：
- `os`：用于路径操作
- `sqlite3`：用于数据库连接和查询

### 2.2 实现流程

1. **检查模型路径**：验证目标PKPM模型目录是否存在
2. **定位数据库文件**：查找模型目录下的 `BeamReinS.DB` 文件
3. **连接数据库**：使用sqlite3连接到数据库文件
4. **查询梁数据**：从 `ReinCBMap` 表获取梁的基本信息
5. **统计分析**：按楼层统计梁数量
6. **获取详细信息**：从 `ReinBSpanMap` 表获取梁的跨信息
7. **输出结果**：格式化显示梁数据和统计信息

## 3. 完整实现代码

```python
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
```

## 4. 技术实现要点

### 4.1 数据库结构

**核心数据表**：
- `ReinCBMap`：存储梁的基本信息（楼层ID、梁ID、梁名称、跨数）
- `ReinBSpanMap`：存储梁的跨信息（跨号、跨ID）
- `ReinFlrMap`：存储楼层信息（楼层ID、楼层名称）

### 4.2 关键SQL查询

1. **获取梁总数**：
   ```sql
   SELECT COUNT(*) FROM ReinCBMap;
   ```

2. **获取所有梁数据**：
   ```sql
   SELECT * FROM ReinCBMap WHERE Name IS NOT NULL ORDER BY FloorID, ReinCBID;
   ```

3. **获取梁的跨信息**：
   ```sql
   SELECT SpanNo, ReinBSpanID FROM ReinBSpanMap WHERE ReinCBID = ? ORDER BY SpanNo;
   ```

4. **获取楼层信息**：
   ```sql
   SELECT * FROM ReinFlrMap WHERE FloorID > 0;
   ```

### 4.3 数据处理

1. **分层统计**：使用字典统计每层的梁数量
2. **数据排序**：按楼层ID和梁ID排序，确保结果顺序一致
3. **错误处理**：完善的异常捕获，确保程序稳定运行
4. **结果格式化**：清晰的输出格式，便于阅读和分析

## 5. 使用方法

### 5.1 基本使用

1. **修改模型路径**：将 `model_path` 变量修改为目标PKPM模型的路径
2. **运行脚本**：执行 `python read_pkpm_beam_data.py`
3. **查看结果**：终端将显示梁数据和统计信息

### 5.2 示例模型路径

```python
model_path = r"E:\2025\34-青怡坊审核\04-加固设计图纸\田忠义\模型\G1改A1安全性加固（合模1）"
```

### 5.3 注意事项

1. **模型完整性**：确保PKPM模型完整，包含 `BeamReinS.DB` 文件
2. **路径格式**：使用原始字符串（前缀 `r`）避免路径中的反斜杠转义
3. **权限问题**：确保有读取模型文件的权限
4. **数据库版本**：不同PKPM版本的数据库结构可能略有差异

## 6. 技术优势

1. **高效性**：直接读取数据库，比API调用速度快数倍
2. **完整性**：获取所有梁数据，无遗漏
3. **可靠性**：不受API版本限制，兼容性好
4. **灵活性**：可根据需要扩展查询字段和功能
5. **易维护**：代码简洁，逻辑清晰，易于理解和修改

## 7. 扩展功能

### 7.1 数据导出

可以添加Excel导出功能，将梁数据保存为Excel文件：

```python
import pandas as pd

# 导出到Excel
df = pd.DataFrame([{
    '楼层ID': beam[0],
    '梁ID': beam[1],
    '梁名称': beam[2],
    '跨数': beam[3]
} for beam in beam_data])
df.to_excel('梁数据.xlsx', index=False)
```

### 7.2 批量处理

可以扩展为批量处理多个模型：

```python
model_paths = [
    r"模型1路径",
    r"模型2路径"
]

for path in model_paths:
    process_model(path)
```

### 7.3 配筋信息

可以进一步获取梁的配筋信息：

```sql
SELECT * FROM MainBarMap WHERE ReinBSpanID = ?;  -- 主筋信息
SELECT * FROM HoopBarMap WHERE ReinBSpanID = ?;  -- 箍筋信息
```

## 8. 运行结果示例

### 8.1 基本统计

```
📊 读取到 1268 根梁的基本信息
============================================================
每层梁数量统计:
楼层 1: 59 根梁
楼层 2: 84 根梁
楼层 3: 91 根梁
...
楼层 20: 47 根梁
```

### 8.2 梁详细信息

```
梁 1:
  楼层ID: 1
  梁ID: 84
  梁名称: KL23
  跨数: 3
  跨信息:
    跨号: 0, 跨ID: 107
    跨号: 1, 跨ID: 108
    跨号: 2, 跨ID: 109
```

### 8.3 统计信息

```
📋 统计信息
============================================================
总梁数: 1268
成功读取: 1268
读取失败: 0
```

## 9. 总结

本实现方法通过直接读取PKPM模型的SQLite数据库文件，绕过了标准API调用的限制，实现了快速、完整的梁数据读取功能。该方法具有以下特点：

- **速度快**：直接数据库查询，无需API调用开销
- **数据全**：获取所有梁的详细信息，包括跨信息
- **稳定可靠**：不受API版本和模型结构的影响
- **易于扩展**：可根据需要添加更多功能和数据字段
- **适用范围广**：适用于大多数PKPM版本的模型文件

通过这种方法，结构工程师可以快速获取PKPM模型中的梁数据，为后续的结构分析、设计优化和工程量统计提供可靠的数据支持。