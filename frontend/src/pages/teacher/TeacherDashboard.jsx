import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, CheckCircle2, Circle, Compass, Activity } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";

export default function TeacherDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/teacher/dashboard")
      .then((res) => setData(res.data.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <Layout title="Teacher Dashboard">
        <div className="card">Loading...</div>
      </Layout>
    );
  }

  const ov = data?.overview || {};
  const reteach = data?.reteach_next;
  const misconceptionMap = data?.misconception_map || [];
  const evidenceFeed = data?.evidence_feed || [];
  const checklist = data?.setup_checklist || {};
  const courses = data?.courses || [];

  const hasDiagnosisData = evidenceFeed.length > 0 || Boolean(reteach);
  const activeMapItems = misconceptionMap.filter((m) => m.total > 0);
  const displayedMap = activeMapItems.length > 0 ? activeMapItems : misconceptionMap.slice(0, 5);

  const checklistSteps = [
    { done: checklist.has_course, label: "Create your first course", to: "/teacher/courses" },
    { done: checklist.has_topic, label: "Add structured topics & notes", to: "/teacher/courses" },
    { done: checklist.has_coding_question, label: "Add a Python coding question", to: "/teacher/questions" },
    { done: checklist.has_student_submission, label: "Publish an assessment or exam", to: "/teacher/evaluations" },
    { done: checklist.has_diagnosis, label: "Wait for a student Python attempt to trigger diagnosis", to: "/teacher/students" },
  ];

  return (
    <Layout title="Teacher Dashboard">
      {/* Slim Summary Row */}
      <div className="slim-summary-row">
        <div className="slim-stat">
          <strong>{ov.total_courses ?? 0}</strong>
          <span>Courses</span>
        </div>
        <div className="slim-stat">
          <strong>{ov.total_topics ?? 0}</strong>
          <span>Topics</span>
        </div>
        <div className="slim-stat">
          <strong>{(ov.total_assessments ?? 0) + (ov.total_examinations ?? 0)}</strong>
          <span>Evaluations</span>
        </div>
        <div className="slim-stat">
          <strong>{ov.total_students ?? 0}</strong>
          <span>Students</span>
        </div>
        <div className="slim-stat">
          <strong>{ov.average_score ?? 0}%</strong>
          <span>Avg Score</span>
        </div>
        <div className="slim-stat">
          <strong>{ov.active_diagnoses ?? 0}</strong>
          <span>Active Misconceptions</span>
        </div>
        <div className="slim-stat">
          <strong>{ov.fixed_diagnoses ?? 0}</strong>
          <span>Fixed</span>
        </div>
      </div>

      {/* Setup Checklist when no diagnosis data exists yet */}
      {!hasDiagnosisData && (
        <div className="card" style={{ marginBottom: 18 }}>
          <div className="card-header">
            <div>
              <h2 className="card-title">Setup Checklist</h2>
              <p style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>
                Complete these steps to start collecting real Python misconception diagnoses from students
              </p>
            </div>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {checklistSteps.map((step) => (
              <div
                key={step.label}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 10,
                  padding: "10px 12px",
                  border: "1px solid var(--border)",
                  borderRadius: 9,
                  background: step.done ? "var(--emerald-soft)" : "var(--surface-muted)",
                  flexWrap: "wrap",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  {step.done ? (
                    <CheckCircle2 size={17} color="#059669" />
                  ) : (
                    <Circle size={17} color="#64748b" />
                  )}
                  <span style={{ fontWeight: 600, fontSize: "0.9rem" }}>{step.label}</span>
                </div>
                {!step.done && (
                  <Link to={step.to} className="btn btn-secondary btn-sm">
                    Open
                  </Link>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Reteach Next Card + Misconception Map */}
      <div className="grid grid-2" style={{ marginBottom: 18 }}>
        <div
          className="card"
          style={reteach ? { borderColor: "#fde68a", background: "#fffbeb" } : undefined}
        >
          <div className="card-header">
            <h2 className="card-title">
              <AlertTriangle size={17} style={{ verticalAlign: "text-bottom", marginRight: 6 }} color="#d97706" />
              Reteach Next
            </h2>
            {reteach && (
              <span className="badge badge-danger">
                {reteach.confirmed_count} confirmed &middot; {reteach.suspected_count} suspected
              </span>
            )}
          </div>
          {!reteach ? (
            <div className="empty-state">
              No active misconceptions detected yet. When students miss Python coding questions and
              complete predictions, the top topic to reteach will appear here.
            </div>
          ) : (
            <div>
              <h3 style={{ fontSize: "1.1rem", fontWeight: 800, marginBottom: 6 }}>{reteach.title}</h3>
              <p style={{ fontSize: "0.88rem", color: "var(--text-muted)", marginBottom: 12 }}>
                {reteach.description}
              </p>
              {reteach.affected_students?.length > 0 && (
                <div style={{ marginBottom: 12 }}>
                  <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: 6 }}>
                    Affected Students ({reteach.affected_students.length}):
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                    {reteach.affected_students.map((name) => (
                      <span key={name} className="badge badge-warning">
                        {name}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <Link to="/teacher/resources" className="btn btn-primary btn-sm">
                  Add Reteach Resource
                </Link>
                <Link to="/teacher/students" className="btn btn-secondary btn-sm">
                  View Students
                </Link>
              </div>
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">
              <Compass size={17} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
              Misconception Map
            </h2>
            <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
              suspected / confirmed / fixed
            </span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {displayedMap.map((m) => (
              <div
                key={m.key}
                style={{
                  padding: "10px 12px",
                  border: "1px solid var(--border)",
                  borderRadius: 9,
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 10,
                  flexWrap: "wrap",
                }}
              >
                <div style={{ minWidth: 160, flex: 1 }}>
                  <strong style={{ fontSize: "0.88rem" }}>{m.title}</strong>
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  <span className="badge badge-warning">{m.suspected} suspected</span>
                  <span className="badge badge-danger">{m.confirmed} confirmed</span>
                  <span className="badge badge-success">{m.fixed} fixed</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Evidence Feed & Courses */}
      <div className="grid grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">
              <Activity size={17} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
              Evidence Feed
            </h2>
          </div>
          {evidenceFeed.length === 0 ? (
            <div className="empty-state">
              No student prediction or retry evidence recorded yet.
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {evidenceFeed.map((ev) => (
                <div
                  key={ev.id}
                  style={{
                    padding: 12,
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                    <div>
                      <strong>{ev.student_name}</strong> &middot; {ev.misconception_title}
                    </div>
                    <span
                      className={`badge ${
                        ev.status === "fixed"
                          ? "badge-success"
                          : ev.status === "confirmed"
                          ? "badge-danger"
                          : ev.status === "suspected"
                          ? "badge-warning"
                          : "badge-info"
                      }`}
                    >
                      {ev.status}
                    </span>
                  </div>
                  {ev.student_prediction && (
                    <div style={{ fontSize: "0.82rem", color: "var(--text-muted)", marginTop: 6 }}>
                      Predicted: <code>{ev.student_prediction}</code> &middot; True output:{" "}
                      <code>{ev.expected_output}</code>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">My Courses</h2>
            <Link to="/teacher/courses" className="btn btn-secondary btn-sm">
              Create / Edit
            </Link>
          </div>
          {courses.length === 0 ? (
            <div className="empty-state">No courses created yet.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {courses.map((c) => (
                <div
                  key={c.id}
                  style={{
                    padding: 12,
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 8,
                    flexWrap: "wrap",
                  }}
                >
                  <div>
                    <strong>
                      {c.code}: {c.title}
                    </strong>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      {c.category} &middot; {c.topic_count} topics
                    </div>
                  </div>
                  <span className={`badge ${c.is_published ? "badge-success" : "badge-muted"}`}>
                    {c.is_published ? "Published" : "Draft"}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
}
