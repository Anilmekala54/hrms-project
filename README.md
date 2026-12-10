# HRMS: Human Resource Management System

A web application for managing a single organisation's employees: secure sign-in,
role-based access, employee records with login accounts, departments, and dashboards
for administrators and employees.

| | |
|---|---|
| **Frontend** | React 19, Vite, Tailwind CSS 4, React Router, Axios, Lucide icons (JavaScript) |
| **Backend** | Python, FastAPI, SQLAlchemy 2, Alembic, Pydantic, JWT, bcrypt |
| **Database** | MySQL 8 |

## Features (version 1)

- **Sign-in** with JWT tokens, bcrypt-hashed passwords, a forced password change after a
  temporary password, change/reset password, and sign-out of old sessions after a password change.
- **Roles:** Admin, HR (same rights as Admin, but cannot create or manage admins), Employee.
  Enforced by the API, not just the screens.
- **Employees:** add (creates the login account in the same transaction), search, filter,
  paginate, view, edit, deactivate/reactivate, reporting managers. Duplicate IDs and emails are blocked.
- **Departments:** list with headcounts, add.
- **Designations:** job titles per department with levels (L1, L2…); add, edit, deactivate.
  The employee form's designation dropdown shows only the chosen department's titles.
- **Attendance:** employees check in, take breaks and check out (server time, office time zone);
  live working clock with breaks excluded; late, early departure, missing check-out and absent
  worked out from configurable rules. Admin/HR get a daily view (exceptions first, status chips,
  CSV export) and a monthly summary; employees see their own month.
- **Leave:** Casual (12), Sick (8) and Paid (18) days a year; apply with a live balance,
  half days, weekends not counted, cancel while pending. Admin/HR approve or reject (with a note)
  from Leave Management or the Overview; nobody approves their own leave. Approved leave shows
  as "On leave" in attendance.
- **Holidays:** a company calendar everyone can see; Admin/HR add, edit and remove holidays.
  Public holidays are skipped when counting leave (existing requests are recounted) and nobody
  is marked absent on them; optional holidays stay working days.
- **Dashboards:** live company numbers for Admin/HR; a personal dashboard and profile for
  employees, who can update their own phone number and address.
- **Installable app (PWA):** works on phones (320px and up), tablets and PCs, and can be
  installed to the home screen on Android, iPhone and desktop browsers (needs HTTPS).
  Only the app's own files are stored on the device, never HR data; attendance actions
  are disabled while offline. See [DEPLOYMENT.md](DEPLOYMENT.md), section 9b.

Planned next: attendance corrections, reports, settings (incl. editing leave allowances and attendance rules).

## Project layout

```
hrms-project/
├── backend/            FastAPI app
│   ├── app/            core (config, security, auth), models, schemas, routes, services
│   ├── migrations/     Alembic database migrations
│   ├── scripts/        create_admin, seed_departments
│   └── tests/          pytest suite (runs on a separate hrms_test database)
├── frontend/           React app
│   └── src/            pages, components, services (API calls), context, routes, utils
├── deploy/             Nginx, systemd and backup files for the server
├── TESTING.md          automated tests + manual test checklist
└── DEPLOYMENT.md       step-by-step production deployment
```

## Run it locally (Windows)

**Requirements:** Python 3.14, Node.js 24, MySQL 8.

**1. Backend** (PowerShell, in `backend`):

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env        # then edit .env: DATABASE_URL and a new JWT_SECRET_KEY
alembic upgrade head          # create the tables
python -m scripts.create_admin --email admin@yourcompany.com
python -m scripts.seed_departments   # optional starter departments
python -m scripts.seed_designations  # optional starter designations
python -m scripts.seed_holidays      # optional sample holidays (edit to your calendar)
uvicorn app.main:app --reload
```

API docs: <http://127.0.0.1:8000/docs>

**2. Frontend** (second terminal, in `frontend`):

```powershell
npm install
npm run dev
```

Open <http://localhost:5173> and sign in with the admin account.

The service worker (offline screen, install, update message) is **off** in `npm run dev`.
To try it on your PC: `npm run build`, then `npm run preview` and open <http://127.0.0.1:4173>.
If the app logo changes, replace `public/dotsoft-logo.png` and run `npm run icons`.

## Tests

```powershell
cd backend
pytest
```

See [TESTING.md](TESTING.md) for what is covered and the manual checklist.

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md): Ubuntu server, Nginx, HTTPS with Let's Encrypt,
systemd, and nightly MySQL backups.

## Security notes

Admin password change, sign-in email change, **Forgot password**, SMTP setup and emergency
recovery: see [ACCOUNT_SECURITY.md](ACCOUNT_SECURITY.md).

- Secrets live only in `backend/.env` (never committed; see `.env.example`).
- `ENVIRONMENT=production` refuses unsafe settings and hides the API docs.
- Passwords are stored as bcrypt hashes and never returned by the API.
- The frontend keeps a short-lived token (60 minutes) in `localStorage`; the API re-checks
  the user's role and status from the database on every request.
