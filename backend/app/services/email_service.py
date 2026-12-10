"""Sending email over SMTP (Python standard library only).

Works with Gmail, Hostinger, company mail servers and any standard SMTP server.
Settings come from SMTP_* in .env (see .env.example and ACCOUNT_SECURITY.md).

- Connections are encrypted and the server certificate is verified
  (STARTTLS with SMTP_USE_TLS, or implicit TLS with SMTP_USE_SSL).
- Sending is blocking, so it is only called from sync routes or background
  tasks, which FastAPI runs in a worker thread, never on the event loop.
- Logs never contain links, tokens or passwords.
- Tests replace _deliver(), so no real email is ever sent from tests.
"""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

from app.core.config import settings

log = logging.getLogger("app.email")


class EmailNotConfigured(RuntimeError):
    """SMTP_ENABLED is false."""


class EmailDeliveryError(RuntimeError):
    """The SMTP server could not be reached or refused the message."""


def is_enabled() -> bool:
    return settings.smtp_enabled


def build_message(to: str, subject: str, text: str, html: str) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr((settings.smtp_from_name, settings.smtp_from_email))
    message["To"] = to
    message["Date"] = formatdate(localtime=False)
    domain = settings.smtp_from_email.rpartition("@")[2] or None
    message["Message-ID"] = make_msgid(domain=domain)
    message.set_content(text)
    message.add_alternative(html, subtype="html")
    return message


def _deliver(message: EmailMessage) -> None:
    """Open an encrypted SMTP connection and send. Replaced in tests."""
    context = ssl.create_default_context()        # verifies the server certificate
    timeout = settings.smtp_timeout_seconds
    if settings.smtp_use_ssl:
        server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=timeout, context=context)
    else:
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=timeout)
    with server:
        if settings.smtp_use_tls and not settings.smtp_use_ssl:
            server.starttls(context=context)
        if settings.smtp_username:
            server.login(settings.smtp_username, settings.smtp_password.get_secret_value())
        server.send_message(message)


def send_email(to: str, subject: str, text: str, html: str, *, kind: str) -> None:
    """Send one email or raise EmailNotConfigured / EmailDeliveryError.
    `kind` (e.g. "password_reset") is only used in log lines."""
    if not is_enabled():
        raise EmailNotConfigured("SMTP is not enabled")
    try:
        _deliver(build_message(to, subject, text, html))
    except (smtplib.SMTPException, OSError, ValueError) as error:
        # The error class only: SMTP replies can echo addresses or credentials.
        log.error("email not sent (%s): %s", kind, type(error).__name__)
        raise EmailDeliveryError(kind) from None
    log.info("email sent (%s)", kind)


def send_quietly(to: str, subject: str, text: str, html: str, *, kind: str) -> None:
    """For background tasks and notices: failures are logged, never raised."""
    try:
        send_email(to, subject, text, html, kind=kind)
    except EmailNotConfigured:
        log.info("email skipped, SMTP disabled (%s)", kind)
    except EmailDeliveryError:
        pass   # already logged
