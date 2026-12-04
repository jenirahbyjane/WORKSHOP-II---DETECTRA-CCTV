> **Historical milestone reference.** For current setup and validation use the root README and docs/REFACTOR_REPORT.md. Do not run old patch installers or use obsolete dependency instructions.

> This document describes the Milestone 1 foundation. Telegram integration is now included; use the outer UPDATE_FROM_MILESTONE_1.md guide and docs/MILESTONE_2_ARCHITECTURE.md for the current phone workflow.

# Start here — build and run the first milestone

This guide assumes a Windows 10/11 64-bit laptop and **Command Prompt (CMD)**. It starts before the database is created. You can use VS Code to open and edit the supplied project.

**Goal:** administrator logs in → arms the system → creates a simulated visitor → administrator or reviewer decides → approval creates no ON command, rejection creates one simulated ON command.

You are setting up local development. Camera, ESP32 and Telegram are not needed for this milestone. Keep the server on your own laptop using `127.0.0.1`.

## 1. Understand the three passwords

| Credential | Used for | Where entered |
| --- | --- | --- |
| MySQL root password | Creating the project database and database account | MySQL client only |
| `security_app` database password | Letting Django connect to this database | MySQL SQL setup and `scripts/configure.py` |
| Dashboard account password | Logging in as admin/reviewer | `createsuperuser` / `create_reviewer`, then web login |

These are separate accounts. Do not use MySQL root as the Django database user. Choose your own unique strong passwords; none are supplied.

## 2. Install the software

### Python

Use **64-bit Python 3.12** for this package. Check first in a new CMD window:

```bat
py -3.12 --version
```

If Python 3.12 is missing, use the official [Python downloads for Windows](https://www.python.org/downloads/windows/). Select a Python 3.12 64-bit installer available there, enable the Python launcher and Add Python to PATH when offered, and install. If a current 3.12 installer is not provided, use the Windows install manager's Python 3.12 option or the most recent official 3.12 release that has a Windows installer. Reopen CMD and verify the command again. Install Windows updates as appropriate for your machine.

The project was tested with Python 3.12.14 on Linux. Windows instructions are provided, but Windows execution has not been tested here. An official `mysqlclient` wheel exists for CPython 3.12 Windows x64; use 64-bit Python to avoid a source-build problem.

### Editor

Install [Visual Studio Code](https://code.visualstudio.com/) if you need an editor. VS Code is optional; the code runs from CMD.

### MySQL Server

Install **MySQL Community Server 8.4 LTS, Windows x86 64-bit MSI** from the official [MySQL Community downloads](https://dev.mysql.com/downloads/mysql/). Select the 8.4 LTS series rather than an Innovation series. Version labels and installer screens may vary.

During server configuration with MySQL Configurator:

1. Choose a development-computer configuration if that choice is offered.
2. Enable TCP/IP on **port 3306** for this local setup.
3. Keep access local; a public firewall opening is not needed for this milestone.
4. Set and safely record the **root password**.
5. Configure MySQL as a Windows service, typically **MySQL84**, and start it.
6. Complete configuration successfully before continuing.

MySQL Workbench is optional; it is not the database server. This guide uses the `mysql` command-line client installed with MySQL Server. If the installer asks for a Microsoft Visual C++ runtime, follow its official prerequisite instructions.

If you already have MySQL 8.4 running, reuse it and create a new project database below. If you already use MariaDB in Kali, leave that coursework setup in place: this project follows the crosscheck's MySQL 8.4 baseline on the Windows host. Do not replace existing databases or services to follow this guide.

## 3. Extract and open the source code

Create `C:\Projects` if it does not exist. Extract the ZIP there using **Extract All**. The supplied top-level folder is `smart-security`; use the folder that contains `manage.py`.

Your intended path is:

```text
C:\Projects\smart-security\manage.py
```

If Windows adds an extra outer folder, open that outer folder and move the inner `smart-security` folder to `C:\Projects`. No new Python source files need to be created manually.

Open CMD and enter:

```bat
cd /d C:\Projects\smart-security
dir
```

**Expected:** `manage.py`, `requirements.txt`, `config`, `accounts`, `incidents`, `scripts` and `START_HERE.md` are listed. If `manage.py` is missing, you are in the wrong folder.

In VS Code, select **File → Open Folder → C:\Projects\smart-security**.

## 4. Create the Python virtual environment

Run from the project folder:

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

**Expected:** CMD shows `(.venv)` at the start of the prompt; `python --version` reports 3.12.x; installation succeeds; pip check reports no broken requirements.

If using VS Code, select this interpreter: `C:\Projects\smart-security\.venv\Scripts\python.exe`. For the commands in this guide, choose a **Command Prompt** terminal rather than PowerShell. This avoids PowerShell activation-policy differences.

## 5. Open MySQL as root

Open a **second CMD window**. Use the full MySQL client path:

```bat
"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe" -h 127.0.0.1 -P 3306 -u root -p
```

If you installed elsewhere, replace that path with the actual `mysql.exe` location. Type your root password when prompted. Nothing appears as you type passwords; this is normal.

**Expected:** a `mysql>` prompt. Enter:

```sql
SELECT VERSION();
```

**Expected:** version starts with `8.4`. These SQL commands are entered at `mysql>`, not at the Windows CMD prompt.

## 6. Create the project database and its own user

At `mysql>`, paste the following SQL **after replacing BOTH occurrences of `CHOOSE_YOUR_APP_PASSWORD` with the same strong password**. Use a password without a single quote or backslash for this manual SQL step; these characters require SQL escaping.

```sql
CREATE DATABASE smart_security
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

CREATE USER 'security_app'@'localhost'
  IDENTIFIED BY 'CHOOSE_YOUR_APP_PASSWORD';
CREATE USER 'security_app'@'127.0.0.1'
  IDENTIFIED BY 'CHOOSE_YOUR_APP_PASSWORD';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, DROP, REFERENCES
  ON smart_security.* TO 'security_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, DROP, REFERENCES
  ON smart_security.* TO 'security_app'@'127.0.0.1';

SHOW DATABASES LIKE 'smart_security';
```

**Expected:** each statement succeeds and `smart_security` appears. The localhost and 127.0.0.1 entries allow the local account to work consistently with local connection matching.

If a database or user already exists, inspect it before proceeding. Do not drop it. For a fresh project choose another database/user and update `.env` accordingly, or reuse the existing project account if you know its correct password and privileges.

You can inspect the setup with:

```sql
SHOW GRANTS FOR 'security_app'@'localhost';
SHOW GRANTS FOR 'security_app'@'127.0.0.1';
EXIT;
```

The SQL template `scripts/create_database.sql` is also supplied for reference. You do not need to run it if you completed the commands above. `FLUSH PRIVILEGES` is not needed after these account/grant statements.

## 7. Configure Django privately

Return to the **first CMD window**, where `(.venv)` is active. Run:

```bat
python scripts/configure.py
```

Enter the **security_app password from Step 6**, not the root password. The script creates `.env`, generates a Django secret key and sets local development defaults.

**Expected:** `Created .env with a generated Django secret. Password was not displayed.`

If MySQL uses a different port or you chose different names, open `.env` in VS Code and edit `DB_PORT`, `DB_NAME` or `DB_USER`. `.env.example` explains the settings. Never post your `.env` file in chat, commit it to Git or include it in a report. The script refuses to overwrite an existing `.env`.

## 8. Check the database connection

```bat
python manage.py check_database
python manage.py check
```

**Expected:** a message like `Connected: MySQL 8.4.x / smart_security / InnoDB.` and `System check identified no issues`.

If this fails, fix the connection before continuing. See Step 16 for common errors.

## 9. Create the database tables

```bat
python manage.py migrate
python manage.py showmigrations accounts incidents
```

**Expected:** migrations finish with `OK`, and every accounts/incidents migration has `[X]`.

You do not manually create the application tables in Workbench. Django migrations create them, including the custom User table and a single installation-state row. The data migration also creates **Virtual buzzer**, the simulated output device.

Optional inspection from the MySQL client, now using the app account:

```bat
"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe" -h 127.0.0.1 -P 3306 -u security_app -p smart_security
```

At `mysql>`:

```sql
SHOW TABLES;
SELECT id, is_armed, generation FROM incidents_systemstate;
SELECT name, is_simulated, is_enabled FROM incidents_device;
EXIT;
```

**Expected:** system starts disarmed (`is_armed = 0`), generation `0`, and an enabled virtual buzzer exists.

## 10. Create the dashboard administrator

Back in the project CMD window:

```bat
python manage.py createsuperuser
```

Choose a username, email and strong password. A superuser receives the application ADMIN role automatically. Do not bypass password-strength warnings; choose a stronger password if prompted.

**Expected:** `Superuser created successfully.` This is a web account, separate from MySQL root and `security_app`.

## 11. Create a reviewer

```bat
python manage.py create_reviewer reviewer1
```

Enter and confirm a strong reviewer password.

**Expected:** `Reviewer reviewer1 created.` The reviewer can inspect and decide incidents but cannot arm, disarm or create simulations.

You can create another reviewer later with a different username. Superusers can also manage accounts through `/admin/`. Application ADMIN and Django staff access are separate: ordinary reviewers should not be marked staff or superuser.

## 12. Start the application

```bat
python manage.py runserver 127.0.0.1:8000
```

Keep this CMD window open. Open your browser at:

**http://127.0.0.1:8000/**

Log in using the dashboard administrator from Step 10.

**Expected:** Sentinel dashboard, System disarmed, zero incidents and simulated device status. The development server serves local CSS; no CDN or frontend build is needed.

This server is for local development. No public URL, port forwarding or router change is needed. Your phone cannot reach `127.0.0.1` on the laptop; phone alerts are part of the later Telegram milestone.

## 13. Complete the first working walkthrough

### A. Approval must create zero ON commands

1. As administrator, click **Arm system**.
2. Click **+ Simulate visitor**.
3. Confirm the event says Pending review and has an explicitly simulated image.
4. Click **Known visitor** within 60 seconds of loading the page.
5. Confirm Approved and **No ON command exists for this event**.

### B. Rejection must create exactly one ON command

1. Return to the overview and create a **new** simulated visitor.
2. Click **Unknown visitor** within 60 seconds.
3. Confirm Rejected and one `ALARM_ON` record, maximum `10000 ms`.
4. Refresh the page. It must still show only one command.
5. After 10 seconds, the command displays Expired. No physical output is executed.

### C. Reviewer permissions and conflicting responses

1. Keep the administrator signed in in your regular browser.
2. Open a private/incognito browser window and sign in as `reviewer1`.
3. Create a new incident using the administrator window.
4. Open that incident in both windows before either decides.
5. Approve it in one window, then attempt rejection in the other.
6. The second decision must be rejected as a conflict. Exactly one review remains.
7. The reviewer window must not offer administrator arm/disarm/simulation controls.

### D. Disarm and unanswered behavior

1. Create another incident but do not decide it.
2. From the administrator overview, disarm.
3. Confirm the pending event becomes Cancelled. Old buttons cannot trigger ON, even after rearming.
4. Rearm, create another event and wait more than 60 seconds without deciding. Reload: it displays Unanswered and no ON command exists.
5. Reloading the incident gives fresh buttons while it remains unresolved and the same session is armed.

Known visitor approves only that event; it does not permanently register a person. Use a new incident for each test.

## 14. Run the automated tests

Stop the development server with **Ctrl+C** if you want to reuse that CMD window. Tests use a separate database called `test_smart_security`, not your project database.

Open MySQL as root again and grant rights only to that exact test database:

```sql
GRANT ALL PRIVILEGES ON `test\_smart\_security`.* TO 'security_app'@'localhost';
GRANT ALL PRIVILEGES ON `test\_smart\_security`.* TO 'security_app'@'127.0.0.1';
EXIT;
```

Then run in the active project virtual environment:

```bat
python manage.py test incidents --verbosity 2
```

**Expected:** all tests pass with `OK`. Tests cover actual MySQL transactions and concurrent reviewers, not an SQLite substitute. They also cover disarm races, token expiry/binding, permissions, CSRF, protected evidence, exact retries and database uniqueness constraints.

If the runner says the test database already exists, stop and verify that `test_smart_security` contains only disposable test data before approving its removal. Never point `DB_TEST_NAME` at a real database. Tests should not be run against a production database server.

To persist overdue statuses manually:

```bat
python manage.py expire_pending
```

The UI calculates overdue labels immediately from timestamps; this command also updates stored statuses for filtering/reporting. Scheduled expiry, notifications and reminders are implemented in later milestones.

## 15. Stop and resume another day

Stop the web server with **Ctrl+C**. You can close CMD after that. MySQL remains managed by its Windows service.

Next time:

```bat
cd /d C:\Projects\smart-security
.venv\Scripts\activate.bat
python manage.py check_database
python manage.py runserver 127.0.0.1:8000
```

Your accounts and incident history remain in MySQL. Do not recreate the database or accounts each time. Apply `python manage.py migrate` after later code updates that include new migrations.

## 16. Troubleshooting

| Error or symptom | What to check |
| --- | --- |
| `py` is not recognized | Reopen CMD after installing Python; verify the Python launcher is installed. |
| `No suitable Python runtime found` | Install 64-bit Python 3.12; run `py -0p` to see installed versions. |
| `No module named django` | Activate `.venv`, then run `python -m pip install -r requirements.txt`. |
| `mysqlclient` tries to compile on Windows | Verify Python is 3.12 x64 and pip is updated. Run `python -m pip install --only-binary=:all: mysqlclient==2.2.8`; do not switch database drivers silently. |
| `mysql.exe` not found | Use your actual MySQL Server bin path; Workbench alone does not install a running server. |
| Connection error 2003 | Check MySQL service in Windows Services, local port and `.env` DB_PORT. |
| Access denied / 1045 | Use the `security_app` password, correct host entry and grants; do not use root in `.env`. |
| Unknown database / 1049 | Complete Step 6 or correct DB_NAME. |
| Permission error 1044 / 1142 | Check the grants for the application account on the exact database. Tests need the separate test grant. |
| `Table ... doesn't exist` | Run `python manage.py migrate` in the correct environment. |
| `.env already exists` | Open and edit that existing file; the configure script intentionally refuses to overwrite it. |
| Buttons expired | Reload the incident for fresh tokens. Expiry does not sound an alarm. |
| Conflict after another decision | The first accepted decision wins; inspect the saved result. |
| Incident becomes Cancelled | The administrator disarmed; create a new incident after rearming. |
| Port 8000 is occupied | Stop your old server, or use port 8001 and open that port in the browser. |
| No alarm sound | Expected: this milestone only stores simulated commands. |
| Unanswered filter misses elapsed events | Run `python manage.py expire_pending` to persist elapsed statuses. |

## 17. What we code after this milestone passes

Follow `docs/NEXT_STEPS.md`: Telegram linking and reliable notifications, then ESP32 secure command handling, followed by camera tracking and face enrollment/recognition. A successful local simulation does not establish real-camera accuracy or hardware operation.

The deployment hardening checklist is in `docs/ARCHITECTURE.md`. Public hosting is not required for this first milestone.

## Official references

- [Python on Windows](https://docs.python.org/3.12/using/windows.html)
- [MySQL 8.4 on Windows](https://dev.mysql.com/doc/refman/8.4/en/windows-installation.html)
- [Django database support](https://docs.djangoproject.com/en/5.2/ref/databases/)
- [Django custom users](https://docs.djangoproject.com/en/5.2/topics/auth/customizing/)
- [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/)
