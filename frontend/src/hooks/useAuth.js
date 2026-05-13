import { useEffect, useState } from "react";

import { authApi, setAuthToken } from "../services/api";

const STORAGE_KEY = "ai-doc-qa-auth";

export function useAuth() {
  const [session, setSession] = useState(() => {
    const stored = localStorage.getItem(STORAGE_KEY);
    return stored ? JSON.parse(stored) : null;
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setAuthToken(session?.token || null);
    if (session) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    } else {
      localStorage.removeItem(STORAGE_KEY);
    }
  }, [session]);

  const authenticate = async (mode, payload) => {
    setLoading(true);
    try {
      const request = mode === "login" ? authApi.login(payload) : authApi.register(payload);
      const { data } = await request;
      setSession({ token: data.access_token, user: data.user });
      return { ok: true };
    } catch (error) {
      return { ok: false, message: error.response?.data?.detail || "Authentication failed." };
    } finally {
      setLoading(false);
    }
  };

  const logout = () => setSession(null);

  return {
    session,
    loading,
    authenticate,
    logout,
  };
}
