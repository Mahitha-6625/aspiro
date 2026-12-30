import React, { useEffect, useState } from "react";
import { UserPlus, Trash2, Check, X } from "lucide-react";
import Layout from "../../components/Layout";
import api from "../../services/api";

export default function AdminUsersPage() {
  const [users, setUsers] = useState([]);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    role: "student",
  });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const loadUsers = async () => {
    const res = await api.get("/admin/users");
    setUsers(res.data.data.users || []);
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const createUser = async (e) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/admin/users", form);
      setForm({ full_name: "", email: "", password: "", role: "student" });
      setMsg("User account created.");
      await loadUsers();
    } catch (error) {
      setErr(error.response?.data?.message || "Failed to create user.");
    }
  };

  const toggleActive = async (u) => {
    setErr("");
    setMsg("");
    try {
      await api.put(`/admin/users/${u.id}`, { is_active: !u.is_active });
      await loadUsers();
    } catch (error) {
      setErr(error.response?.data?.message || "Failed to update permission.");
    }
  };

  const approveTeacher = async (u) => {
    setErr("");
    setMsg("");
    try {
      await api.post(`/admin/users/${u.id}/approve`);
      setMsg(`Approved teacher account for ${u.full_name}.`);
      await loadUsers();
    } catch (error) {
      setErr(error.response?.data?.message || "Failed to approve teacher.");
    }
  };

  const rejectTeacher = async (u) => {
    setErr("");
    setMsg("");
    try {
      await api.post(`/admin/users/${u.id}/reject`);
      setMsg(`Rejected teacher account for ${u.full_name}.`);
      await loadUsers();
    } catch (error) {
      setErr(error.response?.data?.message || "Failed to reject teacher.");
    }
  };

  const changeRole = async (u, nextRole) => {
    await api.put(`/admin/users/${u.id}`, { role: nextRole });
    await loadUsers();
  };

  const deleteUser = async (id) => {
    setErr("");
    setMsg("");
    try {
      await api.delete(`/admin/users/${id}`);
      await loadUsers();
    } catch (error) {
      setErr(error.response?.data?.message || "Failed to delete user.");
    }
  };

  const pendingTeachers = users.filter(
    (u) => u.role === "teacher" && u.approval_status === "pending"
  );

  return (
    <Layout title="User Management">
      {msg && <div className="alert alert-success">{msg}</div>}
      {err && <div className="alert alert-error">{err}</div>}

      {pendingTeachers.length > 0 && (
        <div className="card" style={{ marginBottom: 18, borderColor: "#fde68a", background: "#fffbeb" }}>
          <div className="card-header">
            <h2 className="card-title">Pending Teacher Approvals ({pendingTeachers.length})</h2>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {pendingTeachers.map((u) => (
              <div
                key={u.id}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 12,
                  padding: "10px 12px",
                  background: "var(--surface)",
                  border: "1px solid var(--border)",
                  borderRadius: 9,
                  flexWrap: "wrap",
                }}
              >
                <div>
                  <strong>{u.full_name}</strong>{" "}
                  <span className="badge badge-warning">pending</span>
                  <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{u.email}</div>
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => approveTeacher(u)}
                  >
                    <Check size={14} /> Approve
                  </button>
                  <button
                    type="button"
                    className="btn btn-danger-outline btn-sm"
                    onClick={() => rejectTeacher(u)}
                  >
                    <X size={14} /> Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid" style={{ gridTemplateColumns: "340px 1fr", alignItems: "start" }}>
        <form className="card" onSubmit={createUser}>
          <div className="card-header">
            <h2 className="card-title">Create User Account</h2>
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
          <div className="form-group">
            <label className="form-label">Email</label>
            <input
              type="email"
              className="input"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Password</label>
            <input
              type="password"
              className="input"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              required
              minLength={6}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Role</label>
            <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
              <option value="student">Student</option>
              <option value="teacher">Teacher</option>
              <option value="admin">Administrator</option>
            </select>
          </div>
          <button type="submit" className="btn btn-primary">
            <UserPlus size={15} /> Create Account
          </button>
        </form>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">All Accounts ({users.length})</h2>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name &amp; Email</th>
                  <th>Role</th>
                  <th>Approval</th>
                  <th>Access</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td>
                      <strong>{u.full_name}</strong>
                      <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{u.email}</div>
                    </td>
                    <td>
                      <select
                        value={u.role}
                        onChange={(e) => changeRole(u, e.target.value)}
                        style={{ width: 130, padding: "5px 8px" }}
                      >
                        <option value="student">student</option>
                        <option value="teacher">teacher</option>
                        <option value="admin">admin</option>
                      </select>
                    </td>
                    <td>
                      <span
                        className={`badge ${
                          u.approval_status === "approved"
                            ? "badge-success"
                            : u.approval_status === "rejected"
                            ? "badge-danger"
                            : "badge-warning"
                        }`}
                      >
                        {u.approval_status || "approved"}
                      </span>
                    </td>
                    <td>
                      <button
                        type="button"
                        className={`btn btn-sm ${u.is_active ? "btn-secondary" : "btn-danger-outline"}`}
                        onClick={() => toggleActive(u)}
                      >
                        {u.is_active ? "Active" : "Suspended"}
                      </button>
                    </td>
                    <td>
                      <div style={{ display: "flex", gap: 6 }}>
                        {u.role === "teacher" && u.approval_status !== "approved" && (
                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            title="Approve teacher"
                            onClick={() => approveTeacher(u)}
                          >
                            <Check size={13} />
                          </button>
                        )}
                        {u.role === "teacher" && u.approval_status === "pending" && (
                          <button
                            type="button"
                            className="btn btn-danger-outline btn-sm"
                            title="Reject teacher"
                            onClick={() => rejectTeacher(u)}
                          >
                            <X size={13} />
                          </button>
                        )}
                        <button
                          type="button"
                          className="btn btn-danger-outline btn-sm"
                          onClick={() => deleteUser(u.id)}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </Layout>
  );
}
