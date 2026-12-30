import React, { useEffect, useState } from "react";
import { Play, Terminal } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";

const STARTER = {
  python: '# Write Python code and click Run\nprint("Hello from Aspiro Code Playground!")\n',
  javascript: '// Write Node.js JavaScript code and click Run\nconsole.log("Hello from Aspiro JS Sandbox!");\n',
};

export default function CodePlaygroundPage() {
  const [language, setLanguage] = useState("python");
  const [sourceCode, setSourceCode] = useState(STARTER.python);
  const [stdinData, setStdinData] = useState("");
  const [exercises, setExercises] = useState([]);
  const [selectedExerciseId, setSelectedExerciseId] = useState("");
  const [output, setOutput] = useState(null);
  const [history, setHistory] = useState([]);
  const [running, setRunning] = useState(false);

  const loadSidebarData = async () => {
    const [exRes, histRes] = await Promise.all([
      api.get("/playground/exercises"),
      api.get("/playground/history"),
    ]);
    setExercises(exRes.data.data.exercises || []);
    setHistory(histRes.data.data.submissions || []);
  };

  useEffect(() => {
    loadSidebarData();
  }, []);

  const handleSelectExercise = (id) => {
    setSelectedExerciseId(id);
    if (!id) return;
    const found = exercises.find((e) => String(e.id) === String(id));
    if (found) {
      setLanguage(found.language || "python");
      setSourceCode(found.starter_code || STARTER[found.language || "python"]);
      setOutput(null);
    }
  };

  const handleRun = async () => {
    setRunning(true);
    try {
      const res = await api.post("/playground/run", {
        language,
        source_code: sourceCode,
        stdin: stdinData,
        question_id: selectedExerciseId ? Number(selectedExerciseId) : null,
      });
      setOutput(res.data.data);
      const histRes = await api.get("/playground/history");
      setHistory(histRes.data.data.submissions || []);
    } catch (err) {
      setOutput({
        execution: {
          stdout: "",
          stderr: err.response?.data?.message || "Execution failed.",
          exit_code: 1,
          passed: false,
          execution_ms: 0,
        },
      });
    } finally {
      setRunning(false);
    }
  };

  return (
    <Layout title="Code Playground">
      <div className="grid" style={{ gridTemplateColumns: "1.4fr 1fr", alignItems: "start" }}>
        <div className="card">
          <div className="card-header">
            <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
              <select
                value={language}
                onChange={(e) => {
                  const next = e.target.value;
                  setLanguage(next);
                  if (!selectedExerciseId) setSourceCode(STARTER[next]);
                }}
                style={{ width: 150 }}
              >
                <option value="python">Python 3</option>
                <option value="javascript">JavaScript (Node)</option>
              </select>

              {exercises.length > 0 && (
                <select
                  value={selectedExerciseId}
                  onChange={(e) => handleSelectExercise(e.target.value)}
                  style={{ width: 240 }}
                >
                  <option value="">Free Practice Mode</option>
                  {exercises.map((ex) => (
                    <option key={ex.id} value={ex.id}>
                      Challenge: {ex.prompt.slice(0, 40)}...
                    </option>
                  ))}
                </select>
              )}
            </div>

            <button type="button" className="btn btn-primary" onClick={handleRun} disabled={running}>
              <Play size={15} /> {running ? "Running..." : "Run Code"}
            </button>
          </div>

          {selectedExerciseId && (
            <div className="alert alert-info">
              <strong>Challenge Prompt:</strong>{" "}
              {exercises.find((e) => String(e.id) === String(selectedExerciseId))?.prompt}
            </div>
          )}

          <div className="form-group">
            <label className="form-label">Source Code</label>
            <textarea
              className="code-editor"
              style={{ minHeight: 280 }}
              value={sourceCode}
              onChange={(e) => setSourceCode(e.target.value)}
            />
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Standard Input (stdin, optional)</label>
            <textarea
              rows={2}
              value={stdinData}
              onChange={(e) => setStdinData(e.target.value)}
              placeholder="Provide input lines if your program calls input()"
            />
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div className="card">
            <div className="card-header">
              <h2 className="card-title">
                <Terminal size={16} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
                Execution Output
              </h2>
              {output?.execution && (
                <span className={`badge ${output.execution.passed ? "badge-success" : "badge-danger"}`}>
                  {output.execution.passed ? "Success" : `Exit ${output.execution.exit_code}`} &middot;{" "}
                  {output.execution.execution_ms}ms
                </span>
              )}
            </div>

            {!output ? (
              <div className="empty-state">Run your code to inspect stdout, stderr, and test results.</div>
            ) : (
              <div>
                {output.execution.stdout && (
                  <pre
                    style={{
                      background: "#0f172a",
                      color: "#e2e8f0",
                      padding: 12,
                      borderRadius: 8,
                      overflowX: "auto",
                      fontSize: "0.84rem",
                    }}
                  >
                    {output.execution.stdout}
                  </pre>
                )}
                {output.execution.stderr && (
                  <pre
                    style={{
                      background: "#fef2f2",
                      color: "#b91c1c",
                      padding: 12,
                      borderRadius: 8,
                      marginTop: 10,
                      overflowX: "auto",
                      fontSize: "0.84rem",
                    }}
                  >
                    {output.execution.stderr}
                  </pre>
                )}
                {output.test_report && (
                  <div style={{ marginTop: 12 }}>
                    <strong>
                      Test Cases: {output.test_report.passed_count} / {output.test_report.total_count} passed
                    </strong>
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="card">
            <div className="card-header">
              <h2 className="card-title">Recent Runs</h2>
            </div>
            {history.length === 0 ? (
              <div className="empty-state">No code executions recorded yet.</div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {history.slice(0, 6).map((item) => (
                  <div
                    key={item.id}
                    style={{
                      padding: 10,
                      border: "1px solid var(--border)",
                      borderRadius: 8,
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 600, fontSize: "0.84rem" }}>
                        {item.language} &middot; {item.execution_ms}ms
                      </div>
                      <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                        {item.source_code.slice(0, 42)}...
                      </div>
                    </div>
                    <span className={`badge ${item.passed ? "badge-success" : "badge-danger"}`}>
                      {item.passed ? "Pass" : "Error"}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </Layout>
  );
}

