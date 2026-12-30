import React, { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { CheckCircle2, Bot, ChevronLeft, ChevronRight, ArrowLeft } from "lucide-react";
import Layout from "../../components/Layout";
import MarkdownRenderer from "../../components/MarkdownRenderer";
import api from "../../services/api";

export default function CoursesPage() {
  const { courseId } = useParams();
  const [searchParams] = useSearchParams();
  const initialTopicId = searchParams.get("topicId");

  const [courses, setCourses] = useState([]);
  const [selectedTopic, setSelectedTopic] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const loadCourses = async (preserveTopicId = null) => {
    setError("");
    try {
      const res = await api.get("/student/courses");
      const list = res.data.data.courses || [];
      setCourses(list);

      const scopedList = courseId
        ? list.filter((c) => String(c.id) === String(courseId))
        : list;

      const targetId = preserveTopicId || (initialTopicId ? Number(initialTopicId) : null);
      if (targetId) {
        for (const c of scopedList) {
          const found = c.topics?.find((t) => t.id === targetId);
          if (found) {
            setSelectedTopic(found);
            return;
          }
        }
      }

      if (scopedList.length && scopedList[0].topics?.length) {
        setSelectedTopic(scopedList[0].topics[0]);
      } else {
        setSelectedTopic(null);
      }
    } catch (err) {
      setError(err.response?.data?.message || "Could not load courses right now. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setMessage("");
    loadCourses(null);
  }, [courseId, initialTopicId]);

  const handleCompleteTopic = async (topicId) => {
    setError("");
    try {
      await api.post(`/student/topics/${topicId}/progress`, { status: "completed", time_spent_minutes: 20 });
      setMessage("Topic completed and AI study path updated!");
      await loadCourses(topicId);
    } catch (err) {
      setError(err.response?.data?.message || "Failed to update topic completion.");
    }
  };

  const handleSelectTopic = (topic) => {
    setSelectedTopic(topic);
    setMessage("");
    setError("");
  };

  const displayedCourses = courseId
    ? courses.filter((c) => String(c.id) === String(courseId))
    : courses;

  const currentCourse = displayedCourses.find((c) =>
    (c.topics || []).some((t) => t.id === selectedTopic?.id)
  ) || displayedCourses[0];

  const courseTopics = currentCourse?.topics || [];
  const currentIndex = courseTopics.findIndex((t) => t.id === selectedTopic?.id);
  const prevTopic = currentIndex > 0 ? courseTopics[currentIndex - 1] : null;
  const nextTopic =
    currentIndex >= 0 && currentIndex < courseTopics.length - 1
      ? courseTopics[currentIndex + 1]
      : null;

  return (
    <Layout title={courseId && currentCourse ? currentCourse.title : "Courses"}>
      {courseId && !loading && (
        <div style={{ marginBottom: 14 }}>
          <Link to="/student/courses" className="btn btn-secondary btn-sm">
            <ArrowLeft size={14} /> View all courses
          </Link>
        </div>
      )}

      {message && (
        <div className="alert alert-success" role="status">
          {message}
        </div>
      )}

      {loading ? (
        <div className="loading-state" role="status" aria-live="polite">
          <div className="spinner" />
          <span>Loading courses and lesson notes...</span>
        </div>
      ) : error && courses.length === 0 ? (
        <div className="error-state" role="alert">
          <p>{error}</p>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => {
              setLoading(true);
              loadCourses(null);
            }}
          >
            Try Again
          </button>
        </div>
      ) : displayedCourses.length === 0 ? (
        <div className="empty-state">
          {courseId
            ? "Course not found or not published yet."
            : "No published courses available yet. Teachers can create courses and add lesson notes from the Teacher Portal."}
        </div>
      ) : (
        <>
          {error && (
            <div className="alert alert-error" role="alert">
              {error}
            </div>
          )}

          <div className="split-layout">
            <div style={{ display: "flex", flexDirection: "column", gap: 14, minWidth: 0 }}>
              {displayedCourses.map((course) => (
                <div key={course.id} className="card">
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: 8,
                    }}
                  >
                    <span className="badge badge-primary">{course.code}</span>
                    <span style={{ fontSize: "0.78rem", color: "var(--text-muted)", fontWeight: 600 }}>
                      {course.completion_percentage}% complete
                    </span>
                  </div>
                  <h2 style={{ fontSize: "1rem", fontWeight: 700, marginTop: 10 }}>{course.title}</h2>
                  <div className="progress-track" style={{ margin: "10px 0 14px" }}>
                    <div className="progress-fill" style={{ width: `${course.completion_percentage}%` }} />
                  </div>

                  {!course.topics?.length ? (
                    <div className="empty-state" style={{ padding: 16 }}>
                      No topics added to this course yet.
                    </div>
                  ) : (
                    <div className="topic-nav-list">
                      {course.topics.map((topic) => (
                        <button
                          key={topic.id}
                          type="button"
                          onClick={() => handleSelectTopic(topic)}
                          className={`topic-nav-btn ${selectedTopic?.id === topic.id ? "active" : ""}`}
                        >
                          <span className="topic-nav-title">
                            {topic.order_index}. {topic.title}
                          </span>
                          <span
                            className={`badge ${
                              topic.student_status === "completed"
                                ? "badge-success"
                                : topic.student_status === "in_progress"
                                ? "badge-warning"
                                : "badge-muted"
                            }`}
                          >
                            {topic.student_status.replace("_", " ")}
                          </span>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>

            <div className="card">
              {!selectedTopic ? (
                <div className="empty-state">Select a topic on the left to read its lesson notes.</div>
              ) : (
                <div>
                  <div className="card-header">
                    <div style={{ minWidth: 0 }}>
                      <div className="topic-meta-bar">
                        <span className="badge badge-info">{selectedTopic.difficulty}</span>
                        {selectedTopic.estimated_minutes > 0 && (
                          <span className="badge badge-muted">{selectedTopic.estimated_minutes} min</span>
                        )}
                      </div>
                      <h2 style={{ fontSize: "var(--text-xl)", fontWeight: 800, lineHeight: 1.25 }}>
                        {selectedTopic.title}
                      </h2>
                      {selectedTopic.description && (
                        <p style={{ fontSize: "0.88rem", color: "var(--text-muted)", marginTop: 4 }}>
                          {selectedTopic.description}
                        </p>
                      )}
                    </div>
                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                      <Link
                        to={`/student/assistant?topicId=${selectedTopic.id}`}
                        className="btn btn-secondary"
                      >
                        <Bot size={16} /> Ask AI Tutor
                      </Link>
                      {selectedTopic.student_status !== "completed" && (
                        <button
                          type="button"
                          className="btn btn-primary"
                          onClick={() => handleCompleteTopic(selectedTopic.id)}
                        >
                          <CheckCircle2 size={16} /> Mark Topic Completed
                        </button>
                      )}
                    </div>
                  </div>

                  {selectedTopic.content_markdown ? (
                    <div className="lesson-notes-box">
                      <MarkdownRenderer
                        key={selectedTopic.id}
                        content={selectedTopic.content_markdown}
                      />
                    </div>
                  ) : (
                    <div className="empty-state" style={{ marginBottom: 20 }}>
                      No lesson notes available for this topic yet.
                    </div>
                  )}

                  <div className="topic-pager">
                    <button
                      type="button"
                      className="btn btn-secondary"
                      disabled={!prevTopic}
                      onClick={() => prevTopic && handleSelectTopic(prevTopic)}
                    >
                      <ChevronLeft size={16} /> Previous
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      disabled={!nextTopic}
                      onClick={() => nextTopic && handleSelectTopic(nextTopic)}
                    >
                      Next <ChevronRight size={16} />
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </Layout>
  );
}
