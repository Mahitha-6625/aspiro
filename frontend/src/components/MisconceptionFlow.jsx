import React, { useEffect, useState } from "react";
import { AlertCircle, BookOpen, CheckCircle2, Play, Sparkles } from "lucide-react";
import api from "../services/api";

function DiagnosisCard({ initialItem, onUpdated }) {
  const [diag, setDiag] = useState(initialItem);
  const [prediction, setPrediction] = useState(initialItem.student_prediction || "");
  const [retryCode, setRetryCode] = useState(
    initialItem.retry_submitted_code || initialItem.retry_starter_code || ""
  );
  const [testReport, setTestReport] = useState(null);
  const [loadingStep, setLoadingStep] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    setDiag(initialItem);
    setPrediction(initialItem.student_prediction || "");
    setRetryCode(initialItem.retry_submitted_code || initialItem.retry_starter_code || "");
  }, [initialItem]);

  const hasPredicted = Boolean(diag.student_prediction);
  const isFixed = diag.status === "fixed";

  const handlePredict = async (e) => {
    e.preventDefault();
    if (!prediction.trim()) return;
    setError("");
    setLoadingStep("predict");
    try {
      const res = await api.post(`/misconceptions/${diag.id}/predict`, {
        prediction: prediction.trim(),
      });
      const updated = res.data.data.diagnosis;
      setDiag(updated);
      if (onUpdated) onUpdated(updated);
    } catch (err) {
      setError(err.response?.data?.message || "Failed to evaluate prediction.");
    } finally {
      setLoadingStep("");
    }
  };

  const handleRetry = async (e) => {
    e.preventDefault();
    if (!retryCode.trim()) return;
    setError("");
    setLoadingStep("retry");
    try {
      const res = await api.post(`/misconceptions/${diag.id}/retry`, {
        source_code: retryCode,
      });
      setDiag(res.data.data.diagnosis);
      setTestReport(res.data.data.test_report);
      if (onUpdated) onUpdated(res.data.data.diagnosis);
    } catch (err) {
      setError(err.response?.data?.message || "Failed to run retry problem.");
    } finally {
      setLoadingStep("");
    }
  };

  const statusBadgeClass =
    diag.status === "fixed"
      ? "badge-success"
      : diag.status === "confirmed"
      ? "badge-danger"
      : diag.status === "suspected"
      ? "badge-warning"
      : "badge-info";

  return (
    <div
      style={{
        border: "1px solid var(--border)",
        borderRadius: 10,
        padding: 16,
        background: "var(--surface)",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10, flexWrap: "wrap" }}>
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <Sparkles size={16} color="var(--primary)" />
            <strong>{diag.misconception_title}</strong>
            <span className={`badge ${statusBadgeClass}`}>{diag.status}</span>
          </div>
          {diag.misconception_description && (
            <p style={{ fontSize: "0.84rem", color: "var(--text-muted)", marginTop: 4 }}>
              {diag.misconception_description}
            </p>
          )}
        </div>
      </div>

      <div className="step-pills" style={{ marginTop: 12 }}>
        <span className={`step-pill ${hasPredicted ? "done" : "active"}`}>
          1. Predict Output
        </span>
        <span className={`step-pill ${hasPredicted ? (isFixed ? "done" : "active") : ""}`}>
          2. Explain (RAG)
        </span>
        <span className={`step-pill ${isFixed ? "done" : hasPredicted ? "active" : ""}`}>
          3. Solve Related Problem
        </span>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {/* Step 1: Predict */}
      <div style={{ marginTop: 8 }}>
        <div style={{ fontSize: "0.86rem", fontWeight: 600 }}>
          Step 1 — Predict what this short Python snippet prints:
        </div>
        <pre className="code-snippet-box">{diag.probe_snippet}</pre>

        {!hasPredicted ? (
          <form onSubmit={handlePredict} style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <input
              className="input"
              style={{ flex: 1, minWidth: 200 }}
              value={prediction}
              onChange={(e) => setPrediction(e.target.value)}
              placeholder="Enter exact predicted output (e.g. [1, 2])"
              required
            />
            <button type="submit" className="btn btn-primary btn-sm" disabled={loadingStep === "predict"}>
              {loadingStep === "predict" ? "Running Sandbox..." : "Check Prediction"}
            </button>
          </form>
        ) : (
          <div
            className={`alert ${diag.prediction_matched ? "alert-error" : "alert-info"}`}
            style={{ marginBottom: 12 }}
          >
            <div>
              Your prediction: <code>{diag.student_prediction}</code> &middot; True sandbox output:{" "}
              <code>{diag.expected_output}</code>
            </div>
            {diag.prediction_matched && (
              <div style={{ marginTop: 4, fontWeight: 600 }}>
                <AlertCircle size={14} style={{ verticalAlign: "text-bottom", marginRight: 4 }} />
                Misconception confirmed: your prediction matched this common trap.
              </div>
            )}
          </div>
        )}
      </div>

      {/* Step 2: Explain */}
      {hasPredicted && diag.explanation && (
        <div
          style={{
            marginTop: 12,
            padding: 12,
            borderRadius: 9,
            background: "var(--surface-muted)",
            border: "1px solid var(--border)",
          }}
        >
          <div style={{ fontSize: "0.86rem", fontWeight: 700, marginBottom: 6 }}>
            <BookOpen size={14} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
            Step 2 — Explanation
          </div>
          <div style={{ fontSize: "0.86rem", whiteSpace: "pre-wrap" }}>{diag.explanation}</div>
          {diag.explanation_sources?.length > 0 && (
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 8 }}>
              {diag.explanation_sources.map((src, i) => (
                <span key={i} className="badge badge-info">
                  {src.title}
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Step 3: Retry */}
      {hasPredicted && (
        <div style={{ marginTop: 14 }}>
          <div style={{ fontSize: "0.86rem", fontWeight: 700, marginBottom: 6 }}>
            Step 3 — Solve a New Related Problem to Mark Fixed
          </div>
          <p style={{ fontSize: "0.85rem", marginBottom: 8 }}>{diag.retry_prompt}</p>

          {isFixed ? (
            <div className="alert alert-success" style={{ marginBottom: 0 }}>
              <CheckCircle2 size={15} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
              All test cases passed — this misconception is now marked <strong>fixed</strong>!
            </div>
          ) : (
            <form onSubmit={handleRetry}>
              <textarea
                className="code-editor"
                style={{ minHeight: 130, marginBottom: 8 }}
                value={retryCode}
                onChange={(e) => setRetryCode(e.target.value)}
              />
              <button type="submit" className="btn btn-primary btn-sm" disabled={loadingStep === "retry"}>
                <Play size={14} /> {loadingStep === "retry" ? "Testing..." : "Run & Verify Fix"}
              </button>

              {testReport && !testReport.all_passed && (
                <div className="alert alert-error" style={{ marginTop: 10, marginBottom: 0 }}>
                  Passed {testReport.passed_count} / {testReport.total_count} test cases. Fix the
                  remaining case(s) to clear this misconception.
                </div>
              )}
            </form>
          )}
        </div>
      )}
    </div>
  );
}

export default function MisconceptionFlow({ diagnoses = [], onUpdated }) {
  if (!diagnoses || diagnoses.length === 0) return null;

  return (
    <div className="card" style={{ marginTop: 18, borderColor: "#c7d2fe" }}>
      <div className="card-header">
        <div>
          <h3 className="card-title">Misconception Diagnosis (Python)</h3>
          <p style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
            Predict the output, review the explanation, and solve a follow-up problem to fix each item
          </p>
        </div>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
        {diagnoses.map((d) => (
          <DiagnosisCard key={d.id} initialItem={d} onUpdated={onUpdated} />
        ))}
      </div>
    </div>
  );
}
