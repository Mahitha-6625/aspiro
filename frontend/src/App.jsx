import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import AuthPage from "./pages/AuthPage";

import StudentDashboard from "./pages/student/StudentDashboard";
import StudyPathPage from "./pages/student/StudyPathPage";
import CoursesPage from "./pages/student/CoursesPage";
import AssessmentsPage from "./pages/student/AssessmentsPage";
import ExaminationsPage from "./pages/student/ExaminationsPage";
import CodePlaygroundPage from "./pages/student/CodePlaygroundPage";
import AIAssistantPage from "./pages/student/AIAssistantPage";
import ProgressPage from "./pages/student/ProgressPage";
import StudentProfilePage from "./pages/student/StudentProfilePage";

import TeacherDashboard from "./pages/teacher/TeacherDashboard";
import TeacherCoursesPage from "./pages/teacher/TeacherCoursesPage";
import TeacherResourcesPage from "./pages/teacher/TeacherResourcesPage";
import TeacherQuestionsPage from "./pages/teacher/TeacherQuestionsPage";
import TeacherEvaluationsPage from "./pages/teacher/TeacherEvaluationsPage";
import TeacherStudentsPage from "./pages/teacher/TeacherStudentsPage";

import AdminDashboard from "./pages/admin/AdminDashboard";
import AdminUsersPage from "./pages/admin/AdminUsersPage";
import AdminContentPage from "./pages/admin/AdminContentPage";
import AdminAnalyticsPage from "./pages/admin/AdminAnalyticsPage";

const ROLE_HOME = {
  student: "/student/dashboard",
  teacher: "/teacher/dashboard",
  admin: "/admin/dashboard",
};

function TeacherApprovalGate() {
  const { user, logout, refreshUser } = useAuth();
  const [checking, setChecking] = React.useState(false);

  const isRejected = user?.approval_status === "rejected";

  const handleCheck = async () => {
    setChecking(true);
    try {
      await refreshUser();
    } finally {
      setChecking(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card" style={{ maxWidth: 520 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
          <h1 style={{ fontSize: "1.2rem", fontWeight: 800 }}>
            {isRejected ? "Teacher Account Not Approved" : "Teacher Account Awaiting Approval"}
          </h1>
          <span className={`badge ${isRejected ? "badge-danger" : "badge-warning"}`}>
            {user?.approval_status || "pending"}
          </span>
        </div>

        <div className={`alert ${isRejected ? "alert-error" : "alert-info"}`}>
          {isRejected
            ? "Your teacher registration was rejected by an administrator. Please contact your system administrator for assistance."
            : "Your teacher account is awaiting administrator approval. You cannot access teacher tools until an administrator approves your account."}
        </div>

        <p style={{ fontSize: "0.86rem", color: "var(--text-muted)", marginBottom: 18 }}>
          Signed in as <strong>{user?.full_name}</strong> ({user?.email}).
        </p>

        <div style={{ display: "flex", gap: 10 }}>
          {!isRejected && (
            <button
              type="button"
              className="btn btn-primary"
              onClick={handleCheck}
              disabled={checking}
            >
              {checking ? "Checking..." : "Check Approval Status"}
            </button>
          )}
          <button type="button" className="btn btn-secondary" onClick={logout}>
            Sign Out
          </button>
        </div>
      </div>
    </div>
  );
}

function ProtectedRoute({ allowedRoles, children }) {
  const { user, loading } = useAuth();
  if (loading) return <div style={{ padding: 32 }}>Loading session...</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={ROLE_HOME[user.role] || "/login"} replace />;
  }
  if (user.role === "teacher" && user.approval_status !== "approved") {
    return <TeacherApprovalGate />;
  }
  return children;
}

function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <div style={{ padding: 32 }}>Loading...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={ROLE_HOME[user.role] || "/student/dashboard"} replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomeRedirect />} />
          <Route path="/login" element={<AuthPage />} />

          {/* Student Module */}
          <Route
            path="/student/dashboard"
            element={
              <ProtectedRoute allowedRoles={["student"]}>
                <StudentDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/study-path"
            element={
              <ProtectedRoute allowedRoles={["student"]}>
                <StudyPathPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/courses"
            element={
              <ProtectedRoute allowedRoles={["student"]}>
                <CoursesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/courses/:courseId"
            element={
              <ProtectedRoute allowedRoles={["student"]}>
                <CoursesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/assessments"
            element={
              <ProtectedRoute allowedRoles={["student"]}>
                <AssessmentsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/examinations"
            element={
              <ProtectedRoute allowedRoles={["student"]}>
                <ExaminationsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/playground"
            element={
              <ProtectedRoute allowedRoles={["student"]}>
                <CodePlaygroundPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/assistant"
            element={
              <ProtectedRoute allowedRoles={["student"]}>
                <AIAssistantPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/progress"
            element={
              <ProtectedRoute allowedRoles={["student"]}>
                <ProgressPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/profile"
            element={
              <ProtectedRoute allowedRoles={["student"]}>
                <StudentProfilePage />
              </ProtectedRoute>
            }
          />

          {/* Teacher Module */}
          <Route
            path="/teacher/dashboard"
            element={
              <ProtectedRoute allowedRoles={["teacher", "admin"]}>
                <TeacherDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/teacher/courses"
            element={
              <ProtectedRoute allowedRoles={["teacher", "admin"]}>
                <TeacherCoursesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/teacher/resources"
            element={
              <ProtectedRoute allowedRoles={["teacher", "admin"]}>
                <TeacherResourcesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/teacher/questions"
            element={
              <ProtectedRoute allowedRoles={["teacher", "admin"]}>
                <TeacherQuestionsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/teacher/evaluations"
            element={
              <ProtectedRoute allowedRoles={["teacher", "admin"]}>
                <TeacherEvaluationsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/teacher/students"
            element={
              <ProtectedRoute allowedRoles={["teacher", "admin"]}>
                <TeacherStudentsPage />
              </ProtectedRoute>
            }
          />

          {/* Administrator Module */}
          <Route
            path="/admin/dashboard"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <AdminDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/users"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <AdminUsersPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/content"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <AdminContentPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/analytics"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <AdminAnalyticsPage />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<HomeRedirect />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

