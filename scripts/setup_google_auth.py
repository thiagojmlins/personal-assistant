"""
One-time script to complete Google OAuth2 flow and save token.json.

Usage:
    uv run scripts/setup_google_auth.py

You must have credentials/google_credentials.json downloaded from
Google Cloud Console (OAuth 2.0 client ID, Desktop app type).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google_auth_oauthlib.flow import InstalledAppFlow
from app.config import settings

SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/gmail.readonly",
]


def main() -> None:
    creds_file = settings.GOOGLE_CREDENTIALS_FILE
    token_file = settings.GOOGLE_TOKEN_FILE

    if not os.path.exists(creds_file):
        print(f"ERROR: Credentials file not found: {creds_file}")
        print("Download it from Google Cloud Console:")
        print("  APIs & Services → Credentials → OAuth 2.0 Client IDs → Download JSON")
        sys.exit(1)

    flow = InstalledAppFlow.from_client_secrets_file(creds_file, SCOPES)
    creds = flow.run_local_server(port=0)

    os.makedirs(os.path.dirname(token_file), exist_ok=True)
    with open(token_file, "w") as f:
        f.write(creds.to_json())

    print(f"Token saved to {token_file}")
    print("You can now start the API — it will refresh the token automatically.")


if __name__ == "__main__":
    main()
