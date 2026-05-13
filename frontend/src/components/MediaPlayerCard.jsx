import { useEffect, useMemo, useRef } from "react";

import { filesApi } from "../services/api";

export default function MediaPlayerCard({ file, activeCitation }) {
  const ref = useRef(null);
  const isMedia = file?.file_type === "audio" || file?.file_type === "video";
  const mediaUrl = useMemo(() => (file && isMedia ? filesApi.mediaUrl(file.id) : null), [file, isMedia]);

  useEffect(() => {
    if (!ref.current || !activeCitation?.start_seconds) {
      return;
    }
    ref.current.currentTime = activeCitation.start_seconds;
    ref.current.play().catch(() => {});
  }, [activeCitation]);

  if (!file) {
    return null;
  }

  if (!isMedia) {
    return (
      <div className="glass rounded-3xl border border-white/10 p-6 shadow-panel">
        <p className="text-sm text-slate-300">Timestamp playback is available for audio and video uploads.</p>
      </div>
    );
  }

  const Tag = file.file_type === "audio" ? "audio" : "video";

  return (
    <div className="glass rounded-3xl border border-white/10 p-6 shadow-panel">
      <p className="text-sm uppercase tracking-[0.3em] text-sky-200/70">Media playback</p>
      <h3 className="mt-2 font-display text-3xl text-paper">Jump to cited moments</h3>
      <Tag ref={ref} src={mediaUrl} controls className="mt-5 w-full rounded-2xl bg-black/30" />
      {activeCitation?.start_seconds !== undefined && activeCitation?.start_seconds !== null ? (
        <p className="mt-3 text-sm text-slate-300">
          Current jump point: {Math.floor(activeCitation.start_seconds)}s
          {activeCitation.end_seconds ? ` to ${Math.floor(activeCitation.end_seconds)}s` : ""}
        </p>
      ) : null}
    </div>
  );
}
