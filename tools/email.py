import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "")
EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD", "")


def send_email(recipient: str, subject: str, body: str) -> bool:
    if not EMAIL_ADDRESS or not EMAIL_APP_PASSWORD:
        raise ValueError(
            "Email not configured. "
            "Set EMAIL_ADDRESS and EMAIL_APP_PASSWORD in your .env file."
        )

    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = recipient
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_ADDRESS, EMAIL_APP_PASSWORD)
            server.sendmail(EMAIL_ADDRESS, recipient, msg.as_string())
        return True
    except smtplib.SMTPAuthenticationError:
        raise ValueError(
            "Gmail login failed. "
            "Make sure you are using an App Password, not your real Gmail password."
        )
    except Exception as e:
        raise RuntimeError(f"Failed to send email: {e}")