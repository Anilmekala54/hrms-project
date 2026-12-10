# Admin account security and password recovery

This guide is for the person who deploys and runs the HRMS. It explains how the
Admin keeps their sign-in details up to date without developer help, how to set up
email (SMTP), and what to do in an emergency.

| Task | Who | Where |
|---|---|---|
| Change password | Admin | Account menu → **Change password** (Account security page) |
| Change sign-in email | Admin | Account menu → **Change email** |
| Forgot password | Admin | Sign-in page → **Forgot password?** |
| HR / employee forgot password | Admin or HR | Employees → open the person → **Reset password** (temporary password, as before) |
| Admin lost access to their mailbox | Server administrator | `python -m scripts.reset_admin_password` (see "Emergency recovery") |

The project contains **no login accounts and no passwords**. The real Admin is created on
the server with `python -m scripts.create_admin` (see DEPLOYMENT.md, step 6).

---

## 1. How each feature works

### Change password (Admin)
1. Enter the current password, the new one and the confirmation.
2. The new password needs at least 8 characters with a letter and a number (max 72 bytes).
   It must differ from the current one.
3. Every session on every device is signed out, **including this one**. Sign in again.
4. A "password changed" notice is emailed to the sign-in address (when SMTP is set up).

HR and employees keep the existing **Change password** page. Their first-login change of a
temporary password also works as before.

### Change sign-in email (Admin)
1. Enter the new address and the current password, then press **Verify new email**.
2. A confirmation link goes to the **new** address. Until it is opened, nothing changes:
   the old address still signs in.
3. Opening the link and pressing **Confirm email change** switches the sign-in email and
   signs out every session. A notice goes to the **old** address.
4. Sign in with the new address. The account keeps its ID, role and all records.
   If the Admin also has an employee profile with the same work email, that is updated too.

Rules:
- The link works once and expires after 15 minutes.
- An address already used by another account or employee is refused.
- A password change cancels a pending email change.

### Forgot password (Admin)
1. On the sign-in page press **Forgot password?** and enter the sign-in email.
2. The answer is always the same ("If an eligible account exists..."), so nobody can use
   this page to find out which emails have accounts.
3. Only **active Admin** accounts receive a link. The link works once and expires after
   15 minutes. Asking again cancels the older link.
4. The link opens **Set a new password**. After saving, every session is signed out and the
   Admin signs in with the new password. A "password changed" notice is emailed.

---

## 2. Setting up email (SMTP)

Until SMTP is configured, the rest of the HRMS works normally. Only **Forgot password** and
**Change email** answer "not available on this server yet".

Edit `backend/.env` on the server (`sudo -u hrms nano /opt/hrms/app/backend/.env`), then
`sudo systemctl restart hrms-api`.

```ini
SMTP_ENABLED=true
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=hrms@yourcompany.com
SMTP_PASSWORD=the-mailbox-or-app-password
SMTP_FROM_EMAIL=hrms@yourcompany.com
SMTP_FROM_NAME=Dotsoft HRMS
SMTP_USE_TLS=true
SMTP_USE_SSL=false
SMTP_TIMEOUT_SECONDS=15

FRONTEND_URL=https://hrms.yourcompany.com
COMPANY_NAME=Dotsoft Solutions
PASSWORD_RESET_EXPIRE_MINUTES=15
EMAIL_VERIFICATION_EXPIRE_MINUTES=15
```

Common providers:

| Provider | SMTP_HOST | Port and encryption | Notes |
|---|---|---|---|
| Hostinger email | `smtp.hostinger.com` | 465 + `SMTP_USE_SSL=true`, `SMTP_USE_TLS=false` | Username = full mailbox address |
| Gmail / Google Workspace | `smtp.gmail.com` | 587 + `SMTP_USE_TLS=true` | Turn on 2-step verification and create an **App password**. The normal password will not work. |
| Microsoft 365 | `smtp.office365.com` | 587 + `SMTP_USE_TLS=true` | SMTP AUTH must be allowed for the mailbox |
| Other company server | ask your mail admin | 587 STARTTLS or 465 SSL | |

Important:
- **`FRONTEND_URL` must be the real `https://` address.** Links in emails are built only from it.
  In production the API refuses to start if it is `http://` or localhost while SMTP is on.
- The connection is always encrypted and the server certificate is verified. In production
  the API refuses to start with neither TLS nor SSL.
- `SMTP_PASSWORD` stays in `.env` on the server only. It is never sent to the browser.
- Use `SMTP_FROM_EMAIL` from a domain whose SPF/DKIM records allow that mail server,
  or messages may land in spam.

**Test it:** sign in as Admin → Account security → Change email → enter an address you can
read → the confirmation email should arrive within a minute. Press **Cancel** if you don't
want to change the address. Simply not opening the link changes nothing.

---

## 3. Emergency recovery (server only)

Use this only when the Admin cannot receive email: lost mailbox, SMTP not set up yet,
or the Admin account was deactivated. It is **not** the normal way to reset a password.

```bash
cd /opt/hrms/app/backend
sudo -u hrms venv/bin/python -m scripts.reset_admin_password
# or: ... -m scripts.reset_admin_password --email admin@yourcompany.com
# deactivated Admin: add --activate
```

The script:
- asks for the Admin's email and checks it is an Admin account
- asks for the new password twice, hidden
- asks you to type `YES`

Then it:
- sets the password
- signs out every session of that account
- cancels its pending reset/email links

It never prints the password and changes nothing else.

On Windows (development), from `backend` with the venv active:
`python -m scripts.reset_admin_password`.

---

## 4. Security measures (for the record)

- **Links:**
  - A one-time link token is 256 random bits from Python's `secrets` module.
  - Only its SHA-256 hash is stored, in the `account_tokens` table.
  - Each link works once, by an atomic database update, so two clicks at the same moment
    can't both succeed.
  - Links expire after 15 minutes.
  - Links expired for over a day are deleted automatically.
- **Tokens in links:** the token is after `#` in the link (`/reset-password#token=...`), so
  browsers never send it to any server. It isn't in Nginx logs and isn't in the Referer header.
  The page removes it from the address bar at once. The pages load no outside scripts or fonts.
- **Sign-outs:** every password or email change raises the account's `token_version`, so all
  earlier sign-ins stop working immediately, even ones issued in the same second.
- **Rate limits:** stored in MySQL (table `rate_limit_hits`), so they hold across all API
  workers and restarts. Only hashes of email/IP are stored.

  | What | Limit |
  |---|---|
  | Failed sign-ins | 5 per email per network address, and 30 per network address, per 15 minutes. After that even the right password must wait. |
  | Wrong current password (change password / email) | 5 per 15 minutes |
  | Forgot password requests | 5 per network address per 15 minutes; at most 3 emails per address per hour |
  | Invalid or expired links | 10 per network address per 15 minutes |
  | Email change requests | 5 per hour |

  Behind Nginx the real client address is used because uvicorn runs with
  `--proxy-headers --forwarded-allow-ips 127.0.0.1` (already in `deploy/systemd/hrms-api.service`).
- **No account enumeration:** sign-in and forgot-password answer the same way for unknown
  emails.
- **Passwords:** stored only as bcrypt hashes. No password is ever sent by email.
- **Logs:** they record events with the user ID (for example `password reset completed user_id=1`)
  and never contain passwords, tokens or links.
- **Email sending** runs in a worker thread after the response, so it doesn't slow the API.
  A mail server failure is logged; the user sees a safe message.
- **HTTPS is required in production.** Reset links and tokens must never travel over plain
  HTTP. Enable the HSTS line in `deploy/nginx/hrms.conf` after HTTPS works.

---

## 5. Database changes

Migration `b7e2d4f1a9c3_add_account_security` is **additive only**:

| Change | Purpose |
|---|---|
| `users.token_version` | New column, 0 for everyone, so current sign-ins keep working |
| `account_tokens` | New table: reset and email-change links, hashed |
| `rate_limit_hits` | New table: counted attempts |

Nothing existing is changed or deleted. Apply it with the normal update steps
(DEPLOYMENT.md → "Updating to a new version"):

```bash
sudo /usr/local/bin/hrms-backup
sudo -u hrms venv/bin/alembic upgrade head
sudo systemctl restart hrms-api
```

---

## 6. Troubleshooting email

| What you see | Likely cause / fix |
|---|---|
| "Password recovery by email is not available on this server yet" | `SMTP_ENABLED` is not `true`, or the API wasn't restarted after editing `.env` |
| API won't start after enabling SMTP | Read `sudo journalctl -u hrms-api -n 30`. The message names the missing setting (e.g. `SMTP_HOST`, https `FRONTEND_URL`). |
| "We couldn't send the confirmation email" | Wrong host/port/encryption pair, wrong password, or the provider blocks SMTP. Check the log line `email not sent (...)`, which names the error type (e.g. `SMTPAuthenticationError`). |
| `SMTPAuthenticationError` with Gmail | Use an App password, not the account password |
| Timeout | The server's firewall or hosting provider blocks outgoing port 587/465. Try the other port, or ask the provider. |
| Email arrives in spam | Send from your own domain and set its SPF/DKIM records for the mail server |
| Forgot password says "sent" but nothing arrives | The address isn't an **active Admin** sign-in email (the answer is the same on purpose), the 3-per-hour limit was reached, or check spam |
| Link says "invalid, expired or already used" | Links last 15 minutes and work once; a newer request cancels older links. Request a new one. |
| "Too many attempts" | Wait for the time shown (at most 15-60 minutes) |
