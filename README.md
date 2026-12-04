# DETECTRA CCTV — consolidated application

Django security monitoring application with account administration, camera and network CCTV monitoring, motion/AI detection, incident history, snapshot/video evidence, review decisions, audit, analytics, Telegram notifications and simulated alarm commands.

## Existing installation (Windows PowerShell)

1. Stop the original launcher and workers. Keep a backup of the original folder and MySQL database. Do not delete your original installation yet.
2. Extract this ZIP into a new folder and open PowerShell inside `DETECTRA_CCTV`.
3. Copy your existing private `.env` from the original project into this new folder. Do not upload it to GitHub. For a fresh installation only, follow the database/account setup in `START_HERE.md` and run `python scripts/configure.py` after installing dependencies.
4. Start MySQL and install dependencies in a new virtual environment:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py check_database
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe start_local.py
```

Open http://127.0.0.1:8000/ and sign in with your existing account. The launcher starts the dashboard and configured Telegram workers. Existing database records and migration identities are preserved; this archive does not contain your MySQL database or secrets.

For network cameras and FFmpeg, see [CCTV setup](docs/CCTV_SETUP.md). For optional protected remote access, see [Internet hosting](docs/INTERNET_HOSTING.md). Do not expose the local development server directly to the internet.

## Developer navigation

| Path | Responsibility |
|---|---|
| `config/` | Django settings, URL routing, local and HTTPS deployment |
| `accounts/` | User model, roles, account forms, authorization and administration |
| `incidents/models.py` | Incident, system state, review and evidence schema |
| `incidents/services.py` | State transitions, detection, review and alarm business logic |
| `incidents/forms.py` | History filters and camera configuration forms |
| `incidents/camera_evidence.py` | JPEG normalization and MP4 encoding |
| `incidents/camera_stream.py` | Network camera reader and FFmpeg discovery |
| `incidents/*views.py` | Feature-specific web endpoints |
| `incidents/history.py` | Reporting, queries and CSV export |
| `notifications/` | Telegram linking, transport, polling, outbox and worker |
| `templates/` | Django HTML views grouped by application |
| `static/app.css` | Combined base and workspace styles, in original cascade order |
| `static/*.js` | Browser monitoring, camera capture and location behavior |
| `static/detector/` | Bundled detector model and licenses |
| `scripts/` | Local configuration and MySQL provisioning |
| `docs/` | Setup guides, historical references and refactor validation |

## Testing

```powershell
.\.venv\Scripts\python.exe manage.py test accounts incidents notifications --verbosity 2
```

Use the dedicated MySQL test database configured by `DB_TEST_NAME`; never point tests at your production database. See [refactor report](docs/REFACTOR_REPORT.md) for the actual checks and limitations. Old milestone setup instructions are retained only for historical reference; do not run their patch installers. The current requirements use the MySQL Connector/Python backend already configured in the supplied source.

## GitHub

After local acceptance testing, initialize Git in this folder. `.gitignore` excludes private configuration, virtual environments, generated static files and caches. Check `git status` before committing. Never commit camera URLs, passwords or bot tokens.
