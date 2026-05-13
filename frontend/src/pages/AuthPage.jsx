import AuthForm from "../components/AuthForm";

export default function AuthPage({ onAuthenticate, loading, mode, setMode }) {
  return (
    <div className="relative min-h-screen overflow-hidden px-6 py-10">
      <div className="mx-auto grid max-w-6xl gap-10 lg:grid-cols-[1.1fr_0.9fr]">
        <section className="flex flex-col justify-center rounded-[2rem] border border-white/10 bg-white/5 p-8 shadow-panel">
          <p className="text-sm uppercase tracking-[0.4em] text-sky-200/70">AI knowledge workspace</p>
          <h1 className="mt-6 max-w-3xl font-display text-5xl leading-tight text-paper sm:text-6xl">
            AI Document & Multimedia Q&A Assistant
          </h1>
          <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-300">
            Upload PDFs, calls, and video briefings. Generate grounded summaries, chat only against your content, and jump straight to the relevant media timestamp.
          </p>
          <div className="mt-8 grid gap-4 sm:grid-cols-3">
            {["Grounded answers", "Timestamp citations", "Private per-user workspace"].map((item) => (
              <div key={item} className="rounded-2xl border border-white/10 bg-ink-900/80 p-4 text-sm text-slate-200">
                {item}
              </div>
            ))}
          </div>
        </section>
        <section className="animate-rise">
          <AuthForm mode={mode} onSubmit={(payload) => onAuthenticate(mode, payload)} loading={loading} />
          <button
            type="button"
            onClick={() => setMode((current) => (current === "login" ? "register" : "login"))}
            className="mt-5 text-sm text-slate-300 transition hover:text-white"
          >
            {mode === "login" ? "Need an account? Sign up" : "Already have an account? Login"}
          </button>
        </section>
      </div>
    </div>
  );
}
