const formatBytes = (bytes) => {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / 1024 ** index).toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
};

export default function FileLibrary({ files, selectedFileId, onSelect }) {
  return (
    <div className="glass rounded-3xl border border-white/10 p-6 shadow-panel">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.3em] text-sky-200/70">Library</p>
          <h3 className="mt-2 font-display text-3xl text-paper">Uploaded files</h3>
        </div>
        <span className="rounded-full bg-white/10 px-3 py-1 text-xs text-slate-300">{files.length} files</span>
      </div>
      <div className="mt-5 max-h-[24rem] space-y-3 overflow-y-auto pr-2 scrollbar-thin">
        {files.map((file) => (
          <button
            key={file.id}
            onClick={() => onSelect(file)}
            className={`w-full rounded-2xl border px-4 py-4 text-left transition ${
              selectedFileId === file.id
                ? "border-sky-300 bg-sky-400/10"
                : "border-white/10 bg-white/5 hover:border-white/20"
            }`}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="font-medium text-white">{file.filename}</p>
                <p className="mt-2 text-xs uppercase tracking-[0.25em] text-slate-400">{file.file_type}</p>
              </div>
              <span className="text-xs text-slate-400">{formatBytes(file.size_bytes)}</span>
            </div>
            <p className="mt-3 line-clamp-2 text-sm text-slate-300">{file.short_summary || "Summary is being prepared."}</p>
          </button>
        ))}
        {!files.length ? <p className="text-sm text-slate-400">No uploads yet.</p> : null}
      </div>
    </div>
  );
}
