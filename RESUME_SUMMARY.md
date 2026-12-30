# Aspiro AI — Personalized Study Path & Coding Learning Platform

**One-line pitch:** A full-stack Flask and React learning platform that orders study paths from quiz performance, runs Python and JavaScript practice problems, and diagnoses common Python coding mistakes.

---

## Project Summary

Aspiro AI is a web application with separate portals for students, teachers, and administrators built on Flask, SQLAlchemy, MySQL (SQLite in tests), and React. Students read Markdown course notes, complete MCQ, True/False, and coding assessments or timed exams, practice in a code runner, and ask questions through a TF-IDF and Gemini-backed assistant. Teachers manage courses, questions, and uploaded materials while reviewing confirmed student Python misconceptions, and admins approve teacher sign-ups and manage accounts.

---

## Resume Bullets

- Built a role-based learning platform with Flask, SQLAlchemy, MySQL, React, and JWT supporting student study paths, quizzes, and timed exams.
- Implemented TF-IDF retrieval and Gemini API integration in Python to answer student questions from indexed Markdown, PDF, and text course notes.
- Added a Python misconception flow using subprocess code execution, prediction checks, RAG explanations, and a teacher reteach dashboard tested with pytest.

---

## Tech Stack

**Backend:** Python 3, Flask, Flask-SQLAlchemy, Flask-JWT-Extended, bcrypt, MySQL (PyMySQL), SQLite (testing), scikit-learn (TF-IDF, cosine similarity, MinMaxScaler), NumPy, pypdf, Requests, pytest  
**Frontend:** React 18, React Router DOM, Vite, Axios, Lucide React, plain CSS with CSS variables  
**External AI:** Google Gemini REST API (`gemini-4-hydrogen` default, optional via `GEMINI_API_KEY`)

---

## 30-Second Interview Explanation

"Aspiro AI is a three-role learning platform I built with Flask, MySQL, and React. When a student takes an assessment or timed exam, the backend scores MCQ and coding answers, updates topic mastery, and reorders their study path using weak-topic signals and prerequisite order. If a student fails a Python coding question, the app matches it against 10 common Python mistakes, lets them predict the output of a short snippet, runs the snippet in a subprocess to check their understanding, explains the gap using indexed course notes, and verifies a follow-up fix. Teachers only gain access after admin approval and can see which misconception to reteach next."

---

## Verified Features vs. Partial / Missing Items

### Working and Verified in Code & Tests
- **Authentication, RBAC & Teacher Approval** (`backend/app.py`, `backend/routes/auth_routes.py`, `backend/routes/admin_routes.py`, `backend/utils/decorators.py`): Public registration allows only `student` and `teacher` (returns `403` for `admin`), hashes passwords with `bcrypt`, issues role-claimed JWTs, starts new teachers as `pending` until approved by an admin, and supports admin bootstrap via `.env` or `flask create-admin`. Tested in `test_role_security_and_teacher_approval_workflow` and `test_env_admin_startup_bootstrap_idempotency_and_login`.
- **Personalized Study Path Ordering** (`backend/services/recommendation_engine.py`, `backend/routes/student_routes.py`): Ranks incomplete topics using weighted scoring (`0.45` weakness, `0.25` prerequisite readiness, `0.20` TF-IDF interest similarity, `0.10` difficulty fit) normalized with `MinMaxScaler`, then orders dependencies with a topological sort. Tested end-to-end in `test_end_to_end_teacher_student_admin_workflow` and `test_topic_and_course_completion_without_resources`.
- **RAG Question Answering** (`backend/services/rag_service.py`, `backend/routes/ai_routes.py`): Indexes published course notes and uploaded `.txt`, `.md`, `.py`, `.sql`, `.js`, and `.pdf` resources in an in-memory `TfidfVectorizer` index, calls the Gemini REST endpoint (`gemini-4-hydrogen` default) when `GEMINI_API_KEY` is present, and falls back to retrieved excerpts when no key is set. Tested (with mocked HTTP requests) in `test_ai_assistant_gemini_4_hydrogen`.
- **Python Misconception Diagnosis** (`backend/services/misconception_catalog.py`, `backend/services/misconception_service.py`, `backend/routes/misconception_routes.py`, `frontend/src/components/MisconceptionFlow.jsx`, `frontend/src/pages/teacher/TeacherDashboard.jsx`): Handles failed Python coding submissions across 10 cataloged misconceptions plus an `unsure` fallback, runs predict-the-output checks, fetches RAG explanations, marks items `fixed` only when retry tests pass, and aggregates `reteach_next`, `misconception_map`, and `evidence_feed` for teachers. Tested (with mocked Gemini calls) in `test_misconception_diagnosis_flow_and_teacher_dashboard`.
- **Courses, Lesson Notes & Seed CLI** (`backend/seed.py`, `backend/seed_content/`, `frontend/src/pages/student/CoursesPage.jsx`, `frontend/src/components/MarkdownRenderer.jsx`): Renders safe React JSX Markdown notes with click-to-reveal practice answers and supports idempotent seeding plus `--update-notes` (which skips teacher-edited notes). Verified in `test_seed_markdown_notes_and_update_notes_flag`.

### Partial or Missing (Honest Scope)
- **Code Execution Runner Has No OS/Container Isolation** (`backend/services/code_sandbox.py`): `execute_code()` runs `python -I` or `node` via `subprocess.run` inside a `tempfile.TemporaryDirectory` with a 5-second timeout and trimmed `PATH`. It does **not** use Docker containers, OS namespaces, memory/CPU limits, or network blocking.
- **No Trained ML Model:** Both recommendations (`recommendation_engine.py`) and RAG retrieval (`rag_service.py`) use scikit-learn TF-IDF / `MinMaxScaler` heuristics at request time; no custom model was trained.
- **In-Memory RAG Index:** `RAGKnowledgeIndex` lives in Python process memory and must be rebuilt per process; it is not backed by a persistent vector database.
- **Misconception Scope & API Key Dependency:** Diagnosis runs only on Python `coding` questions (not JavaScript, SQL, MCQ, or True/False) and falls back to `unsure` if `GEMINI_API_KEY` is missing. `teacher_dashboard()` also aggregates `MisconceptionDiagnosis` records across the platform rather than filtering solely by the logged-in teacher's courses.
- **Frontend Test Coverage & Auth Flows:** Only the production Vite bundle build was verified (`frontend/package.json` has no automated unit or browser test suite). Password reset, email verification, and refresh tokens are not implemented.
- **Duplicate Backup Files in Repo:** `backend/` still contains older `... 2.py` duplicate files alongside the active modules.

---

## 8 Likely Interview Questions & Answers

1. **How does authentication and teacher approval work, and how do you stop someone from registering as an admin?**  
   Public sign-up in `backend/routes/auth_routes.py` (`register()`) rejects any role other than `"student"` or `"teacher"` with HTTP `403`, and new teachers start with `approval_status="pending"`. Every protected route uses `@role_required` in `backend/utils/decorators.py`, which blocks non-approved teachers (`403`) until an admin calls `/api/admin/users/<id>/approve` in `backend/routes/admin_routes.py`. Admins are created only via `create_admin_user()` in `backend/app.py` (from `.env` on startup or `flask create-admin`).

2. **Did you train a machine learning model for the study path recommender?**  
   No. `generate_study_path()` in `backend/services/recommendation_engine.py` computes four features per topic at request time—assessment weakness, profile/interest `TfidfVectorizer` cosine similarity, difficulty match, and prerequisite readiness—scales them with `MinMaxScaler`, applies fixed weights (`0.45`, `0.25`, `0.20`, `0.10`), and sorts prerequisites with `_topological_prerequisite_sort()`.

3. **How does the RAG AI assistant retrieve context, and what happens if Gemini is unavailable?**  
   `RAGKnowledgeIndex.rebuild()` in `backend/services/rag_service.py` splits published course descriptions, topic Markdown, and resource text/uploaded files (including PDF text via `pypdf`) into ~550-character chunks and indexes them in memory with `TfidfVectorizer`. `answer_student_question()` retrieves the top chunks (with a `+0.15` score boost for the active topic) and sends them to the Gemini REST API, or falls back to returning grounded excerpts if `GEMINI_API_KEY` is missing or the API fails.

4. **Walk through how Python misconception diagnosis confirms and clears a bug.**  
   When `evaluate_submission()` in `backend/services/evaluation_service.py` sees a failed Python coding question, `diagnose_failed_python_question()` in `backend/services/misconception_service.py` asks Gemini to match it to one of the 10 entries in `backend/services/misconception_catalog.py` (or `"unsure"`). `submit_prediction()` then executes the catalog's short probe snippet in `execute_code()`, marks the status `"confirmed"` only if the student's wrong prediction matches the classic misconception output, generates a RAG explanation, and `submit_retry()` sets `"fixed"` only after a related Python coding problem passes all test cases.

5. **How does the code execution engine work, and how would you harden it for real untrusted users?**  
   `evaluate_code_against_tests()` and `execute_code()` in `backend/services/code_sandbox.py` write submitted code into a temporary directory and run `python -I` or `node` via `subprocess.run` with a 5-second timeout (`SANDBOX_TIMEOUT_SECONDS`) and truncated stdout/stderr. Because a local subprocess still shares the host kernel and network, production hardening would require running each execution inside an ephemeral container or microVM with network disabled, read-only filesystem, and strict CPU/memory cgroups.

6. **How do you grade mixed assessments and update student progress safely?**  
   In `backend/services/evaluation_service.py`, objective questions (`mcq`, `true_false`) are matched case-insensitively against `correct_answer`, while `coding` questions receive partial credit proportional to passed test cases. Results store per-topic accuracy (`weak_topic_ids` below `65%`), upsert rows in `Progress` (marking mastery `>= 75%` as `"completed"`), update `StudentProfile.skills`, and regenerate `StudyPath` items.

7. **How do you render Markdown lesson notes and keep seeded updates from overwriting teacher edits?**  
   The student topic view in `frontend/src/pages/student/CoursesPage.jsx` uses a custom pure-React parser (`frontend/src/components/MarkdownRenderer.jsx`) that turns headings, lists, dark code blocks, and hidden `:::answer` blocks into React elements without `dangerouslySetInnerHTML`. On the backend, `backend/seed.py --update-notes` stores SHA-256 hashes of seeded notes in `backend/seed_content/.note_history.json` and skips any topic whose database content no longer matches a known seeded hash.

8. **How is the React frontend structured so navigation stays usable across desktop and mobile?**  
   `frontend/src/components/Layout.jsx` locks `.app-shell` to `100dvh` with a fixed dark navbar and scrolls only the `.main-area` content pane below it, resetting `scrollTop` on route changes. It uses a `ResizeObserver` (`recomputeVisibleCount()`) to move overflowing role links into a **More** dropdown, fetches published courses with progress into a keyboard-accessible **Courses** dropdown pointing to `/student/courses/:courseId` (`frontend/src/App.jsx`), and switches to a hamburger menu below `900px` (`frontend/src/styles/index.css`).

---

## Verification Check Summary (Observed Before Writing This File)

- **Backend tests:** `.venv/bin/python -m pytest -v tests/test_platform.py` — **9 passed** (using SQLite in-memory/temp DBs in `TestingConfig`, with external Gemini API HTTP requests mocked in tests).
- **Frontend build:** `npm run build --prefix frontend` (`vite build`) — **passed** (`1655` modules transformed, producing `dist/assets/index-ByfQt_6H.css` and `dist/assets/index-BD_h6CMC.js`).
