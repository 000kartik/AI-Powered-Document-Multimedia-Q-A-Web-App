# AI Document & Multimedia Q&A Assistant

Production-minded full-stack application for uploading PDFs, audio, and video, generating summaries, and answering questions grounded strictly in the uploaded content. For media files, the app returns timestamp citations and lets users jump directly to the relevant playback moment.

## Features

- JWT-based signup and login
- Upload support for PDF, audio, and video files
- PDF text extraction with page metadata
- Audio/video transcription pipeline with timestamp-aware segments
- Chunking and embedding generation for retrieval
- FAISS-powered local vector similarity search
- Grounded Q&A that falls back to: `I could not find this information in the uploaded files.`
- Source citations with filename, snippet, page, and media timestamps
- Short and detailed file summaries
- Chat history persisted per user
- Responsive React dashboard with media playback jump support
- Dockerized frontend/backend stack with PostgreSQL and Redis
- GitHub Actions CI for backend tests and frontend build

## Tech Stack

### Frontend

- React 18 with Vite
- Tailwind CSS
- Axios
- React Router

### Backend

- FastAPI
- SQLAlchemy async
- PostgreSQL or SQLite
- FAISS
- LangChain text splitters
- OpenAI API for LLM, embeddings, and ASR when configured
- Redis-ready infrastructure

## Folder Structure

```text
ai-document-multimedia-qa/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models/
│   │   ├── routes/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── tests/
│   │   └── utils/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── pytest.ini
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── .github/workflows/ci.yml
├── docker-compose.yml
└── README.md
```

## Environment Variables

Create a root `.env` or export these values manually:

```env
JWT_SECRET_KEY=super-secret-jwt-key
OPENAI_API_KEY=
OPENAI_CHAT_MODEL=gpt-4.1-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

Backend-specific defaults:

- `DATABASE_URL`
- `REDIS_URL`
- `UPLOADS_DIR`
- `MAX_UPLOAD_SIZE_MB` via `max_upload_size_mb` setting override if needed

## Local Setup

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend runs on `http://localhost:5173` and expects the backend at `http://127.0.0.1:8000/api` unless `VITE_API_BASE_URL` is set.

## Docker Setup

```bash
docker compose up --build
```

Services:

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000/api`
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`

## API Documentation

Once the backend is running:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Main Endpoints

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/files/upload`
- `GET /api/files`
- `GET /api/files/{file_id}/summary`
- `POST /api/chat/ask`
- `GET /api/chat/history`
- `GET /api/media/{file_id}`
- `GET /api/health`

## Testing Instructions

Run the backend test suite:

```bash
cd backend
pytest
```

Generate or inspect coverage details:

```bash
cd backend
pytest --cov=app --cov-report=term-missing --cov-report=html
```

## CI/CD

GitHub Actions automatically:

- installs backend dependencies
- runs backend tests with coverage enforcement
- installs frontend dependencies
- builds the frontend bundle

## Deployment Guide

### Backend

- Set production values for `JWT_SECRET_KEY`, `DATABASE_URL`, and `OPENAI_API_KEY`
- Use PostgreSQL in production
- Mount durable storage for `/app/storage/uploads`
- Run behind a reverse proxy such as Nginx or a managed ingress

### Frontend

- Build the Vite bundle
- Serve the `dist` folder via Nginx, Vercel, Netlify, or a container platform
- Set `VITE_API_BASE_URL` to the deployed backend API URL

## Screenshots / Demo

- Dashboard screenshot placeholder
- Upload flow screenshot placeholder
- Chat with timestamp citation screenshot placeholder

## Walkthrough Video Placeholder

- Add Loom or YouTube link here

## Architecture and Code Flow

### High-level architecture

1. The user signs up or logs in and receives a JWT.
2. The frontend stores the JWT locally and sends it with every API request.
3. When a file is uploaded, FastAPI validates the file type and size, stores the file on disk, and creates a database record.
4. PDFs go through text extraction. Audio and video go through transcription. Extracted units keep page numbers or timestamps.
5. The backend splits text into chunks, generates embeddings, and stores chunk text plus metadata in the database.
6. A FAISS index is built from the user’s stored embeddings when a question is asked.
7. The most relevant chunks are sent into the answer generation step. If no grounded answer is found, the backend returns the required fallback sentence.
8. The frontend renders the answer with source citations. If a citation includes a timestamp, the user can press Play and jump the media player to that moment.

### Backend code flow in simple language

- `routes/auth.py` handles signup and login.
- `routes/files.py` handles upload, listing files, summaries, and protected media streaming.
- `services/file_service.py` orchestrates storage, extraction/transcription, chunking, embeddings, and summaries.
- `services/rag_service.py` performs retrieval with FAISS and produces grounded answers with citations.
- `models/` stores users, files, chunks, and chat history.

### Frontend code flow in simple language

- `useAuth.js` manages login state and the bearer token.
- `DashboardPage.jsx` coordinates uploads, chat calls, selected files, and current media citation.
- `ChatPanel.jsx` shows grounded answers and citation cards.
- `MediaPlayerCard.jsx` jumps the player to the selected timestamp when the user clicks Play.

## Notes

- If `OPENAI_API_KEY` is not set, the app still runs using deterministic local fallback summaries, embeddings, and mock transcription behavior so the full product flow remains testable.
- For production transcription quality, set `OPENAI_API_KEY` and ensure media-friendly system packages such as `ffmpeg` are available.
