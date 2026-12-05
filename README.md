# Snaplink

URL shortener with custom names and click analytics: pick your own short name (like /my-cv), see total clicks, a 7-day chart and top sources.

**Stack:** Python · FastAPI · SQLAlchemy · PostgreSQL (SQLite for local) · plain HTML/CSS/JS served by the same app.
One service does everything, so there is only one thing to deploy.

## Run it on your computer

```bash
cd snaplink
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000 (API docs at /docs). Run the tests with `pytest`.

## Launch it as a real site

1. **Put it on GitHub.** Make a new repo, then `git init`, `git add .`, `git commit -m "first commit"`, and push it.
2. **Make a free Postgres database** (Neon, Supabase or Render all have free ones). Copy its connection string. Without this, the default SQLite file is wiped every time the host redeploys.
3. **Create a Web Service on Render** from your GitHub repo and set:
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Environment variables: `DATABASE_URL` = your connection string, `PYTHON_VERSION` = `3.12.3`
4. **Deploy.** Render gives you a `https://something.onrender.com` address. Open it and test.
5. **Check it:** visit `/api/health`; it should answer `{"status":"ok"}`.

Free services on Render go to sleep when nobody uses them, so the first visit after a quiet spell is slow. Railway and Fly.io work the same way with these commands.

## Getting genuinely short links

Your link will be as short as your domain. `yourapp.onrender.com/my-cv` is still long. Buy a short domain (for example a .link, .to or .co name), add it as a **custom domain** in your Render service settings, and follow Render's DNS steps. Then every link becomes `yourshort.link/my-cv`.

## Folder map

```
app/main.py       all the routes
app/models.py     database tables
app/database.py   connection setup (reads DATABASE_URL)

static/           the pages people see (index.html, app.js, style.css)
tests/            automated tests
```

## For your CV

Name the project, link the live site and the GitHub repo, and say what you built: REST API design, a relational database, deployment, and a responsive frontend.
