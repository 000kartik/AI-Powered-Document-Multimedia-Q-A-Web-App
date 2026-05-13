import { useState } from "react";

const ACCEPT = ".pdf,audio/*,video/*";

export default function FileUploadPanel({ onUpload, uploading }) {
  const [error, setError] = useState("");

  const handleChange = async (event) => {
    const selected = event.target.files?.[0];
    if (!selected) {
      return;
    }
    setError("");
    const result = await onUpload(selected);
    if (!result.ok) {
      setError(result.message);
    }
    event.target.value = "";
  };

  return (
    <div className="glass rounded-3xl border border-white/10 p-6 shadow-panel">
      <p className="text-sm uppercase tracking-[0.3em] text-sky-200/70">Upload knowledge</p>
      <h3 className="mt-3 font-display text-3xl text-paper">Documents, audio, and video</h3>
      <p className="mt-3 text-sm text-slate-300">
        Drop in a PDF, podcast, meeting recording, or video briefing. The assistant will extract content, build summaries, and answer only from what you uploaded.
      </p>
      <label className="mt-6 flex cursor-pointer items-center justify-center rounded-3xl border border-dashed border-white/20 bg-white/5 px-4 py-10 text-center transition hover:border-sky-300/50 hover:bg-white/10">
        <input type="file" accept={ACCEPT} className="hidden" onChange={handleChange} />
        <span className="text-sm text-slate-200">{uploading ? "Processing file..." : "Choose a file to upload"}</span>
      </label>
      {error ? <p className="mt-4 text-sm text-rose-300">{error}</p> : null}
    </div>
  );
}
