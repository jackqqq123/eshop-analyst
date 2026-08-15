# -*- coding: utf-8 -*-
"""轻量 md -> 自包含 HTML 转换（仅本项目受控 md 子集）"""
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SRC = '挖掘-痛点分析与解决方案.md'
OUT = '挖掘-痛点分析与解决方案.html'

def inline(t):
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    return t

def render_table(rows):
    # rows: list of list[str]
    header = rows[0]; body = rows[1:]
    out = ['<div class="tbl"><table>']
    out.append('<thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in header) + '</tr></thead>')
    out.append('<tbody>')
    for r in body:
        out.append('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>')
    out.append('</tbody></table></div>')
    return '\n'.join(out)

lines = open(SRC, encoding='utf-8').read().splitlines()
html = []
i = 0
n = len(lines)
in_code = False
code_buf = []
while i < n:
    line = lines[i]
    if line.strip().startswith('```'):
        if in_code:
            html.append('<pre class="code">' + '\n'.join(code_buf) + '</pre>')
            code_buf = []
            in_code = False
        else:
            in_code = True
        i += 1; continue
    if in_code:
        code_buf.append(line); i += 1; continue
    # table
    if line.startswith('|') and i + 1 < n and re.match(r'^\|[\s\-:|]+\|$', lines[i+1]):
        rows = []
        while i < n and line.startswith('|'):
            if not re.match(r'^\|[\s\-:|]+\|$', line):
                rows.append([c.strip() for c in line.strip().strip('|').split('|')])
            i += 1
            if i < n: line = lines[i]
        html.append(render_table(rows))
        continue
    if line.strip().startswith('# '):
        html.append(f'<h1>{inline(line.strip()[2:])}</h1>'); i += 1; continue
    if line.strip().startswith('## '):
        html.append(f'<h2>{inline(line.strip()[3:])}</h2>'); i += 1; continue
    if line.strip().startswith('### '):
        html.append(f'<h3>{inline(line.strip()[4:])}</h3>'); i += 1; continue
    if line.strip().startswith('> '):
        html.append(f'<blockquote>{inline(line.strip()[2:])}</blockquote>'); i += 1; continue
    if re.match(r'^\s*---+\s*$', line):
        html.append('<hr/>'); i += 1; continue
    if line.strip() == '':
        i += 1; continue
    # list
    m = re.match(r'^\s*[-*]\s+(.*)$', line)
    if m:
        items = []
        while i < n and re.match(r'^\s*[-*]\s+', lines[i]):
            items.append('<li>' + inline(re.sub(r'^\s*[-*]\s+', '', lines[i])) + '</li>')
            i += 1
        html.append('<ul>' + ''.join(items) + '</ul>')
        continue
    m = re.match(r'^\s*(\d+)\.\s+(.*)$', line)
    if m:
        items = []
        while i < n and re.match(r'^\s*\d+\.\s+', lines[i]):
            items.append('<li>' + inline(re.sub(r'^\s*\d+\.\s+', '', lines[i])) + '</li>')
            i += 1
        html.append('<ol>' + ''.join(items) + '</ol>')
        continue
    html.append('<p>' + inline(line) + '</p>')
    i += 1

title = '小熊电器 客户原声挖掘 — 痛点分析与解决方案'
css = '''
:root{--bg:#0f172a;--card:#1e293b;--ink:#e2e8f0;--mut:#94a3b8;--acc:#38bdf8;--acc2:#f59e0b;--line:#334155}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.7 -apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:900px;margin:0 auto;padding:40px 28px 80px}
h1{font-size:26px;border-bottom:3px solid var(--acc);padding-bottom:12px;margin-bottom:6px}
h2{font-size:20px;color:var(--acc);margin-top:44px;border-left:4px solid var(--acc);padding-left:12px}
h3{font-size:16px;color:var(--acc2);margin-top:28px}
blockquote{margin:16px 0;padding:10px 16px;background:#0b1120;border-left:4px solid var(--acc2);border-radius:8px;color:var(--mut)}
.tbl{overflow-x:auto;margin:14px 0}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
th{background:#263449;color:#e0f2fe}
tr:nth-child(even) td{background:#172033}
ul,ol{padding-left:22px}
li{margin:4px 0}
hr{border:none;border-top:1px solid var(--line);margin:32px 0}
.code{background:#0b1120;border:1px solid var(--line);border-radius:10px;padding:14px 16px;overflow-x:auto;font:12.5px Consolas,monospace;color:#a5f3fc}
a{color:var(--acc)}
.tag{display:inline-block;background:#0e7490;color:#e0f2fe;font-size:12px;padding:2px 8px;border-radius:20px;margin-right:6px}
'''
page = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>{css}</style></head>
<body><div class="wrap">{''.join(html)}</div></body></html>'''
open(OUT, 'w', encoding='utf-8').write(page)
print('written', OUT, len(page), 'bytes')
