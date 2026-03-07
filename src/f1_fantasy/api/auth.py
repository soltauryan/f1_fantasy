"""Two-step F1 Fantasy authentication.

Flow:
  1. POST credentials to F1 account API → get subscription token
  2. POST subscription token to Fantasy API /sessions → get session cookie
"""

from __future__ import annotations

import json
from base64 import b64decode

import httpx

from f1_fantasy.config import AUTH_URL, CURRENT_SEASON, FANTASY_BASE_URL

SESSION_COOKIE_NAME = "_playon_whitelabel_session_f1_backend_production"


def _decode_jwt_payload(token: str) -> dict:
    """Decode the payload section of a JWT (no verification)."""
    payload_b64 = token.split(".")[1]
    # Pad base64 if needed
    padding = 4 - len(payload_b64) % 4
    if padding != 4:
        payload_b64 += "=" * padding
    return json.loads(b64decode(payload_b64))


class F1Session:
    """Authenticated F1 Fantasy session."""

    def __init__(self) -> None:
        self.subscription_token: str | None = None
        self.session_cookie: str | None = None
        self._client = httpx.Client(timeout=30)

    def login(self, email: str, password: str) -> None:
        """Authenticate with F1 and obtain a Fantasy session cookie."""
        # Step 1: Password auth
        self.subscription_token = self._login_with_password(email, password)

        # Step 2: Create PlayOn session
        self.session_cookie = self._get_playon_session()

    def _login_with_password(self, email: str, password: str) -> str:
        """POST credentials to F1 account API, return subscription token."""
        resp = self._client.post(
            AUTH_URL,
            json={"Login": email, "Password": password},
            headers={
                "Content-Type": "application/json",
                "apikey": "fCUCjWrKPu9ylJwRAv8BpGLEgiAuThx7",
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data["data"]["subscriptionToken"]

    def _get_playon_session(self) -> str:
        """POST subscription token to Fantasy API /sessions, return cookie."""
        url = f"{FANTASY_BASE_URL}/{CURRENT_SEASON}/sessions"
        resp = self._client.post(
            url,
            json={"login_session": self.subscription_token},
            headers={"Content-Type": "application/json"},
        )
        resp.raise_for_status()

        # Extract session cookie
        for cookie in resp.cookies.jar:
            if cookie.name == SESSION_COOKIE_NAME:
                return cookie.value

        # Fallback: check set-cookie header
        set_cookie = resp.headers.get("set-cookie", "")
        if SESSION_COOKIE_NAME in set_cookie:
            for part in set_cookie.split(";"):
                if SESSION_COOKIE_NAME in part:
                    return part.split("=", 1)[1].strip()

        raise RuntimeError("Session cookie not found in response")

    @property
    def cookies(self) -> dict[str, str]:
        """Cookie dict for authenticated requests."""
        if not self.session_cookie:
            raise RuntimeError("Not authenticated. Call login() first.")
        return {SESSION_COOKIE_NAME: self.session_cookie}

    def close(self) -> None:
        self._client.close()
