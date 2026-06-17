# Outreach Assistant

A template-driven SaaS guest-post outreach tool. It generates short, varied
outreach emails (A/B rotated, no scraping, no AI personalization) and opens
them directly in Gmail with the subject and body prefilled.

## What it does

- Add a single site or paste a bulk list (`url | first name | email`, name
  and email optional).
- For every site, 3 outreach email types are generated (Direct Intent,
  Simple Inquiry, Partnership Style), each pulled from a fixed template.
- Sites automatically alternate between the **A** and **B** version of every
  template (site 1 → A, site 2 → B, site 3 → A, …) so outreach never reads
  identically two sites in a row.
- First name is used only in the greeting (`Hi John,`); if no name is given
  it falls back to `Hi,`. The name is never inserted into the body.
- Each email has Copy Subject / Copy Body buttons and an Open in Gmail
  button (account picker for `/u/0`–`/u/4`). If no editor email was given,
  Gmail opens with the To field empty.
- Manual status tracking per site: New / Sent / Replied / Closed.
- Manual follow-up system: Follow-up 1 unlocks 3 days after a site is marked
  Sent, Follow-up 2 at 6 days, Follow-up 3 at 10 days. Clicking "Open &
  mark sent" opens Gmail with that follow-up and advances the counter.

Data is stored locally in a SQLite file (`outreach.db`), created
automatically on first run. No external services, scraping, or AI calls are
used anywhere in the app.

One assumption worth flagging: the original spec didn't include subject
lines, only bodies, so reasonable subject lines were added for each
template/version. They're plain strings in `EMAIL_TEMPLATES` /
`FOLLOWUP_TEMPLATES` in `app.py` if you want to edit them.

## Project structure

```
app.py              Flask app, templates, routes, SQLite storage
templates/index.html
static/style.css
static/script.js
requirements.txt
Procfile
runtime.txt
```

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

Visit `http://localhost:5000`. Set `FLASK_DEBUG=1` if you want the
auto-reloading dev server while editing templates.

## Deploy to Railway

1. Push this project to a GitHub repo.
2. In Railway, create a new project → **Deploy from GitHub repo** → select
   the repo.
3. Railway auto-detects Python from `requirements.txt`/`runtime.txt` and
   uses the `Procfile` start command: `gunicorn app:app`.
4. No environment variables are required for basic operation. Railway sets
   `PORT` automatically; gunicorn binds to it via the Procfile.
5. Deploy. Every push to the connected branch auto-redeploys.

### Common issues and fixes

- **Port binding errors**: don't hardcode a port. The Procfile's
  `gunicorn app:app` already binds to whatever `$PORT` Railway provides — no
  changes needed in `app.py` for the gunicorn path (the `app.run(...)` block
  with `PORT` env handling only matters if you run `python app.py` directly,
  e.g. locally).
- **Missing dependencies**: if you add new imports, add the package to
  `requirements.txt` and redeploy — Railway reinstalls from that file on
  every build, it won't pick up packages only installed locally.
- **Static file errors (CSS/JS not loading)**: confirm `static/style.css`
  and `static/script.js` are committed to the repo (they're sometimes
  excluded by an overly broad `.gitignore`), and that templates reference
  them with `{{ url_for('static', filename='...') }}` rather than a
  hardcoded path.
- **SQLite resets on redeploy**: Railway's filesystem isn't guaranteed to
  persist across deploys/restarts on the free tier. For anything beyond
  light personal use, attach a Railway volume mounted at the app directory,
  or swap in Railway's managed Postgres later — the app only touches the DB
  through the small helper functions at the top of `app.py`, so swapping
  the storage backend is a contained change.
- **`runtime.txt` ignored**: newer Railway builds (Nixpacks) may ignore
  `runtime.txt` and pick a default Python version instead. If you need an
  exact version, set it explicitly in Railway's project settings under
  the Nixpacks/Python version config, in addition to keeping `runtime.txt`
  for platforms that still read it (e.g. Heroku).
