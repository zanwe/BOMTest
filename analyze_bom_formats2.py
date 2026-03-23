#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分析BomExample文件夹中不同BOM文件的格式 - 详细分析表头
"""

import pandas as pd
import os
import re

# 列名关键词映射
COLUMN_KEYWORDS = {
    '序号': ['序号', '项次', 'No', 'NO', 'no', '编号', 'Item', 'item', '序号\n'],
    '名称': ['名称', '物料名称', '品名', 'Name', 'name', '元件名称', '物料', '名称\n'],
    '规格参数': ['规格参数', '规格', '型号', 'Model', 'model', '描述', 'Description', '参数', '值', 'Value', '规格\n', '型号\n'],
    '位号': ['位号', '位置', 'Designator', 'designator', 'Ref', 'ref', 'Reference', '位号\n', '位置\n', '位号(展开)'],
    '数量': ['数量', '用量', 'Qty', 'qty', 'QTY', 'Quantity', 'quantity', '数量\n'],
    '备注': ['备注', 'Note', 'note', '说明', '注释', '备注\n']
}

def identify_columns(header_row):
    """根据表头内容识别列含义"""
    mapping = {}
    used_indices = set()
    
    for col_idx, cell_value in enumerate(header_row):
        if pd.isna(cell_value):
            continue
        
        cell_str = str(cell_value).strip()
        
        for standard_name, keywords in COLUMN_KEYWORDS.items():
            if standard_name in mapping:
                continue
            
            for keyword in keywords:
                if keyword in cell_str or cell_str in keyword:
                    mapping[standard_name] = col_idx
                    used_indices.add(col_idx)
                    break
    
    return mapping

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
        
        # 尝试找到表头行（通常包含"序号"、"名称"等关键词）
        header_row_idx = None
        for idx in range(min(15, len(df))):
            row = df.iloc[idx]
            row_text = ' '.join([str(x) for x in row if pd.notna(x)])
            
            # 检查是否包含表头关键词
            if any(keyword in row_text for keyword in ['序号', '名称', '规格', '位号', '数量']):
                header_row_idx = idx
                break
        
        if header_row_idx is not None:
            print(f"\n发现表头行: 第{header_row_idx}行")
            header_row = df.iloc[header_row_idx]
            print(f"表头内容: {[str(x) for x in header_row if pd.notna(x)]}")
            
            # 识别列映射
            col_mapping = identify_columns(header_row)
            print(f"\n列映射识别结果:")
            for name, idx in col_mapping.items():
                print(f"  {name} -> 列{idx}: {header_row[idx]}")
            
            # 显示数据示例
            print(f"\n数据示例（第{header_row_idx+1}行开始）:")
            for i in range(header_row_idx + 1, min(header_row_idx + 4, len(df))):
                row = df.iloc[i]
                print(f"  行{i}:")
                for col_name, col_idx in col_mapping.items():
                    value = row[col_idx] if col_idx < len(row) else ''
                    print(f"    {col_name}: {value}")
        else:
            print("未找到表头行")
        
    except Exception as e:
        print(f"分析出错: {str(e)}")

def main():
    bom_dir = 'BomExample'
    
    if not os.path.exists(bom_dir):
        print(f"目录不存在: {bom_dir}")
        return
    
    files = [f for f in os.listdir(bom_dir) if f.endswith(('.xlsx', '.xls', '.csv'))]
    print(f"找到 {len(files)} 个BOM文件")
    
    # 分析所有文件
    for file in sorted(files):
        file_path = os.path.join(bom_dir, file)
        analyze_file(file_path)

if __name__ == '__main__':
    main()
