
import os
import json
import base64
import tempfile

from pathlib import Path
from cryptography.fernet import Fernet

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from credentials import GOOGLE_CLIENT_SECRETS_FILE, GOOGLE_REDIRECT_URI, GMAIL_TOKEN_FILE, TOKEN_ENCRYPTION_KEY


SCOPES = [
    "https://www.googleapis.com/auth/gmail.send"
]

CLIENT_SECRETS_FILE = GOOGLE_CLIENT_SECRETS_FILE
REDIRECT_URI = GOOGLE_REDIRECT_URI
TOKEN_FILE = Path(GMAIL_TOKEN_FILE)


def get_fernet():
    key = TOKEN_ENCRYPTION_KEY.encode()
    return Fernet(key)


def create_oauth_flow(state=None, code_verifier=None):
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        state=state,
        code_verifier=code_verifier
    )

    flow.redirect_uri = REDIRECT_URI
    return flow


def load_credentials():
    if not TOKEN_FILE.exists():
        return None

    encrypted_data = TOKEN_FILE.read_bytes()
    decrypted_data = get_fernet().decrypt(encrypted_data)

    return Credentials.from_authorized_user_info(
        json.loads(decrypted_data),
        SCOPES
    )


def save_credentials(credentials):
    TOKEN_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    encrypted_data = get_fernet().encrypt(
        credentials.to_json().encode()
    )

    # Write atomically to avoid incomplete token files
    fd, temp_path = tempfile.mkstemp(
        dir=TOKEN_FILE.parent
    )

    try:
        os.fchmod(fd, 0o600)

        with os.fdopen(fd, "wb") as file:
            file.write(encrypted_data)

        os.replace(temp_path, TOKEN_FILE)

    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def get_gmail_service():
    credentials = load_credentials()

    if not credentials:
        raise RuntimeError(
            "Gmail is not authorized. "
            "Visit /admin/gmail/authorize first."
        )

    # Refresh the access token when necessary
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        save_credentials(credentials)

    if not credentials.valid:
        raise RuntimeError(
            "Gmail authorization is invalid. "
            "Please authorize again."
        )

    return build(
        "gmail",
        "v1",
        credentials=credentials,
        cache_discovery=False
    )


def send_gmail_message(msg):
    service = get_gmail_service()

    raw_message = base64.urlsafe_b64encode(
        msg.as_bytes()
    ).decode()

    result = service.users().messages().send(
        userId="me",
        body={"raw": raw_message}
    ).execute()

    return result["id"]
