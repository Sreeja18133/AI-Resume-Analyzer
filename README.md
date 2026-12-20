# AI Resume Analyzer
![AI Resume Analyzer Dashboard](screenshots/dashboard.png)

An AI-powered Resume Analyzer built using Python and Flask. This application analyzes resumes, compares skills with job descriptions, identifies missing skills, and generates downloadable PDF reports.

## Features

- Upload resumes in PDF format.
- Extract resume text using PyMuPDF.
- Identify skills from resumes.
- Match resume skills with job descriptions.
- Calculate skill match percentage.
- Identify missing skills.
- Generate automated resume improvement suggestions.
- Download detailed PDF analysis reports.

## Technologies Used

- Python
- Flask
- HTML
- CSS
- PyMuPDF
- ReportLab

## Project Structure

```text
AI_Resume_Analyzer/
│
├── app.py
├── requirements.txt
├── README.md
│
├── static/
│   └── style.css
│
└── templates/
    └── index.html
```

## Installation and Setup

1. Clone the repository:

```bash
git clone https://github.com/Sreeja18133/AI-Resume-Analyzer.git
```

2. Open the project folder:

```bash
cd AI-Resume-Analyzer
```

3. Install the required packages:

```bash
pip install -r requirements.txt
```

4. Run the application:

```bash
python app.py
```

5. Open your browser and visit:

```text
http://127.0.0.1:5000
```

## How It Works

1. Upload your resume in PDF format.
2. Enter the job description.
3. The application extracts resume text.
4. It identifies and matches skills.
5. It calculates the skill match percentage.
6. It displays missing skills and improvement suggestions.
7. Download the resume analysis report as a PDF.

## Future Enhancements

- Improve resume analysis accuracy.
- Add more skill categories.
- Enhance the user interface.
- Add mobile-friendly features.

## Author

Developed as a Computer Science Engineering project.