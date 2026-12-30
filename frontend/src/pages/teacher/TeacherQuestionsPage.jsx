import React, { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";

export default function TeacherQuestionsPage() {
  const [questions, setQuestions] = useState([]);
  const [topics, setTopics] = useState([]);
  const [assessments, setAssessments] = useState([]);
  const [examinations, setExaminations] = useState([]);
  const [targetKind, setTargetKind] = useState("assessment");
  const [targetId, setTargetId] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [testCases, setTestCases] = useState([{ input: "", expected_output: "" }]);
  const [form, setForm] = useState({
    topic_id: "",
    question_type: "mcq",
    prompt: "",
    optionsText: "Option A\nOption B\nOption C\nOption D",
    correct_answer: "",
    starter_code: "",
    marks: 2,
    difficulty: "beginner",
    explanation: "",
  });
  const [msg, setMsg] = useState("");

  const loadAll = async () => {
    const [qRes, tRes, aRes, eRes] = await Promise.all([
      api.get("/teacher/questions"),
      api.get("/teacher/topics"),
      api.get("/teacher/assessments"),
      api.get("/teacher/examinations"),
    ]);
    setQuestions(qRes.data.data.questions || []);
    setTopics(tRes.data.data.topics || []);
    const aList = aRes.data.data.assessments || [];
    const eList = eRes.data.data.examinations || [];
    setAssessments(aList);
    setExaminations(eList);
    if (!targetId && aList.length) setTargetId(String(aList[0].id));
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMsg("");
    const options =
      form.question_type === "true_false"
        ? ["True", "False"]
        : form.question_type === "mcq"
        ? form.optionsText
            .split("\n")
            .map((s) => s.trim())
            .filter(Boolean)
        : [];

    const validTestCases =
      form.question_type === "coding"
        ? testCases.filter((tc) => tc.expected_output.trim() !== "")
        : [];

    await api.post("/teacher/questions", {
      assessment_id: targetKind === "assessment" && targetId ? Number(targetId) : null,
      examination_id: targetKind === "examination" && targetId ? Number(targetId) : null,
      topic_id: form.topic_id ? Number(form.topic_id) : null,
      question_type: form.question_type,
      prompt: form.prompt,
      options,
      correct_answer: form.correct_answer,
      starter_code: form.starter_code,
      test_cases: validTestCases,
      marks: Number(form.marks),
      difficulty: form.difficulty,
      explanation: form.explanation,
    });

    setForm((f) => ({ ...f, prompt: "", correct_answer: "", explanation: "" }));
    setTestCases([{ input: "", expected_output: "" }]);
    setMsg("Question added to evaluation bank.");
    await loadAll();
  };

  const handleDelete = async (id) => {
    await api.delete(`/teacher/questions/${id}`);
    await loadAll();
  };

  const targets = targetKind === "assessment" ? assessments : examinations;
  const visibleQuestions = questions.filter(
    (q) => typeFilter === "all" || q.question_type === typeFilter
  );

  return (
    <Layout title="Question Management">
      {msg && <div className="alert alert-success">{msg}</div>}

      <div className="grid grid-2" style={{ alignItems: "start" }}>
        <form className="card" onSubmit={handleSubmit}>
          <div className="card-header">
            <h2 className="card-title">Create Question</h2>
          </div>

          <div className="grid grid-2">
            <div className="form-group">
              <label className="form-label">Attach To</label>
              <select
                value={targetKind}
                onChange={(e) => {
                  setTargetKind(e.target.value);
                  setTargetId("");
                }}
              >
                <option value="assessment">Assessment</option>
                <option value="examination">Examination</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Select {targetKind}</label>
              <select value={targetId} onChange={(e) => setTargetId(e.target.value)} required>
                <option value="">Select...</option>
                {targets.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-3">
            <div className="form-group">
              <label className="form-label">Topic (for weak-area AI)</label>
              <select
                value={form.topic_id}
                onChange={(e) => setForm({ ...form, topic_id: e.target.value })}
              >
                <option value="">General</option>
                {topics.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title}
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Type</label>
              <select
                value={form.question_type}
                onChange={(e) => setForm({ ...form, question_type: e.target.value })}
              >
                <option value="mcq">Multiple Choice (MCQ)</option>
                <option value="true_false">True / False</option>
                <option value="coding">Coding Problem</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Marks</label>
              <input
                type="number"
                className="input"
                value={form.marks}
                onChange={(e) => setForm({ ...form, marks: e.target.value })}
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Question Prompt</label>
            <textarea
              rows={3}
              value={form.prompt}
              onChange={(e) => setForm({ ...form, prompt: e.target.value })}
              required
            />
          </div>

          {form.question_type === "mcq" && (
            <div className="form-group">
              <label className="form-label">Options (one per line)</label>
              <textarea
                rows={4}
                value={form.optionsText}
                onChange={(e) => setForm({ ...form, optionsText: e.target.value })}
              />
            </div>
          )}

          {form.question_type !== "coding" ? (
            <div className="form-group">
              <label className="form-label">Correct Answer (must match option text exactly)</label>
              <input
                className="input"
                value={form.correct_answer}
                onChange={(e) => setForm({ ...form, correct_answer: e.target.value })}
                required
              />
            </div>
          ) : (
            <>
              <div className="form-group">
                <label className="form-label">Starter Code (Python)</label>
                <textarea
                  className="code-editor"
                  style={{ minHeight: 100 }}
                  value={form.starter_code}
                  onChange={(e) => setForm({ ...form, starter_code: e.target.value })}
                />
              </div>
              <div className="form-group">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                  <label className="form-label" style={{ margin: 0 }}>
                    Automated Test Cases
                  </label>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => setTestCases([...testCases, { input: "", expected_output: "" }])}
                  >
                    + Add Test Case
                  </button>
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {testCases.map((tc, idx) => (
                    <div key={idx} className="grid grid-2" style={{ gap: 8 }}>
                      <input
                        className="input"
                        placeholder={`Case ${idx + 1} stdin`}
                        value={tc.input}
                        onChange={(e) => {
                          const next = [...testCases];
                          next[idx] = { ...next[idx], input: e.target.value };
                          setTestCases(next);
                        }}
                      />
                      <div style={{ display: "flex", gap: 6 }}>
                        <input
                          className="input"
                          placeholder={`Case ${idx + 1} expected stdout`}
                          value={tc.expected_output}
                          onChange={(e) => {
                            const next = [...testCases];
                            next[idx] = { ...next[idx], expected_output: e.target.value };
                            setTestCases(next);
                          }}
                          required={idx === 0}
                        />
                        {testCases.length > 1 && (
                          <button
                            type="button"
                            className="btn btn-danger-outline btn-sm"
                            onClick={() => setTestCases(testCases.filter((_, i) => i !== idx))}
                          >
                            <Trash2 size={13} />
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}

          <div className="form-group">
            <label className="form-label">Explanation (shown after grading)</label>
            <input
              className="input"
              value={form.explanation}
              onChange={(e) => setForm({ ...form, explanation: e.target.value })}
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={!targets.length}>
            <Plus size={15} /> Save Question
          </button>
        </form>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Question Bank ({visibleQuestions.length})</h2>
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              style={{ width: 150, padding: "6px 10px" }}
            >
              <option value="all">All Types</option>
              <option value="mcq">MCQ</option>
              <option value="true_false">True / False</option>
              <option value="coding">Coding</option>
            </select>
          </div>
          {visibleQuestions.length === 0 ? (
            <div className="empty-state">No questions match this filter.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {visibleQuestions.map((q) => (
                <div key={q.id} style={{ padding: 12, border: "1px solid var(--border)", borderRadius: 9 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8 }}>
                    <div>
                      <span className="badge badge-info">{q.question_type}</span>{" "}
                      <span className="badge badge-muted">{q.marks} pts</span>
                      {q.topic_title && (
                        <span className="badge badge-primary" style={{ marginLeft: 4 }}>
                          {q.topic_title}
                        </span>
                      )}
                      <p style={{ fontSize: "0.88rem", fontWeight: 600, marginTop: 6 }}>{q.prompt}</p>
                    </div>
                    <button
                      type="button"
                      className="btn btn-danger-outline btn-sm"
                      onClick={() => handleDelete(q.id)}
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
