import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";

const ROLE_HOME = {
  student: "/student/dashboard",
  teacher: "/teacher/dashboard",
  admin: "/admin/dashboard",
};

export default function AuthPage() {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("student");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const { login, register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      let user;
      if (mode === "login") {
        user = await login(email, password);
      } else {
        user = await register({
          email,
          password,
          full_name: fullName,
          role,
        });
      }
      navigate(ROLE_HOME[user.role] || "/student/dashboard");
    } catch (err) {
      setError(err.response?.data?.message || "Authentication failed. Please check your details.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-header">
          <div className="brand-icon">
            <Sparkles size={18} />
          </div>
          <div>
            <h1 className="auth-title">Aspiro AI Learning System</h1>
            <p className="auth-subtitle">
              Personalized Study Path &amp; RAG Learning Support
            </p>
          </div>
        </div>

        <div className="tabs" role="tablist" aria-label="Authentication mode">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "login"}
            className={`tab-btn ${mode === "login" ? "active" : ""}`}
            onClick={() => {
              setMode("login");
              setError("");
            }}
          >
            Sign In
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "register"}
            className={`tab-btn ${mode === "register" ? "active" : ""}`}
            onClick={() => {
              setMode("register");
              setError("");
            }}
          >
            Create Account
          </button>
        </div>

        {error && (
          <div className="alert alert-error" role="alert">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          {mode === "register" && (
            <>
              <div className="form-group">
                <label className="form-label" htmlFor="auth-full-name">
                  Full Name
                </label>
                <input
                  id="auth-full-name"
                  className="input"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Enter your full name"
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label">Account Role</label>
                <div className="role-toggle" role="group" aria-label="Account Role">
                  <button
                    type="button"
                    className={`role-toggle-btn ${role === "student" ? "active" : ""}`}
                    aria-pressed={role === "student"}
                    onClick={() => setRole("student")}
                  >
                    Student
                  </button>
                  <button
                    type="button"
                    className={`role-toggle-btn ${role === "teacher" ? "active" : ""}`}
                    aria-pressed={role === "teacher"}
                    onClick={() => setRole("teacher")}
                  >
                    Teacher
                  </button>
                </div>
                {role === "teacher" && (
                  <p className="auth-hint">
                    New teacher accounts require administrator approval before accessing teacher tools.
                  </p>
                )}
              </div>
            </>
          )}

          <div className="form-group">
            <label className="form-label" htmlFor="auth-email">
              Email Address
            </label>
            <input
              id="auth-email"
              type="email"
              className="input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@example.com"
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="auth-password">
              Password
            </label>
            <input
              id="auth-password"
              type="password"
              className="input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 6 characters"
              required
              minLength={6}
            />
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            style={{ width: "100%", marginTop: 6 }}
            disabled={submitting}
          >
            {submitting
              ? "Please wait..."
              : mode === "login"
              ? "Sign In"
              : "Register & Continue"}
          </button>
        </form>
      </div>
    </div>
  );
}
