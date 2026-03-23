#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分析特定BOM文件 Rep_1IN4_V5.3AC.xlsx 的格式
"""

import pandas as pd

file_path = 'BomExample/Rep_1IN4_V5.3AC.xlsx'

try:
    df = pd.read_excel(file_path, header=None)
    
    print(f"文件: {file_path}")
    print(f"总行数: {len(df)}, 总列数: {len(df.columns)}")
    print("\n前15行原始数据:")
    print("=" * 100)
    
    for idx in range(min(15, len(df))):
        row = df.iloc[idx]
        row_data = [str(x) if pd.notna(x) else '' for x in row]
        print(f"行{idx}: {row_data}")
    
    print("\n" + "=" * 100)
    print("\n分析表头:")
    
    # 检查每一行是否可能是表头
    for idx in range(min(10, len(df))):
        row = df.iloc[idx]
        row_text = ' '.join([str(x).lower() for x in row if pd.notna(x)])
        
        # 检查关键词
        keywords = ['序号', '名称', '规格', '位号', '数量', 'no', 'name', 'qty', 'item']
        found = [k for k in keywords if k in row_text]
        
        if found:
            print(f"行{idx} 可能包含表头关键词: {found}")
            print(f"  内容: {[str(x) for x in row if pd.notna(x)]}")
    
except Exception as e:
    print(f"错误: {str(e)}")
