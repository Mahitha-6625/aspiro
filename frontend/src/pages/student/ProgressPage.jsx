import React, { useEffect, useState } from "react";
import { CheckCircle, XCircle, Eye } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";

export default function ProgressPage() {
  const [data, setData] = useState(null);
  const [selectedResult, setSelectedResult] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/student/progress")
      .then((res) => setData(res.data.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <Layout title="Progress Tracking">
        <div className="card">Loading progress...</div>
      </Layout>
    );
  }

  const courseProg = data?.course_progress || [];
  const assessments = data?.assessment_results || [];
  const exams = data?.examination_results || [];
  const coding = data?.coding_stats || {};
  const weakAreas = data?.weak_areas || [];
  const allResults = [...assessments, ...exams];

  return (
    <Layout title="Progress Tracking & Performance Analytics">
      <div className="grid grid-3" style={{ marginBottom: 20 }}>
        <div className="stat-card">
          <div className="stat-label">Code Playground Runs</div>
          <div className="stat-value">{coding.total_runs ?? 0}</div>
          <div className="stat-sub">{coding.success_rate ?? 0}% pass rate</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Assessments Completed</div>
          <div className="stat-value">{assessments.length}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Examinations Completed</div>
          <div className="stat-value">{exams.length}</div>
        </div>
      </div>

      <div className="grid grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Course Completion</h2>
          </div>
          {courseProg.length === 0 ? (
            <div className="empty-state">No published courses available yet.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              {courseProg.map((c) => (
                <div key={c.course_id}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.88rem", marginBottom: 4 }}>
                    <strong>{c.title}</strong>
                    <span>
                      {c.completed_topics}/{c.total_topics} topics ({c.completion_percentage}%)
                    </span>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${c.completion_percentage}%` }} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Areas Needing Improvement</h2>
          </div>
          {weakAreas.length === 0 ? (
            <div className="empty-state">No weak topics detected right now.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {weakAreas.map((w) => (
                <div
                  key={w.topic_id}
                  style={{
                    padding: 12,
                    border: "1px solid #fde68a",
                    background: "#fffbeb",
                    borderRadius: 9,
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                  }}
                >
                  <div>
                    <strong>{w.topic_title}</strong>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{w.course_title}</div>
                  </div>
                  <span className="badge badge-warning">{w.accuracy}% Accuracy</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="card" style={{ marginBottom: selectedResult ? 20 : 0 }}>
        <div className="card-header">
          <h2 className="card-title">Assessment &amp; Examination History</h2>
        </div>
        {allResults.length === 0 ? (
          <div className="empty-state">No graded submissions yet.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Type</th>
                  <th>Score</th>
                  <th>Percentage</th>
                  <th>Result</th>
                  <th>Review</th>
                </tr>
              </thead>
              <tbody>
                {allResults.map((r) => (
                  <tr key={r.id}>
                    <td>{r.title}</td>
                    <td>
                      <span className="badge badge-muted">{r.kind.replace("_", " ")}</span>
                    </td>
                    <td>
                      {r.score} / {r.max_score}
                    </td>
                    <td>{r.percentage}%</td>
                    <td>
                      <span className={`badge ${r.passed ? "badge-success" : "badge-danger"}`}>
                        {r.passed ? "Passed" : "Needs Review"}
                      </span>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => setSelectedResult(selectedResult?.id === r.id ? null : r)}
                      >
                        <Eye size={13} /> {selectedResult?.id === r.id ? "Hide" : "Details"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {selectedResult && (
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Question Breakdown: {selectedResult.title}</h2>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => setSelectedResult(null)}>
              Close
            </button>
          </div>
          {!selectedResult.answers_detail?.length ? (
            <div className="empty-state">No per-question details available for this submission.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {selectedResult.answers_detail.map((item, idx) => (
                <div
                  key={item.question_id}
                  style={{
                    padding: 12,
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                    background: item.is_correct ? "#f0fdf4" : "#fef2f2",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <strong>
                      Q{idx + 1}. {item.prompt}
                    </strong>
                    <span style={{ display: "inline-flex", alignItems: "center", gap: 4, fontWeight: 700 }}>
                      {item.is_correct ? <CheckCircle size={15} color="#059669" /> : <XCircle size={15} color="#dc2626" />}
                      {item.earned_marks}/{item.max_marks}
                    </span>
                  </div>
                  <div style={{ fontSize: "0.84rem", marginTop: 4 }}>
                    Submitted: <code>{item.submitted_answer || "(blank)"}</code> &middot; Expected:{" "}
                    <code>{item.correct_answer}</code>
                  </div>
                  {item.explanation && (
                    <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: 4 }}>
                      {item.explanation}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </Layout>
  );
}
