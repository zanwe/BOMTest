from flask import Flask, render_template, request, send_file, jsonify
import os
import pandas as pd
from io import BytesIO
import re
import logging
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB
app.config['UPLOAD_FOLDER'] = 'uploads'

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bom_export.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 确保上传文件夹存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# 允许的文件扩展名
ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# 元件识别规则库（按优先级排序）
# prefixes: 位号开头的字母前缀
# keywords: 名称或规格中包含的关键字
COMPONENT_RULES = [
    ('PCB', {'prefixes': [], 'keywords': ['pcb', '印制板', '电路板', '线路板']}),
    ('IC', {'prefixes': ['U', 'IC', 'N'], 'keywords': ['ic', '芯片', '集成电路', 'mcu', 'cpu', 'fpga', 'dsp', '主控']}),
    ('电阻', {'prefixes': ['R', 'RN'], 'keywords': ['电阻', 'resistor', '排阻', '电阻网络']}),
    ('电容', {'prefixes': ['C', 'CP'], 'keywords': ['电容', 'capacitor', '电容阵列', 'e.cap']}),
    ('电感', {'prefixes': ['L', 'FB', 'BEAD'], 'keywords': ['电感', 'inductor', '磁珠', 'ferrite bead', '贴片电感']}),
    ('二极管', {'prefixes': ['D', 'ZD', 'LED'], 'keywords': ['二极管', 'diode', 'led', '稳压管', '发光二极管']}),
    ('三极管', {'prefixes': ['Q'], 'keywords': ['三极管', 'transistor', 'bjt', 'mosfet', 'mos管']}),
    ('TVS', {'prefixes': ['D', 'TVS'], 'keywords': ['tvs', '瞬态抑制']}),
    ('晶振', {'prefixes': ['Y', 'X'], 'keywords': ['晶振', 'oscillator', '晶体']}),
    ('连接器', {'prefixes': ['J', 'P', 'CN', 'CON', 'JP', 'SD', 'USB'], 'keywords': ['连接器', 'connector', '插座', '插头', '接口', '排针', '端子', '卡座', 'socket']}),
    ('开关', {'prefixes': ['SW', 'KEY', 'S'], 'keywords': ['开关', 'switch', '按键']}),
    ('保险丝', {'prefixes': ['F', 'FUSE'], 'keywords': ['保险丝', 'fuse']}),
    ('变压器', {'prefixes': ['T'], 'keywords': ['变压器', 'transformer']}),
    ('继电器', {'prefixes': ['K'], 'keywords': ['继电器', 'relay']})
]

# 封装类型识别模式
PACKAGE_PATTERNS = [
    r'\b(SOT-?\d+L?)\b',
    r'\b(SOP-?\d+L?)\b',
    r'\b(SSOP-?\d+L?)\b',
    r'\b(TSSOP-?\d+L?)\b',
    r'\b(QFP-?\d+L?)\b',
    r'\b(LQFP-?\d+L?)\b',
    r'\b(TQFP-?\d+L?)\b',
    r'\b(QFN-?\d+L?)\b',
    r'\b(BGA-?\d+)\b',
    r'\b(SOIC-?\d+)\b',
    r'\b(DIP-?\d+)\b',
    r'\b(TO-?\d+[A-Z]?)\b',
    r'\b(SOD-?\d+)\b',
    r'\b(0201)\b',
    r'\b(0402)\b',
    r'\b(0603)\b',
    r'\b(0805)\b',
    r'\b(1206)\b',
    r'\b(1210)\b',
    r'\b(1812)\b',
    r'\b(2010)\b',
    r'\b(2512)\b',
    r'\b(SMA)\b',
    r'\b(SMB)\b',
    r'\b(SMC)\b',
    r'\b(DO-?\d+)\b',
    r'\b(AXIAL-?\d+)\b',
    r'\b(RADIAL-?\d+)\b',
    r'\b(LED-?\d+)\b',
    r'\b(USB-?[A-Z0-9\-]+)\b',
    r'\b(HDMI)\b',
    r'\b(RJ-?45|RJ-?11)\b',
    r'\b(PH-?\d+\.?\d*[A-Z]?)\b',
    r'\b(XH-?\d+\.?\d*[A-Z]?)\b',
    r'\b(间距\d+\.?\d*)\b',
    r'\b(SMD)\b',
]

# 列名关键词映射（用于智能识别列）
COLUMN_KEYWORDS = {
    '序号': ['序号', '项次', 'no', '编号', 'item', 'id', 'sn'],
    '名称': ['名称', '物料名称', '品名', 'name', '元件名称', '物料', 'description', '零件名称', '材料名称'],
    '规格参数': ['规格参数', '规格', '型号', 'model', '描述', '参数', '值', 'value', '规格描述', '规格型号', '规格（mm）'],
    '位号': ['位号', '位置', 'designator', 'ref', 'reference', 'location', '位置号', '零件位置', '位号(ref des)'],
    '数量': ['数量', '用量', 'qty', 'quantity', '单位用量'],
    '品牌': ['品牌', '厂商', 'brand', 'manufacturer', '厂家', '品牌/厂商'],
    '单位': ['单位', 'unit'],
    '封装': ['封装', 'package', '型号封装/图号'],
    '备注': ['备注', 'note', '说明', '注释', 'remarks']
}


def extract_tolerance(name, spec):
    """
    提取精度信息（如 1%, ±5%, 0.1% 等）
    """
    text = (str(name) + " " + str(spec)).upper()
    # 匹配带百分号的精度，如 1%, 5%, ±1%, +-5%, 0.1% 等
    match = re.search(r'([±\+-]?\s*\d+\.?\d*\s*%)', text)
    if match:
        return match.group(1).replace(' ', '')
    return ''

def extract_core_value(name, spec, comp_type):
    """
    根据元件类型从名称和规格中提取核心“值”
    电阻：提取阻值 (如 10K, 100R)
    电容：提取容值和耐压 (如 10uF/16V, 100nF)
    电感：提取感值 (如 10uH)
    IC：提取型号 (如 STM32F407VGT6)
    其他：尝试提取型号或保留名称关键部分
    """
    text = (str(name) + " " + str(spec)).upper()
    
    if comp_type == 'PCB':
        return ""
    
    if comp_type == '电阻':
        # 匹配阻值，如 10K, 4.7K, 100R, 0.2R, 10M
        res_match = re.search(r'(\d+\.?\d*[KkMmRrΩ]+)', text)
        if res_match:
            return res_match.group(1)
        # 兜底匹配无单位数字
        res_match = re.search(r'(\d+\.?\d*)', text)
        if res_match:
            return res_match.group(1)
            
    elif comp_type == '电容':
        # 匹配容值和耐压，如 10UF/16V, 100NF, 10UF 25V
        cap_match = re.search(r'(\d+\.?\d*[UuNnPpfF]{1,2})\s*([/\s]?\d+V)?', text)
        if cap_match:
            val = cap_match.group(1)
            volt = cap_match.group(2).replace('/', '').strip() if cap_match.group(2) else ""
            return f"{val}/{volt}" if volt else val
            
    elif comp_type == '电感':
        # 匹配感值，如 10UH, 4.7NH
        ind_match = re.search(r'(\d+\.?\d*[UuNnHh]{1,2})', text)
        if ind_match:
            return ind_match.group(1)
            
    elif comp_type == 'IC':
        # IC 型号通常是字母开头，后面带数字和字母的组合，且较长
        # 尝试排除常见的描述词，提取看起来像型号的部分
        # 这里使用一种启发式方法：找最长的看起来像型号的单词
        words = re.findall(r'[A-Z0-9\-]{4,}', text)
        if words:
            # 排除掉常见的非型号大写词
            exclude = ['ROHS', 'LQFP', 'SOP', 'TSSOP', 'QFN', 'BGA', 'PACKAGE']
            filtered = [w for w in words if w not in exclude]
            if filtered:
                return max(filtered, key=len)
    
    # 如果是二极管、三极管等，也尝试寻找型号
    if comp_type in ['二极管', '三极管', 'MOS管', 'TVS', '稳压管']:
        words = re.findall(r'[A-Z0-9\-]{3,}', text)
        if words:
            exclude = ['ROHS', 'SOT-23', 'SOD-123', 'SMA', 'SMB', 'SMC', 'LED', 'DIODE']
            filtered = [w for w in words if w not in exclude]
            if filtered:
                return max(filtered, key=len)

    # 默认处理：如果无法精准提取，则返回名称或规格的前一部分
    if pd.notna(name) and str(name).strip():
        return str(name).split()[0]
    return str(spec).split()[0] if pd.notna(spec) else "未知"


def identify_component_type(name, spec, ref):
    """
    智能识别元件类型
    优先级：位号前缀 > 强关键字匹配
    """
    text = (str(name) + " " + str(spec)).lower()
    ref = str(ref).upper().strip()
    
    # 1. 尝试从位号识别 (最精准)
    if ref:
        # 提取位号前缀 (如 R123 -> R, ANT1 -> ANT, CN1 -> CN, SD1 -> SD)
        prefix_match = re.match(r'^([A-Z]+)', ref)
        if prefix_match:
            prefix = prefix_match.group(1)
            # 优先匹配较长的前缀 (如 ZD 优于 D)
            matching_types = []
            for comp_type, rules in COMPONENT_RULES:
                if prefix in rules['prefixes']:
                    matching_types.append((comp_type, len(prefix)))
            
            if matching_types:
                # 按前缀长度降序排序，取最长匹配
                matching_types.sort(key=lambda x: x[1], reverse=True)
                return matching_types[0][0]

    # 2. 尝试从关键字识别
    for comp_type, rules in COMPONENT_RULES:
        for keyword in rules['keywords']:
            # 关键字匹配需要注意：避免单字误杀
            if len(keyword) == 1:
                # 单个字母关键字不参与文本内容匹配，只用于前缀匹配（已在上面处理）
                continue
            if keyword.lower() in text:
                return comp_type
                
    return '其他'


def extract_package_type(value_str):
    """
    从规格参数中提取封装类型
    """
    if pd.isna(value_str):
        return ''
    
    value_str = str(value_str).upper()
    packages = []
    
    for pattern in PACKAGE_PATTERNS:
        matches = re.findall(pattern, value_str, re.IGNORECASE)
        packages.extend(matches)
    
    # 去重并保持顺序
    seen = set()
    unique_packages = []
    for pkg in packages:
        pkg_upper = pkg.upper()
        if pkg_upper not in seen:
            seen.add(pkg_upper)
            unique_packages.append(pkg)
    
    return ','.join(unique_packages) if unique_packages else ''


def expand_designator(designator_str):
    """
    位号分离处理：将包含连字符("-")和波浪号("~")的位号格式
    分离为连续的单个位号列表
    支持中英文逗号、顿号、斜杠、空格等多种分隔符
    例如：
      - R1-R3 或 R1~R3 -> ['R1', 'R2', 'R3']
      - R7/R8 -> ['R7', 'R8']
      - R4-2, R4-5 -> ['R4-2', 'R4-5'] (带连字符的独立位号，不展开)
    """
    if not designator_str or pd.isna(designator_str):
        return []
    
    designator_str = str(designator_str).strip()
    if not designator_str:
        return []
    
    result = []
    # 支持中英文逗号、顿号、斜杠、点号、空格、制表符、换行符等多种分隔符
    parts = re.split(r'[,，、/／;；\.\u3002\uff0e\s\t\n\r]+', designator_str)
    
    for part in parts:
        part = part.strip()
        if not part:
            continue
        
        # 检查是否包含范围分隔符 (- 或 ~)
        # 范围格式：前缀+数字-前缀+数字，如 R1-R3
        # 注意：R4-5 这种应该作为独立位号，不是范围
        range_match = re.match(r'^([A-Za-z]+)(\d+)[\-~]([A-Za-z]*)(\d+)$', part)
        
        if range_match:
            prefix1 = range_match.group(1)
            start_num = int(range_match.group(2))
            prefix2 = range_match.group(3)
            end_num = int(range_match.group(4))
            
            # 如果第二个前缀为空，使用第一个前缀
            if not prefix2:
                prefix2 = prefix1
            
            # 判断是否为真正的范围：
            # 1. 前缀必须一致
            # 2. 必须是递增范围（end_num > start_num）
            # 3. 范围跨度至少为2（至少3个元素），如 R1-R3 跨度为2
            # 4. 如果 start_num 是1位数且 end_num 也是1位数，可能是 R4-5 这种位号
            # 5. 如果 start_num >= 10，更可能是范围（如 R10-R12）
            # 6. 如果 end_num <= 3，更可能是范围（如 R1-R3）
            
            span = end_num - start_num
            
            # 是范围的条件：
            # - 前缀一致
            # - 递增
            # - 跨度 >= 2 (至少3个连续位号)
            # - 或者 start_num 很小 (1-3) 且跨度 >= 1
            is_valid_range = (
                prefix1.upper() == prefix2.upper() and 
                end_num > start_num and 
                (span >= 2 or (start_num <= 3 and span >= 1))
            )
            
            # 特殊情况：如果 start_num 是1位数且 end_num 也是1位数，且跨度为1
            # 如 R4-5，这可能是独立位号，不是范围
            if prefix1.upper() == prefix2.upper() and start_num >= 4 and end_num <= 9 and span == 1:
                is_valid_range = False
            
            if is_valid_range:
                # 生成连续的位号
                for num in range(start_num, end_num + 1):
                    result.append(f'{prefix1}{num}')
            else:
                # 不是有效范围，保留原始格式作为独立位号
                result.append(part)
        else:
            # 不是范围格式，直接添加
            result.append(part)
    
    return result


def count_designators(designator_str):
    """
    计算位号的实际数量（展开后的数量）
    """
    expanded = expand_designator(designator_str)
    return len(expanded)


def find_header_row(df):
    """
    智能查找表头行
    根据行内容判断是否包含表头关键词
    """
    for idx in range(min(20, len(df))):  # 扩大搜索范围到前20行
        row = df.iloc[idx]
        row_text = ' '.join([str(x).lower() for x in row if pd.notna(x)])
        
        # 检查是否包含关键表头词
        header_keywords = ['序号', '名称', '规格', '位号', '数量', 'no', 'name', 'qty', 'item', '料号', '位置']
        match_count = sum(1 for keyword in header_keywords if keyword in row_text)
        
        # 如果匹配到2个或以上关键词，或者是包含特定行业关键词，认为是表头行
        if match_count >= 2:
            return idx
    
    # 如果没找到明显表头，但列数较多，可能第0行就是表头
    if len(df.columns) >= 4:
        return 0
        
    return 0


def identify_columns(df, header_row_idx):
    """
    根据表头内容智能识别列含义
    返回列名到列索引的映射
    """
    if header_row_idx >= len(df):
        return {}
    
    header_row = df.iloc[header_row_idx]
    mapping = {}
    used_indices = set()
    
    for col_idx, cell_value in enumerate(header_row):
        if pd.isna(cell_value):
            continue
        
        cell_str = str(cell_value).strip().lower()
        
        for standard_name, keywords in COLUMN_KEYWORDS.items():
            if standard_name in mapping:
                continue
            
            for keyword in keywords:
                if keyword.lower() in cell_str:
                    mapping[standard_name] = col_idx
                    used_indices.add(col_idx)
                    break
    
    return mapping


def analyze_column_content(df, data_start_row):
    """
    通过分析列的内容来辅助识别列含义
    """
    if data_start_row >= len(df):
        return {}
    
    content_analysis = {}
    
    for col_idx in range(len(df.columns)):
        values = []
        for row_idx in range(data_start_row, min(data_start_row + 20, len(df))):
            try:
                val = df.iloc[row_idx, col_idx]
                if pd.notna(val):
                    values.append(str(val))
            except:
                continue
        
        if not values:
            continue
        
        # 分析是否为位号列（包含类似R1, C1, U1, CN1, LED1等格式）
        ref_pattern = re.compile(r'^[A-Za-z]{1,6}\d+([,，、/\.\u3002\uff0e\s]|$)')
        ref_matches = sum(1 for v in values if ref_pattern.match(str(v)))
        if ref_matches >= len(values) * 0.3:
            content_analysis['位号'] = col_idx
            continue
        
        # 分析是否为数量列（主要是数字）
        num_count = 0
        for v in values:
            try:
                float(str(v).strip())
                num_count += 1
            except:
                pass
        if num_count >= len(values) * 0.7:
            content_analysis['数量'] = col_idx
            continue
        
        # 分析是否为序号列（递增数字）
        try:
            nums = [int(float(str(v).strip())) for v in values[:5] if str(v).strip().isdigit() or str(v).replace('.','').isdigit()]
            if len(nums) >= 3 and all(nums[i] < nums[i+1] for i in range(len(nums)-1)):
                content_analysis['序号'] = col_idx
        except:
            pass
    
    return content_analysis


def parse_single_column_line(line):
    """
    解析单列固定宽度格式的BOM行
    格式: [规格参数] [封装] [数量] [位号]
    例如: " 0.2R  1%            LC-1206_R        2    R5, R6"
    """
    if not line or not str(line).strip():
        return None
    
    line = str(line).strip()
    
    # 尝试匹配模式：规格... 封装... 数量 位号
    # 位号通常是 R/C/U 开头加数字，可能有多个用逗号分隔
    # 数量通常是1-3位数字
    
    # 从行尾开始匹配位号（允许逗号/顿号/斜杠/点号等分隔）
    ref_match = re.search(r'([A-Za-z]{1,6}\d+(?:\s*[,，、/／\.\u3002\uff0e]\s*[A-Za-z]{1,6}\d+)*)\s*$', line)
    if ref_match:
        ref = ref_match.group(1).strip()
        line_without_ref = line[:ref_match.start()].strip()
        
        # 匹配数量（位号前的1-3位数字）
        qty_match = re.search(r'(\d{1,3})\s*$', line_without_ref)
        if qty_match:
            qty = qty_match.group(1)
            line_without_qty = line_without_ref[:qty_match.start()].strip()
            
            # 剩下的部分分为规格和封装
            # 封装通常是类似 LC-1206_R, SMD6.3, 1206 这样的格式
            # 优先匹配包含数字的封装格式
            package_match = re.search(r'([A-Za-z]+[-_]?[\w\-*\.]+)\s*$', line_without_qty)
            if package_match:
                package = package_match.group(1)
                spec = line_without_qty[:package_match.start()].strip()
            else:
                package = ''
                spec = line_without_qty
            
            return {
                '规格参数': spec,
                '封装': package,
                '数量': qty,
                '位号': ref
            }
    
    return None


def parse_bom(file_path, file_ext):
    """解析BOM文件 - 智能识别格式"""
    try:
        logger.info(f"开始解析文件: {file_path}")
        
        if file_ext in ['xlsx', 'xls']:
            df = pd.read_excel(file_path, header=None)
        elif file_ext == 'csv':
            # 尝试多种编码
            encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig']
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, header=None, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                return None, '无法解码CSV文件，请检查文件编码'
        else:
            logger.error(f"不支持的文件格式: {file_ext}")
            return None, '不支持的文件格式'

        logger.info(f"文件读取成功，共 {len(df)} 行数据，{len(df.columns)} 列")
        
        # 检测是否为单列固定宽度格式（如 Rep_1IN4_V5.3AC.xlsx）
        is_single_column_format = len(df.columns) == 1
        
        if is_single_column_format:
            logger.info("检测到单列格式，使用固定宽度解析")
            return parse_single_column_bom(df)
        
        # 标准多列表格解析
        # 智能查找表头行
        header_row_idx = find_header_row(df)
        logger.info(f"识别到表头行: 第{header_row_idx}行")
        
        # 识别列映射
        col_mapping = identify_columns(df, header_row_idx)
        logger.info(f"表头识别结果: {col_mapping}")
        
        # 如果关键列（名称、规格、位号、数量）识别不完整，尝试通过内容分析补充
        critical_keys = ['名称', '规格参数', '位号', '数量']
        missing_critical = [k for k in critical_keys if k not in col_mapping]
        
        if missing_critical:
            content_mapping = analyze_column_content(df, header_row_idx + 1)
            for key, val in content_mapping.items():
                if key not in col_mapping:
                    col_mapping[key] = val
            logger.info(f"补充内容分析后: {col_mapping}")
        
        # 设置默认列映射（如果某些列未识别到）
        # 只有在完全没有识别到任何列时才使用极端默认
        if not col_mapping:
            col_mapping = {'序号': 0, '名称': 1, '规格参数': 2, '位号': 3, '数量': 4}
        
        result = []
        seq_counter = 1
        
        # 从表头下一行开始解析数据
        for idx in range(header_row_idx + 1, len(df)):
            try:
                row = df.iloc[idx]
                
                # 检查是否是空行
                if row.isna().all():
                    continue
                
                # 安全获取列数据
                def get_cell_value(row, col_idx, default=''):
                    try:
                        if col_idx is not None and col_idx < len(row):
                            val = row[col_idx]
                            return val if pd.notna(val) else default
                        return default
                    except:
                        return default
                
                # 获取各列数据
                name = get_cell_value(row, col_mapping.get('名称'), '')
                value = get_cell_value(row, col_mapping.get('规格参数'), '')
                ref = get_cell_value(row, col_mapping.get('位号'), '')
                qty = get_cell_value(row, col_mapping.get('数量'), 1)
                brand = get_cell_value(row, col_mapping.get('品牌'), '')
                unit = get_cell_value(row, col_mapping.get('单位'), '')
                pkg_col = get_cell_value(row, col_mapping.get('封装'), '')
                remark = get_cell_value(row, col_mapping.get('备注'), '')
                
                # 如果名称、值、位号都为空，跳过
                if str(name).strip() == '' and str(value).strip() == '' and str(ref).strip() == '':
                    continue
                
                # 过滤掉可能的重复表头行或说明行
                if str(name) == '物料名称' or str(ref) == '位号' or str(name) == '名称':
                    continue

                # 识别元件类型
                comp_type = identify_component_type(name, value, ref)

                if comp_type == 'PCB':
                    if str(remark).strip() == '' and str(ref).strip() != '':
                        remark = ref
                    ref = ''
                
                # 提取核心“值”
                core_value = extract_core_value(name, value, comp_type)
                
                # 提取精度
                tolerance = extract_tolerance(name, value)
                
                # 提取封装类型
                package_type = pkg_col if pkg_col else extract_package_type(str(value) + " " + str(name))
                
                # 处理位号分离
                expanded_refs = expand_designator(ref) if comp_type != 'PCB' else []
                expanded_ref_str = ','.join(expanded_refs) if expanded_refs else ''
                
                # 计算位号实际数量
                actual_qty = len(expanded_refs) if comp_type != 'PCB' else 0
                
                # 处理数量
                try:
                    # 尝试处理类似 "10套" 这样的字符串
                    qty_str = str(qty).replace('套', '').replace('个', '').replace('PCS', '').strip()
                    declared_qty = int(float(qty_str))
                except (ValueError, TypeError):
                    declared_qty = 1
                
                # 检查数量是否匹配
                qty_match = True if comp_type == 'PCB' else (actual_qty == declared_qty if actual_qty > 0 else True)
                
                result.append({
                    '序号': str(seq_counter),
                    '类型': comp_type,
                    '值': core_value,
                    '精度': tolerance,
                    '名称': str(name),
                    '规格参数': str(value),
                    '封装类型': package_type,
                    '位号(展开)': expanded_ref_str,
                    '数量': declared_qty,
                    '数量匹配': '✓' if qty_match else '✗',
                    '品牌': str(brand),
                    '单位': str(unit),
                    '备注': str(remark)
                })
                seq_counter += 1
                
            except Exception as row_error:
                logger.warning(f"处理第 {idx} 行时出错: {str(row_error)}")
                continue

        logger.info(f"解析完成，共提取 {len(result)} 条记录")
        return result, None

    except Exception as e:
        logger.error(f"解析文件时出错: {str(e)}")
        return None, f'解析文件时出错: {str(e)}'


def parse_single_column_bom(df):
    """解析单列固定宽度格式的BOM"""
    result = []
    seq_counter = 1
    
    for idx in range(len(df)):
        try:
            line = df.iloc[idx, 0] if pd.notna(df.iloc[idx, 0]) else ''
            
            parsed = parse_single_column_line(line)
            if parsed:
                spec = parsed['规格参数']
                package = parsed['封装']
                qty = parsed['数量']
                ref = parsed['位号']
                
                # 识别元件类型（从规格参数中识别）
                comp_type = identify_component_type(spec, spec, ref)
                
                # 提取核心“值”
                core_value = extract_core_value(spec, spec, comp_type)
                
                # 提取精度
                tolerance = extract_tolerance(spec, spec)
                
                # 提取封装类型
                package_type = extract_package_type(package + ' ' + spec)
                
                # 处理位号分离
                expanded_refs = expand_designator(ref)
                expanded_ref_str = ','.join(expanded_refs) if expanded_refs else ''
                
                # 计算位号实际数量
                actual_qty = len(expanded_refs)
                
                # 处理数量
                try:
                    declared_qty = int(float(qty))
                except (ValueError, TypeError):
                    declared_qty = 1
                
                # 检查数量是否匹配
                qty_match = actual_qty == declared_qty if actual_qty > 0 else True
                
                result.append({
                    '序号': str(seq_counter),
                    '类型': comp_type,
                    '值': core_value,
                    '精度': tolerance,
                    '名称': spec[:30] if len(spec) > 30 else spec,  # 规格作为名称
                    '规格参数': spec,
                    '封装类型': package_type or package,
                    '位号(展开)': expanded_ref_str,
                    '数量': declared_qty,
                    '数量匹配': '✓' if qty_match else '✗'
                })
                seq_counter += 1
                
        except Exception as row_error:
            logger.warning(f"处理第 {idx} 行时出错: {str(row_error)}")
            continue
    
    logger.info(f"单列格式解析完成，共提取 {len(result)} 条记录")
    return result, None


def merge_designators(designators_str):
    """合并位号（将连续的位号合并为范围格式）"""
    if not designators_str or pd.isna(designators_str):
        return ''

    designators = re.split(r'[,，\s]+', str(designators_str).strip())
    designators = [d.strip() for d in designators if d.strip()]

    if not designators:
        return ''

    # 按前缀和数字分组
    groups = {}
    for d in designators:
        match = re.match(r'([A-Za-z]+)(\d+)', d)
        if match:
            prefix = match.group(1)
            num = int(match.group(2))
            if prefix not in groups:
                groups[prefix] = []
            groups[prefix].append(num)
        else:
            if 'other' not in groups:
                groups['other'] = []
            groups['other'].append(d)

    result = []
    for prefix, nums in groups.items():
        if prefix == 'other':
            result.extend(nums)
            continue

        nums.sort()
        ranges = []
        start = nums[0]
        end = nums[0]

        for num in nums[1:]:
            if num == end + 1:
                end = num
            else:
                if start == end:
                    ranges.append(f'{prefix}{start}')
                else:
                    ranges.append(f'{prefix}{start}-{end}')
                start = num
                end = num

        if start == end:
            ranges.append(f'{prefix}{start}')
        else:
            ranges.append(f'{prefix}{start}-{end}')

        result.extend(ranges)

    return ','.join(result)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        logger.warning("上传请求中没有文件")
        return jsonify({'error': '没有选择文件'}), 400

    file = request.files['file']
    if file.filename == '':
        logger.warning("上传的文件名为空")
        return jsonify({'error': '没有选择文件'}), 400

    if not allowed_file(file.filename):
        logger.warning(f"不支持的文件格式: {file.filename}")
        return jsonify({'error': '不支持的文件格式，请上传CSV、XLSX或XLS文件'}), 400

    try:
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        logger.info(f"文件已保存: {file_path}")

        file_ext = filename.rsplit('.', 1)[1].lower()
        data, error = parse_bom(file_path, file_ext)

        os.remove(file_path)
        logger.info(f"临时文件已删除: {file_path}")

        if error:
            return jsonify({'error': error}), 400

        return jsonify({'data': data})

    except Exception as e:
        logger.error(f"上传文件时出错: {str(e)}")
        return jsonify({'error': f'上传文件时出错: {str(e)}'}), 500


@app.route('/export', methods=['POST'])
def export_data():
    try:
        data = request.json.get('data', [])
        format_type = request.json.get('format', 'csv')
        export_mode = request.json.get('mode', 'normal')  # normal 或 expanded

        if not data:
            logger.warning("导出请求中没有数据")
            return jsonify({'error': '没有可导出的数据'}), 400

        logger.info(f"开始导出数据，格式: {format_type}, 模式: {export_mode}, 记录数: {len(data)}")

        # 根据导出模式处理数据
        if export_mode == 'expanded':
            # 展开模式：每个位号一行
            expanded_data = []
            for item in data:
                expanded_refs = expand_designator(item.get('位号(展开)', ''))
                if expanded_refs:
                    for ref in expanded_refs:
                        expanded_item = item.copy()
                        expanded_item['位号(展开)'] = ref
                        expanded_data.append(expanded_item)
                else:
                    expanded_data.append(item)
            df = pd.DataFrame(expanded_data)
        else:
            df = pd.DataFrame(data)

        output = BytesIO()
        
        if format_type == 'csv':
            df.to_csv(output, index=False, encoding='utf-8-sig')
            mimetype = 'text/csv'
            filename = 'bom_export.csv'
        else:
            # 使用ExcelWriter来设置列宽
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='BOM数据')
                worksheet = writer.sheets['BOM数据']
                
                # 自动调整列宽
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
            
            mimetype = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            filename = 'bom_export.xlsx'

        output.seek(0)
        logger.info(f"导出完成: {filename}")

        return send_file(
            output,
            mimetype=mimetype,
            as_attachment=True,
            download_name=filename
        )

    except Exception as e:
        logger.error(f"导出文件时出错: {str(e)}")
        return jsonify({'error': f'导出文件时出错: {str(e)}'}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
