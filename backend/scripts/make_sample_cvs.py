"""Creates dummy CVs (DOCX) for the demo. No real personal data."""
from pathlib import Path
from docx import Document

OUT = Path(__file__).resolve().parent / "sample_cvs"
OUT.mkdir(exist_ok=True)

CVS = {
 "sara_khan_automation.docx": """Sara Khan
sara.khan.demo@example.com | +92 300 1112233
Senior Automation Engineer, 5 years experience
Skills: Python, n8n, REST APIs, SQL, FastAPI, LLM/AI integration, Docker, webhooks
Experience: Built 40+ n8n workflows connecting Gmail, Google Sheets and CRMs. Developed Python microservices with FastAPI. Integrated LLM APIs for document processing, cutting manual work by 70%.
Education: BS Computer Science""",
 "ali_raza_data.docx": """Ali Raza
ali.raza.demo@example.com | +92 321 4445566
Data Analyst, 3 years experience
Skills: SQL, Excel, Power BI, Python, Statistics
Experience: Built executive dashboards in Power BI, automated monthly reporting with Python and SQL, ran A/B test analysis.
Education: BBA, Data Analytics certificate""",
 "mohammed_alharbi_arabic.docx": """محمد الحربي
mohammed.demo@example.com | +966 50 123 4567
مهندس أتمتة - خبرة 4 سنوات
المهارات: Python, n8n, REST APIs, SQL, الذكاء الاصطناعي, أتمتة العمليات
الخبرة: تصميم وتنفيذ أكثر من 25 سير عمل آلي باستخدام n8n وربطها مع أنظمة ERP وواجهات REST. تطوير سكربتات Python لمعالجة المستندات وتكامل نماذج LLM.
التعليم: بكالوريوس هندسة برمجيات""",
 "omar_chef_weak.docx": """Omar Siddiqui
omar.demo@example.com | +92 333 7778899
Restaurant Chef, 6 years experience
Skills: Cooking, kitchen management, inventory, customer service, team leadership
Experience: Head chef at a family restaurant, managed a team of 8 and daily food costs.
Education: Diploma in Culinary Arts""",
}
for name, body in CVS.items():
    doc = Document()
    for line in body.split("\n"):
        doc.add_paragraph(line)
    doc.save(OUT / name)
(OUT / "corrupted.docx").write_bytes(b"this is not a real docx file")
print(f"Created {len(CVS) + 1} sample files in {OUT}")
