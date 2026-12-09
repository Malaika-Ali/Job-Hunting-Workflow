import os
import base64
import mimetypes

from pathlib import Path
from email.message import EmailMessage

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build


# Permission to send emails through Gmail
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

CLIENT_SECRET = PROJECT_ROOT / "client_secret.json"
TOKEN_FILE = PROJECT_ROOT / "token.json"


def get_gmail_service():

    creds = None

    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(
            str(TOKEN_FILE), SCOPES
        )

    if not creds or not creds.valid:

        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())

        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CLIENT_SECRET),
                SCOPES
            )

            creds = flow.run_local_server(port=0)

        TOKEN_FILE.write_text(creds.to_json())

    service = build(
        "gmail",
        "v1",
        credentials=creds
    )

    return service


def send_gmail_message(draft):

    message = EmailMessage()

    message["To"] = draft.recipient
    message["Subject"] = draft.subject

    message.set_content(draft.body)

    # Attach resume PDF
    file_path = Path(draft.attachment_path)

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Resume not found: {file_path}"
        )

    mime_type, _ = mimetypes.guess_type(str(file_path))

    if mime_type is None:
        mime_type = "application/octet-stream"

    main_type, sub_type = mime_type.split("/", 1)

    with open(file_path, "rb") as file:

        message.add_attachment(
            file.read(),
            maintype=main_type,
            subtype=sub_type,
            filename=file_path.name
        )

    # Encode the email for Gmail API
    encoded_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()

    service = get_gmail_service()

    result = service.users().messages().send(
        userId="me",
        body={
            "raw": encoded_message
        }
    ).execute()

    return result


def send_notification_email(recipient, subject, body):

    message = EmailMessage()
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)

    encoded = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()

    service = get_gmail_service()

    return service.users().messages().send(
        userId="me",
        body={"raw": encoded}
    ).execute()