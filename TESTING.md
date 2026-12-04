# Testing the HRMS

Two kinds of testing:

1. **Automated API tests** (`backend/tests/`): run them after every change.
2. **Manual checklist** (below): run it before a demo or a release.

---

## 1. Automated tests

They run against a **separate database, `hrms_test`**, never your real `hrms_db`.
The suite creates the test database if needed, empties every table after each
test, and refuses to start if the database name does not end in `_test`.

**One-time setup** (PowerShell, in `backend`):

```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

**Run them:**

```powershell
pytest                       # everything (about 40 seconds, 209 tests)
pytest tests/test_auth.py    # one file
pytest -k duplicate          # tests whose name contains "duplicate"
pytest -x                    # stop at the first failure
```

| File | What it covers |
|---|---|
| `test_security.py` | bcrypt hashing, JWT creation/expiry/forgery, token-vs-password-change timing |
| `test_auth.py` | Login (valid, wrong password, unknown email, deactivated), `/me`, bad tokens, change password, forced change after a temporary password |
| `test_departments.py` | Create, duplicates, validation, who may create, headcounts |
| `test_designations.py` | Create/edit/deactivate, duplicates per department, levels, counts, designation must match the employee's department, search and filter by designation |
| `test_employees.py` | Create + login account in one transaction, duplicates, 16 validation cases, permissions, search/filter/pagination, edit, reporting loops, deactivate/reactivate, password reset, employee self-service |
| `test_attendance.py` | Check-in/out, breaks (paused clock, several per day, check-out ends a break), late after the grace period, early departure, missing check-out, absent, weekly off, history, daily and monthly reports, permissions. Uses a fake clock |
| `test_attendance_rules.py` | Validation of the attendance settings in `.env` |
| `test_leave.py` | Leave types and balances, working-day counting (weekends, half days), date rules, overlap, balance limits, cancel, approve/reject (incl. own and admin's leave), approved leave as "On leave" in attendance |
| `test_holidays.py` | Holiday calendar (add, edit, delete, one per date, permissions); public holidays skipped in leave counts and existing requests recounted; nobody absent on a holiday; optional holidays stay working days |
| `test_dashboard.py` | Admin numbers computed from data, employee dashboard shows only your own profile |

To use a different test database, set `TEST_DATABASE_URL` in `backend/.env`
(its name must still end in `_test`).

---

## 2. Manual checklist

**Start both servers** (two terminals):

```powershell
# Terminal 1: API (backend folder, venv active)
uvicorn app.main:app --reload

# Terminal 2: frontend (frontend folder)
npm run dev
```

Open <http://localhost:5173>. Swagger is at <http://127.0.0.1:8000/docs>.

> Tip: use `127.0.0.1` rather than `localhost` for the API on Windows. It avoids
> a ~2 second delay per request.

### Login and logout
- [ ] Open `/employees` while signed out → you are sent to **Sign in**.
- [ ] Click **Sign in** with empty fields → "Enter your work email." / "Enter your password."
- [ ] Wrong password → "Invalid email or password". Unknown email → **the same** message.
- [ ] The eye icon shows and hides the password.
- [ ] Correct admin login → you return to `/employees` (the page you asked for).
- [ ] Avatar menu → **Log out** → back to Sign in; opening `/admin` again asks you to sign in.

### Role-based protection
- [ ] Signed in as an **employee**, the sidebar shows only My Dashboard, My Profile and the "Soon" items.
- [ ] As an employee, type `/employees` in the address bar → you are sent back to **My Dashboard**.
- [ ] In Swagger, **Authorize** with an employee token and call `GET /api/employees` → **403**.
- [ ] Call any `/api/...` endpoint with no token → **401**.

### Add an employee
- [ ] **Add employee** shows a suggested Employee ID (e.g. `EMP-0002`).
- [ ] Click **Save employee** with an empty form → red banner "Fix N fields to continue" and a message under each field.
- [ ] Employee ID `EMP-04` → "Use the format EMP-0000." Email `rohan@` → "Enter a valid email…".
- [ ] **Designation** is disabled until a department is chosen, then lists only that department's titles.
- [ ] Fill in the form, click **Generate** for the password, save → "*Name* was added" screen.
- [ ] MySQL Workbench: `SELECT * FROM employees;` shows the row; `SELECT email, role, password_hash FROM users;` shows only a `$2b$…` hash, never the password.

### Duplicate prevention
- [ ] **Add another** with the same Employee ID → "Employee ID … is already in use."
- [ ] Same work email → "Another employee already uses this work email."
- [ ] Login email of an existing account → "A login account with this email already exists."

### Designations
- [ ] **Designations** lists job titles with department, level and employee count.
- [ ] **Add designation** → title, department, level `l2` → saved as **L2**. Level `senior` → "Use a level like L1, L2 or L3."
- [ ] The same title twice in one department → "… already exists in …" (allowed in a different department).
- [ ] Edit → untick **Active** → it no longer appears in the Add employee dropdown; people who hold it keep it.
- [ ] A designation held by employees cannot be moved to another department.
- [ ] Click an employee count → the Employees list filtered to that designation.

### List, search and filter
- [ ] **Employees** lists everyone with ID, department, designation, email, joined date and status.
- [ ] Search by part of a name, full name, employee ID and email: each finds the right person.
- [ ] Status and department filters work, alone and together with search.
- [ ] Refresh the page (F5) → you are still signed in and the filters are kept.
- [ ] With more than 10 employees, **Next / Previous** and page numbers work.

### View and edit
- [ ] Click a row → details page with Personal, Job and Account panels.
- [ ] **Edit** → change the designation → **Save changes** → "Changes saved." and the new value shows.
- [ ] Refresh → the change is still there (saved in MySQL).
- [ ] Setting A's manager to B when B already reports to A → "This would create a reporting loop".

### Deactivate and reactivate
- [ ] Row **…** → **Deactivate** → confirm → status **Inactive**.
- [ ] That employee can no longer sign in ("This account has been deactivated").
- [ ] **Reactivate** → status **Active** → they can sign in again.
- [ ] You cannot deactivate your own account (no button on your own record).

### Passwords
- [ ] A new employee signing in with their temporary password sees **Choose your own password** and nothing else, even if they type another URL.
- [ ] New password `short` → "Use at least 8 characters."; mismatched confirmation → "Passwords do not match."
- [ ] After saving, they reach **My Dashboard**; the old temporary password no longer works.
- [ ] Admin → employee details → **Reset password** → the new temporary password is shown once with **Copy**.
- [ ] After a reset, the employee's open session is signed out and they must choose a new password again.
- [ ] Avatar menu → **Change password** works for any account; a wrong current password is reported.

### Attendance (employee)
- [ ] **My Dashboard** shows "Not checked in" and 00:00:00. **Check in** → "Checked in · working" and the clock ticks.
- [ ] Checking in after 09:15 shows a **Late** badge.
- [ ] **Start break** → "On break since …" and the working clock stops; **End break** → it continues.
- [ ] Refresh the page → still checked in (the time is stored on the server).
- [ ] **Check out** → "Checked out · day complete"; fewer than 8 hours shows **Early departure**.
- [ ] **This week** and **Recent attendance** show your days; **My Attendance** lists the month with totals.

### Attendance (admin / HR)
- [ ] **Attendance → Daily**: everyone for today, problems first; chips show counts and filter the list.
- [ ] Previous/next day arrows and the date box change the day; you cannot pick a future date.
- [ ] Someone who checked in yesterday but never checked out shows **Missing check-out**.
- [ ] Working days with no check-in show **Absent** (today: **Not checked in** until 18:00).
- [ ] **Monthly** shows present/late/absent/average hours per person. **Export** downloads a CSV.
- [ ] An employee who opens `/attendance` is sent back to their dashboard.

### Leave (employee)
- [ ] **My Dashboard** shows leave balance bars (e.g. "12 of 12 days left").
- [ ] **Apply for Leave** with empty fields → "Choose a start date.", "Choose an end date.", "Add a short reason (at least 5 characters)."
- [ ] Pick Mon–Wed → side card "This request 3 days"; a range over a weekend doesn't count Sat/Sun.
- [ ] **Half day** → 0.5 days (one date only). Dates on a weekend only → explained, not allowed.
- [ ] Submit → **Leave History** shows it as **Pending**; the balance shows it as pending.
- [ ] Overlapping dates with another pending/approved request → refused.
- [ ] **Cancel** a pending request → Cancelled, days returned.

### Leave (admin / HR)
- [ ] The **Leave Management** menu item shows a badge with the number pending.
- [ ] Overview → **Pending leave approvals** lists the oldest four with Approve / Reject.
- [ ] **Leave Management** tabs: Pending · n, Approved · n, Rejected · n, All · n.
- [ ] **Reject** asks for an optional note; the employee sees it in Leave History.
- [ ] An HR user can't approve their own leave (shows "Your own request").
- [ ] After approving leave for today, **Attendance → Daily** shows that person as **On leave**.

### Holidays
- [ ] **Holidays** (Admin/HR): **Add holiday** with date, name and Public/Optional; the list shows date, weekday and type.
- [ ] A second holiday on the same date → "There is already a holiday on this date."
- [ ] Edit and remove work; removing asks for confirmation.
- [ ] Employees see **Holidays** in their menu, read-only (no Add/Edit/Delete).
- [ ] On a public holiday: Attendance shows everyone as **Holiday**, not Absent; the employee card says "Holiday today".
- [ ] Applying for leave over a public holiday doesn't count that day; an optional holiday is counted.
- [ ] Adding a holiday inside someone's pending leave reduces that request's days.

### Employee dashboard and profile
- [ ] Employee sees "Hello, *first name*", their ID, department, designation, joining date and account details.
- [ ] **My Profile → Edit** → change phone and address → saved; job details cannot be edited.
- [ ] An invalid phone (`12ab`) is rejected.

### Admin dashboard
- [ ] With no employees: an "Add your first employee" (or "Add a department first") prompt.
- [ ] After adding employees: totals, active/inactive, departments and "joined this month" match the data.
- [ ] Deactivating someone updates the numbers immediately.

### Mobile (browser dev tools → phone size, e.g. 390 px wide)
- [ ] The menu button (☰) opens the sidebar; choosing a page closes it.
- [ ] The employee list shows stacked rows (name, ID · department, status) with no sideways scrolling.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Login says "Cannot reach the server" | The API is not running: start it in Terminal 1. |
| A new API endpoint returns 404 | `--reload` sometimes misses changes in OneDrive folders. Stop the API (Ctrl+C) and start it again. |
| `pytest` says "Refusing to run tests" | `TEST_DATABASE_URL` points at a database whose name does not end in `_test`. |
| `pytest`: "Access denied … hrms_test" | Your MySQL user needs permission to create/use the `hrms_test` database. |
