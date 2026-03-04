# CloudReportManager

A full-stack time-series data management system for industrial PLC monitoring.

## Features
- **FastAPI Backend**: Efficiently handles data ingestion and serves the dashboard.
- **PostgreSQL**: Stores robust production logs.
- **React Dashboard**: Modern UI with charts, data range pickers, and live filtering.
- **Export**: Downoad current views as CSV or TXT.
- **Dockerized**: One-command setup for entire infrastructure.

## Project Structure
- `/backend`: FastAPI source code & database models.
- `/frontend`: React + TypeScript dashboard.
- `/uploader`: Python script to push data to the API.

## Quick Start (Docker)
1. Ensure you have Docker and Docker Compose installed.
2. Run:
   ```bash
   docker-compose up --build
   ```
3. Access:
   - Dashboard: `http://localhost:3000`
   - API Docs: `http://localhost:8000/docs`

## Environment Variables
The following variables should be set in your production environment:

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@host:port/db` |
| `API_KEY` | Secret key for data ingestion | `your-secure-ingest-key` |
| `DASHBOARD_USERNAME` | Login username for dashboard | `admin` |
| `DASHBOARD_PASSWORD` | Login password for dashboard | `secret-pass` |
| `ALLOWED_ORIGINS` | Commma separated CORS origins | `https://your-frontend.com` |
| `VITE_API_BASE_URL` | Frontend: URL of the FastAPI backend | `https://your-api.com/api` |

## Deployment Options

### Option A: Render.com (Easiest)
1. **Database**: Create a "New PostgreSQL" database.
2. **Backend**: 
   - New -> Web Service.
   - Connect your Repo, set Root Directory to `backend`.
   - Environment: Python. Build Command: `pip install -r requirements.txt`. Start Command: `alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 10000`.
   - Add Env Vars from table above.
3. **Frontend**:
   - New -> Static Site.
   - Root Directory: `frontend`. Build Command: `npm install && npm run build`. Publish Directory: `dist`.
   - Add `VITE_API_BASE_URL` env var.

### Option B: High Performance (Fly.io + Neon + Vercel)
1. **Postgres**: Create a free serverless DB on [Neon.tech](https://neon.tech).
2. **Backend (Fly.io)**: 
   - `cd backend`
   - `fly launch` (uses provided Dockerfile).
   - Set secrets: `fly secrets set DATABASE_URL=... API_KEY=...`
3. **Frontend (Vercel)**:
   - Connect Github repo to [Vercel](https://vercel.com).
   - Set Root Directory to `frontend`.
   - Add `VITE_API_BASE_URL` to the project settings.

## Seeding & Testing
### Seed Sample Data
Populate your database with 1000 rows across 7 days:
```bash
cd backend
python seed.py
```

### Run Tests
```bash
cd backend
pytest
```

## QA Checklist
Before handing over to production, verify the following:

- [ ] **Ingestion**: Run `uploader.py` with sample data. Check backend logs for `Successfully uploaded` messages.
- [ ] **Authentication**: Access `/api/ingest` without `X-API-KEY`. It should return `403 Forbidden`.
- [ ] **Dashboard Range**: Select a 1-day range on the dashboard. Verify that charts and tables only show data for that specific day.
- [ ] **Source Filtering**: Select `PLC1`. Verify that only `PLC1` rows appear in the table and charts.
- [ ] **Exports**: Download a CSV for a specific source and date range. Open in Excel and verify the `Timestamp` and `Source` columns match your filters.
- [ ] **Mobile View**: Open the dashboard on a mobile screen size. Verify the layout stacks vertically and remains readable.

## Ingesting Data
Use the uploader script in `uploader/uploader.py` to push data. Ensure the `API_KEY` matches the backend configuration.
