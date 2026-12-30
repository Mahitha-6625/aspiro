# Aspiro — AI-Driven Personalized Study Path & Learning Support System

Built from scratch using **Python (Flask)**, **MySQL (Flask-SQLAlchemy + PyMySQL)**, **Scikit-learn (ML Recommendation Engine & TF-IDF RAG)**, and **React (Vite)**.

---

## Architecture & Modules

### 1. Student Module
- **Student Dashboard**: Overview of personalized study path, recommended topics, completed topics, pending assessments, recent scores, and examinations.
- **Student Profile**: Personal, academic, skill-level, learning-preference, and interest settings that directly feed the AI Recommendation Engine.
- **AI Recommendation Module**: Analyzes assessment scores, failed questions, topic progress, skills, and interests using `scikit-learn` (`TfidfVectorizer`, cosine similarity, `MinMaxScaler`) and topological prerequisite sorting to generate an individualized `StudyPath`.
- **Courses & Learning Resources**: Structured courses, topics, markdown notes, videos, PDFs, tutorials, and coding exercises.
- **Assessment & Automated Evaluation**: Diagnostic, skill, topic, practice, and coding assessments with automated objective + sandboxed coding grading.
- **Online Examination**: Timed exams with countdown timer, auto-submit, and automatic evaluation.
- **Code Playground**: Subprocess execution sandbox supporting Python and JavaScript with stdin and test-case validation.
- **RAG-Based AI Learning Assistant**: Retrieves relevant chunks from platform courses, topics, and uploaded resources via TF-IDF cosine similarity and generates grounded explanations with citations.
- **Progress Tracking**: Course completion, topic mastery, assessment/exam results, coding pass rate, and weak-area diagnostics.

### 2. Teacher Module
- **Teacher Dashboard**: Overview of courses, assessments, examinations, and student performance.
- **Course & Topic Management**: Create and organize courses, topics, prerequisites, and markdown lesson notes.
- **Resource Management**: Upload files (PDF/TXT/MD) or add videos, links, and notes (automatically indexed into RAG).
- **Question Bank**: Author MCQ, True/False, and Coding questions (with automated test cases).
- **Assessment & Examination Management**: Create and publish assessments and timed online examinations.
- **Student Performance**: View student scores, completion rates, and weak areas.

### 3. Administrator Module
- **Admin Dashboard**: Platform-wide KPIs across students, teachers, courses, assessments, and examinations.
- **User Management**: Create accounts, change roles (`student`, `teacher`, `admin`), and toggle access permissions.
- **Content Management**: Platform-wide oversight and publish/draft visibility toggles.
- **Analytics & Monitoring**: Topic difficulty/accuracy reports, usage metrics, and RAG vector index controls.

---

## Running Locally

### 1. Backend (Flask + MySQL)
```bash
cd backend
source .venv/bin/activate
# Configure MySQL connection in backend/.env
python app.py
```
Tables are created automatically in MySQL (`aspiro_study_db`) via `db.create_all()` on startup. No pre-seeded sample data is included; register accounts (`Student`, `Teacher`, or `Administrator`) directly from the UI.

### 2. Frontend (React + Vite)
```bash
cd frontend
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` requests to `http://127.0.0.1:5001`.
