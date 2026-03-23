#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用真实BOM文件测试导出功能
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import parse_bom

def main():
    print("=" * 60)
    print("使用真实BOM文件测试导出功能")
    print("=" * 60)
    
    # 测试示例文件
    test_files = [
        'BomExample/GC5016.xlsx',
        'BomExample/54-DMX2SM-2022.xlsx',
    ]
    
    for file_path in test_files:
        if os.path.exists(file_path):
            print(f"\n测试文件: {file_path}")
            print("-" * 60)
            file_ext = file_path.rsplit('.', 1)[1].lower()
            data, error = parse_bom(file_path, file_ext)
            
            if error:
                print(f"✗ 错误: {error}")
                continue
            
            print(f"✓ 成功解析 {len(data)} 条记录\n")
            
            # 显示前5条记录
            print("前5条记录:")
            for i, item in enumerate(data[:5]):
                print(f"\n记录 {i+1}:")
                print(f"  序号: {item['序号']}")
                print(f"  类型: {item['类型']}")
                print(f"  名称: {item['名称']}")
                print(f"  值: {item['值']}")
                print(f"  封装类型: {item['封装类型'] or '(未识别)'}")
                print(f"  位号: {item['位号']}")
                expanded = item['位号(展开)']
                if len(expanded) > 50:
                    print(f"  位号(展开): {expanded[:50]}... (共{len(expanded)}字符)")
                else:
                    print(f"  位号(展开): {expanded or '(无)'}")
                print(f"  数量: {item['数量']}")
                print(f"  实际数量: {item['实际数量']}")
                print(f"  数量差异: {item['数量差异']}")
            
            # 统计数量差异的记录
            mismatch_count = sum(1 for item in data if item['数量差异'] == '是')
            print(f"\n统计信息:")
            print(f"  总记录数: {len(data)}")
            print(f"  数量不一致: {mismatch_count} 条")
            
            # 统计有封装类型的记录
            has_package_count = sum(1 for item in data if item['封装类型'])
            print(f"  识别到封装类型: {has_package_count} 条")
            
        else:
            print(f"跳过: 文件不存在 {file_path}")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == '__main__':
    main()
