import React, { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";

export default function AdminAnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState("");

  const loadAnalytics = async () => {
    try {
      const res = await api.get("/admin/analytics");
      setData(res.data.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, []);

  const handleReindex = async () => {
    const res = await api.post("/ai/reindex");
    setMsg(`RAG index rebuilt (${res.data.data.chunks_indexed} chunks indexed).`);
    await loadAnalytics();
  };

  return (
    <Layout title="Analytics & System Monitoring">
      {msg && <div className="alert alert-success">{msg}</div>}

      {loading ? (
        <div className="card">Loading analytics...</div>
      ) : (
        <>
          <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 14 }}>
            <button type="button" className="btn btn-primary" onClick={handleReindex}>
              <RefreshCw size={15} /> Rebuild RAG Vector Index
            </button>
          </div>
          <div className="grid grid-4" style={{ marginBottom: 20 }}>
            <div className="stat-card">
              <div className="stat-label">Active Users</div>
              <div className="stat-value">{data?.usage?.active_users ?? 0}</div>
              <div className="stat-sub">{data?.usage?.inactive_users ?? 0} suspended</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Completed Topic Milestones</div>
              <div className="stat-value">{data?.usage?.completed_topic_progress ?? 0}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Code Playground Runs</div>
              <div className="stat-value">{data?.usage?.code_playground_runs ?? 0}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">RAG Vector Chunks</div>
              <div className="stat-value">{data?.rag_index?.total_chunks ?? 0}</div>
              <div className="stat-sub">
                {data?.rag_index?.topics_indexed ?? 0} topics &middot; {data?.rag_index?.resources_indexed ?? 0} resources
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h2 className="card-title">Topic Difficulty &amp; Weak-Area Frequency Report</h2>
            </div>
            {!data?.topic_difficulty_report?.length ? (
              <div className="empty-state">No assessment topic breakdown data recorded yet.</div>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Topic</th>
                      <th>Attempts</th>
                      <th>Average Accuracy</th>
                      <th>Weak Detections (&lt;65%)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.topic_difficulty_report.map((row) => (
                      <tr key={row.topic}>
                        <td>
                          <strong>{row.topic}</strong>
                        </td>
                        <td>{row.attempts}</td>
                        <td>{row.avg_accuracy}%</td>
                        <td>
                          <span className={`badge ${row.weak_hits > 0 ? "badge-warning" : "badge-success"}`}>
                            {row.weak_hits}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </Layout>
  );
}

