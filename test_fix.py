#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试位号分离功能修正
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import expand_designator

test_cases = [
    # 截图中的问题案例 - 带连字符的独立位号应该保留
    ('R4-2,R5-2, R4-4, R4-5,', ['R4-2', 'R5-2', 'R4-4', 'R4-5']),
    # 真正的范围应该展开
    ('R1-R3', ['R1', 'R2', 'R3']),
    ('U1-U4', ['U1', 'U2', 'U3', 'U4']),
    ('C1-C10', ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10']),
    # 带连字符的独立位号应该保留（4-9之间的数字组合，跨度为1）
    ('R4-5', ['R4-5']),
    ('R5-2', ['R5-2']),
    ('R4-2', ['R4-2']),
    # 斜杠分隔
    ('R7/R8', ['R7', 'R8']),
    # 混合情况
    ('R1-R3,R4-5', ['R1', 'R2', 'R3', 'R4-5']),
    ('R4-2,R4-5', ['R4-2', 'R4-5']),
]

print('测试位号分离功能修正：')
print('=' * 70)
all_pass = True
for input_str, expected in test_cases:
    result = expand_designator(input_str)
    status = '✓' if result == expected else '✗'
    if result != expected:
        all_pass = False
    print(f'{status} 输入: "{input_str}"')
    print(f'  期望: {expected}')
    print(f'  实际: {result}')
    print()

print('=' * 70)
print('全部通过!' if all_pass else '有测试失败!')
