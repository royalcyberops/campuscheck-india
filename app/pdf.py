from html import escape
from io import BytesIO
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether, PageBreak

def render(report):
    output = BytesIO()
    doc = SimpleDocTemplate(output,pagesize=A4,leftMargin=42,rightMargin=42,
                            topMargin=58,bottomMargin=48,title="Institution verification")
    def page(canvas,doc):
        canvas.setFillColor(HexColor("#075848"))
        canvas.setFont("Helvetica-Bold",10)
        canvas.drawString(42,810,"TEAM 023    /    INSTITUTION VERIFICATION")
        canvas.drawRightString(553,810,report["saved"][:10])
        canvas.setFont("Helvetica",9)
        canvas.drawString(42,24,"This is a verification verdict, not a legal ruling.")
        canvas.drawRightString(553,24,"Page "+str(doc.page))
    def line(text,size=10,bold=False,color="#24453F",url=None):
        content = escape(text)
        if url:
            content = '<a href="'+escape(url,quote=True)+'">'+content+'</a>'
        style = ParagraphStyle("text",fontName="Helvetica-Bold" if bold else "Helvetica",
                               fontSize=size,leading=size*1.32,spaceAfter=4,textColor=HexColor(color))
        return Paragraph(content,style)

    story = [line(report["name"],20,True),line(report["verdict"],15,True),line(report["reason"])]
    if report["programme"]:
        story.append(line(f"{report['programme']} | {report['intake']} intake"))
    story.extend([line(f"Registry retrieval {report['fetched']}   /   AISHE 2022–23   /   UGC warnings February 2026",9),
                  Spacer(1,12)])
    colors = {"pass":"#076452","fail":"#A33326","unknown":"#53635F"}
    for index,item in enumerate(report["checks"]):
        if index == 7:
            story.extend([PageBreak(),line("Website, documents and admission",17,True),Spacer(1,10)])
        status = item["status"]
        block = [line(item["title"]+"   /   "+status.upper(),11,True,colors[status]),line(item["evidence"])]
        for src in item.get("sources") or [item]:
            link = src["url"] if src["url"].startswith("https://") else None
            block.append(line(src["source"]+"   |   "+src["checked_at"][:16]+" UTC",8,False,"#08705F",link))
        story.append(KeepTogether(block+[Spacer(1,8)]))
    story.append(KeepTogether([line("Before paying fees",14,True),
        line("[ ] Visit the campus, check reviews and call an independently listed office number."),
        line("[ ] Verify the approval QR, course, year and affiliation order with the issuing bodies."),
        line("[ ] Check degree records through NAD or DigiLocker and confirm the payment recipient."),
        line("[ ] Question guaranteed or accelerated degrees, exam waivers, cash demands and urgency.")]))
    doc.build(story,onFirstPage=page,onLaterPages=page)
    return output.getvalue()
