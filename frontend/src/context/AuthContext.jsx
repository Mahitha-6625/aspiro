import React, { createContext, useContext, useEffect, useState } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem("aspiro_user");
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("aspiro_token");
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .get("/auth/me")
      .then((res) => {
        const fetched = res.data.data.user;
        setUser(fetched);
        localStorage.setItem("aspiro_user", JSON.stringify(fetched));
      })
      .catch(() => {
        localStorage.removeItem("aspiro_token");
        localStorage.removeItem("aspiro_user");
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email, password) => {
    const res = await api.post("/auth/login", { email, password });
    const { access_token, user: u } = res.data.data;
    localStorage.setItem("aspiro_token", access_token);
    localStorage.setItem("aspiro_user", JSON.stringify(u));
    setUser(u);
    return u;
  };

  const register = async (payload) => {
    const res = await api.post("/auth/register", payload);
    const { access_token, user: u } = res.data.data;
    localStorage.setItem("aspiro_token", access_token);
    localStorage.setItem("aspiro_user", JSON.stringify(u));
    setUser(u);
    return u;
  };

  const logout = () => {
    localStorage.removeItem("aspiro_token");
    localStorage.removeItem("aspiro_user");
    setUser(null);
  };

  const refreshUser = async () => {
    const res = await api.get("/auth/me");
    const fetched = res.data.data.user;
    setUser(fetched);
    localStorage.setItem("aspiro_user", JSON.stringify(fetched));
    return fetched;
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}

