import React, { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";

export default function TeacherEvaluationsPage() {
  const [courses, setCourses] = useState([]);
  const [assessments, setAssessments] = useState([]);
  const [exams, setExams] = useState([]);
  const [aForm, setAForm] = useState({
    title: "",
    description: "",
    assessment_type: "topic_test",
    course_id: "",
    time_limit_minutes: 20,
    passing_score: 60,
  });
  const [eForm, setEForm] = useState({
    title: "",
    description: "",
    course_id: "",
    duration_minutes: 30,
    passing_percentage: 60,
  });
  const [msg, setMsg] = useState("");

  const loadAll = async () => {
    const [cRes, aRes, eRes] = await Promise.all([
      api.get("/teacher/courses"),
      api.get("/teacher/assessments"),
      api.get("/teacher/examinations"),
    ]);
    setCourses(cRes.data.data.courses || []);
    setAssessments(aRes.data.data.assessments || []);
    setExams(eRes.data.data.examinations || []);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const createAssessment = async (e) => {
    e.preventDefault();
    await api.post("/teacher/assessments", {
      ...aForm,
      course_id: aForm.course_id ? Number(aForm.course_id) : null,
      time_limit_minutes: Number(aForm.time_limit_minutes),
      passing_score: Number(aForm.passing_score),
    });
    setAForm({ ...aForm, title: "", description: "" });
    setMsg("Assessment created. Add questions to it in the Question Bank.");
    await loadAll();
  };

  const createExam = async (e) => {
    e.preventDefault();
    await api.post("/teacher/examinations", {
      ...eForm,
      course_id: eForm.course_id ? Number(eForm.course_id) : null,
      duration_minutes: Number(eForm.duration_minutes),
      passing_percentage: Number(eForm.passing_percentage),
    });
    setEForm({ ...eForm, title: "", description: "" });
    setMsg("Online Examination created. Add questions to it in the Question Bank.");
    await loadAll();
  };

  const toggleAssessmentPublish = async (a) => {
    await api.put(`/teacher/assessments/${a.id}`, { is_published: !a.is_published });
    await loadAll();
  };

  const toggleExamPublish = async (ex) => {
    await api.put(`/teacher/examinations/${ex.id}`, { is_published: !ex.is_published });
    await loadAll();
  };

  const deleteAssessment = async (id) => {
    await api.delete(`/teacher/assessments/${id}`);
    await loadAll();
  };

  const deleteExam = async (id) => {
    await api.delete(`/teacher/examinations/${id}`);
    await loadAll();
  };

  return (
    <Layout title="Assessment & Examination Management">
      {msg && <div className="alert alert-success">{msg}</div>}

      <div className="grid grid-2" style={{ marginBottom: 20 }}>
        <form className="card" onSubmit={createAssessment}>
          <div className="card-header">
            <h2 className="card-title">Create Assessment</h2>
          </div>
          <div className="form-group">
            <label className="form-label">Title</label>
            <input
              className="input"
              value={aForm.title}
              onChange={(e) => setAForm({ ...aForm, title: e.target.value })}
              required
            />
          </div>
          <div className="grid grid-2">
            <div className="form-group">
              <label className="form-label">Assessment Type</label>
              <select
                value={aForm.assessment_type}
                onChange={(e) => setAForm({ ...aForm, assessment_type: e.target.value })}
              >
                <option value="initial_diagnostic">Initial Diagnostic</option>
                <option value="skill_assessment">Skill Assessment</option>
                <option value="topic_test">Topic Test</option>
                <option value="practice_test">Practice Test</option>
                <option value="coding_assessment">Coding Assessment</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Course (Optional)</label>
              <select
                value={aForm.course_id}
                onChange={(e) => setAForm({ ...aForm, course_id: e.target.value })}
              >
                <option value="">General / Cross-Course</option>
                {courses.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid grid-2">
            <div className="form-group">
              <label className="form-label">Time Limit (min)</label>
              <input
                type="number"
                className="input"
                value={aForm.time_limit_minutes}
                onChange={(e) => setAForm({ ...aForm, time_limit_minutes: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Passing Score (%)</label>
              <input
                type="number"
                className="input"
                value={aForm.passing_score}
                onChange={(e) => setAForm({ ...aForm, passing_score: e.target.value })}
              />
            </div>
          </div>
          <div className="form-group">
            <label className="form-label">Description</label>
            <textarea
              rows={2}
              value={aForm.description}
              onChange={(e) => setAForm({ ...aForm, description: e.target.value })}
            />
          </div>
          <button type="submit" className="btn btn-primary">
            <Plus size={15} /> Create Assessment
          </button>
        </form>

        <form className="card" onSubmit={createExam}>
          <div className="card-header">
            <h2 className="card-title">Create Timed Examination</h2>
          </div>
          <div className="form-group">
            <label className="form-label">Examination Title</label>
            <input
              className="input"
              value={eForm.title}
              onChange={(e) => setEForm({ ...eForm, title: e.target.value })}
              required
            />
          </div>
          <div className="grid grid-3">
            <div className="form-group">
              <label className="form-label">Course</label>
              <select
                value={eForm.course_id}
                onChange={(e) => setEForm({ ...eForm, course_id: e.target.value })}
              >
                <option value="">Comprehensive</option>
                {courses.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Duration (min)</label>
              <input
                type="number"
                className="input"
                value={eForm.duration_minutes}
                onChange={(e) => setEForm({ ...eForm, duration_minutes: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Pass %</label>
              <input
                type="number"
                className="input"
                value={eForm.passing_percentage}
                onChange={(e) => setEForm({ ...eForm, passing_percentage: e.target.value })}
              />
            </div>
          </div>
          <div className="form-group">
            <label className="form-label">Description</label>
            <textarea
              rows={2}
              value={eForm.description}
              onChange={(e) => setEForm({ ...eForm, description: e.target.value })}
            />
          </div>
          <button type="submit" className="btn btn-primary">
            <Plus size={15} /> Create Examination
          </button>
        </form>
      </div>

      <div className="grid grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Assessments ({assessments.length})</h2>
          </div>
          {assessments.length === 0 ? (
            <div className="empty-state">No assessments created yet.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {assessments.map((a) => (
                <div
                  key={a.id}
                  style={{
                    padding: 12,
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 8,
                  }}
                >
                  <div>
                    <strong>{a.title}</strong>{" "}
                    <span className={`badge ${a.is_published ? "badge-success" : "badge-muted"}`}>
                      {a.is_published ? "Published" : "Draft"}
                    </span>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      {a.assessment_type.replace("_", " ")} &middot; {a.question_count} questions
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: 6 }}>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => toggleAssessmentPublish(a)}
                    >
                      {a.is_published ? "Hide" : "Publish"}
                    </button>
                    <button
                      type="button"
                      className="btn btn-danger-outline btn-sm"
                      onClick={() => deleteAssessment(a.id)}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Online Examinations ({exams.length})</h2>
          </div>
          {exams.length === 0 ? (
            <div className="empty-state">No examinations created yet.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {exams.map((ex) => (
                <div
                  key={ex.id}
                  style={{
                    padding: 12,
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 8,
                  }}
                >
                  <div>
                    <strong>{ex.title}</strong>{" "}
                    <span className={`badge ${ex.is_published ? "badge-success" : "badge-muted"}`}>
                      {ex.is_published ? "Published" : "Draft"}
                    </span>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      {ex.duration_minutes} mins &middot; {ex.question_count} questions
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: 6 }}>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => toggleExamPublish(ex)}
                    >
                      {ex.is_published ? "Hide" : "Publish"}
                    </button>
                    <button
                      type="button"
                      className="btn btn-danger-outline btn-sm"
                      onClick={() => deleteExam(ex.id)}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
}
