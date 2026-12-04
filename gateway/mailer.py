import smtplib
from email.message import EmailMessage

import config
from arcade import setting

SMTP_HOST = setting("SMTP_HOST", "127.0.0.1")
SMTP_PORT = int(setting("SMTP_PORT", "1025"))
MAIL_FROM = setting("MAIL_FROM", "AI Arcade <no-reply@arcade.localhost>")


def send(to, subject, body):
    message = EmailMessage()
    message["From"] = MAIL_FROM
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
        server.send_message(message)


def send_reset_link(to, token):
    link = f"{config.SITE_URL}/reset-password#token={token}"
    body = (f"Someone asked to reset the password of your AI Arcade account.\n\n"
            f"Open this link within {config.RESET_MINUTES} minutes to choose a new password:\n{link}\n\n"
            f"If it was not you, ignore this email. Your password has not changed.")
    send(to, "Reset your AI Arcade password", body)
