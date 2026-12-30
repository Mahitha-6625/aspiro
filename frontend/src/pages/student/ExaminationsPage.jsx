import React, { useEffect, useState, useRef } from "react";
import { Timer, CheckCircle, XCircle, Play } from "lucide-react";
import Layout from "../../components/Layout";
import MisconceptionFlow from "../../components/MisconceptionFlow";
import api from "../../services/api";

export default function ExaminationsPage() {
  const [exams, setExams] = useState([]);
  const [activeExam, setActiveExam] = useState(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState({});
  const [codeOutputs, setCodeOutputs] = useState({});
  const [testingQid, setTestingQid] = useState(null);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [totalSeconds, setTotalSeconds] = useState(0);
  const [evaluation, setEvaluation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const answersRef = useRef(answers);
  answersRef.current = answers;

  const loadExams = async () => {
    try {
      const res = await api.get("/examinations");
      setExams(res.data.data.examinations || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadExams();
  }, []);

  useEffect(() => {
    if (!activeExam) return;
    if (secondsLeft <= 0) {
      handleSubmit();
      return;
    }
    const id = setTimeout(() => setSecondsLeft((s) => s - 1), 1000);
    return () => clearTimeout(id);
  }, [activeExam, secondsLeft]);

  const startExam = async (id) => {
    setEvaluation(null);
    setCodeOutputs({});
    const res = await api.get(`/examinations/${id}`);
    const exam = res.data.data.examination;
    const init = {};
    (exam.questions || []).forEach((q) => {
      init[q.id] = q.question_type === "coding" ? q.starter_code || "" : "";
    });
    const secs = (exam.duration_minutes || 30) * 60;
    setAnswers(init);
    setCurrentIdx(0);
    setTotalSeconds(secs);
    setSecondsLeft(secs);
    setActiveExam(exam);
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
            stderr: err.response?.data?.message || "Execution error",
            passed: false,
          },
        },
      }));
    } finally {
      setTestingQid(null);
    }
  };

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    if (!activeExam || submitting) return;
    setSubmitting(true);
    try {
      const taken = Math.max(0, totalSeconds - secondsLeft);
      const payload = {
        time_taken_seconds: taken,
        answers: Object.entries(answersRef.current).map(([qid, ans]) => ({
          question_id: Number(qid),
          answer: ans,
        })),
      };
      const res = await api.post(`/examinations/${activeExam.id}/submit`, payload);
      setEvaluation(res.data.data);
      setActiveExam(null);
      await loadExams();
    } finally {
      setSubmitting(false);
    }
  };

  const formatClock = (s) => {
    const m = Math.floor(s / 60);
    const rem = s % 60;
    return `${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
  };

  const questions = activeExam?.questions || [];
  const currentQ = questions[currentIdx];
  const answeredCount = questions.filter((q) => String(answers[q.id] || "").trim().length > 0).length;

  return (
    <Layout title="Online Examinations">
      {evaluation && (
        <div className="card" style={{ marginBottom: 20 }}>
          <div className="card-header">
            <div>
              <h2 className="card-title">Examination Result: {evaluation.result.title}</h2>
              <p style={{ fontSize: "0.86rem", color: "var(--text-muted)" }}>
                Score: {evaluation.result.score}/{evaluation.result.max_score} ({evaluation.result.percentage}%) &middot; Time:{" "}
                {Math.floor((evaluation.result.time_taken_seconds || 0) / 60)}m {(evaluation.result.time_taken_seconds || 0) % 60}s
              </p>
            </div>
            <span className={`badge ${evaluation.result.passed ? "badge-success" : "badge-danger"}`}>
              {evaluation.result.passed ? "Passed" : "Failed"}
            </span>
          </div>

          {evaluation.weak_areas?.length > 0 && (
            <div className="alert alert-info">
              AI Study Path Updated — Weak areas detected:{" "}
              <strong>{evaluation.weak_areas.map((w) => w.topic_title).join(", ")}</strong>
            </div>
          )}

          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {evaluation.result.answers_detail.map((item, i) => (
              <div key={item.question_id} style={{ padding: 10, border: "1px solid var(--border)", borderRadius: 8 }}>
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <strong>
                    Q{i + 1}. {item.prompt}
                  </strong>
                  <span>
                    {item.is_correct ? <CheckCircle size={15} color="#059669" /> : <XCircle size={15} color="#dc2626" />}{" "}
                    {item.earned_marks}/{item.max_marks}
                  </span>
                </div>
                {item.explanation && (
                  <p style={{ fontSize: "0.82rem", color: "var(--text-muted)", marginTop: 4 }}>
                    {item.explanation}
                  </p>
                )}
              </div>
            ))}
          </div>

          <MisconceptionFlow diagnoses={evaluation.diagnoses || []} />
        </div>
      )}

      {activeExam ? (
        <form className="grid" style={{ gridTemplateColumns: "1fr 270px", alignItems: "start" }} onSubmit={handleSubmit}>
          <div className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">{activeExam.title}</h2>
                <p style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>
                  Question {currentIdx + 1} of {questions.length}
                </p>
              </div>
              <div className="badge badge-danger" style={{ fontSize: "0.95rem", padding: "7px 14px" }}>
                <Timer size={16} /> {formatClock(secondsLeft)}
              </div>
            </div>

            {currentQ && (
              <div style={{ padding: 14, border: "1px solid var(--border)", borderRadius: 10 }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
                  <strong>
                    Question {currentIdx + 1} ({currentQ.marks} marks)
                  </strong>
                  <span className="badge badge-muted">{currentQ.question_type}</span>
                </div>
                <p style={{ marginBottom: 12 }}>{currentQ.prompt}</p>

                {currentQ.question_type === "coding" ? (
                  <div>
                    <textarea
                      className="code-editor"
                      value={answers[currentQ.id] || ""}
                      onChange={(e) => setAnswers({ ...answers, [currentQ.id]: e.target.value })}
                    />
                    <div style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 8 }}>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => handleTestCode(currentQ)}
                        disabled={testingQid === currentQ.id}
                      >
                        <Play size={14} /> {testingQid === currentQ.id ? "Running..." : "Test Code"}
                      </button>
                      {codeOutputs[currentQ.id]?.test_report && (
                        <span
                          className={`badge ${
                            codeOutputs[currentQ.id].test_report.all_passed ? "badge-success" : "badge-warning"
                          }`}
                        >
                          {codeOutputs[currentQ.id].test_report.passed_count}/
                          {codeOutputs[currentQ.id].test_report.total_count} passed
                        </span>
                      )}
                    </div>
                    {codeOutputs[currentQ.id]?.execution && (
                      <pre
                        style={{
                          marginTop: 8,
                          padding: 10,
                          borderRadius: 8,
                          background: "#0f172a",
                          color: "#e2e8f0",
                          fontSize: "0.8rem",
                          overflowX: "auto",
                        }}
                      >
                        {codeOutputs[currentQ.id].execution.stdout ||
                          codeOutputs[currentQ.id].execution.stderr ||
                          "(no output)"}
                      </pre>
                    )}
                  </div>
                ) : (
                  <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    {(currentQ.options || []).map((opt) => (
                      <label
                        key={opt}
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: 10,
                          padding: "9px 12px",
                          border: "1px solid var(--border)",
                          borderRadius: 8,
                          cursor: "pointer",
                        }}
                      >
                        <input
                          type="radio"
                          name={`ex-q-${currentQ.id}`}
                          checked={answers[currentQ.id] === opt}
                          onChange={() => setAnswers({ ...answers, [currentQ.id]: opt })}
                        />
                        <span>{opt}</span>
                      </label>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div style={{ display: "flex", justifyContent: "space-between", marginTop: 16 }}>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={currentIdx === 0}
                onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
              >
                Previous
              </button>
              {currentIdx < questions.length - 1 ? (
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => setCurrentIdx((i) => Math.min(questions.length - 1, i + 1))}
                >
                  Next Question
                </button>
              ) : (
                <button type="submit" className="btn btn-primary" disabled={submitting}>
                  {submitting ? "Submitting..." : "Finish & Submit Exam"}
                </button>
              )}
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h3 className="card-title">Question Palette</h3>
              <span className="badge badge-info">
                {answeredCount}/{questions.length}
              </span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 8, marginBottom: 16 }}>
              {questions.map((q, idx) => {
                const isAnswered = String(answers[q.id] || "").trim().length > 0;
                const isCurrent = idx === currentIdx;
                return (
                  <button
                    key={q.id}
                    type="button"
                    onClick={() => setCurrentIdx(idx)}
                    style={{
                      padding: "8px 0",
                      borderRadius: 8,
                      fontWeight: 700,
                      cursor: "pointer",
                      border: isCurrent ? "2px solid var(--primary)" : "1px solid var(--border)",
                      background: isAnswered ? "var(--emerald-soft)" : "var(--surface)",
                      color: isAnswered ? "var(--emerald)" : "var(--text)",
                    }}
                  >
                    {idx + 1}
                  </button>
                );
              })}
            </div>
            <button type="submit" className="btn btn-primary" style={{ width: "100%" }} disabled={submitting}>
              {submitting ? "Submitting Exam..." : "Submit Examination"}
            </button>
          </div>
        </form>
      ) : loading ? (
        <div className="card">Loading examinations...</div>
      ) : exams.length === 0 ? (
        <div className="empty-state">
          No timed examinations published yet. Teachers can create examinations in the Teacher Portal.
        </div>
      ) : (
        <div className="grid grid-2">
          {exams.map((ex) => (
            <div key={ex.id} className="card">
              <div className="card-header">
                <span className="badge badge-info">{ex.duration_minutes} Minutes</span>
                <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                  {ex.question_count} Questions &middot; {ex.total_marks} Marks
                </span>
              </div>
              <h3 style={{ fontSize: "1.05rem", fontWeight: 700 }}>{ex.title}</h3>
              <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", margin: "6px 0 12px" }}>
                {ex.description}
              </p>
              {ex.latest_result && (
                <div style={{ fontSize: "0.82rem", marginBottom: 12 }}>
                  Previous Score: <strong>{ex.latest_result.percentage}%</strong>
                </div>
              )}
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => startExam(ex.id)}
                disabled={ex.question_count === 0}
              >
                <Timer size={16} /> {ex.question_count === 0 ? "No Questions Yet" : "Start Timed Exam"}
              </button>
            </div>
          ))}
        </div>
      )}
    </Layout>
  );
}
