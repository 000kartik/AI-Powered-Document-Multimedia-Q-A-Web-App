import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api",
});

export const setAuthToken = (token) => {
  if (token) {
    api.defaults.headers.common.Authorization = `Bearer ${token}`;
  } else {
    delete api.defaults.headers.common.Authorization;
  }
};

export const authApi = {
  register: (payload) => api.post("/auth/register", payload),
  login: (payload) => api.post("/auth/login", payload),
};

export const filesApi = {
  upload: (file) => {
    const formData = new FormData();
    formData.append("file", file);
    return api.post("/files/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  list: () => api.get("/files"),
  summary: (fileId) => api.get(`/files/${fileId}/summary`),
  mediaUrl: (fileId) => `${api.defaults.baseURL.replace(/\/api$/, "")}/api/media/${fileId}`,
};

export const chatApi = {
  ask: (payload) => api.post("/chat/ask", payload),
  history: () => api.get("/chat/history"),
};

export default api;
