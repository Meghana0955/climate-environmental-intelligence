"""Verify a Google ID token issued to this app's OAuth client."""

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from app.core.config import get_settings


class GoogleAuthError(Exception):
    pass


def verify_google_credential(credential: str) -> dict:
    """
    Validate signature, audience and expiry of a Google ID token.
    Returns {"sub", "email", "name"} or raises GoogleAuthError.
    """
    client_id = get_settings().google_client_id
    if not client_id:
        raise GoogleAuthError("Google sign-in is not configured.")
    try:
        claims = id_token.verify_oauth2_token(credential, google_requests.Request(), client_id)
    except ValueError as exc:
        raise GoogleAuthError("Invalid Google credential.") from exc

    if not claims.get("email_verified"):
        raise GoogleAuthError("Google account email is not verified.")
    return {
        "sub": claims["sub"],
        "email": claims["email"].lower(),
        "name": claims.get("name") or claims["email"].split("@")[0],
    }
