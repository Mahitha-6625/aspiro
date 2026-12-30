import React, { useEffect, useState } from "react";
import { Save } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";
import { useAuth } from "../../context/AuthContext";

export default function StudentProfilePage() {
  const { refreshUser } = useAuth();
  const [form, setForm] = useState({
    full_name: "",
    academic_level: "Undergraduate",
    institution: "",
    major: "",
    skill_level: "beginner",
    learning_preference: "hands-on",
    daily_study_minutes: 45,
    interestsText: "",
    learning_goal: "",
    bio: "",
  });
  const [skills, setSkills] = useState({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    api
      .get("/student/profile")
      .then((res) => {
        const { profile, user } = res.data.data;
        setForm({
          full_name: user.full_name || "",
          academic_level: profile.academic_level || "Undergraduate",
          institution: profile.institution || "",
          major: profile.major || "",
          skill_level: profile.skill_level || "beginner",
          learning_preference: profile.learning_preference || "hands-on",
          daily_study_minutes: profile.daily_study_minutes || 45,
          interestsText: (profile.interests || []).join(", "),
          learning_goal: profile.learning_goal || "",
          bio: profile.bio || "",
        });
        setSkills(profile.skills || {});
      })
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMessage("");
    try {
      const interests = form.interestsText
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      await api.put("/student/profile", {
        full_name: form.full_name,
        academic_level: form.academic_level,
        institution: form.institution,
        major: form.major,
        skill_level: form.skill_level,
        learning_preference: form.learning_preference,
        daily_study_minutes: Number(form.daily_study_minutes),
        interests,
        learning_goal: form.learning_goal,
        bio: form.bio,
      });
      await refreshUser();
      setMessage("Profile saved and AI Study Path updated!");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Layout title="Student Profile & Learning Preferences">
      {message && <div className="alert alert-success">{message}</div>}

      {loading ? (
        <div className="card">Loading profile...</div>
      ) : (
        <div className="grid grid-2">
          <form className="card" onSubmit={handleSave}>
            <div className="card-header">
              <h2 className="card-title">Academic &amp; Preference Settings</h2>
            </div>

            <div className="form-group">
              <label className="form-label">Full Name</label>
              <input
                className="input"
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                required
              />
            </div>

            <div className="grid grid-2">
              <div className="form-group">
                <label className="form-label">Academic Level</label>
                <input
                  className="input"
                  value={form.academic_level}
                  onChange={(e) => setForm({ ...form, academic_level: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label">Major / Stream</label>
                <input
                  className="input"
                  value={form.major}
                  onChange={(e) => setForm({ ...form, major: e.target.value })}
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Institution</label>
              <input
                className="input"
                value={form.institution}
                onChange={(e) => setForm({ ...form, institution: e.target.value })}
              />
            </div>

            <div className="grid grid-3">
              <div className="form-group">
                <label className="form-label">Skill Level</label>
                <select
                  value={form.skill_level}
                  onChange={(e) => setForm({ ...form, skill_level: e.target.value })}
                >
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Learning Preference</label>
                <select
                  value={form.learning_preference}
                  onChange={(e) => setForm({ ...form, learning_preference: e.target.value })}
                >
                  <option value="hands-on">Hands-On Coding</option>
                  <option value="video">Video Tutorials</option>
                  <option value="reading">Notes &amp; PDFs</option>
                  <option value="mixed">Mixed</option>
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">Daily Study (min)</label>
                <input
                  type="number"
                  className="input"
                  value={form.daily_study_minutes}
                  onChange={(e) => setForm({ ...form, daily_study_minutes: e.target.value })}
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Interests (comma-separated)</label>
              <input
                className="input"
                value={form.interestsText}
                onChange={(e) => setForm({ ...form, interestsText: e.target.value })}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Primary Learning Goal</label>
              <input
                className="input"
                value={form.learning_goal}
                onChange={(e) => setForm({ ...form, learning_goal: e.target.value })}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Bio</label>
              <textarea
                rows={3}
                value={form.bio}
                onChange={(e) => setForm({ ...form, bio: e.target.value })}
              />
            </div>

            <button type="submit" className="btn btn-primary" disabled={saving}>
              <Save size={15} /> {saving ? "Saving..." : "Save Profile & Update AI Path"}
            </button>
          </form>

          <div className="card">
            <div className="card-header">
              <h2 className="card-title">Measured Topic Skill Scores</h2>
            </div>
            {Object.keys(skills).length === 0 ? (
              <div className="empty-state">
                Take assessments or examinations to build your verified skill profile automatically.
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                {Object.entries(skills).map(([topicName, score]) => (
                  <div key={topicName}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.86rem", marginBottom: 4 }}>
                      <strong>{topicName}</strong>
                      <span>{score}%</span>
                    </div>
                    <div className="progress-track">
                      <div className="progress-fill" style={{ width: `${Math.min(100, Number(score))}%` }} />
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

