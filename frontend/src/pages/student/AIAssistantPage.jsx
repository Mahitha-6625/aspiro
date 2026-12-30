import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Bot, Send, Trash2, BookOpen } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";

const QUICK_PROMPTS = [
  "Explain the core concepts of this topic simply",
  "Give me a practical example or code snippet",
  "What are common mistakes to avoid?",
];

export default function AIAssistantPage() {
  const [searchParams] = useSearchParams();
  const initialTopicId = searchParams.get("topicId") || "";

  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [courses, setCourses] = useState([]);
  const [topicId, setTopicId] = useState(initialTopicId);
  const [aiConfig, setAiConfig] = useState(null);
  const [sending, setSending] = useState(false);

  const loadInitial = async () => {
    const [histRes, courseRes, cfgRes] = await Promise.all([
      api.get("/ai/history"),
      api.get("/student/courses"),
      api.get("/ai/config"),
    ]);
    setMessages(histRes.data.data.messages || []);
    setCourses(courseRes.data.data.courses || []);
    setAiConfig(cfgRes.data.data);
  };

  useEffect(() => {
    loadInitial();
  }, []);

  useEffect(() => {
    if (initialTopicId) setTopicId(initialTopicId);
  }, [initialTopicId]);

  const sendQuestion = async (text) => {
    if (!text.trim() || sending) return;
    const clean = text.trim();
    setQuestion("");
    setMessages((prev) => [...prev, { id: `tmp-${Date.now()}`, role: "user", content: clean, sources: [] }]);
    setSending(true);
    try {
      const res = await api.post("/ai/ask", {
        question: clean,
        topic_id: topicId ? Number(topicId) : null,
      });
      setMessages((prev) => [...prev, res.data.data.message]);
    } finally {
      setSending(false);
    }
  };

  const handleAsk = async (e) => {
    e.preventDefault();
    await sendQuestion(question);
  };

  const clearHistory = async () => {
    await api.delete("/ai/history");
    setMessages([]);
  };

  const allTopics = courses.flatMap((c) => c.topics || []);
  const selectedTopicObj = allTopics.find((t) => String(t.id) === String(topicId));

  const providerBadgeText = aiConfig
    ? aiConfig.gemini_configured
      ? `Gemini (${aiConfig.gemini_model})`
      : "Local RAG Fallback (No Gemini Key)"
    : "Checking AI Provider...";

  return (
    <Layout title="RAG-Based AI Learning Assistant">
      {aiConfig && !aiConfig.gemini_configured && (
        <div className="alert alert-info">
          To enable live <code>{aiConfig.gemini_model}</code> answers, add <code>GEMINI_API_KEY</code> in{" "}
          <code>backend/.env</code> and restart the Flask server. Until then, the assistant uses local
          TF-IDF RAG synthesis from uploaded course materials.
        </div>
      )}

      <div className="card" style={{ display: "flex", flexDirection: "column", height: "72vh" }}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 12,
            marginBottom: 12,
            flexWrap: "wrap",
          }}
        >
          <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap", flex: 1 }}>
            <label className="form-label" style={{ margin: 0, whiteSpace: "nowrap" }}>
              Focus Topic:
            </label>
            <select value={topicId} onChange={(e) => setTopicId(e.target.value)} style={{ maxWidth: 340 }}>
              <option value="">Search All Platform Materials</option>
              {allTopics.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.course_title} — {t.title}
                </option>
              ))}
            </select>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <span
              className={`badge ${
                aiConfig?.gemini_configured ? "badge-success" : "badge-warning"
              }`}
            >
              {providerBadgeText}
            </span>
            <button type="button" className="btn btn-secondary btn-sm" onClick={clearHistory}>
              <Trash2 size={14} /> Clear Chat
            </button>
          </div>
        </div>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
          {QUICK_PROMPTS.map((promptText) => (
            <button
              key={promptText}
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={sending}
              onClick={() =>
                sendQuestion(
                  selectedTopicObj ? `${promptText} (${selectedTopicObj.title})` : promptText
                )
              }
            >
              {promptText}
            </button>
          ))}
        </div>

        <div
          style={{
            flex: 1,
            overflowY: "auto",
            padding: 14,
            background: "var(--surface-muted)",
            border: "1px solid var(--border)",
            borderRadius: 10,
            display: "flex",
            flexDirection: "column",
            gap: 14,
            marginBottom: 14,
          }}
        >
          {messages.length === 0 ? (
            <div className="empty-state" style={{ margin: "auto" }}>
              <Bot size={28} style={{ marginBottom: 8 }} />
              <p>
                Ask any question! The RAG engine retrieves matching study materials from your courses and
                sends them to Gemini 4 Hydrogen for a personalized explanation.
              </p>
            </div>
          ) : (
            messages.map((m) => (
              <div
                key={m.id}
                style={{
                  alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                  maxWidth: "82%",
                  background: m.role === "user" ? "var(--primary)" : "#fff",
                  color: m.role === "user" ? "#fff" : "var(--text)",
                  border: m.role === "user" ? "none" : "1px solid var(--border)",
                  padding: "12px 15px",
                  borderRadius: 12,
                }}
              >
                <div style={{ whiteSpace: "pre-wrap", fontSize: "0.9rem" }}>{m.content}</div>
                {m.sources?.length > 0 && (
                  <div style={{ marginTop: 10, paddingTop: 8, borderTop: "1px solid var(--border)" }}>
                    <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--text-muted)", marginBottom: 4 }}>
                      <BookOpen size={12} style={{ verticalAlign: "middle", marginRight: 4 }} />
                      Retrieved Sources:
                    </div>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                      {m.sources.map((src, i) => (
                        <span key={i} className="badge badge-info" title={src.excerpt}>
                          {src.title} ({Math.round(src.relevance * 100)}% match)
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))
          )}
        </div>

        <form onSubmit={handleAsk} style={{ display: "flex", gap: 10 }}>
          <input
            className="input"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question about your courses, code, or topics..."
          />
          <button type="submit" className="btn btn-primary" disabled={sending}>
            <Send size={15} /> {sending ? "Thinking..." : "Ask AI"}
          </button>
        </form>
      </div>
    </Layout>
  );
}
