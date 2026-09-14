# EduMind service setup guide

This guide configures the production architecture used by EduMind: Clerk for identity, Supabase for PostgreSQL + pgvector, a private local per-user document directory for original PDFs, OpenAI for chat and embeddings, Tavily for web search, and YouTube Data API v3 for video discovery. The frontend never receives backend/provider secrets.

## 1. Start with local files

Copy the provided examples without committing either `.env` file:

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

The important split is:

| File | Safe values |
| --- | --- |
| `frontend/.env` | `VITE_API_URL`, `VITE_CLERK_PUBLISHABLE_KEY` only |
| `backend/.env` | Database URL and all provider secrets |

Use Python 3.11+ and Node 20+.

## 2. Supabase: database and pgvector

1. Create a project at [Supabase](https://supabase.com/dashboard). Choose a region close to the Render service.
2. In **Project settings → Database**, copy the **URI** / connection string. Use the direct connection for migrations and Render when possible. Convert it to SQLAlchemy's Psycopg form:

   ```env
   DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@db.YOUR_PROJECT.supabase.co:5432/postgres
   ```

   If Supabase supplies a pooler URL, keep the host and credentials it provides, but retain the `postgresql+psycopg://` scheme.
3. In **Database → Extensions**, search for `vector` and enable it. pgvector is the Postgres extension EduMind uses to store and search embeddings. [Supabase's pgvector guide](https://supabase.com/docs/guides/database/extensions/pgvector) describes this setup.
4. Open **SQL Editor** and run the project migration files in this order:

   - `backend/alembic/versions/0001_pgvector.sql`
   - `backend/alembic/versions/0002_preferences_activity.sql`
   - `backend/alembic/versions/0003_course_source.sql`

   For a brand-new database, run the schema bootstrap instead after setting `DATABASE_URL`:

   ```powershell
   cd backend
   python scripts/bootstrap_postgres.py
   ```

5. EduMind's default `DOCUMENT_STORAGE_MODE=local` stores the original PDF in a per-user local directory while its metadata, extracted chunks, embeddings, and retrieval records are persisted in PostgreSQL. Set a durable mounted path rather than a repository path:

   ```env
   DOCUMENT_STORAGE_MODE=local
   LOCAL_DOCUMENT_DIR=/var/data/edumind-user-documents
   ```

   A local directory is suitable for a self-hosted or mounted-volume deployment. Render's free filesystem is ephemeral, so it is not suitable if you require files to survive redeploys. You can explicitly set `DOCUMENT_STORAGE_MODE=supabase` and configure the `SUPABASE_*` storage values if durable hosted originals are needed later.

6. Check the connection:

   ```powershell
   cd backend
   python -c "from app.db import engine; from sqlalchemy import text; print(engine.connect().execute(text('select 1')).scalar())"
   ```

## 3. Clerk: sign-in and backend token verification

1. Create a Clerk application at [Clerk Dashboard](https://dashboard.clerk.com/). Enable Email and, if desired, Google under **User & Authentication → Social connections**.
2. Copy the **Publishable key** into the frontend file:

   ```env
   # frontend/.env
   VITE_CLERK_PUBLISHABLE_KEY=pk_test_or_live_...
   VITE_API_URL=http://localhost:8000/api
   ```

3. In Clerk, note the instance issuer/domain and its JWKS endpoint. Place them in the backend file:

   ```env
   CLERK_ISSUER=https://YOUR_INSTANCE.clerk.accounts.dev
   CLERK_JWKS_URL=https://YOUR_INSTANCE.clerk.accounts.dev/.well-known/jwks.json
   ```

   The frontend attaches the Clerk session bearer token; the FastAPI dependency verifies it from Clerk's JWKS and derives the local user from its subject. Do not create a separate EduMind password or send a user ID from the browser.
4. In Clerk **Paths**, set the production allowed origin / redirect URL to the Vercel domain. Keep the Vite local URL (`http://localhost:5173`) for development. Clerk's [integration documentation](https://clerk.com/docs/guides/development/integrations/overview) is the source of truth if the dashboard terminology changes.

For development, `ENVIRONMENT=development` permits Clerk's local development issuer behavior. For deployment, set `ENVIRONMENT=production` and configure `CLERK_ISSUER` explicitly.

## 4. OpenAI: tutor and hosted embeddings

1. Create a project and API key in the [OpenAI API platform](https://platform.openai.com/api-keys). Add billing/usage limits appropriate for your environment.
2. Add only to `backend/.env`:

   ```env
   OPENAI_API_KEY=sk-...
   OPENAI_MODEL=gpt-4.1-mini
   OPENAI_EMBEDDING_MODEL=text-embedding-3-small
   EMBEDDING_DIMENSIONS=1536
   ```

3. Keep `EMBEDDING_DIMENSIONS` equal to the pgvector column dimension and do not change it after production documents have been indexed without a planned re-embedding migration. The backend does not download or run local ML models.

See the [OpenAI developer quickstart](https://developers.openai.com/api/docs/quickstart) for account and key management.

## 5. YouTube Data API v3: real course videos

1. Sign in to [Google Cloud Console](https://console.cloud.google.com/) and create/select a project.
2. Go to **APIs & Services → Library**, search for **YouTube Data API v3**, and enable it.
3. Go to **Credentials → Create credentials → API key**.
4. Restrict the key to **YouTube Data API v3**. For a Render-only backend, restrict server/IP access if your deployment arrangement permits it. Never expose this key in Vite.
5. Add it to the backend:

   ```env
   YOUTUBE_API_KEY=AIza...
   ```

EduMind only stores URLs returned by the official API. Search requests consume quota; monitor **APIs & Services → Quotas** and use the built-in course caching rather than generating the same course repeatedly. Google's [YouTube Data API overview](https://developers.google.com/youtube/v3/getting-started) covers enabling, credentials, and quota behavior.

## 6. Tavily: articles and documentation resources

1. Create an account at [Tavily](https://app.tavily.com/), then create an API key from its dashboard.
2. Add it only to `backend/.env`:

   ```env
   TAVILY_API_KEY=tvly-...
   ```

Tavily failures are soft: a course still saves when an article lookup is unavailable, and YouTube resources can still be returned. Consult the [Tavily quickstart](https://docs.tavily.com/documentation/quickstart) for current key and quota details.

## 7. Complete backend environment file

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@db.YOUR_PROJECT.supabase.co:5432/postgres
ENVIRONMENT=development
FRONTEND_URL=http://localhost:5173
CLERK_ISSUER=https://YOUR_INSTANCE.clerk.accounts.dev
CLERK_JWKS_URL=https://YOUR_INSTANCE.clerk.accounts.dev/.well-known/jwks.json
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536
TAVILY_API_KEY=
YOUTUBE_API_KEY=
SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_SERVICE_ROLE_KEY=
SUPABASE_STORAGE_BUCKET=documents
DOCUMENT_STORAGE_MODE=local
LOCAL_DOCUMENT_DIR=../edumind-user-documents
```

## 8. Run locally

```powershell
# Terminal 1
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2
cd frontend
npm install
npm run dev -- --host 127.0.0.1
```

Open `http://localhost:5173`. If an optional provider key is missing, its feature returns a clear configuration error; FastAPI still starts.

## 9. Production handoff

### Render backend

- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check: `/api/health`
- Set every backend variable above, with `ENVIRONMENT=production` and `FRONTEND_URL=https://YOUR_APP.vercel.app`.

### Vercel frontend

- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Environment variables:

  ```env
  VITE_API_URL=https://YOUR_RENDER_SERVICE.onrender.com/api
  VITE_CLERK_PUBLISHABLE_KEY=pk_live_...
  ```

After deployment, add the Vercel origin to Clerk's allowed origins and update `FRONTEND_URL` on Render. Do not use `*` CORS with credentials.

## 10. Pre-launch checklist

- Confirm `GET /api/health` returns `{"status":"ok"}`.
- Sign in through Clerk and confirm protected API calls include a bearer token.
- Upload a PDF; verify its object appears in the private Supabase bucket and document status becomes `READY`.
- Create a roadmap and a YouTube course; verify each saved video URL opens on YouTube.
- Confirm a second Clerk account cannot open the first account's documents, courses, or roadmaps.
- Keep `.env` files outside version control and rotate any key that was accidentally exposed.
