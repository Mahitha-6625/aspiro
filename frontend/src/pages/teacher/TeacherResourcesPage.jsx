import React, { useEffect, useState } from "react";
import { Upload, Trash2 } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";

export default function TeacherResourcesPage() {
  const [topics, setTopics] = useState([]);
  const [resources, setResources] = useState([]);
  const [form, setForm] = useState({
    topic_id: "",
    title: "",
    resource_type: "notes",
    url: "",
    content_text: "",
    difficulty: "beginner",
    duration_minutes: 15,
  });
  const [file, setFile] = useState(null);
  const [msg, setMsg] = useState("");

  const loadData = async () => {
    const [topRes, resRes] = await Promise.all([
      api.get("/teacher/topics"),
      api.get("/teacher/resources"),
    ]);
    const tList = topRes.data.data.topics || [];
    setTopics(tList);
    setResources(resRes.data.data.resources || []);
    if (tList.length && !form.topic_id) {
      setForm((f) => ({ ...f, topic_id: String(tList[0].id) }));
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMsg("");
    const fd = new FormData();
    fd.append("topic_id", form.topic_id);
    fd.append("title", form.title);
    fd.append("resource_type", form.resource_type);
    fd.append("url", form.url);
    fd.append("content_text", form.content_text);
    fd.append("difficulty", form.difficulty);
    fd.append("duration_minutes", String(form.duration_minutes));
    if (file) fd.append("file", file);

    await api.post("/teacher/resources", fd, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    setForm((f) => ({ ...f, title: "", url: "", content_text: "" }));
    setFile(null);
    setMsg("Resource uploaded and indexed into the RAG Knowledge Base.");
    await loadData();
  };

  const handleDelete = async (id) => {
    await api.delete(`/teacher/resources/${id}`);
    await loadData();
  };

  return (
    <Layout title="Resource Management">
      {msg && <div className="alert alert-success">{msg}</div>}

      <div className="grid grid-2" style={{ alignItems: "start" }}>
        <form className="card" onSubmit={handleSubmit}>
          <div className="card-header">
            <h2 className="card-title">Add Learning Material</h2>
          </div>

          <div className="form-group">
            <label className="form-label">Topic</label>
            <select
              value={form.topic_id}
              onChange={(e) => setForm({ ...form, topic_id: e.target.value })}
              required
            >
              <option value="">Select topic...</option>
              {topics.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.course_title} — {t.title}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">Resource Title</label>
            <input
              className="input"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              required
            />
          </div>

          <div className="grid grid-3">
            <div className="form-group">
              <label className="form-label">Type</label>
              <select
                value={form.resource_type}
                onChange={(e) => setForm({ ...form, resource_type: e.target.value })}
              >
                <option value="notes">Notes</option>
                <option value="video">Video</option>
                <option value="pdf">PDF</option>
                <option value="tutorial">Tutorial</option>
                <option value="article">Article</option>
                <option value="practice">Practice</option>
                <option value="coding_exercise">Coding Exercise</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Difficulty</label>
              <select
                value={form.difficulty}
                onChange={(e) => setForm({ ...form, difficulty: e.target.value })}
              >
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Duration (min)</label>
              <input
                type="number"
                className="input"
                value={form.duration_minutes}
                onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })}
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">External URL (optional)</label>
            <input
              className="input"
              value={form.url}
              onChange={(e) => setForm({ ...form, url: e.target.value })}
              placeholder="https://..."
            />
          </div>

          <div className="form-group">
            <label className="form-label">Upload File (PDF, TXT, MD — optional)</label>
            <input
              type="file"
              accept=".pdf,.txt,.md,.py,.sql,.js"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Study Notes / Content Text (used by RAG AI Assistant)</label>
            <textarea
              rows={4}
              value={form.content_text}
              onChange={(e) => setForm({ ...form, content_text: e.target.value })}
              placeholder="Paste key explanations, definitions, or examples..."
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={!topics.length}>
            <Upload size={15} /> Upload &amp; Index Resource
          </button>
        </form>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Published Resources ({resources.length})</h2>
          </div>
          {resources.length === 0 ? (
            <div className="empty-state">No resources added yet.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {resources.map((r) => (
                <div
                  key={r.id}
                  style={{
                    padding: 12,
                    border: "1px solid var(--border)",
                    borderRadius: 9,
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 10,
                  }}
                >
                  <div>
                    <strong>{r.title}</strong> <span className="badge badge-primary">{r.resource_type}</span>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      Topic: {r.topic_title} &middot; {r.duration_minutes}m
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn btn-danger-outline btn-sm"
                    onClick={() => handleDelete(r.id)}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
}

