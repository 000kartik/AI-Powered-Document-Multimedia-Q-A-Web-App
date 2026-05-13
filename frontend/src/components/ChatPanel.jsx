import { useMemo, useState } from "react";

const formatTimestamp = (seconds) => {
  if (seconds === null || seconds === undefined) {
    return null;
  }
  const total = Math.max(0, Math.floor(seconds));
  const mins = Math.floor(total / 60);
  const secs = total % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
};

export default function ChatPanel({
  messages,
  files,
  selectedFile,
  onAsk,
  loading,
  onPlayCitation,
}) {
  const [question, setQuestion] = useState("");
  const fileLookup = useMemo(() => new Map(files.map((file) => [file.id, file])), [files]);

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!question.trim()) {
      return;
    }
    const asked = question;
    setQuestion("");
    await onAsk(asked);
  };

  return (
    <div className="glass flex h-[44rem] flex-col rounded-3xl border border-white/10 p-6 shadow-panel">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.3em] text-sky-200/70">Chat</p>
          <h3 className="mt-2 font-display text-3xl text-paper">Ask grounded questions</h3>
        </div>
        <span className="rounded-full bg-white/10 px-3 py-1 text-xs text-slate-300">
          {selectedFile ? `Scoped to ${selectedFile.filename}` : "All uploaded files"}
        </span>
      </div>
      <div className="mt-5 flex-1 space-y-4 overflow-y-auto pr-2 scrollbar-thin">
        {messages.map((message) => (
          <div
            key={message.id}
            className={`max-w-[92%] rounded-3xl px-4 py-4 ${
              message.role === "assistant"
                ? "border border-white/10 bg-white/5 text-slate-100"
                : "ml-auto bg-gradient-to-r from-sky-500 to-cyan-400 text-white"
            }`}
          >
            <p className="text-sm leading-6">{message.content}</p>
            {message.role === "assistant" && message.citations?.length ? (
              <div className="mt-4 space-y-3">
                {message.citations.map((citation, index) => {
                  const sourceFile = fileLookup.get(citation.file_id);
                  const hasTimestamp = citation.start_seconds !== null && citation.start_seconds !== undefined;
                  return (
                    <div key={`${message.id}-${index}`} className="rounded-2xl border border-white/10 bg-ink-900/70 p-3">
                      <p className="text-xs uppercase tracking-[0.2em] text-slate-400">{citation.filename}</p>
                      <p className="mt-2 text-sm text-slate-200">{citation.snippet}</p>
                      <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-slate-300">
                        {citation.page_number ? <span>Page {citation.page_number}</span> : null}
                        {hasTimestamp ? <span>{formatTimestamp(citation.start_seconds)} to {formatTimestamp(citation.end_seconds)}</span> : null}
                        {hasTimestamp && sourceFile ? (
                          <button
                            type="button"
                            onClick={() => onPlayCitation(sourceFile, citation)}
                            className="rounded-full bg-orange-500 px-3 py-1 font-medium text-white transition hover:bg-orange-400"
                          >
                            Play
                          </button>
                        ) : null}
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : null}
          </div>
        ))}
        {!messages.length ? (
          <p className="text-sm text-slate-400">
            Ask things like “Summarize the pricing discussion” or “Which page explains the renewal policy?”
          </p>
        ) : null}
      </div>
      <form onSubmit={handleSubmit} className="mt-5 flex gap-3">
        <input
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Ask a question grounded in your uploaded files..."
          className="flex-1 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-white outline-none transition focus:border-sky-300"
        />
        <button
          type="submit"
          disabled={loading}
          className="rounded-2xl bg-gradient-to-r from-orange-500 to-sky-500 px-5 py-3 font-medium text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? "Thinking..." : "Ask"}
        </button>
      </form>
    </div>
  );
}
