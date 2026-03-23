#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试单列固定宽度格式BOM解析
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import parse_bom, parse_single_column_line

# 测试单行解析
test_lines = [
    ' 0.2R  1%            LC-1206_R        2    R5, R6',
    ' 100UF/35V 6.3*7.8mm SMD6.3           2    C1, C6',
    ' 100NF 10% 50V X7R   LC-1206_C        4    C2, C3, C4, C5',
    ' 1K 1%               LC-1206_R        2    R1, R2',
]

print("测试单行解析:")
print("=" * 80)
for line in test_lines:
    result = parse_single_column_line(line)
    print(f"输入: {line}")
    if result:
        print(f"  规格: {result['规格参数']}")
        print(f"  封装: {result['封装']}")
        print(f"  数量: {result['数量']}")
        print(f"  位号: {result['位号']}")
    else:
        print("  解析失败")
    print()

# 测试完整文件解析
print("=" * 80)
print("测试完整文件解析:")
print("=" * 80)

file_path = 'BomExample/Rep_1IN4_V5.3AC.xlsx'
if os.path.exists(file_path):
    data, error = parse_bom(file_path, 'xlsx')
    if error:
        print(f"错误: {error}")
    else:
        print(f"成功解析 {len(data)} 条记录\n")
        print("前5条记录:")
        for i, item in enumerate(data[:5]):
            print(f"\n记录 {i+1}:")
            print(f"  序号: {item['序号']}")
            print(f"  类型: {item['类型']}")
            print(f"  名称: {item['名称']}")
            print(f"  值: {item['值']}")
            print(f"  封装类型: {item['封装类型']}")
            print(f"  位号: {item['位号']}")
            print(f"  位号(展开): {item['位号(展开)']}")
            print(f"  数量: {item['数量']}")
            print(f"  实际数量: {item['实际数量']}")
            print(f"  数量匹配: {item['数量匹配']}")
else:
    print(f"文件不存在: {file_path}")
