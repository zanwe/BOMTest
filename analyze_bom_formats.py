#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分析BomExample文件夹中不同BOM文件的格式
"""

import pandas as pd
import os
import re

def analyze_file(file_path):
    """分析单个BOM文件的结构"""
    print(f"\n{'='*80}")
    print(f"文件: {os.path.basename(file_path)}")
    print('='*80)
    
    try:
        file_ext = file_path.rsplit('.', 1)[1].lower()
        if file_ext in ['xlsx', 'xls']:
            df = pd.read_excel(file_path, header=None)
        elif file_ext == 'csv':
            df = pd.read_csv(file_path, header=None, encoding='utf-8')
        else:
            print(f"不支持的格式: {file_ext}")
            return
        
        print(f"总行数: {len(df)}, 总列数: {len(df.columns)}")
        print(f"\n前10行原始数据:")
        print(df.head(10).to_string())
        
        # 尝试找到表头行
        print(f"\n分析可能的表头行...")
        for idx in range(min(10, len(df))):
            row = df.iloc[idx]
            row_str = ' | '.join([str(x) for x in row if pd.notna(x)])
            print(f"  行{idx}: {row_str[:100]}")
        
    except Exception as e:
        print(f"分析出错: {str(e)}")

def main():
    bom_dir = 'BomExample'
    
    if not os.path.exists(bom_dir):
        print(f"目录不存在: {bom_dir}")
        return
    
    files = [f for f in os.listdir(bom_dir) if f.endswith(('.xlsx', '.xls', '.csv'))]
    print(f"找到 {len(files)} 个BOM文件")
    
    # 分析前5个文件
    for file in sorted(files)[:5]:
        file_path = os.path.join(bom_dir, file)
        analyze_file(file_path)

if __name__ == '__main__':
    main()
