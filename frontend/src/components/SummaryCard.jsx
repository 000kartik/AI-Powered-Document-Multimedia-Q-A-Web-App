export default function SummaryCard({ file }) {
  if (!file) {
    return (
      <div className="glass rounded-3xl border border-white/10 p-6 shadow-panel">
        <p className="text-sm text-slate-400">Select a file to view its summary and media preview.</p>
      </div>
    );
  }

  return (
    <div className="glass rounded-3xl border border-white/10 p-6 shadow-panel">
      <p className="text-sm uppercase tracking-[0.3em] text-orange-200/70">Summary</p>
      <h3 className="mt-2 font-display text-3xl text-paper">{file.filename}</h3>
      <div className="mt-5 space-y-4">
        <div className="rounded-2xl bg-white/5 p-4">
          <p className="text-xs uppercase tracking-[0.25em] text-slate-400">Short summary</p>
          <p className="mt-2 text-sm leading-6 text-slate-200">{file.short_summary || "Not available yet."}</p>
        </div>
        <div className="rounded-2xl bg-white/5 p-4">
          <p className="text-xs uppercase tracking-[0.25em] text-slate-400">Detailed summary</p>
          <p className="mt-2 text-sm leading-6 text-slate-200">{file.detailed_summary || "Not available yet."}</p>
        </div>
      </div>
    </div>
  );
}
