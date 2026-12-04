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
- **Dashboards:** live company numbers for Admin/HR; a personal dashboard and profile for
  employees, who can update their own phone number and address.

Planned next: attendance (check-in/out, breaks), leave, holidays, reports, settings.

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
uvicorn app.main:app --reload
```

API docs: <http://127.0.0.1:8000/docs>

**2. Frontend** (second terminal, in `frontend`):

```powershell
npm install
npm run dev
```

Open <http://localhost:5173> and sign in with the admin account.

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

- Secrets live only in `backend/.env` (never committed; see `.env.example`).
- `ENVIRONMENT=production` refuses unsafe settings and hides the API docs.
- Passwords are stored as bcrypt hashes and never returned by the API.
- The frontend keeps a short-lived token (60 minutes) in `localStorage`; the API re-checks
  the user's role and status from the database on every request.
