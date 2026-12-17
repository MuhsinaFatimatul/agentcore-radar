from __future__ import annotations
import logging
import os
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

log = logging.getLogger(__name__)


def send_email(html: str, plain: str, subject: str) -> bool:
    user = os.environ.get("GMAIL_USER", "")
    password = os.environ.get("GMAIL_APP_PASSWORD", "")
    to_addrs = os.environ.get("EMAIL_TO", "")

    if not all([user, password, to_addrs]):
        log.warning("[email] Missing GMAIL_USER, GMAIL_APP_PASSWORD, or EMAIL_TO")
        return False

    recipients = [a.strip() for a in to_addrs.split(",") if a.strip()]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"AgentCore Radar <{user}>"
    msg["To"] = ", ".join(recipients)

    msg.attach(MIMEText(plain, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            server.login(user, password)
            server.sendmail(user, recipients, msg.as_string())
        log.info("[email] Sent to %s", ", ".join(recipients))
        return True
    except Exception as e:
        log.error("[email] Failed to send: %s", e)
        return False


def send_failure_email(run_url: str) -> bool:
    subject = "AgentCore Radar: Run Failed"
    html = f"""<html><body style="font-family:sans-serif;padding:20px;">
    <h2 style="color:#dc3545;">AgentCore Radar run failed</h2>
    <p>The scheduled radar collection run encountered an error.</p>
    <p><a href="{run_url}" style="color:#0066cc;">View the Actions run log</a></p>
    </body></html>"""
    plain = f"AgentCore Radar run failed.\nView log: {run_url}"
    return send_email(html, plain, subject)
