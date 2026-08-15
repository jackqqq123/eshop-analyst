"""PPT 导出：python-pptx 生成周报/月报"""

from datetime import datetime
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt

from app.services.reporting import charts


def export_pptx(report: dict, report_data: dict, out_path: str | Path) -> str:
    """生成 PPT 报告：封面→品类总览→Top10→优先级矩阵→建议清单→闭环状态"""
    prs = Presentation()
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    def add_title_slide(title, sub):
        s = prs.slides.add_slide(blank)
        box = s.shapes.add_textbox(Inches(0.8), Inches(2.6), Inches(11.7), Inches(1.2))
        tf = box.text_frame
        tf.text = title
        tf.paragraphs[0].font.size = Pt(32)
        tf.paragraphs[0].font.bold = True
        box2 = s.shapes.add_textbox(Inches(0.8), Inches(3.9), Inches(11.7), Inches(0.8))
        box2.text_frame.text = sub
        return s

    def add_bullet_slide(title, bullets):
        s = prs.slides.add_slide(blank)
        box = s.shapes.add_textbox(Inches(0.8), Inches(0.5), Inches(11.7), Inches(0.9))
        box.text_frame.text = title
        box.text_frame.paragraphs[0].font.size = Pt(26)
        box.text_frame.paragraphs[0].font.bold = True
        body = s.shapes.add_textbox(Inches(0.9), Inches(1.7), Inches(11.4), Inches(5.2))
        tf = body.text_frame
        tf.word_wrap = True
        for i, b in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = f"• {b}"
            p.font.size = Pt(16)
            p.space_after = Pt(8)
        return s

    # 封面
    add_title_slide(
        report.get("title", "小熊电器客户原声洞察报告"),
        f"周期 {report_data['period']['start']} ~ {report_data['period']['end']} · 生成时间 {datetime.now().strftime('%Y-%m-%d %H:%M')}",
    )

    # 执行摘要
    add_bullet_slide("执行摘要", [report.get("narrative", "")])

    # 品类声量
    if report_data.get("per_product"):
        chart_path = charts.category_chart(report_data["per_product"])
        s = prs.slides.add_slide(blank)
        box = s.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.9))
        box.text_frame.text = "品类声量总览"
        box.text_frame.paragraphs[0].font.size = Pt(26)
        box.text_frame.paragraphs[0].font.bold = True
        s.shapes.add_picture(chart_path, Inches(2.5), Inches(1.4), width=Inches(8))

    # Top10
    if report_data.get("top_topics"):
        chart_path = charts.top10_chart(report_data["top_topics"])
        s = prs.slides.add_slide(blank)
        box = s.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.9))
        box.text_frame.text = "Top10 反馈类型及占比"
        box.text_frame.paragraphs[0].font.size = Pt(26)
        box.text_frame.paragraphs[0].font.bold = True
        s.shapes.add_picture(chart_path, Inches(2.6), Inches(1.4), width=Inches(8))

    # 建议清单表格
    if report_data.get("suggestions"):
        s = prs.slides.add_slide(blank)
        box = s.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.9))
        box.text_frame.text = "改进建议清单"
        box.text_frame.paragraphs[0].font.size = Pt(26)
        box.text_frame.paragraphs[0].font.bold = True
        sugs = report_data["suggestions"][:6]
        rows, cols = len(sugs) + 1, 3
        tbl = s.shapes.add_table(rows, cols, Inches(0.9), Inches(1.6), Inches(11.5), Inches(4.5)).table
        headers = ["优先级", "建议标题", "状态"]
        for c, h in enumerate(headers):
            tbl.cell(0, c).text = h
        for r, sug in enumerate(sugs, start=1):
            tbl.cell(r, 0).text = sug.get("priority", "")
            tbl.cell(r, 1).text = (sug.get("title") or "")[:50]
            tbl.cell(r, 2).text = sug.get("status", "")

    # 闭环状态
    cl = report_data.get("closed_loop") or {}
    bullets = ["闭环状态：" + str(cl.get("status_counts", {})),
               "效果：" + "；".join(f"{e['task_title']}(delta={e['delta']})" for e in (cl.get("task_effects") or [])[:5]) or "暂无"]
    add_bullet_slide("闭环跟踪状态", bullets)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    return str(out_path)
