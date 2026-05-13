import { useState } from "react";

const initialState = { email: "", password: "" };

export default function AuthForm({ mode, onSubmit, loading }) {
  const [formData, setFormData] = useState(initialState);
  const [error, setError] = useState("");

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    const result = await onSubmit(formData);
    if (!result.ok) {
      setError(result.message);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="glass rounded-3xl border border-white/10 p-8 shadow-panel">
      <div className="mb-6">
        <p className="text-sm uppercase tracking-[0.3em] text-sky-200/70">Secure workspace</p>
        <h2 className="mt-3 font-display text-4xl text-paper">
          {mode === "login" ? "Welcome back" : "Create your account"}
        </h2>
      </div>
      <div className="space-y-4">
        <label className="block">
          <span className="mb-2 block text-sm text-slate-300">Email</span>
          <input
            type="email"
            required
            value={formData.email}
            onChange={(event) => setFormData((current) => ({ ...current, email: event.target.value }))}
            className="w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition focus:border-sky-300"
          />
        </label>
        <label className="block">
          <span className="mb-2 block text-sm text-slate-300">Password</span>
          <input
            type="password"
            required
            minLength={8}
            value={formData.password}
            onChange={(event) => setFormData((current) => ({ ...current, password: event.target.value }))}
            className="w-full rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition focus:border-orange-300"
          />
        </label>
      </div>
      {error ? <p className="mt-4 text-sm text-rose-300">{error}</p> : null}
      <button
        type="submit"
        disabled={loading}
        className="mt-6 w-full rounded-2xl bg-gradient-to-r from-sky-500 to-orange-500 px-4 py-3 font-medium text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {loading ? "Please wait..." : mode === "login" ? "Login" : "Sign up"}
      </button>
    </form>
  );
}
