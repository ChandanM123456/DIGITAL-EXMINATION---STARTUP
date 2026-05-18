# EduPortal — AI & Blockchain-Powered Digital Examination Platform

A complete college/tuition/academy management system with secure online exams, AI proctoring, blockchain result verification, homework diary, and a built-in code lab.

## Features

- **3 Dashboards** — Institute, Teacher, Student
- **Secure Exam Platform** — Scheduled launch, face detection, tab-switch detection, noise monitoring, auto-suspend
- **Mixed Exams** — MCQ + Written + Code questions in one exam
- **AI Grading** — Automatic mark suggestions for written answers with reasoning
- **Blockchain Results** — Every result recorded on an immutable blockchain ledger
- **Homework Diary** — Teachers post homework, students submit written answers in-platform
- **Code Lab** — VS Code-like editor supporting Python, JavaScript, HTML, Java, C++, Go, Rust and more
- **Circulars & Notices** — Institute-wide announcements
- **Violations Log** — Real-time integrity monitoring

## Quick Start

```bash
pip install flask werkzeug opencv-python-headless
python seed.py        # Load demo data
python app.py         # Start server → http://127.0.0.1:5000
```

## Demo Credentials

| Role | Email | Password |
|------|-------|----------|
| Institute (Academy) | bright@academy.com | bright123 |
| Institute (College) | admin@stmarys.edu | stmarys123 |
| Teacher | priya@bright.com | priya123 |
| Teacher | arjun@bright.com | arjun123 |
| Student | alice@student.com | alice123 |
| Student | bob@student.com | bob123 |

## Tech Stack

- **Backend**: Python Flask
- **Database**: SQLite (no setup needed)
- **AI**: Custom grading engine + OpenCV face detection
- **Blockchain**: Custom proof-of-work ledger
- **Code Execution**: Piston API (free, no key needed)
- **Editor**: Monaco Editor (VS Code engine)
