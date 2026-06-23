"""
将 需求分析文档.md 转换为格式完整的 Word 文档。
运行方式：python convert_to_docx.py
"""
import re
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()

# ── 全局样式设置 ──
style = doc.styles['Normal']
font = style.font
font.name = '微软雅黑'
font.size = Pt(10.5)
style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

# 页边距
for section in doc.sections:
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)


def set_cell_shading(cell, color):
    """设置单元格背景色"""
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), color)
    shading.set(qn('w:val'), 'clear')
    cell._tc.get_or_add_tcPr().append(shading)


def add_heading_styled(text, level):
    """添加标题并设置样式"""
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.name = '微软雅黑'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    return h


def add_para(text, bold=False, italic=False, font_size=None, color=None, alignment=None):
    """添加段落"""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.name = '微软雅黑'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    if font_size:
        run.font.size = Pt(font_size)
    if color:
        run.font.color.rgb = RGBColor(*color)
    if alignment is not None:
        p.alignment = alignment
    return p


def add_code_block(text):
    """添加代码块（灰色背景段落）"""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(1)
    run = p.add_run(text)
    run.font.name = 'Consolas'
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(50, 50, 50)
    # 灰色背景
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), 'F0F0F0')
    shading.set(qn('w:val'), 'clear')
    p._element.get_or_add_pPr().append(shading)
    return p


def add_table(headers, rows):
    """添加带样式的表格"""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # 表头
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ''
        run = cell.paragraphs[0].add_run(h)
        run.bold = True
        run.font.name = '微软雅黑'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(255, 255, 255)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_shading(cell, '4472C4')

    # 数据行
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = table.rows[r + 1].cells[c]
            cell.text = ''
            run = cell.paragraphs[0].add_run(str(val))
            run.font.name = '微软雅黑'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
            run.font.size = Pt(9)
            if r % 2 == 1:
                set_cell_shading(cell, 'F2F7FB')

    doc.add_paragraph()  # 表后空行
    return table


def parse_markdown_to_docx(md_text):
    """解析 Markdown 文本并生成 Word 文档"""
    lines = md_text.split('\n')
    i = 0
    in_code_block = False
    code_lines = []
    in_table = False
    table_lines = []
    in_quote = False

    while i < len(lines):
        line = lines[i]

        # ── 代码块 ──
        if line.strip().startswith('```'):
            if in_code_block:
                add_code_block('\n'.join(code_lines))
                code_lines = []
                in_code_block = False
            else:
                in_code_block = True
            i += 1
            continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        # ── 引用块 ──
        if line.strip().startswith('>'):
            quote_text = line.strip()[1:].strip()
            # 处理连续引用行
            while i + 1 < len(lines) and lines[i + 1].strip().startswith('>'):
                i += 1
                quote_text += ' ' + lines[i].strip()[1:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1)
            run = p.add_run(quote_text)
            run.font.name = '微软雅黑'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(100, 100, 100)
            run.italic = True
            i += 1
            continue

        # ── 表格 ──
        if '|' in line and line.strip().startswith('|'):
            if not in_table:
                in_table = True
                table_lines = []
            table_lines.append(line)
            # 检查下一行是否还是表格
            if i + 1 < len(lines) and '|' in lines[i + 1] and lines[i + 1].strip().startswith('|'):
                i += 1
                continue
            else:
                # 解析表格
                if len(table_lines) >= 2:
                    # 第一行是表头
                    header_cells = [c.strip() for c in table_lines[0].split('|')[1:-1]]
                    # 跳过分隔行（第二行）
                    data_rows = []
                    for tl in table_lines[2:]:
                        cells = [c.strip() for c in tl.split('|')[1:-1]]
                        data_rows.append(cells)
                    if header_cells and data_rows:
                        add_table(header_cells, data_rows)
                in_table = False
                table_lines = []
                i += 1
                continue

        # ── 标题 ──
        if line.startswith('# ') and not line.startswith('## '):
            add_heading_styled(line[2:].strip(), level=1)
        elif line.startswith('## '):
            add_heading_styled(line[3:].strip(), level=2)
        elif line.startswith('### '):
            add_heading_styled(line[4:].strip(), level=3)
        elif line.startswith('#### '):
            add_heading_styled(line[5:].strip(), level=4)

        # ── 分隔线 ──
        elif line.strip() == '---':
            doc.add_paragraph('─' * 50)

        # ── 列表项 ──
        elif line.strip().startswith('- ') or line.strip().startswith('* '):
            text = line.strip()[2:]
            # 处理粗体 **text**
            text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
            # 处理行内代码 `code`
            text = re.sub(r'`(.+?)`', r'\1', text)
            p = doc.add_paragraph(text, style='List Bullet')
            for run in p.runs:
                run.font.name = '微软雅黑'
                run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

        # ── 编号列表 ──
        elif re.match(r'^\d+\.\s', line.strip()):
            text = re.sub(r'^\d+\.\s', '', line.strip())
            text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
            text = re.sub(r'`(.+?)`', r'\1', text)
            p = doc.add_paragraph(text, style='List Number')
            for run in p.runs:
                run.font.name = '微软雅黑'
                run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

        # ── 空行 ──
        elif line.strip() == '':
            pass  # 跳过空行，Word 段落间自然有间距

        # ── 普通段落 ──
        else:
            # 处理行内格式
            text = line.strip()
            if text:
                text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
                text = re.sub(r'`(.+?)`', r'\1', text)
                text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)  # 链接只保留文本
                add_para(text)

        i += 1


# ── 主程序 ──
md_path = '需求分析文档.md'

with open(md_path, 'r', encoding='utf-8') as f:
    md_content = f.read()

# 移除 YAML frontmatter 风格的目录块（如果存在）
# 直接解析
parse_markdown_to_docx(md_content)

output_path = '需求分析文档.docx'
doc.save(output_path)
print(f'✅ 转换完成：{output_path}')
