#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试智能BOM解析功能
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import expand_designator, find_header_row, identify_columns, parse_bom
import pandas as pd

def test_expand_designator():
    """测试增强的位号分离功能"""
    print("=" * 60)
    print("测试位号分离功能（支持多种分隔符）")
    print("=" * 60)
    
    test_cases = [
        # 基本范围
        ("R1-R3", ["R1", "R2", "R3"]),
        ("R1~R3", ["R1", "R2", "R3"]),
        # 中英文逗号
        ("R1,R2,R3", ["R1", "R2", "R3"]),
        ("R1，R2，R3", ["R1", "R2", "R3"]),
        # 中文顿号
        ("R1、R2、R3", ["R1", "R2", "R3"]),
        # 空格
        ("R1 R2 R3", ["R1", "R2", "R3"]),
        # 混合分隔符
        ("R1-R3,C1、C2 U1 U2", ["R1", "R2", "R3", "C1", "C2", "U1", "U2"]),
        # 分号
        ("R1;R2;R3", ["R1", "R2", "R3"]),
        ("R1；R2；R3", ["R1", "R2", "R3"]),
        # 换行符
        ("R1\nR2\nR3", ["R1", "R2", "R3"]),
        # 制表符
        ("R1\tR2\tR3", ["R1", "R2", "R3"]),
        # 复杂组合
        ("R1-R3、C1-C2，U1", ["R1", "R2", "R3", "C1", "C2", "U1"]),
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


def test_header_detection():
    """测试表头行检测"""
    print("=" * 60)
    print("测试智能表头行检测")
    print("=" * 60)
    
    # 模拟不同格式的表头
    test_data = [
        # 格式1: 标准表头在第4行
        {
            'data': [
                ['公司名', '', ''],
                ['物料表', '', ''],
                ['产品名称', 'xxx', ''],
                ['序号', '名称', '规格', '位号', '数量'],
                ['1', 'IC', 'xxx', 'U1', '1'],
            ],
            'expected': 3
        },
        # 格式2: 表头在第0行
        {
            'data': [
                ['No', 'Name', 'Spec', 'Ref', 'Qty'],
                ['1', 'IC', 'xxx', 'U1', '1'],
            ],
            'expected': 0
        },
    ]
    
    all_passed = True
    for i, test in enumerate(test_data):
        df = pd.DataFrame(test['data'])
        result = find_header_row(df)
        expected = test['expected']
        status = "✓ PASS" if result == expected else "✗ FAIL"
        if result != expected:
            all_passed = False
        print(f"{status}: 测试用例{i+1} - 检测到表头行{result} (期望: {expected})")
    
    print()
    return all_passed


def test_column_identification():
    """测试列识别"""
    print("=" * 60)
    print("测试智能列识别")
    print("=" * 60)
    
    # 测试不同表头格式
    test_headers = [
        {
            'header': ['序号', '名称', '规格参数', '位号', '数量'],
            'expected': {'序号': 0, '名称': 1, '规格参数': 2, '位号': 3, '数量': 4}
        },
        {
            'header': ['No', 'Name', 'Model', 'Designator', 'Qty'],
            'expected': {'序号': 0, '名称': 1, '规格参数': 2, '位号': 3, '数量': 4}
        },
        {
            'header': ['项次', '物料名称', '型号', '位置', '用量'],
            'expected': {'序号': 0, '名称': 1, '规格参数': 2, '位号': 3, '数量': 4}
        },
    ]
    
    all_passed = True
    for i, test in enumerate(test_headers):
        df = pd.DataFrame([test['header']])
        result = identify_columns(df, 0)
        expected = test['expected']
        
        # 检查关键列是否识别正确
        key_match = all(result.get(k) == v for k, v in expected.items())
        status = "✓ PASS" if key_match else "✗ FAIL"
        if not key_match:
            all_passed = False
        
        print(f"{status}: 测试用例{i+1}")
        print(f"  表头: {test['header']}")
        print(f"  识别结果: {result}")
        print()
    
    return all_passed


def test_parse_different_formats():
    """测试解析不同格式的BOM文件"""
    print("=" * 60)
    print("测试解析不同格式的BOM文件")
    print("=" * 60)
    
    bom_dir = 'BomExample'
    if not os.path.exists(bom_dir):
        print(f"目录不存在: {bom_dir}")
        return True
    
    files = [f for f in os.listdir(bom_dir) if f.endswith(('.xlsx', '.xls', '.csv'))]
    files = [f for f in files if not f.startswith('~$')]  # 排除临时文件
    
    print(f"找到 {len(files)} 个BOM文件\n")
    
    success_count = 0
    fail_count = 0
    
    for file in sorted(files)[:10]:  # 测试前10个文件
        file_path = os.path.join(bom_dir, file)
        print(f"测试: {file}")
        
        try:
            file_ext = file.rsplit('.', 1)[1].lower()
            data, error = parse_bom(file_path, file_ext)
            
            if error:
                print(f"  ✗ FAIL: {error}")
                fail_count += 1
            else:
                print(f"  ✓ PASS: 成功解析 {len(data)} 条记录")
                
                # 显示第一条记录作为示例
                if data:
                    first = data[0]
                    print(f"    示例: {first['名称'][:20]}... | 位号: {first['位号'][:20]}... | 数量匹配: {first['数量匹配']}")
                success_count += 1
                
        except Exception as e:
            print(f"  ✗ ERROR: {str(e)}")
            fail_count += 1
        
        print()
    
    print(f"统计: 成功 {success_count} 个, 失败 {fail_count} 个")
    return fail_count == 0


def main():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("智能BOM解析功能测试")
    print("=" * 60 + "\n")
    
    results = []
    
    # 测试位号分离
    results.append(("位号分离（多种分隔符）", test_expand_designator()))
    
    # 测试表头检测
    results.append(("智能表头检测", test_header_detection()))
    
    # 测试列识别
    results.append(("智能列识别", test_column_identification()))
    
    # 测试解析不同格式
    results.append(("解析不同格式BOM", test_parse_different_formats()))
    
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
