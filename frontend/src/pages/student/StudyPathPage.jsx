import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { RefreshCw, CheckCircle2, Clock, Sparkles, Bot, X } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";

export default function StudyPathPage() {
  const [studyPath, setStudyPath] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    try {
      const res = await api.get("/student/study-path");
      setStudyPath(res.data.data.study_path);
      setRecommendations(res.data.data.recommendations || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      const res = await api.post("/student/study-path/refresh");
      setStudyPath(res.data.data.study_path);
      setRecommendations(res.data.data.recommendations || []);
    } finally {
      setRefreshing(false);
    }
  };

  const markCompleted = async (topicId) => {
    await api.post(`/student/topics/${topicId}/progress`, { status: "completed", time_spent_minutes: 20 });
    await loadData();
  };

  const dismissRec = async (recId) => {
    await api.post(`/student/recommendations/${recId}/dismiss`);
    setRecommendations((prev) => prev.filter((r) => r.id !== recId));
  };

  const remainingMinutes = (studyPath?.items || [])
    .filter((item) => item.status !== "completed")
    .reduce((sum, item) => sum + (item.estimated_minutes || 0), 0);

  return (
    <Layout title="Personalized AI Study Path">
      {loading ? (
        <div className="card">Loading personalized study path...</div>
      ) : !studyPath?.items?.length ? (
        <div className="empty-state">
          <p style={{ marginBottom: 12 }}>
            No study path steps generated yet. Courses and topics created by teachers will automatically
            populate your personalized roadmap.
          </p>
          <button type="button" className="btn btn-primary btn-sm" onClick={handleRefresh} disabled={refreshing}>
            <RefreshCw size={14} />
            {refreshing ? "Analyzing..." : "Regenerate AI Path"}
          </button>
        </div>
      ) : (
        <div className="grid grid-2">
          <div className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">{studyPath.title}</h2>
                <p style={{ fontSize: "0.84rem", color: "var(--text-muted)", marginTop: 4 }}>
                  {studyPath.summary} &middot; Est. remaining: <strong>{remainingMinutes} min</strong>
                </p>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                <span className="badge badge-primary">{studyPath.completion_percentage}% Done</span>
                <button type="button" className="btn btn-secondary btn-sm" onClick={handleRefresh} disabled={refreshing}>
                  <RefreshCw size={14} />
                  {refreshing ? "Analyzing..." : "Regenerate AI Path"}
                </button>
              </div>
            </div>

            <div className="progress-track" style={{ marginBottom: 18 }}>
              <div className="progress-fill" style={{ width: `${studyPath.completion_percentage}%` }} />
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {studyPath.items.map((item) => (
                <div
                  key={item.id}
                  style={{
                    border: "1px solid var(--border)",
                    borderRadius: 10,
                    padding: 14,
                    background: item.status === "completed" ? "#f8fafc" : "#fff",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10 }}>
                    <div>
                      <div style={{ fontWeight: 700 }}>
                        Step {item.step_order}: {item.topic_title}
                      </div>
                      <div style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                        {item.course_title} &middot; {item.difficulty} &middot;{" "}
                        <Clock size={12} style={{ verticalAlign: "middle" }} /> {item.estimated_minutes}m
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
                          : "badge-info"
                      }`}
                    >
                      {item.status === "completed" ? "Completed" : item.priority_label.replace("_", " ")}
                    </span>
                  </div>
                  <p style={{ fontSize: "0.84rem", color: "var(--text-muted)", marginTop: 8 }}>
                    {item.reason}
                  </p>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 10 }}>
                    <Link to={`/student/courses?topicId=${item.topic_id}`} className="btn btn-secondary btn-sm">
                      Study Topic
                    </Link>
                    <Link to={`/student/assistant?topicId=${item.topic_id}`} className="btn btn-secondary btn-sm">
                      <Bot size={14} /> Ask AI Tutor
                    </Link>
                    {item.status !== "completed" && (
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        onClick={() => markCompleted(item.topic_id)}
                      >
                        <CheckCircle2 size={14} /> Mark Completed
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h2 className="card-title">
                <Sparkles size={16} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
                Top AI Recommendations
              </h2>
            </div>
            {recommendations.length === 0 ? (
              <div className="empty-state">No active recommendations. Click Regenerate AI Path to refresh.</div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                {recommendations.map((rec) => (
                  <div key={rec.id} style={{ border: "1px solid var(--border)", borderRadius: 10, padding: 14 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                      <strong>{rec.topic_title}</strong>
                      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                        <span className="badge badge-primary">Score: {Math.round(rec.priority_score * 100)}%</span>
                        <button
                          type="button"
                          title="Dismiss recommendation"
                          className="btn btn-secondary btn-sm"
                          style={{ padding: "4px 6px" }}
                          onClick={() => dismissRec(rec.id)}
                        >
                          <X size={13} />
                        </button>
                      </div>
                    </div>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: 2 }}>
                      {rec.course_title} &middot; {rec.category.replace("_", " ")}
                    </div>
                    <p style={{ fontSize: "0.85rem", marginTop: 8 }}>{rec.reason}</p>
                    {rec.resource && (
                      <div
                        style={{
                          marginTop: 10,
                          padding: 10,
                          background: "var(--surface-muted)",
                          borderRadius: 8,
                          fontSize: "0.82rem",
                        }}
                      >
                        <strong>Recommended Resource:</strong> {rec.resource.title}{" "}
                        <span className="badge badge-muted">{rec.resource.resource_type}</span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </Layout>
  );
}
