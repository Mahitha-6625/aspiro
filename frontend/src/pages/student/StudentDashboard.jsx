import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, RefreshCw, Sparkles, AlertTriangle } from "lucide-react";
import Layout from "../../components/Layout";
import MisconceptionFlow from "../../components/MisconceptionFlow";
import api from "../../services/api";

export default function StudentDashboard() {
  const [data, setData] = useState(null);
  const [diagnoses, setDiagnoses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadDashboard = async () => {
    try {
      const [dashRes, diagRes] = await Promise.all([
        api.get("/student/dashboard"),
        api.get("/misconceptions?status=active"),
      ]);
      setData(dashRes.data.data);
      setDiagnoses(diagRes.data.data.diagnoses || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const handleRefreshPath = async () => {
    setRefreshing(true);
    try {
      await api.post("/student/study-path/refresh");
      await loadDashboard();
    } finally {
      setRefreshing(false);
    }
  };

  if (loading) {
    return (
      <Layout title="Student Dashboard">
        <div className="card">Loading dashboard...</div>
      </Layout>
    );
  }

  const ov = data?.overview || {};
  const studyPath = data?.study_path;
  const recommendations = data?.recommendations || [];
  const weakAreas = data?.weak_areas || [];
  const pendingAssessments = data?.pending_assessments || [];
  const recentResults = data?.recent_results || [];
  const examinations = data?.examinations || [];

  return (
    <Layout title={`Welcome back, ${data?.student?.full_name || "Student"}`}>
      <div className="grid grid-4" style={{ marginBottom: 20 }}>
        <div className="stat-card">
          <div className="stat-label">Overall Progress</div>
          <div className="stat-value">{ov.overall_progress ?? 0}%</div>
          <div className="progress-track" style={{ marginTop: 8 }}>
            <div className="progress-fill" style={{ width: `${ov.overall_progress ?? 0}%` }} />
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Topics Completed</div>
          <div className="stat-value">
            {ov.completed_topics ?? 0} / {ov.total_topics ?? 0}
          </div>
          <div className="stat-sub">{ov.in_progress_topics ?? 0} in progress</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Pending Assessments</div>
          <div className="stat-value">{ov.pending_assessments_count ?? 0}</div>
          <div className="stat-sub">{ov.assessments_taken ?? 0} completed</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Average Score</div>
          <div className="stat-value">{ov.average_score ?? 0}%</div>
          <div className="stat-sub">Across assessments &amp; exams</div>
        </div>
      </div>

      {weakAreas.length > 0 && (
        <div className="card" style={{ marginBottom: 20, borderColor: "#fde68a", background: "#fffbeb" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
            <AlertTriangle size={18} color="#d97706" />
            <strong>Weak Topics Detected &amp; Prioritized in Your Study Path</strong>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {weakAreas.map((w) => (
              <span key={w.topic_id} className="badge badge-warning">
                {w.topic_title} {w.accuracy !== undefined ? `(${w.accuracy}%)` : ""}
              </span>
            ))}
          </div>
        </div>
      )}

      {diagnoses.length > 0 && (
        <div style={{ marginBottom: 20 }}>
          <MisconceptionFlow
            diagnoses={diagnoses}
            onUpdated={(updated) =>
              setDiagnoses((prev) => prev.map((item) => (item.id === updated.id ? updated : item)))
            }
          />
        </div>
      )}

      <div className="grid grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Current AI Study Path</h2>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={handleRefreshPath}
                disabled={refreshing}
              >
                <RefreshCw size={14} />
                {refreshing ? "Updating AI Path..." : "Recalculate AI Study Path"}
              </button>
              <Link to="/student/study-path" className="btn btn-secondary btn-sm">
                Full Path <ArrowRight size={14} />
              </Link>
            </div>
          </div>
          {studyPath?.items?.length ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <p style={{ fontSize: "0.86rem", color: "var(--text-muted)" }}>{studyPath.summary}</p>
              {studyPath.items.slice(0, 5).map((item) => (
                <div
                  key={item.id}
                  style={{
                    padding: "10px 12px",
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 10,
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600, fontSize: "0.9rem" }}>
                      {item.step_order}. {item.topic_title}
                    </div>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      {item.course_title} &middot; {item.estimated_minutes} min
                    </div>
                  </div>
                  <span
                    className={`badge ${
                      item.status === "completed"
                        ? "badge-success"
                        : item.priority_label === "critical_gap"
                        ? "badge-danger"
                        : item.priority_label === "high"
                        ? "badge-warning"
                        : "badge-primary"
                    }`}
                  >
                    {item.status === "completed" ? "completed" : item.priority_label.replace("_", " ")}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">
              No topics available yet. Once a teacher publishes courses and topics, your personalized
              study path will appear here automatically.
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">
              <Sparkles size={16} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
              AI Topic &amp; Resource Recommendations
            </h2>
          </div>
          {recommendations.length ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {recommendations.slice(0, 4).map((rec) => (
                <div
                  key={rec.id}
                  style={{ padding: 12, border: "1px solid var(--border)", borderRadius: 9 }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                    <strong style={{ fontSize: "0.92rem" }}>{rec.topic_title}</strong>
                    <span className="badge badge-info">{rec.category.replace("_", " ")}</span>
                  </div>
                  <p style={{ fontSize: "0.82rem", color: "var(--text-muted)", marginTop: 4 }}>
                    {rec.reason}
                  </p>
                  {rec.resource && (
                    <div style={{ marginTop: 6, fontSize: "0.8rem" }}>
                      Suggested Resource: <strong>{rec.resource.title}</strong> ({rec.resource.resource_type})
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">
              No recommendations yet. Complete your profile or wait for courses to be published.
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Pending Assessments &amp; Exams</h2>
            <Link to="/student/assessments" className="btn btn-secondary btn-sm">
              View All
            </Link>
          </div>
          {pendingAssessments.length === 0 && examinations.length === 0 ? (
            <div className="empty-state">No pending assessments or examinations at the moment.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {pendingAssessments.map((a) => (
                <div
                  key={`a-${a.id}`}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: 10,
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600, fontSize: "0.9rem" }}>{a.title}</div>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      {a.assessment_type.replace("_", " ")} &middot; {a.question_count} questions &middot; {a.time_limit_minutes}m
                    </div>
                  </div>
                  <Link to="/student/assessments" className="btn btn-primary btn-sm">
                    Start
                  </Link>
                </div>
              ))}
              {examinations.map((ex) => (
                <div
                  key={`e-${ex.id}`}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: 10,
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600, fontSize: "0.9rem" }}>{ex.title}</div>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      Online Examination &middot; {ex.duration_minutes} mins
                    </div>
                  </div>
                  <Link to="/student/examinations" className="btn btn-secondary btn-sm">
                    Exam Portal
                  </Link>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Recent Evaluation Scores</h2>
            <Link to="/student/progress" className="btn btn-secondary btn-sm">
              Progress Report
            </Link>
          </div>
          {recentResults.length === 0 ? (
            <div className="empty-state">You haven&apos;t submitted any assessments or exams yet.</div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Title</th>
                    <th>Score</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {recentResults.map((r) => (
                    <tr key={r.id}>
                      <td>{r.title}</td>
                      <td>
                        {r.score}/{r.max_score} ({r.percentage}%)
                      </td>
                      <td>
                        <span className={`badge ${r.passed ? "badge-success" : "badge-danger"}`}>
                          {r.passed ? "Passed" : "Needs Review"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
}

