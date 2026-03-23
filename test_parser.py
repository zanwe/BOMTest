import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import parse_bom

print("测试BOM文件解析...")
file_path = 'GC5016.xlsx'
data, error = parse_bom(file_path, 'xlsx')

if error:
    print(f"错误: {error}")
else:
    print(f"成功解析 {len(data)} 条记录！")
    print("\n前5条记录:")
    for i, item in enumerate(data[:5]):
        print(f"\n记录 {i+1}:")
        print(f"  序号: {item['序号']}")
        print(f"  类型: {item['类型']}")
        print(f"  名称: {item['名称']}")
        print(f"  值: {item['值']}")
        print(f"  位号: {item['位号']}")
        print(f"  用量: {item['用量']}")