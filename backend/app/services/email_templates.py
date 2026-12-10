"""The four account emails, as (subject, plain text, HTML).

HTML uses tables and inline styles because many email apps ignore <style>.
Every value is HTML-escaped. No images or outside resources are loaded, so
opening the email reveals nothing to third parties.
"""

from datetime import datetime, timezone
from html import escape
from zoneinfo import ZoneInfo

from app.core.config import settings

BRAND = "#B83A43"
INK = "#1D2433"
MUTED = "#667085"
LINE = "#E7EAF0"
SOFT = "#F7F8FB"

NOT_YOU = ("If you did not do this, someone may know your password. Reset it at once "
           "from the sign-in page and tell your IT administrator.")


def _local_time(moment: datetime | None = None) -> str:
    moment = (moment or datetime.now(timezone.utc)).astimezone(ZoneInfo(settings.attendance_timezone))
    return moment.strftime("%d %b %Y, %H:%M ") + (moment.tzname() or "")


def _layout(heading: str, paragraphs: list[str], button: tuple[str, str] | None, footnote: str) -> str:
    company = escape(settings.company_name)
    body = "".join(
        f'<p style="margin:0 0 16px;font-size:15px;line-height:24px;color:{INK}">{p}</p>' for p in paragraphs
    )
    action = ""
    if button:
        label, url = button
        action = (
            f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin:8px 0 24px"><tr>'
            f'<td style="border-radius:6px;background:{BRAND}">'
            f'<a href="{escape(url)}" style="display:inline-block;padding:12px 22px;font-size:15px;font-weight:600;'
            f'color:#FFFFFF;text-decoration:none;border-radius:6px">{escape(label)}</a></td></tr></table>'
            f'<p style="margin:0 0 16px;font-size:13px;line-height:20px;color:{MUTED}">If the button does not work, '
            f'copy this address into your browser:<br><span style="word-break:break-all;color:{INK}">{escape(url)}</span></p>'
        )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>{escape(heading)}</title></head>
<body style="margin:0;padding:0;background:{SOFT};font-family:Segoe UI,Roboto,Helvetica,Arial,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{SOFT};padding:24px 12px">
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"
 style="max-width:560px;background:#FFFFFF;border:1px solid {LINE};border-radius:10px">
<tr><td style="height:4px;background:{BRAND};border-radius:10px 10px 0 0;font-size:0;line-height:0">&nbsp;</td></tr>
<tr><td style="padding:28px 28px 8px">
<p style="margin:0 0 20px;font-size:14px;font-weight:700;letter-spacing:.3px;color:{BRAND}">{company} · HRMS</p>
<h1 style="margin:0 0 16px;font-size:20px;line-height:28px;color:{INK}">{escape(heading)}</h1>
{body}{action}
</td></tr>
<tr><td style="padding:16px 28px 24px;border-top:1px solid {LINE}">
<p style="margin:0;font-size:12px;line-height:18px;color:{MUTED}">{footnote}</p>
</td></tr></table>
<p style="margin:16px 0 0;font-size:12px;color:{MUTED}">This is an automatic security message from {company} HRMS. Please do not reply.</p>
</td></tr></table></body></html>"""


def _text(lines: list[str]) -> str:
    return "\n\n".join(lines + [f"This is an automatic security message from {settings.company_name} HRMS."]) + "\n"


def password_reset(link: str, minutes: int) -> tuple[str, str, str]:
    subject = f"Reset your {settings.company_name} HRMS password"
    intro = "We received a request to reset the password for your HRMS Admin account."
    expiry = f"This link works once and expires in {minutes} minutes."
    ignore = ("If you did not ask for this, you can ignore this email: your password stays the same. "
              "Never share this link with anyone.")
    html = _layout("Reset your password", [escape(intro), escape(expiry)], ("Reset password", link), escape(ignore))
    return subject, _text([intro, f"Reset your password: {link}", expiry, ignore]), html


def password_changed(when: datetime | None = None) -> tuple[str, str, str]:
    subject = f"Your {settings.company_name} HRMS password was changed"
    line = f"The password for your HRMS account was changed on {_local_time(when)}."
    signed_out = "All devices were signed out. Sign in again with the new password."
    html = _layout("Your password was changed", [escape(line), escape(signed_out)], None, escape(NOT_YOU))
    return subject, _text([line, signed_out, NOT_YOU]), html


def verify_new_email(link: str, new_email: str, minutes: int) -> tuple[str, str, str]:
    subject = f"Confirm your new {settings.company_name} HRMS sign-in email"
    intro = f"Confirm that {new_email} should become the sign-in email for your HRMS Admin account."
    expiry = (f"This link works once and expires in {minutes} minutes. Your sign-in email does not "
              "change until you confirm.")
    ignore = "If you did not ask for this, ignore this email and nothing will change."
    html = _layout("Confirm your new email", [escape(intro), escape(expiry)], ("Confirm new email", link),
                   escape(ignore))
    return subject, _text([intro, f"Confirm: {link}", expiry, ignore]), html


def email_changed(new_email: str, when: datetime | None = None) -> tuple[str, str, str]:
    subject = f"Your {settings.company_name} HRMS sign-in email was changed"
    line = f"On {_local_time(when)} the sign-in email of your HRMS account was changed to {new_email}."
    after = "This address can no longer be used to sign in. All devices were signed out."
    warning = ("If you did not make this change, contact your IT administrator at once. "
               "They can restore access with the emergency recovery steps.")
    html = _layout("Your sign-in email was changed", [escape(line), escape(after)], None, escape(warning))
    return subject, _text([line, after, warning]), html
