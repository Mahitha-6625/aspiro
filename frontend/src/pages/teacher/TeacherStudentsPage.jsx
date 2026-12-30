import React, { useEffect, useState } from "react";
import Layout from "../../components/Layout";
import api from "../../services/api";

export default function TeacherStudentsPage() {
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/teacher/students/performance")
      .then((res) => setStudents(res.data.data.students || []))
      .finally(() => setLoading(false));
  }, []);

  return (
    <Layout title="Student Performance Monitoring">
      <div className="card">
        {loading ? (
          <div>Loading student metrics...</div>
        ) : students.length === 0 ? (
          <div className="empty-state">No student accounts registered yet.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Student</th>
                  <th>Skill Level</th>
                  <th>Topic Completion</th>
                  <th>Assessments</th>
                  <th>Avg Score</th>
                  <th>Coding / Study Time</th>
                  <th>Weak Areas</th>
                </tr>
              </thead>
              <tbody>
                {students.map((s) => (
                  <tr key={s.student_id}>
                    <td>
                      <strong>{s.full_name}</strong>
                      <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{s.email}</div>
                    </td>
                    <td>
                      <span className="badge badge-info">{s.skill_level}</span>
                    </td>
                    <td>
                      {s.completed_topics}/{s.total_topics} ({s.completion_percentage}%)
                    </td>
                    <td>{s.assessments_taken}</td>
                    <td>
                      <strong>{s.average_score}%</strong>
                    </td>
                    <td>
                      {s.coding_runs ?? 0} runs &middot; {s.time_spent_minutes ?? 0}m
                    </td>
                    <td>
                      {s.weak_areas?.length ? (
                        <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                          {s.weak_areas.map((w) => (
                            <span key={w} className="badge badge-warning">
                              {w}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <span className="badge badge-success">On Track</span>
                      )}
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
