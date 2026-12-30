import React, { useEffect, useState } from "react";
import { ClipboardCheck, CheckCircle, XCircle, Play } from "lucide-react";
import Layout from "../../components/Layout";
import MisconceptionFlow from "../../components/MisconceptionFlow";
import api from "../../services/api";

export default function AssessmentsPage() {
  const [assessments, setAssessments] = useState([]);
  const [active, setActive] = useState(null);
  const [answers, setAnswers] = useState({});
  const [codeOutputs, setCodeOutputs] = useState({});
  const [testingQid, setTestingQid] = useState(null);
  const [evaluation, setEvaluation] = useState(null);
  const [startTime, setStartTime] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const loadList = async () => {
    try {
      const res = await api.get("/assessments");
      setAssessments(res.data.data.assessments || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadList();
  }, []);

  const startAssessment = async (id) => {
    setEvaluation(null);
    setCodeOutputs({});
    const res = await api.get(`/assessments/${id}`);
    const a = res.data.data.assessment;
    const initAns = {};
    (a.questions || []).forEach((q) => {
      initAns[q.id] = q.question_type === "coding" ? q.starter_code || "" : "";
    });
    setAnswers(initAns);
    setActive(a);
    setStartTime(Date.now());
  };

  const handleTestCode = async (q) => {
    setTestingQid(q.id);
    try {
      const res = await api.post("/playground/run", {
        language: q.language || "python",
        source_code: answers[q.id] || "",
        question_id: q.id,
        topic_id: q.topic_id || null,
      });
      setCodeOutputs((prev) => ({ ...prev, [q.id]: res.data.data }));
    } catch (err) {
      setCodeOutputs((prev) => ({
        ...prev,
        [q.id]: {
          execution: {
            stdout: "",
            stderr: err.response?.data?.message || "Failed to execute code.",
            passed: false,
          },
        },
      }));
    } finally {
      setTestingQid(null);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const elapsed = startTime ? Math.round((Date.now() - startTime) / 1000) : 0;
      const payload = {
        time_taken_seconds: elapsed,
        answers: Object.entries(answers).map(([qid, ans]) => ({
          question_id: Number(qid),
          answer: ans,
        })),
      };
      const res = await api.post(`/assessments/${active.id}/submit`, payload);
      setEvaluation(res.data.data);
      setActive(null);
      await loadList();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout title="Assessments & Automated Evaluation">
      {evaluation && (
        <div className="card" style={{ marginBottom: 20, borderColor: evaluation.result.passed ? "#a7f3d0" : "#fecaca" }}>
          <div className="card-header">
            <div>
              <h2 className="card-title">Evaluation Report: {evaluation.result.title}</h2>
              <p style={{ fontSize: "0.86rem", color: "var(--text-muted)" }}>
                Score: {evaluation.result.score} / {evaluation.result.max_score} ({evaluation.result.percentage}%)
              </p>
            </div>
            <span className={`badge ${evaluation.result.passed ? "badge-success" : "badge-danger"}`}>
              {evaluation.result.passed ? "Passed" : "Needs Improvement"}
            </span>
          </div>

          {evaluation.weak_areas?.length > 0 && (
            <div className="alert alert-info">
              AI Study Path Updated — Weak areas prioritized:{" "}
              <strong>{evaluation.weak_areas.map((w) => w.topic_title).join(", ")}</strong>
            </div>
          )}

          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {evaluation.result.answers_detail.map((item, idx) => (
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
                    {item.is_correct ? <CheckCircle size={16} color="#059669" /> : <XCircle size={16} color="#dc2626" />}
                    {item.earned_marks}/{item.max_marks}
                  </span>
                </div>
                <div style={{ fontSize: "0.84rem", marginTop: 6 }}>
                  Your Answer: <code>{item.submitted_answer || "(blank)"}</code> &middot; Expected:{" "}
                  <code>{item.correct_answer}</code>
                </div>
                {item.explanation && (
                  <div style={{ fontSize: "0.82rem", color: "var(--text-muted)", marginTop: 4 }}>
                    Explanation: {item.explanation}
                  </div>
                )}
              </div>
            ))}
          </div>

          <MisconceptionFlow diagnoses={evaluation.diagnoses || []} />
        </div>
      )}

      {active ? (
        <form className="card" onSubmit={handleSubmit}>
          <div className="card-header">
            <div>
              <h2 className="card-title">{active.title}</h2>
              <p style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>{active.description}</p>
            </div>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => setActive(null)}>
              Cancel
            </button>
          </div>

          {(active.questions || []).length === 0 ? (
            <div className="empty-state">This assessment has no questions yet.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
              {active.questions.map((q, idx) => {
                const runOut = codeOutputs[q.id];
                return (
                  <div key={q.id} style={{ padding: 14, border: "1px solid var(--border)", borderRadius: 10 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
                      <strong>
                        Question {idx + 1} ({q.marks} pts)
                      </strong>
                      <span className="badge badge-muted">
                        {q.question_type} &middot; {q.difficulty}
                      </span>
                    </div>
                    <p style={{ marginBottom: 12 }}>{q.prompt}</p>

                    {q.question_type === "coding" ? (
                      <div>
                        <textarea
                          className="code-editor"
                          value={answers[q.id] || ""}
                          onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })}
                        />
                        <div style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 8 }}>
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleTestCode(q)}
                            disabled={testingQid === q.id}
                          >
                            <Play size={14} /> {testingQid === q.id ? "Testing..." : "Test Code"}
                          </button>
                          {runOut?.test_report && (
                            <span className={`badge ${runOut.test_report.all_passed ? "badge-success" : "badge-warning"}`}>
                              {runOut.test_report.passed_count}/{runOut.test_report.total_count} test cases passed
                            </span>
                          )}
                        </div>
                        {runOut?.execution && (
                          <pre
                            style={{
                              marginTop: 8,
                              padding: 10,
                              borderRadius: 8,
                              background: "#0f172a",
                              color: runOut.execution.stderr ? "#fca5a5" : "#e2e8f0",
                              fontSize: "0.8rem",
                              overflowX: "auto",
                            }}
                          >
                            {runOut.execution.stdout || runOut.execution.stderr || "(no output)"}
                          </pre>
                        )}
                      </div>
                    ) : (
                      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                        {(q.options || []).map((opt) => (
                          <label
                            key={opt}
                            style={{
                              display: "flex",
                              alignItems: "center",
                              gap: 10,
                              padding: "8px 12px",
                              border: "1px solid var(--border)",
                              borderRadius: 8,
                              cursor: "pointer",
                            }}
                          >
                            <input
                              type="radio"
                              name={`q-${q.id}`}
                              checked={answers[q.id] === opt}
                              onChange={() => setAnswers({ ...answers, [q.id]: opt })}
                            />
                            <span>{opt}</span>
                          </label>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}

              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? "Evaluating Submission..." : "Submit for Automated Evaluation"}
              </button>
            </div>
          )}
        </form>
      ) : loading ? (
        <div className="card">Loading assessments...</div>
      ) : assessments.length === 0 ? (
        <div className="empty-state">
          No published assessments yet. Teachers can create assessments and questions from the Teacher Portal.
        </div>
      ) : (
        <div className="grid grid-2">
          {assessments.map((a) => (
            <div key={a.id} className="card">
              <div className="card-header">
                <span className="badge badge-primary">{a.assessment_type.replace("_", " ")}</span>
                <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                  {a.question_count} Questions &middot; {a.total_marks} Marks
                </span>
              </div>
              <h3 style={{ fontSize: "1.05rem", fontWeight: 700 }}>{a.title}</h3>
              <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", margin: "6px 0 12px" }}>
                {a.description}
              </p>
              {a.latest_result && (
                <div style={{ fontSize: "0.82rem", marginBottom: 12 }}>
                  Last Attempt: <strong>{a.latest_result.percentage}%</strong>{" "}
                  <span className={`badge ${a.latest_result.passed ? "badge-success" : "badge-warning"}`}>
                    {a.latest_result.passed ? "Passed" : "Review"}
                  </span>
                </div>
              )}
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => startAssessment(a.id)}
                disabled={a.question_count === 0}
              >
                <ClipboardCheck size={16} />{" "}
                {a.question_count === 0
                  ? "No Questions Yet"
                  : a.latest_result
                  ? "Retake Assessment"
                  : "Start Assessment"}
              </button>
            </div>
          ))}
        </div>
      )}
    </Layout>
  );
}
