#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试文件导出功能的新特性：
1. 位号分离处理（支持 - 和 ~ 分隔符）
2. 位号数量对比功能
3. 封装类型列提取
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import expand_designator, count_designators, extract_package_type

def test_expand_designator():
    """测试位号分离功能"""
    print("=" * 60)
    print("测试位号分离功能")
    print("=" * 60)
    
    test_cases = [
        ("R1-R3", ["R1", "R2", "R3"]),
        ("R1~R3", ["R1", "R2", "R3"]),
        ("C1-C5", ["C1", "C2", "C3", "C4", "C5"]),
        ("U1~U4", ["U1", "U2", "U3", "U4"]),
        ("R1-R3,C1-C2", ["R1", "R2", "R3", "C1", "C2"]),
        ("R1,R2,R3", ["R1", "R2", "R3"]),
        ("R10-R12", ["R10", "R11", "R12"]),
        ("", []),
        ("R1", ["R1"]),
    ]
    
    all_passed = True
    for input_str, expected in test_cases:
        result = expand_designator(input_str)
        status = "✓ PASS" if result == expected else "✗ FAIL"
        if result != expected:
            all_passed = False
        print(f"{status}: expand_designator('{input_str}')")
        print(f"  期望: {expected}")
        print(f"  实际: {result}")
        print()
    
    return all_passed


def test_count_designators():
    """测试位号数量统计功能"""
    print("=" * 60)
    print("测试位号数量统计功能")
    print("=" * 60)
    
    test_cases = [
        ("R1-R3", 3),
        ("R1~R5", 5),
        ("C1-C10", 10),
        ("R1,R2,R3", 3),
        ("U1-U4,C1-C3", 7),
        ("", 0),
        ("R1", 1),
    ]
    
    all_passed = True
    for input_str, expected in test_cases:
        result = count_designators(input_str)
        status = "✓ PASS" if result == expected else "✗ FAIL"
        if result != expected:
            all_passed = False
        print(f"{status}: count_designators('{input_str}') = {result} (期望: {expected})")
    
    print()
    return all_passed


def test_extract_package_type():
    """测试封装类型提取功能"""
    print("=" * 60)
    print("测试封装类型提取功能")
    print("=" * 60)
    
    test_cases = [
        ("贴片电阻 0805 1KΩ ±5%", "0805"),
        ("贴片电容 0603 10uF 16V", "0603"),
        ("IC芯片 SOT-23-5 稳压器", "SOT-23"),
        ("MOSFET SOP-8 N沟道", "SOP-8"),
        ("连接器 USB-A 母座", "USB-A"),
        ("LED灯 1206 红色", "1206"),
        ("芯片 LQFP-48 MCU", "LQFP-48"),
        ("二极管 SOD-123", "SOD-123"),
        ("普通电阻 1K", ""),
        ("", ""),
    ]
    
    all_passed = True
    for input_str, expected in test_cases:
        result = extract_package_type(input_str)
        status = "✓ PASS" if result == expected else "✗ FAIL"
        if result != expected:
            all_passed = False
        print(f"{status}: extract_package_type('{input_str}')")
        print(f"  期望: '{expected}'")
        print(f"  实际: '{result}'")
        print()
    
    return all_passed


def test_parse_bom():
    """测试BOM文件解析"""
    print("=" * 60)
    print("测试BOM文件解析")
    print("=" * 60)
    
    from app import parse_bom
    
    # 测试示例文件
    test_files = [
        'GC5016.xlsx',
    ]
    
    for file_path in test_files:
        if os.path.exists(file_path):
            print(f"\n测试文件: {file_path}")
            file_ext = file_path.rsplit('.', 1)[1].lower()
            data, error = parse_bom(file_path, file_ext)
            
            if error:
                print(f"✗ FAIL: {error}")
                return False
            else:
                print(f"✓ PASS: 成功解析 {len(data)} 条记录")
                
                # 显示前3条记录
                print("\n前3条记录:")
                for i, item in enumerate(data[:3]):
                    print(f"\n记录 {i+1}:")
                    print(f"  序号: {item['序号']}")
                    print(f"  类型: {item['类型']}")
                    print(f"  名称: {item['名称']}")
                    print(f"  值: {item['值']}")
                    print(f"  封装类型: {item['封装类型']}")
                    print(f"  位号: {item['位号']}")
                    print(f"  位号(展开): {item['位号(展开)'][:50]}..." if len(item['位号(展开)']) > 50 else f"  位号(展开): {item['位号(展开)']}")
                    print(f"  数量: {item['数量']}")
                    print(f"  实际数量: {item['实际数量']}")
                    print(f"  数量差异: {item['数量差异']}")
                
                # 统计数量差异的记录
                mismatch_count = sum(1 for item in data if item['数量差异'] == '是')
                print(f"\n数量不一致的记录: {mismatch_count} 条")
                
                return True
        else:
            print(f"跳过: 文件不存在 {file_path}")
    
    return True


def main():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("BOM导出功能测试")
    print("=" * 60 + "\n")
    
    results = []
    
    # 测试位号分离
    results.append(("位号分离", test_expand_designator()))
    
    # 测试位号数量统计
    results.append(("位号数量统计", test_count_designators()))
    
    # 测试封装类型提取
    results.append(("封装类型提取", test_extract_package_type()))
    
    # 测试BOM解析
    results.append(("BOM文件解析", test_parse_bom()))
    
    # 汇总结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    for name, passed in results:
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"{status}: {name}")
    
    all_passed = all(passed for _, passed in results)
    print("\n" + "=" * 60)
    if all_passed:
        print("所有测试通过！✓")
    else:
        print("部分测试失败！✗")
    print("=" * 60 + "\n")
    
    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(main())
