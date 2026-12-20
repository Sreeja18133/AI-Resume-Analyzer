
from reportlab.platypus import KeepTogether
from reportlab.pdfgen import canvas
import os
import re
import uuid
from io import BytesIO

import pymupdf
import pytesseract
from PIL import Image

from flask import (
    Flask, render_template, request,
    session, redirect, url_for, send_file
)

from dotenv import load_dotenv
from openai import OpenAI

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Preformatted,Table,TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from xml.sax.saxutils import escape
load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

print("API KEY DETECTED:", bool(api_key))


# --------------------------------
# 1. APPLICATION CONFIGURATION
# --------------------------------

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "local-development-secret-change-before-deployment"
)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

api_key = os.getenv("OPENAI_API_KEY")
print("API KEY DETECTED:", bool(api_key))

client = OpenAI(api_key=api_key) if api_key else None

# Store reports on the server rather than in the browser cookie.
REPORTS = {}


# --------------------------------
# 2. TESSERACT CONFIGURATION
# --------------------------------

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


# --------------------------------
# 3. SKILLS DATABASE
# --------------------------------

SKILLS = [
    "python", "java", "c", "c++", "javascript",
    "html", "css", "flask", "django",
    "react", "node.js", "sql", "mysql",
    "mongodb", "machine learning", "deep learning",
    "data structures", "algorithms",
    "git", "github", "linux", "aws",
    "communication", "problem solving",
    "php", "windows"
]


# --------------------------------
# 4. EXTRACT TEXT FROM PDF
# --------------------------------

def extract_text(pdf_file):

    document = pymupdf.open(
        stream=pdf_file.read(),
        filetype="pdf"
    )

    text = ""

    try:
        for page in document:

            page_text = page.get_text()

            # Use OCR if the page has no readable text
            if not page_text.strip():

                pix = page.get_pixmap(dpi=300)

                image = Image.open(
                    BytesIO(pix.tobytes("png"))
                )

                page_text = pytesseract.image_to_string(
                    image,
                    lang="eng"
                )

            text += page_text + "\n"

    finally:
        document.close()

    return text


# --------------------------------
# 5. FIND SKILLS IN TEXT
# --------------------------------

def find_skills(text):

    text = text.lower()

    found = []

    for skill in SKILLS:

        pattern = (
            r"(?<!\w)" + re.escape(skill) + r"(?!\w)"
        )

        if re.search(pattern, text):
            found.append(skill)

    return found


# --------------------------------
# 6. AI RESUME IMPROVEMENT FUNCTION
# --------------------------------


def generate_ai_suggestions(resume_text, job_description, matched_skills, missing_skills):

    suggestions = []

    # 1. Skill-based suggestions
    if missing_skills:
        suggestions.append(
            "IMPORTANT SKILLS TO LEARN:\n"
            "Your resume is missing some skills required for this job.\n"
            "Focus on learning: " + ", ".join(missing_skills[:10])
        )
    else:
        suggestions.append(
            "SKILLS:\nYour resume includes all the recognized skills "
            "from the job description. Keep strengthening them with projects."
        )

    # 2. Matched skills
    if matched_skills:
        suggestions.append(
            "YOUR STRENGTHS:\n"
            "You already have these relevant skills: "
            + ", ".join(matched_skills)
        )

    # 3. Resume content
    if len(resume_text.strip()) < 500:
        suggestions.append(
            "RESUME CONTENT:\n"
            "Your resume appears to contain limited information. "
            "Add more details about your education, projects, skills and experience."
        )
    else:
        suggestions.append(
            "RESUME CONTENT:\n"
            "Your resume has useful content. Make sure every section "
            "is clearly organized and easy to read."
        )

    # 4. Projects
    suggestions.append(
        "PROJECT IMPROVEMENT:\n"
        "Add at least two practical projects related to the job role. "
        "Mention the technologies used and explain your contribution."
    )

    # 5. Keywords
    suggestions.append(
        "KEYWORD OPTIMIZATION:\n"
        "Include relevant technical keywords from the job description "
        "naturally in your resume."
    )

    # 6. Final advice
    suggestions.append(
        "FINAL RECOMMENDATION:\n"
        "Keep your resume clear and concise. Highlight your technical "
        "skills, academic projects and problem-solving abilities. "
        "Update your resume for each job application."
    )

    return "\n\n".join(suggestions)


# --------------------------------
# 7. HOME PAGE AND RESUME ANALYSIS
# --------------------------------

@app.route("/", methods=["GET", "POST"])
def home():

    results = None
    error = None

    if request.method == "POST":

        resume = request.files.get("resume")

        job_description = request.form.get(
            "job_description", ""
        )

        if not resume or resume.filename == "":

            error = "Please upload your resume."

        elif not resume.filename.lower().endswith(".pdf"):

            error = "Please upload a PDF file."

        elif not job_description.strip():

            error = "Please enter a job description."

        else:

            try:

                resume_text = extract_text(resume)

                if not resume_text.strip():

                    error = (
                        "No readable text found. "
                        "Please try another PDF."
                    )

                else:

                    # Find skills
                    resume_skills = find_skills(resume_text)

                    required_skills = find_skills(
                        job_description
                    )

                    # Compare skills
                    matched_skills = [
                        skill for skill in required_skills
                        if skill in resume_skills
                    ]

                    missing_skills = [
                        skill for skill in required_skills
                        if skill not in resume_skills
                    ]

                    # Calculate match score
                    score = (
                        round(
                            len(matched_skills)
                            / len(required_skills) * 100
                        )
                        if required_skills else 0
                    )

                    # Generate AI suggestions
                    ai_suggestions = generate_ai_suggestions(
                        resume_text,
                        job_description,
                        matched_skills,
                        missing_skills
                    )

                    # Prepare results
                    results = {
                        "score": score,
                        "resume_skills": resume_skills,
                        "matched_skills": matched_skills,
                        "missing_skills": missing_skills,
                        "ai_suggestions": ai_suggestions
                    }

                    # Store report on server
                    report_id = str(uuid.uuid4())

                    REPORTS[report_id] = results

                    session["report_id"] = report_id

            except Exception as e:

                print("Analysis Error:", e)

                error = (
                    "Unable to analyze this PDF. "
                    "Please try again."
                )

    return render_template(
        "index.html",
        results=results,
        error=error
    )


# --------------------------------
# 8. DOWNLOAD PDF REPORT
# --------------------------------



class NumberedCanvas(canvas.Canvas):

    def __init__(self, *args, **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        self.saved_page_states = []

    def showPage(self):
        self.saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self.saved_page_states)

        for state in self.saved_page_states:
            self.__dict__.update(state)
            self.draw_footer(total_pages)
            canvas.Canvas.showPage(self)

        canvas.Canvas.save(self)

    def draw_footer(self, total_pages):

        self.saveState()

        page_width, page_height = self._pagesize

        # Footer horizontal line
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.8)

        self.line(
            45, 35,
            page_width - 45, 35
        )

        # Project name
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))

        self.drawString(
            45, 22,
            "AI Resume Analyzer"
        )

        # Page number
        self.drawRightString(
            page_width - 45,
            22,
            f"Page {self._pageNumber} of {total_pages}"
        )

        self.restoreState()
    
@app.route("/download-pdf")
def download_pdf():

    report_id = session.get("report_id")
    results = REPORTS.get(report_id)

    if not results:
        return redirect(url_for("home"))

    
    # Get report information
    score = int(results.get("score", 0))
    score = max(0, min(score, 100))

    skills = results.get("resume_skills", [])
    matched = results.get("matched_skills", [])
    missing = results.get("missing_skills", [])
    ai_text = results.get(
        "ai_suggestions",
        "No suggestions available."
    )

    total_skills = len(skills)
    matched_count = len(matched)

    total_required_skills = matched_count + len(missing)

    skill_percentage = (
        round((matched_count / total_required_skills) * 100)
        if total_required_skills > 0 else 0
    )


    # Resume strength
    if score >= 75:
        strength = "Strong Resume"
        readiness = "Good Job Readiness"
    elif score >= 50:
        strength = "Average Resume"
        readiness = "Moderate Job Readiness"
    else:
        strength = "Needs Improvement"
        readiness = "More Preparation Recommended"

    # Create PDF
    pdf_buffer = BytesIO()

    document = SimpleDocTemplate(
        pdf_buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=40,
        bottomMargin=45
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=23,
        textColor=colors.HexColor("#1d4ed8"),
        alignment=TA_CENTER,
        spaceAfter=8
    )

    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#64748b"),
        alignment=TA_CENTER,
        spaceAfter=22
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        textColor=colors.HexColor("#1d4ed8"),
        spaceBefore=16,
        spaceAfter=8
    )

    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["BodyText"],
        fontSize=10,
        leading=15,
        spaceAfter=6
    )

    ai_style = ParagraphStyle(
        "AISuggestions",
        parent=styles["Code"],
        fontName="Helvetica",
        fontSize=9,
        leading=14,
        leftIndent=5,
        spaceAfter=8
    )

    story = []

    # Function to create colored skill badges
    def create_skill_badges(skill_list, badge_color, text_color):

        if not skill_list:
            return Paragraph("None found", body_style)

        badge_style = ParagraphStyle(
            "SkillBadge",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=text_color,
            alignment=TA_CENTER
        )

        rows = []

        for i in range(0, len(skill_list), 4):
            chunk = skill_list[i:i + 4]

            row = [
                Paragraph(escape(skill), badge_style)
                for skill in chunk
            ]

            while len(row) < 4:
                row.append("")

            rows.append(row)

        badge_table = Table(
            rows,
            colWidths=[126.25] * 4
        )

        badge_commands = [
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]

        for row_index, row in enumerate(rows):
            for col_index, skill in enumerate(
                skill_list[row_index * 4:row_index * 4 + 4]
            ):
                badge_commands.append((
                    "BACKGROUND",
                    (col_index, row_index),
                    (col_index, row_index),
                    badge_color
                ))

        badge_table.setStyle(TableStyle(badge_commands))

        return badge_table


    # Title
    story.append(
        Paragraph("AI RESUME ANALYZER", title_style)
    )

    story.append(
        Paragraph(
            "Professional Resume Analysis Report",
            subtitle_style
        )
    )

    # Score card
    score_data = [[
        Paragraph(
            f"<font size='12'>RESUME MATCH SCORE</font>"
            f"<br/><font size='30'><b>{score}%</b></font>"
            f"<br/><font size='10'>{strength}</font>",
            ParagraphStyle(
                "ScoreCard",
                parent=styles["Normal"],
                textColor=colors.white,
                alignment=TA_CENTER,
                leading=25
            )
        )
    ]]

    score_table = Table(score_data, colWidths=[505])

    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1),
         colors.HexColor("#2563eb")),
        ("BOX", (0, 0), (-1, -1), 1,
         colors.HexColor("#2563eb")),
        ("TOPPADDING", (0, 0), (-1, -1), 18),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 18),
    ]))

    story.append(score_table)
    story.append(Spacer(1, 15))
       # Resume analysis
    story.append(
        KeepTogether([
            Paragraph(
                "1. Resume Strength Analysis",
                heading_style
            ),
            Paragraph(
                f"<b>Resume Status:</b> {escape(strength)}",
                body_style
            )
        ])
    )

    # Skill match percentage
    story.append(
        KeepTogether([
            Paragraph(
                "2. Skill Match Percentage",
                heading_style
            ),
            Paragraph(
                f"<b>{skill_percentage}%</b> of the required job skills "
                f"are matched "
                f"({matched_count} out of {total_required_skills}).",
                body_style
            )
        ])
    )

    # Visual Skill Match Progress Bar
    bar_width = 505

    filled_width = max(
        1, bar_width * skill_percentage / 100
    )

    remaining_width = max(
        1, bar_width - filled_width
    )

    progress_data = [["", ""]]

    progress_bar = Table(
        progress_data,
        colWidths=[filled_width, remaining_width],
        rowHeights=[14]
    )

    progress_bar.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0),
         colors.HexColor("#2563eb")),
        ("BACKGROUND", (1, 0), (1, 0),
         colors.HexColor("#dbeafe")),
        ("BOX", (0, 0), (-1, -1), 0.5,
         colors.HexColor("#cbd5e1")),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))

    story.append(Spacer(1, 8))
    story.append(progress_bar)
    story.append(Spacer(1, 12))

    # Skill Gap Breakdown
    story.append(
        Paragraph(
            "<b>Skill Gap Breakdown</b>",
            body_style
        )
    )

    matched_bar_width = (
        max(1, min(
            bar_width - 1,
            bar_width * matched_count / total_required_skills
        ))
        if total_required_skills > 0 else 1
    )

    missing_bar_width = bar_width - matched_bar_width

    gap_data = [["", ""]]

    gap_bar = Table(
        gap_data,
        colWidths=[
            matched_bar_width,
            missing_bar_width
        ],
        rowHeights=[16]
    )

    gap_bar.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0),
         colors.HexColor("#16a34a")),
        ("BACKGROUND", (1, 0), (1, 0),
         colors.HexColor("#ef4444")),
        ("BOX", (0, 0), (-1, -1), 0.5,
         colors.HexColor("#cbd5e1")),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))

    story.append(Spacer(1, 8))
    story.append(gap_bar)

    # Skill Gap Legend
    legend_data = [[
        Paragraph(
            f"<font color='#16a34a'><b>Matched Skills: {matched_count}</b></font>",
            body_style
        ),
        Paragraph(
            f"<font color='#ef4444'><b>Missing Skills: {len(missing)}</b></font>",
            body_style
        )
    ]]

    legend_table = Table(
        legend_data,
        colWidths=[252.5, 252.5]
    )

    story.append(Spacer(1, 8))
    story.append(legend_table)
    story.append(Spacer(1, 12))


    # Skills overview
    story.append(
        Paragraph("3. Skills Overview", heading_style)
    )

    overview_data = [
    ["Required Skills", "Matched Skills", "Missing Skills"],
    [
        str(total_required_skills),
        str(matched_count),
        str(len(missing))
    ]
]

    overview_table = Table(
        overview_data,
        colWidths=[168, 168, 169]
    )

    overview_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#dbeafe")),
        ("TEXTCOLOR", (0, 0), (-1, 0),
         colors.HexColor("#1e40af")),
        ("BACKGROUND", (0, 1), (-1, 1),
         colors.HexColor("#f1f5f9")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.5,
         colors.HexColor("#cbd5e1")),
    ]))

    story.append(overview_table)

    # Skills found
    story.append(
        Paragraph("4. Skills Found in Your Resume", heading_style)
    )

    story.append(
        Paragraph(
            escape(", ".join(skills) if skills else "None found"),
            body_style
        )
    )

    # Matched skills
    story.append(
        Paragraph("5. Matched Skills", heading_style)
    )

    story.append(
        create_skill_badges(
            matched,
            colors.HexColor("#dcfce7"),
            colors.HexColor("#166534")
        )
    )

    

    
   
    # Missing skills
    story.append(
        Paragraph("6. Missing Skills", heading_style)
    )

    story.append(
        create_skill_badges(
            missing,
            colors.HexColor("#fee2e2"),
            colors.HexColor("#991b1b")
        )
    )


       # Job readiness
    story.append(
        KeepTogether([
            Paragraph(
                "7. Job Readiness Analysis",
                heading_style
            ),
            Paragraph(
                f"<b>Readiness Status:</b> {escape(readiness)}",
                body_style
            )
        ])
    )

       # Career recommendations

    if missing:
        recommendation = (
            "Focus on learning and practising these missing skills: "
            + ", ".join(missing)
            + ". Add relevant projects and practical experience "
              "to your resume."
        )
    else:
        recommendation = (
            "Your resume contains the identified skills. "
            "Continue improving your practical knowledge and "
            "include relevant projects."
        )

    story.append(
        KeepTogether([
            Paragraph(
                "8. Career Improvement Recommendations",
                heading_style
            ),
            Paragraph(
                escape(recommendation),
                body_style
            )
        ])
    )

        # AI suggestions

    ai_heading_style = ParagraphStyle(
        "AIHeading",
        parent=heading_style,
        keepWithNext=1
    )

    story.append(
        Paragraph(
            "9. AI-Powered Resume Improvement Suggestions",
            ai_heading_style
        )
    )

    story.append(
    Paragraph(
        escape(str(ai_text)).replace("\n", "<br/>"),
        ai_style
    )
)

    story.append(Spacer(1, 20))

    # Disclaimer
    story.append(
        Paragraph(
            "<b>Note:</b> This report uses recognized skill "
            "keywords to calculate the resume match score. "
            "Automated suggestions are guidance only and do not "
            "guarantee interview selection.",
            styles["Italic"]
        )
    )

    # Generate PDF
    document.build(
    story,
    canvasmaker=NumberedCanvas
)

    pdf_buffer.seek(0)

    return send_file(
        pdf_buffer,
        as_attachment=True,
        download_name="resume_analysis_report.pdf",
        mimetype="application/pdf"
    )


# --------------------------------
# 9. RUN APPLICATION
# --------------------------------

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)