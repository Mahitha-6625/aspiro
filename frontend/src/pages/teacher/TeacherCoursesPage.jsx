import React, { useEffect, useState } from "react";
import { ChevronDown, ChevronRight, Plus, Trash2 } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";

function getNextOrder(courseObj) {
  const topics = courseObj?.topics || [];
  if (!topics.length) return 1;
  return Math.max(...topics.map((t) => Number(t.order_index) || 0)) + 1;
}

export default function TeacherCoursesPage() {
  const [courses, setCourses] = useState([]);
  const [step, setStep] = useState(1); // 1 = Create course, 2 = Add topic
  const [showMoreCourse, setShowMoreCourse] = useState(false);
  const [showMoreTopic, setShowMoreTopic] = useState(false);

  const [courseForm, setCourseForm] = useState({
    title: "",
    description: "",
    code: "",
    category: "Programming",
    difficulty: "beginner",
    is_published: true,
  });

  const [topicForm, setTopicForm] = useState({
    course_id: "",
    title: "",
    content_markdown: "",
    description: "",
    order_index: 1,
    difficulty: "beginner",
    estimated_minutes: 30,
    tagsText: "",
    prerequisite_topic_ids: [],
  });

  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadCourses = async (selectedIdOverride = null) => {
    const res = await api.get("/teacher/courses");
    const list = res.data.data.courses || [];
    setCourses(list);

    const activeId = selectedIdOverride || topicForm.course_id;
    if (activeId) {
      const matched = list.find((c) => String(c.id) === String(activeId));
      if (matched) {
        setTopicForm((f) => ({
          ...f,
          course_id: String(matched.id),
          order_index: getNextOrder(matched),
        }));
      }
    }
    return list;
  };

  useEffect(() => {
    loadCourses();
  }, []);

  const createCourse = async (e) => {
    e.preventDefault();
    setErr("");
    setMsg("");

    if (!courseForm.title.trim()) {
      setErr("Course title is required.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await api.post("/teacher/courses", {
        title: courseForm.title.trim(),
        description: courseForm.description.trim(),
        code: courseForm.code.trim(),
        category: courseForm.category.trim() || "Programming",
        difficulty: courseForm.difficulty || "beginner",
        is_published: courseForm.is_published,
      });
      const created = res.data.data.course;
      setCourseForm({
        title: "",
        description: "",
        code: "",
        category: "Programming",
        difficulty: "beginner",
        is_published: true,
      });
      setShowMoreCourse(false);
      await loadCourses(created.id);
      setTopicForm((f) => ({
        ...f,
        course_id: String(created.id),
        title: "",
        content_markdown: "",
        description: "",
        order_index: 1,
        difficulty: "beginner",
        estimated_minutes: 30,
        tagsText: "",
        prerequisite_topic_ids: [],
      }));
      setStep(2);
      setMsg(`Course "${created.title}" (${created.code}) created. Add topics below or click Done.`);
    } catch (error) {
      setErr(error.response?.data?.message || "Failed to create course.");
    } finally {
      setSubmitting(false);
    }
  };

  const openAddTopicForCourse = (course) => {
    setErr("");
    setMsg("");
    setStep(2);
    setShowMoreTopic(false);
    setTopicForm({
      course_id: String(course.id),
      title: "",
      content_markdown: "",
      description: "",
      order_index: getNextOrder(course),
      difficulty: "beginner",
      estimated_minutes: 30,
      tagsText: "",
      prerequisite_topic_ids: [],
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const togglePrereq = (tid) => {
    setTopicForm((f) => {
      const exists = f.prerequisite_topic_ids.includes(tid);
      return {
        ...f,
        prerequisite_topic_ids: exists
          ? f.prerequisite_topic_ids.filter((id) => id !== tid)
          : [...f.prerequisite_topic_ids, tid],
      };
    });
  };

  const createTopic = async (e) => {
    e.preventDefault();
    setErr("");
    setMsg("");

    if (!topicForm.course_id) {
      setErr("Please select a course.");
      return;
    }
    if (!topicForm.title.trim()) {
      setErr("Topic title is required.");
      return;
    }
    const orderNum = Number(topicForm.order_index);
    const minutesNum = Number(topicForm.estimated_minutes);
    if (!Number.isFinite(orderNum) || orderNum < 1) {
      setErr("Topic order must be 1 or greater.");
      return;
    }
    if (!Number.isFinite(minutesNum) || minutesNum < 1) {
      setErr("Estimated minutes must be at least 1.");
      return;
    }

    setSubmitting(true);
    try {
      const tags = topicForm.tagsText
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      await api.post("/teacher/topics", {
        course_id: Number(topicForm.course_id),
        title: topicForm.title.trim(),
        content_markdown: topicForm.content_markdown,
        description: topicForm.description.trim(),
        order_index: orderNum,
        difficulty: topicForm.difficulty || "beginner",
        estimated_minutes: minutesNum,
        tags,
        prerequisite_topic_ids: topicForm.prerequisite_topic_ids,
      });
      const updatedList = await loadCourses(topicForm.course_id);
      const refreshedCourse = updatedList.find((c) => String(c.id) === String(topicForm.course_id));
      setTopicForm((f) => ({
        ...f,
        title: "",
        content_markdown: "",
        description: "",
        order_index: getNextOrder(refreshedCourse),
        tagsText: "",
        prerequisite_topic_ids: [],
      }));
      setMsg("Topic added and indexed for AI RAG.");
    } catch (error) {
      setErr(error.response?.data?.message || "Failed to add topic.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDone = () => {
    setErr("");
    setMsg("");
    setShowMoreTopic(false);
    setStep(1);
  };

  const toggleCoursePublish = async (course) => {
    setErr("");
    await api.put(`/teacher/courses/${course.id}`, { is_published: !course.is_published });
    await loadCourses();
  };

  const deleteCourse = async (id) => {
    setErr("");
    await api.delete(`/teacher/courses/${id}`);
    if (String(topicForm.course_id) === String(id)) {
      setStep(1);
      setTopicForm((f) => ({ ...f, course_id: "" }));
    }
    await loadCourses();
  };

  const deleteTopic = async (id) => {
    setErr("");
    await api.delete(`/teacher/topics/${id}`);
    await loadCourses();
  };

  const selectedCourseObj = courses.find((c) => String(c.id) === String(topicForm.course_id));
  const availablePrereqs = selectedCourseObj?.topics || [];

  return (
    <Layout title="Course & Topic Management">
      {/* Centered ~640px 2-Step Card */}
      <div className="card" style={{ maxWidth: 640, width: "100%", margin: "0 auto 22px" }}>
        <div className="card-header" style={{ flexWrap: "wrap" }}>
          <div>
            <span className="badge badge-primary">Step {step} of 2</span>
            <h2 className="card-title" style={{ marginTop: 6 }}>
              {step === 1
                ? "Create a New Course"
                : `Add Topic${selectedCourseObj ? ` to ${selectedCourseObj.title}` : ""}`}
            </h2>
          </div>
          {step === 2 && (
            <button type="button" className="btn btn-secondary btn-sm" onClick={handleDone}>
              Done
            </button>
          )}
        </div>

        {msg && <div className="alert alert-success">{msg}</div>}
        {err && <div className="alert alert-error">{err}</div>}

        {step === 1 ? (
          <form onSubmit={createCourse} noValidate>
            <div className="form-group">
              <label className="form-label" htmlFor="course-title">
                Course Title
              </label>
              <input
                id="course-title"
                className="input"
                value={courseForm.title}
                onChange={(e) => setCourseForm({ ...courseForm, title: e.target.value })}
                placeholder="e.g. Python Fundamentals"
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="course-desc">
                Description
              </label>
              <textarea
                id="course-desc"
                rows={3}
                value={courseForm.description}
                onChange={(e) => setCourseForm({ ...courseForm, description: e.target.value })}
                placeholder="Briefly describe what students will learn..."
              />
            </div>

            <div style={{ marginBottom: 14 }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setShowMoreCourse((v) => !v)}
              >
                {showMoreCourse ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                More options
              </button>

              {showMoreCourse && (
                <div
                  style={{
                    marginTop: 12,
                    padding: 14,
                    borderRadius: 10,
                    border: "1px solid var(--border)",
                    background: "var(--surface-muted)",
                  }}
                >
                  <div className="grid grid-3">
                    <div className="form-group">
                      <label className="form-label">Course Code (optional)</label>
                      <input
                        className="input"
                        value={courseForm.code}
                        onChange={(e) => setCourseForm({ ...courseForm, code: e.target.value })}
                        placeholder="Auto-generated if blank"
                      />
                    </div>
                    <div className="form-group">
                      <label className="form-label">Category</label>
                      <input
                        className="input"
                        value={courseForm.category}
                        onChange={(e) => setCourseForm({ ...courseForm, category: e.target.value })}
                      />
                    </div>
                    <div className="form-group">
                      <label className="form-label">Difficulty</label>
                      <select
                        value={courseForm.difficulty}
                        onChange={(e) => setCourseForm({ ...courseForm, difficulty: e.target.value })}
                      >
                        <option value="beginner">Beginner</option>
                        <option value="intermediate">Intermediate</option>
                        <option value="advanced">Advanced</option>
                      </select>
                    </div>
                  </div>

                  <label
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 8,
                      fontSize: "0.86rem",
                      fontWeight: 600,
                      cursor: "pointer",
                    }}
                  >
                    <input
                      type="checkbox"
                      checked={courseForm.is_published}
                      onChange={(e) =>
                        setCourseForm({ ...courseForm, is_published: e.target.checked })
                      }
                    />
                    <span>Publish immediately (uncheck to save as Draft)</span>
                  </label>
                </div>
              )}
            </div>

            <button type="submit" className="btn btn-primary" disabled={submitting}>
              <Plus size={15} /> {submitting ? "Creating..." : "Create course"}
            </button>
          </form>
        ) : (
          <form onSubmit={createTopic} noValidate>
            <div className="form-group">
              <label className="form-label" htmlFor="topic-title">
                Topic Title
              </label>
              <input
                id="topic-title"
                className="input"
                value={topicForm.title}
                onChange={(e) => setTopicForm({ ...topicForm, title: e.target.value })}
                placeholder="e.g. Lists and References"
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="topic-notes">
                Lesson Notes
              </label>
              <textarea
                id="topic-notes"
                rows={4}
                value={topicForm.content_markdown}
                onChange={(e) => setTopicForm({ ...topicForm, content_markdown: e.target.value })}
                placeholder="Write key concepts or markdown notes (indexed by AI RAG)..."
              />
            </div>

            <div style={{ marginBottom: 14 }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setShowMoreTopic((v) => !v)}
              >
                {showMoreTopic ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                More options
              </button>

              {showMoreTopic && (
                <div
                  style={{
                    marginTop: 12,
                    padding: 14,
                    borderRadius: 10,
                    border: "1px solid var(--border)",
                    background: "var(--surface-muted)",
                  }}
                >
                  <div className="form-group">
                    <label className="form-label">Course</label>
                    <select
                      value={topicForm.course_id}
                      onChange={(e) => {
                        const chosen = courses.find((c) => String(c.id) === e.target.value);
                        setTopicForm({
                          ...topicForm,
                          course_id: e.target.value,
                          order_index: getNextOrder(chosen),
                          prerequisite_topic_ids: [],
                        });
                      }}
                    >
                      <option value="">Select a course...</option>
                      {courses.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.code} — {c.title}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="grid grid-3">
                    <div className="form-group">
                      <label className="form-label">Order</label>
                      <input
                        type="number"
                        min={1}
                        className="input"
                        value={topicForm.order_index}
                        onChange={(e) => setTopicForm({ ...topicForm, order_index: e.target.value })}
                      />
                    </div>
                    <div className="form-group">
                      <label className="form-label">Difficulty</label>
                      <select
                        value={topicForm.difficulty}
                        onChange={(e) => setTopicForm({ ...topicForm, difficulty: e.target.value })}
                      >
                        <option value="beginner">Beginner</option>
                        <option value="intermediate">Intermediate</option>
                        <option value="advanced">Advanced</option>
                      </select>
                    </div>
                    <div className="form-group">
                      <label className="form-label">Est. Minutes</label>
                      <input
                        type="number"
                        min={1}
                        className="input"
                        value={topicForm.estimated_minutes}
                        onChange={(e) =>
                          setTopicForm({ ...topicForm, estimated_minutes: e.target.value })
                        }
                      />
                    </div>
                  </div>

                  <div className="form-group">
                    <label className="form-label">Topic Summary</label>
                    <input
                      className="input"
                      value={topicForm.description}
                      onChange={(e) => setTopicForm({ ...topicForm, description: e.target.value })}
                      placeholder="Short one-line summary (optional)"
                    />
                  </div>

                  <div className="form-group">
                    <label className="form-label">Tags (comma-separated)</label>
                    <input
                      className="input"
                      value={topicForm.tagsText}
                      onChange={(e) => setTopicForm({ ...topicForm, tagsText: e.target.value })}
                      placeholder="e.g. Python, Lists, Functions"
                    />
                  </div>

                  {availablePrereqs.length > 0 && (
                    <div className="form-group" style={{ marginBottom: 0 }}>
                      <label className="form-label">Prerequisite Topics (AI Study Path Ordering)</label>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                        {availablePrereqs.map((pt) => (
                          <label
                            key={pt.id}
                            style={{
                              display: "inline-flex",
                              alignItems: "center",
                              gap: 5,
                              padding: "4px 9px",
                              border: "1px solid var(--border)",
                              borderRadius: 6,
                              fontSize: "0.8rem",
                              background: "var(--surface)",
                              cursor: "pointer",
                            }}
                          >
                            <input
                              type="checkbox"
                              checked={topicForm.prerequisite_topic_ids.includes(pt.id)}
                              onChange={() => togglePrereq(pt.id)}
                            />
                            <span>{pt.title}</span>
                          </label>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>

            <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                <Plus size={15} /> {submitting ? "Adding..." : "Add topic"}
              </button>
              <button type="button" className="btn btn-secondary" onClick={handleDone}>
                Done
              </button>
            </div>
          </form>
        )}
      </div>

      {/* Existing Courses Below */}
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Existing Courses &amp; Topics ({courses.length})</h2>
        </div>
        {courses.length === 0 ? (
          <div className="empty-state">No courses created yet.</div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            {courses.map((course) => (
              <div key={course.id} style={{ border: "1px solid var(--border)", borderRadius: 10, padding: 14 }}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    flexWrap: "wrap",
                    gap: 8,
                  }}
                >
                  <div>
                    <span className="badge badge-primary">{course.code}</span>{" "}
                    <strong style={{ marginLeft: 6 }}>{course.title}</strong>{" "}
                    <span className={`badge ${course.is_published ? "badge-success" : "badge-muted"}`}>
                      {course.is_published ? "Published" : "Draft"}
                    </span>
                  </div>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      onClick={() => openAddTopicForCourse(course)}
                    >
                      <Plus size={14} /> Add topic
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => toggleCoursePublish(course)}
                    >
                      {course.is_published ? "Set Draft" : "Publish"}
                    </button>
                    <button
                      type="button"
                      className="btn btn-danger-outline btn-sm"
                      onClick={() => deleteCourse(course.id)}
                    >
                      <Trash2 size={14} /> Delete Course
                    </button>
                  </div>
                </div>
                <div style={{ marginTop: 10, display: "flex", flexDirection: "column", gap: 6 }}>
                  {(course.topics || []).map((t) => (
                    <div
                      key={t.id}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: 8,
                        padding: "8px 10px",
                        background: "var(--surface-muted)",
                        borderRadius: 8,
                      }}
                    >
                      <span style={{ fontSize: "0.86rem" }}>
                        {t.order_index}. <strong>{t.title}</strong> ({t.difficulty}, {t.estimated_minutes}m)
                        {t.prerequisite_topic_ids?.length > 0 && (
                          <span className="badge badge-info" style={{ marginLeft: 8 }}>
                            {t.prerequisite_topic_ids.length} prereq(s)
                          </span>
                        )}
                      </span>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => deleteTopic(t.id)}
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}
