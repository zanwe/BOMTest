import pandas as pd

# 读取BOM文件
df = pd.read_excel('GC5016.xlsx')

print("BOM文件前20行内容:")
print(df.head(20))
print("\n" + "="*80 + "\n")
print("BOM文件列名:")
print(df.columns.tolist())
print("\n" + "="*80 + "\n")
print("BOM文件形状(行数, 列数):", df.shape)
print("\n" + "="*80 + "\n")
print("BOM文件信息:")
df.info()