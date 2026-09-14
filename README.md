# EduMind — AI Learning OS

EduMind turns a goal or a PDF into a structured learning journey: discover, plan, learn, ask, practice, review, and master.

```mermaid
flowchart LR
U[User] --> V[Vercel React app]
V --> C[Clerk]
V --> F[FastAPI Render]
F --> O[OpenAI]
F --> T[Tavily]
F --> Y[YouTube API]
F --> P[(PostgreSQL + pgvector)]
F --> L[Private local per-user PDF directory]
```

## V2 architecture

- Clerk replaces custom password/JWT authentication.
- Hosted OpenAI embeddings replace local Chroma, Torch, Transformers, and SentenceTransformers.
- Roadmaps become resource-backed courses with tutor, quizzes, mastery, flashcards, planning, and progress.
- URLs are collected only from Tavily and the official YouTube API.
- Every user-owned query is ownership scoped; document answers return page citations.

## Local run

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload

cd ../frontend
npm install
copy .env.example .env
npm run dev
```

Backend variables: `DATABASE_URL`, `FRONTEND_URL`, `ENVIRONMENT=production`, `CLERK_ISSUER`, `CLERK_JWKS_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_EMBEDDING_MODEL`, `DOCUMENT_STORAGE_MODE=local`, and `LOCAL_DOCUMENT_DIR`; add `TAVILY_API_KEY` and `YOUTUBE_API_KEY` for discovery. Frontend variables: `VITE_API_URL`, `VITE_CLERK_PUBLISHABLE_KEY`.

SQLite is created automatically for local development. For a fresh PostgreSQL/Supabase database, run this once before deploying:

```bash
cd backend
python scripts/bootstrap_postgres.py
```

For an existing PostgreSQL database, apply the incremental SQL files in `backend/alembic/versions/` in order. They enable pgvector, add account preferences/activity tracking, add course source types, then add document-course links, lazy article caching, and persisted quiz attempt history.

For Clerk, set `CLERK_ISSUER` and `CLERK_JWKS_URL` in the backend to the values from your Clerk instance. Local development can verify a trusted Clerk development issuer from a signed session token; production requires a pinned `CLERK_ISSUER`.

## Deploy

Render uses `render.yaml`: backend root, `pip install -r requirements.txt`, `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health `/api/health`. Deploy `frontend` to Vercel with `npm run build`, output `dist`, and the supplied SPA rewrite.

Selectable-text PDFs are deliberately prioritized; OCR is optional, avoiding Windows-only Tesseract paths and heavyweight runtime dependencies.
