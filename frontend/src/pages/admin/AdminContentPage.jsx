import React, { useEffect, useState } from "react";
import Layout from "../../components/Layout";
import api from "../../services/api";

export default function AdminContentPage() {
  const [content, setContent] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadContent = async () => {
    try {
      const res = await api.get("/admin/content");
      setContent(res.data.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadContent();
  }, []);

  const toggleCourse = async (courseId) => {
    await api.patch(`/admin/content/course/${courseId}/toggle`);
    await loadContent();
  };

  return (
    <Layout title="Content Management">
      {loading ? (
        <div className="card">Loading platform content...</div>
      ) : (
        <div className="grid grid-2">
          <div className="card">
            <div className="card-header">
              <h2 className="card-title">Courses ({content?.courses?.length || 0})</h2>
            </div>
            {!content?.courses?.length ? (
              <div className="empty-state">No courses created yet.</div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {content.courses.map((c) => (
                  <div
                    key={c.id}
                    style={{
                      padding: 12,
                      border: "1px solid var(--border)",
                      borderRadius: 9,
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                    }}
                  >
                    <div>
                      <strong>
                        {c.code}: {c.title}
                      </strong>
                      <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                        Instructor: {c.teacher_name} &middot; {c.topic_count} topics
                      </div>
                    </div>
                    <button
                      type="button"
                      className={`btn btn-sm ${c.is_published ? "btn-secondary" : "btn-primary"}`}
                      onClick={() => toggleCourse(c.id)}
                    >
                      {c.is_published ? "Published (Hide)" : "Draft (Publish)"}
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="card">
            <div className="card-header">
              <h2 className="card-title">
                Assessments ({content?.assessments?.length || 0}) &amp; Exams ({content?.examinations?.length || 0})
              </h2>
            </div>
            {!content?.assessments?.length && !content?.examinations?.length ? (
              <div className="empty-state">No assessments or examinations created yet.</div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {(content?.assessments || []).map((a) => (
                  <div key={`a-${a.id}`} style={{ padding: 10, border: "1px solid var(--border)", borderRadius: 8 }}>
                    <strong>{a.title}</strong>{" "}
                    <span className="badge badge-primary">{a.assessment_type.replace("_", " ")}</span>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      {a.question_count} questions &middot; {a.total_marks} marks
                    </div>
                  </div>
                ))}
                {(content?.examinations || []).map((ex) => (
                  <div key={`e-${ex.id}`} style={{ padding: 10, border: "1px solid var(--border)", borderRadius: 8 }}>
                    <strong>{ex.title}</strong> <span className="badge badge-info">Examination</span>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      {ex.duration_minutes} mins &middot; {ex.question_count} questions
                    </div>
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

