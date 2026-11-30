# FormSaathi

FormSaathi is a citizen-facing scheme discovery and application-readiness MVP. It includes a React dashboard, FastAPI APIs, a traceable Python readiness engine, per-user document and preparation tracking, Telugu/English interfaces and assistant responses, voice input, speech playback, and SQLite/PostgreSQL persistence.

## Run locally

1. Copy `.env.example` to `.env`.
2. The default `FORMSAATHI_DATABASE_URL` uses a local SQLite database. Install the backend requirements and start the API:

   ```powershell
   python -m pip install -r backend/requirements.txt
   python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
   ```

3. In a second terminal:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

4. Open `http://127.0.0.1:5173` and choose **Demo** login.

The API health check is at `/api/health`; interactive API documentation is at `/docs`.

## Database options

- **SQLite (default):** `sqlite:///backend/form_saathi.db`.
- **Supabase PostgreSQL:** set `FORMSAATHI_DATABASE_URL` in the backend `.env` to the Supabase PostgreSQL connection string (use the SSL-enabled connection string). The backend uses SQLAlchemy with psycopg and initializes the schema at startup.
- `FORMSAATHI_SQLITE_PATH` can override the default SQLite file path.

## Optional AI provider

The assistant uses the clearly identified demo response provider by default. To enable the OpenAI-compatible provider, configure `FORMSAATHI_LLM_PROVIDER=openai` and `OPENAI_API_KEY` in the backend `.env`. The key stays server-side. If no key is configured, the assistant uses the demo provider. `FORMSAATHI_LLM_MODEL` and `FORMSAATHI_LLM_BASE_URL` allow selecting a compatible model and endpoint. Assistant responses explain scheme information; the Python rules engine remains the only source of eligibility statuses.

## Data and trust

The small scheme catalogue is **sample data**, not a current, independently verified government dataset. It provides links to official portals; the displayed sample records do not represent a guarantee of current benefits, eligibility, or approval. Confirm details with the linked official source before applying. The site prepares information only and never submits a government application. It does not collect identity-document uploads.

Demo sessions have separate user data and are removed at sign-out. Account data and session tokens are stored in the configured database. The application is an MVP and still needs deployment-specific security review, operational monitoring, backup policy, and scheme-data verification before public production use.

## Checks

```powershell
python -m pytest backend/tests
cd frontend
npm run build
npm run lint
```

## Deployment

- Deploy the backend on Render using `render.yaml`.
- Deploy the repository root on Vercel using `vercel.json`.
- Set `VITE_API_URL` in Vercel to the deployed Render API base, for example `https://form-saathi-api.onrender.com/api`.
- Set `FORMSAATHI_CORS_ORIGINS` on Render to the Vercel site origin, for example `https://form-saathi.vercel.app`.
