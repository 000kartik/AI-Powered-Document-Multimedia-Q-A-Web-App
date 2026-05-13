import { useEffect, useState } from "react";

import ChatPanel from "../components/ChatPanel";
import FileLibrary from "../components/FileLibrary";
import FileUploadPanel from "../components/FileUploadPanel";
import MediaPlayerCard from "../components/MediaPlayerCard";
import SummaryCard from "../components/SummaryCard";
import { chatApi, filesApi } from "../services/api";

export default function DashboardPage({ session, onLogout }) {
  const [files, setFiles] = useState([]);
  const [messages, setMessages] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [activeCitation, setActiveCitation] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [asking, setAsking] = useState(false);
  const [pageError, setPageError] = useState("");

  const loadData = async () => {
    try {
      const [{ data: fileData }, { data: historyData }] = await Promise.all([filesApi.list(), chatApi.history()]);
      setFiles(fileData);
      setMessages(
        historyData.map((item) => ({
          ...item,
          citations: item.citations || [],
        })),
      );
      if (!selectedFile && fileData.length) {
        setSelectedFile(fileData[0]);
      }
    } catch (error) {
      setPageError(error.response?.data?.detail || "Failed to load workspace data.");
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleUpload = async (file) => {
    setUploading(true);
    setPageError("");
    try {
      const { data } = await filesApi.upload(file);
      setFiles((current) => [data, ...current]);
      setSelectedFile(data);
      return { ok: true };
    } catch (error) {
      return { ok: false, message: error.response?.data?.detail || "Upload failed." };
    } finally {
      setUploading(false);
    }
  };

  const handleAsk = async (question) => {
    setAsking(true);
    setPageError("");
    const optimisticUser = {
      id: `user-${Date.now()}`,
      role: "user",
      content: question,
      citations: [],
    };
    setMessages((current) => [...current, optimisticUser]);
    try {
      const payload = {
        question,
        file_ids: selectedFile ? [selectedFile.id] : undefined,
      };
      const { data } = await chatApi.ask(payload);
      setMessages((current) => [
        ...current,
        {
          id: `assistant-${Date.now()}`,
          role: "assistant",
          content: data.answer,
          citations: data.citations,
        },
      ]);
    } catch (error) {
      setPageError(error.response?.data?.detail || "Question failed.");
    } finally {
      setAsking(false);
    }
  };

  const handlePlayCitation = (file, citation) => {
    setSelectedFile(file);
    setActiveCitation(citation);
  };

  return (
    <div className="min-h-screen px-4 py-4 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <header className="mb-6 flex flex-col gap-4 rounded-[2rem] border border-white/10 bg-white/5 p-6 shadow-panel md:flex-row md:items-center md:justify-between">
          <div>
            <p className="text-sm uppercase tracking-[0.35em] text-sky-200/70">Private AI workspace</p>
            <h1 className="mt-3 font-display text-4xl text-paper">AI Document & Multimedia Q&A Assistant</h1>
            <p className="mt-2 text-sm text-slate-300">{session.user.email}</p>
          </div>
          <button
            type="button"
            onClick={onLogout}
            className="rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-slate-200 transition hover:bg-white/10"
          >
            Logout
          </button>
        </header>

        {pageError ? <p className="mb-4 rounded-2xl border border-rose-300/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">{pageError}</p> : null}

        <div className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr_1.1fr]">
          <div className="space-y-6">
            <FileUploadPanel onUpload={handleUpload} uploading={uploading} />
            <FileLibrary files={files} selectedFileId={selectedFile?.id} onSelect={setSelectedFile} />
          </div>
          <div className="space-y-6">
            <SummaryCard file={selectedFile} />
            <MediaPlayerCard file={selectedFile} activeCitation={activeCitation} />
          </div>
          <ChatPanel
            files={files}
            messages={messages}
            selectedFile={selectedFile}
            onAsk={handleAsk}
            loading={asking}
            onPlayCitation={handlePlayCitation}
          />
        </div>
      </div>
    </div>
  );
}
