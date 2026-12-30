import React, { useEffect, useState } from "react";
import Layout from "../../components/Layout";
import api from "../../services/api";

export default function AdminDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/admin/dashboard")
      .then((res) => setData(res.data.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <Layout title="Administrator Dashboard">
        <div className="card">Loading...</div>
      </Layout>
    );
  }

  const s = data?.stats || {};
  const recent = data?.recent_results || [];

  return (
    <Layout title="Administrator Dashboard">
      <div className="grid grid-4" style={{ marginBottom: 20 }}>
        <div className="stat-card">
          <div className="stat-label">Total Students</div>
          <div className="stat-value">{s.total_students ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Total Teachers</div>
          <div className="stat-value">{s.total_teachers ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Courses &amp; Topics</div>
          <div className="stat-value">{s.total_courses ?? 0}</div>
          <div className="stat-sub">
            {s.total_topics ?? 0} topics &middot; {s.total_resources ?? 0} resources
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Assessments &amp; Exams</div>
          <div className="stat-value">
            {(s.total_assessments ?? 0) + (s.total_examinations ?? 0)}
          </div>
          <div className="stat-sub">
            Avg Score: {s.average_score ?? 0}% &middot; Pass Rate: {s.pass_rate ?? 0}%
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Recent Platform Evaluation Results</h2>
        </div>
        {recent.length === 0 ? (
          <div className="empty-state">No evaluation submissions recorded yet.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Student</th>
                  <th>Assessment / Exam</th>
                  <th>Score</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((r) => (
                  <tr key={r.id}>
                    <td>{r.student_name}</td>
                    <td>{r.title}</td>
                    <td>
                      {r.score}/{r.max_score} ({r.percentage}%)
                    </td>
                    <td>
                      <span className={`badge ${r.passed ? "badge-success" : "badge-danger"}`}>
                        {r.passed ? "Passed" : "Failed"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Layout>
  );
}

