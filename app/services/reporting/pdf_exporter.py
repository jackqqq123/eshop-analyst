"""PDF 导出：reportlab Platypus 生成周报/月报（中文字体 MSYH）"""

from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.reporting import charts

_FONT = "MSYH"
_registered = False


def _register_font():
    global _registered
    if _registered:
        return
    candidates = [
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        # Linux：wqy-microhei 是 TrueType 轮廓（reportlab 可解析）；
        # Noto CJK 是 CFF/PostScript 轮廓，reportlab 不支持，仅 matplotlib 可用
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    ]
    for p in candidates:
        if Path(p).exists():
            pdfmetrics.registerFont(TTFont(_FONT, p, subfontIndex=0))
            _registered = True
            return
    _registered = True  # 无法注册则用默认


def export_pdf(report: dict, report_data: dict, out_path: str | Path) -> str:
    _register_font()
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=0.8 * inch, rightMargin=0.8 * inch,
        topMargin=0.8 * inch, bottomMargin=0.8 * inch,
    )
    styles = {
        "h1": ParagraphStyle("h1", fontName=_FONT, fontSize=20, leading=26, spaceAfter=6),
        "h2": ParagraphStyle("h2", fontName=_FONT, fontSize=15, leading=20, spaceBefore=14, spaceAfter=6),
        "body": ParagraphStyle("body", fontName=_FONT, fontSize=10.5, leading=16, spaceAfter=6),
    }
    story = []

    story.append(Paragraph(report.get("title", "小熊电器客户原声洞察报告"), styles["h1"]))
    story.append(Paragraph(
        f"周期 {report_data['period']['start']} ~ {report_data['period']['end']} · "
        f"生成 {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles["body"]))
    story.append(Spacer(1, 12))

    # 执行摘要
    story.append(Paragraph("执行摘要", styles["h2"]))
    story.append(Paragraph(report.get("narrative", ""), styles["body"]))
    story.append(Spacer(1, 6))

    # 品类声量
    if report_data.get("per_product"):
        story.append(Paragraph("品类声量总览", styles["h2"]))
        chart_path = charts.category_chart(report_data["per_product"])
        story.append(Image(chart_path, width=6.2 * inch, height=3.4 * inch))
        story.append(Spacer(1, 8))

    # Top10
    if report_data.get("top_topics"):
        story.append(Paragraph("Top10 反馈类型及占比", styles["h2"]))
        chart_path = charts.top10_chart(report_data["top_topics"])
        story.append(Image(chart_path, width=6.2 * inch, height=3.2 * inch))
        story.append(Spacer(1, 8))

    # 建议清单
    if report_data.get("suggestions"):
        story.append(Paragraph("改进建议清单", styles["h2"]))
        sugs = report_data["suggestions"][:8]
        data = [["优先级", "建议标题", "状态"]] + [
            [s.get("priority", ""), (s.get("title") or "")[:40], s.get("status", "")]
            for s in sugs
        ]
        tbl = Table(data, colWidths=[0.9 * inch, 4.6 * inch, 1.1 * inch])
        tbl.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), _FONT),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(tbl)

    # 闭环状态
    cl = report_data.get("closed_loop") or {}
    story.append(Paragraph("闭环跟踪状态", styles["h2"]))
    story.append(Paragraph("状态统计：" + str(cl.get("status_counts", {})), styles["body"]))
    for e in (cl.get("task_effects") or [])[:5]:
        story.append(Paragraph(f"• {e['task_title']}（delta={e['delta']}）", styles["body"]))

    doc.build(story)
    return str(out_path)
