import { useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import { useAuth } from "./hooks/useAuth";
import AuthPage from "./pages/AuthPage";
import DashboardPage from "./pages/DashboardPage";

export default function App() {
  const { session, loading, authenticate, logout } = useAuth();
  const [mode, setMode] = useState("login");

  return (
    <Routes>
      <Route
        path="/"
        element={
          session ? (
            <Navigate to="/app" replace />
          ) : (
            <AuthPage
              mode={mode}
              setMode={setMode}
              loading={loading}
              onAuthenticate={(authMode, payload) => authenticate(authMode, payload)}
            />
          )
        }
      />
      <Route
        path="/app"
        element={session ? <DashboardPage session={session} onLogout={logout} /> : <Navigate to="/" replace />}
      />
    </Routes>
  );
}
