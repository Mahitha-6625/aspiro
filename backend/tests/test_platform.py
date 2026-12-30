import pytest
from app import create_app
from config import TestingConfig
from extensions import db


@pytest.fixture()
def app_instance():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app_instance):
    return app_instance.test_client()


def register_and_login(client, email, role="student", full_name="Test User"):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "password123",
            "full_name": full_name,
            "role": role,
        },
    )
    assert resp.status_code == 201
    return resp.get_json()["data"]


def create_admin_and_login(app_instance, client, email="admin@test.edu", full_name="Admin One"):
    runner = app_instance.test_cli_runner()
    res = runner.invoke(
        args=["create-admin", "--email", email, "--name", full_name],
        input="password123\npassword123\n",
    )
    assert res.exit_code == 0, res.output
    login_resp = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    assert login_resp.status_code == 200
    return login_resp.get_json()["data"]["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_health_check(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["success"] is True


def test_role_security_and_teacher_approval_workflow(app_instance, client):
    # 1. Admin self-registration and arbitrary roles must be rejected with 403
    for bad_role in ("admin", "ADMIN", "superuser", "moderator"):
        resp = client.post(
            "/api/auth/register",
            json={
                "email": f"{bad_role}@test.edu",
                "password": "password123",
                "full_name": "Bad Role",
                "role": bad_role,
            },
        )
        assert resp.status_code == 403

    # 2. Student registration works and starts approved
    student_data = register_and_login(client, "stu@test.edu", role="student", full_name="Student")
    student_token = student_data["access_token"]
    assert student_data["user"]["role"] == "student"
    assert student_data["user"]["approval_status"] == "approved"

    # 3. Teacher registration starts as "pending" and is blocked from teacher APIs
    teacher_data = register_and_login(client, "tea@test.edu", role="teacher", full_name="Pending Teacher")
    teacher_token = teacher_data["access_token"]
    teacher_id = teacher_data["user"]["id"]
    assert teacher_data["user"]["role"] == "teacher"
    assert teacher_data["user"]["approval_status"] == "pending"

    me_resp = client.get("/api/auth/me", headers=auth_header(teacher_token))
    assert me_resp.status_code == 200
    assert me_resp.get_json()["data"]["user"]["approval_status"] == "pending"

    blocked_dash = client.get("/api/teacher/dashboard", headers=auth_header(teacher_token))
    assert blocked_dash.status_code == 403
    assert "awaiting administrator approval" in blocked_dash.get_json()["message"].lower()

    blocked_create = client.post(
        "/api/teacher/courses",
        json={"code": "BLK101", "title": "Blocked"},
        headers=auth_header(teacher_token),
    )
    assert blocked_create.status_code == 403

    # 4. Only admins can approve or reject teachers
    assert client.post(f"/api/admin/users/{teacher_id}/approve", headers=auth_header(student_token)).status_code == 403
    assert client.post(f"/api/admin/users/{teacher_id}/approve", headers=auth_header(teacher_token)).status_code == 403
    assert client.post(f"/api/admin/users/{teacher_id}/reject", headers=auth_header(student_token)).status_code == 403

    # 5. Create admin via Flask CLI `create-admin` and approve teacher
    admin_token = create_admin_and_login(app_instance, client, email="cli_admin@test.edu", full_name="CLI Admin")
    approve_resp = client.post(f"/api/admin/users/{teacher_id}/approve", headers=auth_header(admin_token))
    assert approve_resp.status_code == 200
    assert approve_resp.get_json()["data"]["user"]["approval_status"] == "approved"

    # 6. Approved teacher now has access to teacher APIs
    ok_dash = client.get("/api/teacher/dashboard", headers=auth_header(teacher_token))
    assert ok_dash.status_code == 200
    ok_course = client.post(
        "/api/teacher/courses",
        json={"code": "OK101", "title": "Approved Course"},
        headers=auth_header(teacher_token),
    )
    assert ok_course.status_code == 201

    # 7. Rejected teacher stays blocked
    rej_teacher = register_and_login(client, "rej@test.edu", role="teacher", full_name="Rejected Teacher")
    rej_id = rej_teacher["user"]["id"]
    rej_token = rej_teacher["access_token"]
    rej_action = client.post(f"/api/admin/users/{rej_id}/reject", headers=auth_header(admin_token))
    assert rej_action.status_code == 200
    assert rej_action.get_json()["data"]["user"]["approval_status"] == "rejected"
    assert client.get("/api/teacher/dashboard", headers=auth_header(rej_token)).status_code == 403


def test_end_to_end_teacher_student_admin_workflow(app_instance, client):
    # 1. Create Admin via CLI, register Teacher & Student, Admin approves Teacher
    admin_token = create_admin_and_login(app_instance, client, email="a@test.edu", full_name="Admin One")
    teacher_data = register_and_login(client, "t@test.edu", role="teacher", full_name="Teacher One")
    teacher_token = teacher_data["access_token"]
    assert client.post(f"/api/admin/users/{teacher_data['user']['id']}/approve", headers=auth_header(admin_token)).status_code == 200
    student_token = register_and_login(client, "s@test.edu", role="student", full_name="Student One")["access_token"]

    # 2. RBAC enforcement: student cannot access admin or teacher endpoints
    assert client.get("/api/admin/dashboard", headers=auth_header(student_token)).status_code == 403
    assert client.post("/api/teacher/courses", json={"code": "X1", "title": "X"}, headers=auth_header(student_token)).status_code == 403

    # 3. Teacher creates Course, 2 Topics (Python Basics & SQL Joins), and Resources
    c_resp = client.post(
        "/api/teacher/courses",
        json={"code": "CS101", "title": "Core CS", "category": "Programming", "difficulty": "beginner"},
        headers=auth_header(teacher_token),
    )
    assert c_resp.status_code == 201
    course_id = c_resp.get_json()["data"]["course"]["id"]

    t_py = client.post(
        "/api/teacher/topics",
        json={
            "course_id": course_id,
            "title": "Python Basics",
            "description": "Variables and loops",
            "content_markdown": "Python loops iterate sequences using for and while.",
            "order_index": 1,
            "tags": ["Python"],
        },
        headers=auth_header(teacher_token),
    ).get_json()["data"]["topic"]["id"]

    t_sql = client.post(
        "/api/teacher/topics",
        json={
            "course_id": course_id,
            "title": "SQL Joins",
            "description": "INNER and LEFT JOIN",
            "content_markdown": "LEFT JOIN keeps all rows from the left table and NULLs for unmatched right rows.",
            "order_index": 2,
            "tags": ["SQL", "Joins"],
        },
        headers=auth_header(teacher_token),
    ).get_json()["data"]["topic"]["id"]

    res_resp = client.post(
        "/api/teacher/resources",
        json={
            "topic_id": t_sql,
            "title": "SQL Joins Guide",
            "resource_type": "notes",
            "content_text": "LEFT JOIN preserves unmatched rows from the left table, whereas INNER JOIN only keeps matching keys.",
        },
        headers=auth_header(teacher_token),
    )
    assert res_resp.status_code == 201

    # 4. Teacher creates Assessment with MCQ + Coding question
    a_resp = client.post(
        "/api/teacher/assessments",
        json={"title": "Diagnostic Check", "assessment_type": "initial_diagnostic", "course_id": course_id},
        headers=auth_header(teacher_token),
    )
    assert a_resp.status_code == 201
    assessment_id = a_resp.get_json()["data"]["assessment"]["id"]

    q1_id = client.post(
        "/api/teacher/questions",
        json={
            "assessment_id": assessment_id,
            "topic_id": t_py,
            "question_type": "mcq",
            "prompt": "Keyword for loop?",
            "options": ["for", "switch"],
            "correct_answer": "for",
            "marks": 2,
        },
        headers=auth_header(teacher_token),
    ).get_json()["data"]["question"]["id"]

    q2_id = client.post(
        "/api/teacher/questions",
        json={
            "assessment_id": assessment_id,
            "topic_id": t_sql,
            "question_type": "mcq",
            "prompt": "Which join keeps all left rows?",
            "options": ["INNER JOIN", "LEFT JOIN"],
            "correct_answer": "LEFT JOIN",
            "marks": 2,
        },
        headers=auth_header(teacher_token),
    ).get_json()["data"]["question"]["id"]

    q3_id = client.post(
        "/api/teacher/questions",
        json={
            "assessment_id": assessment_id,
            "topic_id": t_py,
            "question_type": "coding",
            "prompt": "Print double of input int",
            "test_cases": [{"input": "4\n", "expected_output": "8"}],
            "marks": 2,
        },
        headers=auth_header(teacher_token),
    ).get_json()["data"]["question"]["id"]

    # 5. Student submits Assessment: gets Python right (MCQ + coding), SQL Joins wrong
    sub_resp = client.post(
        f"/api/assessments/{assessment_id}/submit",
        json={
            "time_taken_seconds": 90,
            "answers": [
                {"question_id": q1_id, "answer": "for"},
                {"question_id": q2_id, "answer": "INNER JOIN"},
                {"question_id": q3_id, "answer": "n = int(input())\nprint(n * 2)"},
            ],
        },
        headers=auth_header(student_token),
    )
    assert sub_resp.status_code == 200
    eval_data = sub_resp.get_json()["data"]
    assert eval_data["result"]["score"] == 4.0
    assert eval_data["result"]["max_score"] == 6.0
    weak_titles = [w["topic_title"] for w in eval_data["weak_areas"]]
    assert "SQL Joins" in weak_titles

    # Verify active AI recommendation exists for weak topic and can be dismissed
    recs = client.get("/api/student/recommendations", headers=auth_header(student_token)).get_json()["data"]["recommendations"]
    assert len(recs) >= 1
    assert any(r["topic_title"] == "SQL Joins" for r in recs)
    dis_resp = client.post(
        f"/api/student/recommendations/{recs[0]['id']}/dismiss",
        headers=auth_header(student_token),
    )
    assert dis_resp.status_code == 200

    # 6. Student tests RAG AI Learning Assistant
    rag_resp = client.post(
        "/api/ai/ask",
        json={"question": "How does LEFT JOIN work?"},
        headers=auth_header(student_token),
    )
    assert rag_resp.status_code == 200
    rag_data = rag_resp.get_json()["data"]
    assert len(rag_data["sources"]) >= 1
    assert "LEFT JOIN" in rag_data["answer"]

    # 7. Student runs code in Code Playground
    play_resp = client.post(
        "/api/playground/run",
        json={"language": "python", "source_code": "print(6 * 7)"},
        headers=auth_header(student_token),
    )
    assert play_resp.status_code == 200
    assert play_resp.get_json()["data"]["execution"]["stdout"].strip() == "42"

    # 8. Teacher creates Timed Examination and Student submits
    ex_id = client.post(
        "/api/teacher/examinations",
        json={"title": "Final Exam", "course_id": course_id, "duration_minutes": 30},
        headers=auth_header(teacher_token),
    ).get_json()["data"]["examination"]["id"]

    ex_q = client.post(
        "/api/teacher/questions",
        json={
            "examination_id": ex_id,
            "topic_id": t_sql,
            "question_type": "true_false",
            "prompt": "LEFT JOIN keeps left table rows.",
            "options": ["True", "False"],
            "correct_answer": "True",
            "marks": 5,
        },
        headers=auth_header(teacher_token),
    ).get_json()["data"]["question"]["id"]

    ex_sub = client.post(
        f"/api/examinations/{ex_id}/submit",
        json={"time_taken_seconds": 60, "answers": [{"question_id": ex_q, "answer": "True"}]},
        headers=auth_header(student_token),
    )
    assert ex_sub.status_code == 200
    assert ex_sub.get_json()["data"]["result"]["passed"] is True

    # 9. Admin Analytics & Dashboard
    adm_dash = client.get("/api/admin/dashboard", headers=auth_header(admin_token))
    assert adm_dash.status_code == 200
    assert adm_dash.get_json()["data"]["stats"]["total_courses"] == 1

    adm_ana = client.get("/api/admin/analytics", headers=auth_header(admin_token))
    assert adm_ana.status_code == 200
    assert adm_ana.get_json()["data"]["rag_index"]["total_chunks"] >= 1

    # 10. Teacher uploads a study file & Student downloads it; dismiss recommendation
    import io
    up_resp = client.post(
        "/api/teacher/resources",
        data={
            "topic_id": str(t_sql),
            "title": "Joins Cheat Sheet",
            "resource_type": "notes",
            "file": (io.BytesIO(b"SQL LEFT JOIN notes"), "joins.txt"),
        },
        content_type="multipart/form-data",
        headers=auth_header(teacher_token),
    )
    assert up_resp.status_code == 201
    uploaded_res = up_resp.get_json()["data"]["resource"]
    assert uploaded_res["has_file"] is True

    dl_resp = client.get(
        f"/api/student/resources/{uploaded_res['id']}/download",
        headers=auth_header(student_token),
    )
    assert dl_resp.status_code == 200
    assert b"SQL LEFT JOIN notes" in dl_resp.data

    # Clean up uploaded test file via teacher resource DELETE
    del_resp = client.delete(
        f"/api/teacher/resources/{uploaded_res['id']}",
        headers=auth_header(teacher_token),
    )
    assert del_resp.status_code == 200

    perf_resp = client.get("/api/teacher/students/performance", headers=auth_header(teacher_token))
    assert perf_resp.status_code == 200
    assert perf_resp.get_json()["data"]["students"][0]["coding_runs"] == 1


def test_ai_assistant_gemini_4_hydrogen(monkeypatch):
    from unittest.mock import MagicMock

    app = create_app(TestingConfig)
    app.config["GEMINI_API_KEY"] = "test-gemini-key"
    app.config["GEMINI_MODEL"] = "gemini-4-hydrogen"

    with app.app_context():
        db.create_all()
        c = app.test_client()
        token = register_and_login(c, "ai_student@test.edu", role="student", full_name="AI Student")["access_token"]

        cfg_resp = c.get("/api/ai/config", headers=auth_header(token))
        assert cfg_resp.status_code == 200
        cfg = cfg_resp.get_json()["data"]
        assert cfg["active_provider"] == "gemini"
        assert cfg["gemini_configured"] is True
        assert cfg["gemini_model"] == "gemini-4-hydrogen"

        called_urls = []
        attempts = {"count": 0}

        def fake_post(url, **kwargs):
            called_urls.append(url)
            attempts["count"] += 1
            mock_resp = MagicMock()
            if attempts["count"] == 1:
                mock_resp.status_code = 503
                mock_resp.json.return_value = {"error": {"message": "High demand"}}
                mock_resp.text = "High demand"
                return mock_resp
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"thought": True, "text": "Internal reasoning"},
                                {"text": "Gemini 4 Hydrogen explanation of SQL Joins."},
                            ]
                        }
                    }
                ]
            }
            return mock_resp

        monkeypatch.setattr("services.rag_service.requests.post", fake_post)

        gm_resp = c.post(
            "/api/ai/ask",
            json={"question": "Explain SQL Joins"},
            headers=auth_header(token),
        )
        assert gm_resp.status_code == 200
        data = gm_resp.get_json()["data"]
        assert data["provider"] == "gemini"
        assert attempts["count"] == 2
        assert "gemini-4-hydrogen:generateContent" in called_urls[0]
        assert "Internal reasoning" not in data["answer"]
        assert "Gemini 4 Hydrogen explanation" in data["answer"]

        def always_503(url, **kwargs):
            r = MagicMock()
            r.status_code = 503
            r.json.return_value = {"error": {"message": "Temporarily unavailable"}}
            r.text = "Temporarily unavailable"
            return r

        monkeypatch.setattr("services.rag_service.requests.post", always_503)
        err_resp = c.post(
            "/api/ai/ask",
            json={"question": "Explain Recursion"},
            headers=auth_header(token),
        )
        assert err_resp.status_code == 200
        err_answer = err_resp.get_json()["data"]["answer"]
        assert "is not configured" not in err_answer
        assert "503" in err_answer

        db.session.remove()
        db.drop_all()


def test_env_admin_startup_bootstrap_idempotency_and_login(tmp_path, caplog):
    from flask_jwt_extended import decode_token
    from models.user import User

    db_file = tmp_path / "bootstrap_test.sqlite"

    class MissingEnvConfig(TestingConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_file}"
        ADMIN_EMAIL = ""
        ADMIN_PASSWORD = ""

    # 1. Missing ADMIN_EMAIL / ADMIN_PASSWORD skips cleanly without crashing
    app_missing = create_app(MissingEnvConfig)
    with app_missing.app_context():
        assert User.query.count() == 0

    class BootstrapConfig(TestingConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_file}"
        ADMIN_EMAIL = "env_admin@test.edu"
        ADMIN_PASSWORD = "EnvPassword123!"
        ADMIN_NAME = "Env Admin"

    # 2. First startup creates the admin once
    app1 = create_app(BootstrapConfig)
    with app1.app_context():
        admins = User.query.filter_by(email="env_admin@test.edu").all()
        assert len(admins) == 1
        assert admins[0].role == "admin"
        assert admins[0].approval_status == "approved"

    # 3. Restarting app does not create a duplicate or overwrite password
    class BootstrapRestartConfig(BootstrapConfig):
        ADMIN_PASSWORD = "DifferentPassword999!"

    app2 = create_app(BootstrapRestartConfig)
    with app2.app_context():
        admins = User.query.filter_by(email="env_admin@test.edu").all()
        assert len(admins) == 1
        client2 = app2.test_client()

        # Public admin registration must still be rejected
        reg_resp = client2.post(
            "/api/auth/register",
            json={
                "email": "attacker@test.edu",
                "password": "password123",
                "full_name": "Attacker",
                "role": "admin",
            },
        )
        assert reg_resp.status_code == 403

        # Admin can log in with the original password (was not overwritten)
        login_resp = client2.post(
            "/api/auth/login",
            json={"email": "env_admin@test.edu", "password": "EnvPassword123!"},
        )
        assert login_resp.status_code == 200
        login_data = login_resp.get_json()["data"]
        assert login_data["user"]["role"] == "admin"
        decoded = decode_token(login_data["access_token"])
        assert decoded["role"] == "admin"

        # Admin is not blocked by teacher approval checks and can reach admin dashboard
        dash_resp = client2.get(
            "/api/admin/dashboard",
            headers=auth_header(login_data["access_token"]),
        )
        assert dash_resp.status_code == 200

        # 4. Existing non-admin email must NOT be promoted; clear warning logged
        client2.post(
            "/api/auth/register",
            json={
                "email": "existing_student@test.edu",
                "password": "password123",
                "full_name": "Student User",
                "role": "student",
            },
        )

    class ConflictConfig(TestingConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_file}"
        ADMIN_EMAIL = "existing_student@test.edu"
        ADMIN_PASSWORD = "AnotherPassword123!"

    caplog.clear()
    app3 = create_app(ConflictConfig)
    with app3.app_context():
        stu = User.query.filter_by(email="existing_student@test.edu").first()
        assert stu is not None
        assert stu.role == "student"
    assert any(
        "already belongs to a non-admin" in rec.message and "use another email" in rec.message
        for rec in caplog.records
    )


def test_misconception_diagnosis_flow_and_teacher_dashboard(monkeypatch):
    from unittest.mock import MagicMock

    app = create_app(TestingConfig)
    app.config["GEMINI_API_KEY"] = "test-gemini-key"
    app.config["GEMINI_MODEL"] = "gemini-4-hydrogen"

    with app.app_context():
        db.create_all()
        c = app.test_client()

        admin_token = create_admin_and_login(app, c, email="adm_m@test.edu", full_name="Admin M")
        t_data = register_and_login(c, "tea_m@test.edu", role="teacher", full_name="Teacher M")
        teacher_token = t_data["access_token"]
        assert c.post(f"/api/admin/users/{t_data['user']['id']}/approve", headers=auth_header(admin_token)).status_code == 200
        student_token = register_and_login(c, "stu_m@test.edu", role="student", full_name="Student M")["access_token"]

        # 1. Verify 10 misconceptions catalog and empty setup checklist on teacher dashboard
        cat_resp = c.get("/api/misconceptions/catalog", headers=auth_header(student_token))
        assert cat_resp.status_code == 200
        assert len(cat_resp.get_json()["data"]["misconceptions"]) == 10

        empty_dash = c.get("/api/teacher/dashboard", headers=auth_header(teacher_token)).get_json()["data"]
        assert empty_dash["reteach_next"] is None
        assert empty_dash["evidence_feed"] == []
        assert empty_dash["setup_checklist"]["has_course"] is False

        # 2. Teacher creates course, topic, resource (for RAG), assessment, and Python + JS coding questions
        course_id = c.post(
            "/api/teacher/courses",
            json={"code": "PY10", "title": "Python Lab", "category": "Programming"},
            headers=auth_header(teacher_token),
        ).get_json()["data"]["course"]["id"]

        topic_id = c.post(
            "/api/teacher/topics",
            json={
                "course_id": course_id,
                "title": "List References",
                "content_markdown": "b = a aliases the same list; use a.copy() to clone.",
                "tags": ["Python", "Lists"],
            },
            headers=auth_header(teacher_token),
        ).get_json()["data"]["topic"]["id"]

        c.post(
            "/api/teacher/resources",
            json={
                "topic_id": topic_id,
                "title": "Aliasing vs Copy Guide",
                "resource_type": "notes",
                "content_text": "Assigning b = a makes b reference the same list object in memory, so b.append(3) mutates a as well.",
            },
            headers=auth_header(teacher_token),
        )

        a_id = c.post(
            "/api/teacher/assessments",
            json={"title": "Python List Test", "assessment_type": "coding_assessment", "course_id": course_id},
            headers=auth_header(teacher_token),
        ).get_json()["data"]["assessment"]["id"]

        q_py_id = c.post(
            "/api/teacher/questions",
            json={
                "assessment_id": a_id,
                "topic_id": topic_id,
                "question_type": "coding",
                "language": "python",
                "prompt": "Read ints, copy safely, append 99 to copy, print original then copy.",
                "test_cases": [{"input": "1 2\n", "expected_output": "[1, 2]\n[1, 2, 99]"}],
                "marks": 5,
            },
            headers=auth_header(teacher_token),
        ).get_json()["data"]["question"]["id"]

        q_js_id = c.post(
            "/api/teacher/questions",
            json={
                "assessment_id": a_id,
                "topic_id": topic_id,
                "question_type": "coding",
                "language": "javascript",
                "prompt": "JS question should not trigger Python misconception diagnosis",
                "test_cases": [{"input": "", "expected_output": "ok"}],
                "marks": 2,
            },
            headers=auth_header(teacher_token),
        ).get_json()["data"]["question"]["id"]

        def fake_gemini(url, **kwargs):
            import json as _json
            payload = kwargs.get("json", {})
            text = _json.dumps(payload)
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            if "diagnosing a student's failed Python" in text:
                ans = '{"misconception_key": "list_aliasing", "reason": "Used b = a instead of copying."}'
            else:
                ans = "In Python, b = a binds both names to the same list object, so mutating b mutates a."
            mock_resp.json.return_value = {"candidates": [{"content": {"parts": [{"text": ans}]}}]}
            return mock_resp

        monkeypatch.setattr("services.misconception_service.requests.post", fake_gemini)
        monkeypatch.setattr("services.rag_service.requests.post", fake_gemini)

        # 3. Student submits wrong Python answer (and wrong JS answer); only Python triggers diagnosis
        sub_resp = c.post(
            f"/api/assessments/{a_id}/submit",
            json={
                "answers": [
                    {"question_id": q_py_id, "answer": "a = [1, 2]\nb = a\nb.append(3)\nprint(a)\nprint(b)"},
                    {"question_id": q_js_id, "answer": "console.log('wrong')"},
                ]
            },
            headers=auth_header(student_token),
        )
        assert sub_resp.status_code == 200
        diagnoses = sub_resp.get_json()["data"]["diagnoses"]
        assert len(diagnoses) == 1
        diag = diagnoses[0]
        assert diag["misconception_key"] == "list_aliasing"
        assert diag["status"] == "suspected"

        # 4. Student predicts wrong output matching the misconception -> confirmed + RAG explanation
        pred_resp = c.post(
            f"/api/misconceptions/{diag['id']}/predict",
            json={"prediction": "[1, 2]"},
            headers=auth_header(student_token),
        )
        assert pred_resp.status_code == 200
        pred_data = pred_resp.get_json()["data"]
        assert pred_data["confirmed"] is True
        assert pred_data["true_output"] == "[1, 2, 3]"
        assert pred_data["diagnosis"]["status"] == "confirmed"
        assert "same list" in pred_data["diagnosis"]["explanation"].lower()

        # Teacher Dashboard reflects Reteach Next, Misconception Map, and Evidence Feed
        dash1 = c.get("/api/teacher/dashboard", headers=auth_header(teacher_token)).get_json()["data"]
        assert dash1["reteach_next"]["key"] == "list_aliasing"
        assert dash1["reteach_next"]["confirmed_count"] == 1
        assert len(dash1["evidence_feed"]) == 1

        # 5. Failing retry keeps status as confirmed; passing retry marks it fixed
        fail_retry = c.post(
            f"/api/misconceptions/{diag['id']}/retry",
            json={"source_code": "print('wrong')"},
            headers=auth_header(student_token),
        )
        assert fail_retry.status_code == 200
        assert fail_retry.get_json()["data"]["fixed"] is False
        assert fail_retry.get_json()["data"]["diagnosis"]["status"] == "confirmed"

        pass_retry = c.post(
            f"/api/misconceptions/{diag['id']}/retry",
            json={
                "source_code": "a = list(map(int, input().split()))\nb = a.copy()\nb.append(99)\nprint(a)\nprint(b)\n"
            },
            headers=auth_header(student_token),
        )
        assert pass_retry.status_code == 200
        assert pass_retry.get_json()["data"]["fixed"] is True
        assert pass_retry.get_json()["data"]["diagnosis"]["status"] == "fixed"

        # 6. Test Gemini returning "unsure"
        def fake_unsure(url, **kwargs):
            r = MagicMock()
            r.status_code = 200
            r.json.return_value = {
                "candidates": [{"content": {"parts": [{"text": '{"misconception_key": "unsure", "reason": "Unclear bug"}'}]}}]
            }
            return r

        monkeypatch.setattr("services.misconception_service.requests.post", fake_unsure)
        unsure_sub = c.post(
            f"/api/assessments/{a_id}/submit",
            json={"answers": [{"question_id": q_py_id, "answer": "print('broken')"}]},
            headers=auth_header(student_token),
        )
        assert unsure_sub.status_code == 200
        assert unsure_sub.get_json()["data"]["diagnoses"][0]["status"] == "unsure"

        db.session.remove()
        db.drop_all()


def test_teacher_course_and_topic_defaults(app_instance, client):
    admin_token = create_admin_and_login(app_instance, client, email="adm_d@test.edu", full_name="Admin D")
    t_data = register_and_login(client, "tea_d@test.edu", role="teacher", full_name="Teacher D")
    teacher_token = t_data["access_token"]
    assert client.post(
        f"/api/admin/users/{t_data['user']['id']}/approve",
        headers=auth_header(admin_token),
    ).status_code == 200

    # Missing title rejected
    assert client.post(
        "/api/teacher/courses",
        json={"title": "   ", "description": "No title"},
        headers=auth_header(teacher_token),
    ).status_code == 400

    # Blank course code auto-generates unique codes and defaults category/difficulty
    c1 = client.post(
        "/api/teacher/courses",
        json={"title": "Python Fundamentals", "description": "Intro"},
        headers=auth_header(teacher_token),
    )
    assert c1.status_code == 201
    c1_data = c1.get_json()["data"]["course"]
    assert c1_data["code"]
    assert c1_data["category"] == "Programming"
    assert c1_data["difficulty"] == "beginner"

    c2 = client.post(
        "/api/teacher/courses",
        json={"title": "Python Fundamentals"},
        headers=auth_header(teacher_token),
    )
    assert c2.status_code == 201
    assert c2.get_json()["data"]["course"]["code"] != c1_data["code"]

    # Topic defaults: order = next number, minutes = 30, difficulty = beginner
    t1 = client.post(
        "/api/teacher/topics",
        json={"course_id": c1_data["id"], "title": "Variables", "content_markdown": "Notes 1"},
        headers=auth_header(teacher_token),
    )
    assert t1.status_code == 201
    t1_data = t1.get_json()["data"]["topic"]
    assert t1_data["order_index"] == 1
    assert t1_data["estimated_minutes"] == 30
    assert t1_data["difficulty"] == "beginner"

    t2 = client.post(
        "/api/teacher/topics",
        json={"course_id": c1_data["id"], "title": "Loops", "content_markdown": "Notes 2"},
        headers=auth_header(teacher_token),
    )
    assert t2.status_code == 201
    assert t2.get_json()["data"]["topic"]["order_index"] == 2


def test_seed_markdown_notes_and_update_notes_flag(tmp_path):
    import io
    import re
    import sqlite3
    from contextlib import redirect_stdout
    from pathlib import Path
    from models.curriculum import Course, Topic
    from models.user import User
    import seed as seed_mod

    # 1. All 15 seed_content markdown files exist, are 500-800 words, have 3 hidden answers,
    #    and every Python / SQL code example matches its documented output on temp/isolated execution.
    for (course_code, _topic_title), rel_path in seed_mod.TOPIC_NOTE_FILES.items():
        md_path = seed_mod.SEED_CONTENT_DIR / rel_path
        assert md_path.exists(), f"Missing markdown note: {md_path}"
        text = md_path.read_text(encoding="utf-8")
        words = len(re.findall(r"\S+", text))
        assert 500 <= words <= 800, f"{rel_path} word count {words} outside 500-800"
        assert len(re.findall(r"^:::answer\b", text, flags=re.MULTILINE)) == 3

        if course_code == "SEED-SQL301":
            pairs = re.findall(r"```sql\n(.*?)\n```\s*```output\n(.*?)\n```", text, flags=re.DOTALL)
            assert 2 <= len(pairs) <= 3
            for sql_block, expected in pairs:
                conn = sqlite3.connect(":memory:")
                conn.execute("PRAGMA foreign_keys = ON;")
                last_out = ""
                for stmt in [s.strip() for s in sql_block.split(";") if s.strip()]:
                    cur = conn.execute(stmt)
                    if cur.description:
                        cols = [d[0] for d in cur.description]
                        rows = [[("NULL" if v is None else str(v)) for v in r] for r in cur.fetchall()]
                        widths = [max([len(c)] + [len(r[i]) for r in rows]) for i, c in enumerate(cols)]
                        hdr = " | ".join(c.ljust(widths[i]) for i, c in enumerate(cols)).rstrip()
                        sep = "-+-".join("-" * w for w in widths)
                        body = [(" | ".join(r[i].ljust(widths[i]) for i in range(len(cols)))).rstrip() for r in rows]
                        last_out = "\n".join([hdr, sep] + body)
                    else:
                        conn.commit()
                conn.close()
                assert last_out.strip() == expected.strip(), f"SQL mismatch in {rel_path}"
        else:
            pairs = re.findall(r"```python\n(.*?)\n```\s*```output\n(.*?)\n```", text, flags=re.DOTALL)
            assert 2 <= len(pairs) <= 3
            for code, expected in pairs:
                buf = io.StringIO()
                ns = {}
                with redirect_stdout(buf):
                    exec(compile(code, rel_path, "exec"), ns, ns)
                assert buf.getvalue().rstrip("\n") == expected.rstrip("\n"), f"Py mismatch in {rel_path}"

    # 2. --update-notes updates untouched seeded topics, skips teacher-edited ones, and never duplicates/deletes.
    db_file = tmp_path / "notes_update.sqlite"

    class LocalNotesConfig(TestingConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_file}"

    app = create_app(LocalNotesConfig)
    with app.app_context():
        teacher = User(email="t_notes@test.edu", full_name="T", role="teacher", approval_status="approved")
        teacher.set_password("pass1234")
        db.session.add(teacher)
        db.session.flush()

        # Non-seeded custom course/topic must remain untouched
        custom_course = Course(
            code="CUSTOM-1", title="Custom", category="Other", teacher_id=teacher.id, is_published=True
        )
        db.session.add(custom_course)
        db.session.flush()
        custom_topic = Topic(
            course_id=custom_course.id, title="Teacher Custom Topic", content_markdown="Original custom note", order_index=1
        )
        db.session.add(custom_topic)

        # Seeded course with 2 topics: 1 untouched short note, 1 edited by teacher
        py_spec = seed_mod.COURSE_SPECS[0]
        py_course = Course(
            code=py_spec["code"], title=py_spec["title"], category="Programming", teacher_id=teacher.id, is_published=True
        )
        db.session.add(py_course)
        db.session.flush()

        t1_spec = py_spec["topics"][0]
        t2_spec = py_spec["topics"][1]
        t1 = Topic(course_id=py_course.id, title=t1_spec["title"], content_markdown=t1_spec["notes"], order_index=1)
        t2 = Topic(course_id=py_course.id, title=t2_spec["title"], content_markdown="Teacher customized this note.", order_index=2)
        db.session.add_all([t1, t2])
        db.session.commit()
        before_topic_count = Topic.query.count()

    manifest = tmp_path / "note_history.json"
    summary1 = seed_mod.update_seeded_notes(manifest_path=manifest, app=app)
    assert f"{py_spec['title']} / {t1_spec['title']}" in summary1["updated"]
    assert f"{py_spec['title']} / {t2_spec['title']}" in summary1["skipped_edited"]

    # Re-running is idempotent and still skips the teacher-edited topic
    summary2 = seed_mod.update_seeded_notes(manifest_path=manifest, app=app)
    assert summary2["updated"] == []
    assert f"{py_spec['title']} / {t1_spec['title']}" in summary2["unchanged"]
    assert f"{py_spec['title']} / {t2_spec['title']}" in summary2["skipped_edited"]

    with app.app_context():
        assert Topic.query.count() == before_topic_count
        assert Topic.query.filter_by(title=t1_spec["title"]).first().content_markdown.startswith("# Variables")
        assert Topic.query.filter_by(title=t2_spec["title"]).first().content_markdown == "Teacher customized this note."
        assert Topic.query.filter_by(title="Teacher Custom Topic").first().content_markdown == "Original custom note"


def test_topic_and_course_completion_without_resources(app_instance, client):
    admin_token = create_admin_and_login(app_instance, client, email="adm_nr@test.edu", full_name="Admin NR")
    t_data = register_and_login(client, "tea_nr@test.edu", role="teacher", full_name="Teacher NR")
    teacher_token = t_data["access_token"]
    assert client.post(
        f"/api/admin/users/{t_data['user']['id']}/approve",
        headers=auth_header(admin_token),
    ).status_code == 200
    student_token = register_and_login(client, "stu_nr@test.edu", role="student", full_name="Student NR")["access_token"]

    course_id = client.post(
        "/api/teacher/courses",
        json={"title": "Notes Only Course", "is_published": True},
        headers=auth_header(teacher_token),
    ).get_json()["data"]["course"]["id"]

    t1_id = client.post(
        "/api/teacher/topics",
        json={"course_id": course_id, "title": "Topic One", "content_markdown": "# Intro"},
        headers=auth_header(teacher_token),
    ).get_json()["data"]["topic"]["id"]

    t2_id = client.post(
        "/api/teacher/topics",
        json={"course_id": course_id, "title": "Topic Two", "content_markdown": "# Deep Dive"},
        headers=auth_header(teacher_token),
    ).get_json()["data"]["topic"]["id"]

    # Complete Topic One with 0 resources attached -> 50% course completion
    p1 = client.post(
        f"/api/student/topics/{t1_id}/progress",
        json={"status": "completed", "time_spent_minutes": 20},
        headers=auth_header(student_token),
    )
    assert p1.status_code == 200
    assert p1.get_json()["data"]["progress"]["status"] == "completed"

    c_mid = client.get("/api/student/courses", headers=auth_header(student_token)).get_json()["data"]["courses"]
    target_mid = next(c for c in c_mid if c["id"] == course_id)
    assert target_mid["completion_percentage"] == 50.0

    # Complete Topic Two with 0 resources -> 100% course completion
    p2 = client.post(
        f"/api/student/topics/{t2_id}/progress",
        json={"status": "completed", "time_spent_minutes": 20},
        headers=auth_header(student_token),
    )
    assert p2.status_code == 200

    c_done = client.get("/api/student/courses", headers=auth_header(student_token)).get_json()["data"]["courses"]
    target_done = next(c for c in c_done if c["id"] == course_id)
    assert target_done["completion_percentage"] == 100.0
    assert all(t["student_status"] == "completed" for t in target_done["topics"])




