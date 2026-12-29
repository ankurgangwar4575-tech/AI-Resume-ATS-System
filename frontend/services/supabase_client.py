import os
import logging
from pathlib import Path
import tomllib
from typing import Any, Dict
import streamlit as st
from supabase import Client, create_client

logger = logging.getLogger("ats_resume_scorer")


try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
except ImportError:
    pass


def _secret(key: str, section: str = "supabase") -> str:
    """Read environment, Streamlit secrets, then the frontend secrets file."""
    val = os.getenv(key, "").strip()
    if val:
        return val
    try:
        val = str(st.secrets.get(section, {}).get(key, "")).strip()
        if not val:
            val = str(st.secrets.get(key, "")).strip()
        if val:
            return val
    except (KeyError, FileNotFoundError, AttributeError):
        pass
    secrets_path = Path(__file__).resolve().parents[1] / ".streamlit" / "secrets.toml"
    try:
        with secrets_path.open("rb") as secrets_file:
            secrets = tomllib.load(secrets_file)
        return str(secrets.get(section, {}).get(key, "") or secrets.get(key, "")).strip()
    except (OSError, tomllib.TOMLDecodeError) as exc:
        logger.error("Could not read Streamlit secrets file %s: %s", secrets_path, exc)
        return ""


def _supabase_config() -> tuple[str, str]:
    return _secret("SUPABASE_URL"), _secret("SUPABASE_ANON_KEY")


def _oauth_redirect_url() -> str:
    return (
        os.getenv("AUTH_REDIRECT_URL", "").strip()
        or _secret("AUTH_REDIRECT_URL")
        or _secret("redirect_uri", "google_oauth")
        or "http://localhost:8501"
    )


def _missing_config() -> str | None:
    url, anon_key = _supabase_config()
    missing = [name for name, value in (("SUPABASE_URL", url), ("SUPABASE_ANON_KEY", anon_key)) if not value]
    if missing:
        path = Path(__file__).resolve().parents[1] / ".streamlit" / "secrets.toml"
        return f"Supabase config missing {', '.join(missing)}. Checked environment and {path}."
    return None

@st.cache_resource
def _cached_client(url: str, anon_key: str) -> Client:
    """Keep auth storage alive across Streamlit reruns for PKCE callbacks."""
    return create_client(url, anon_key)


def get_client() -> Client | None:
    """Get the cached client for the current Supabase configuration."""
    url, anon_key = _supabase_config()
    if not url or not anon_key:
        return None
    return _cached_client(url, anon_key)


def _session_dict(session, user) -> Dict[str, Any]:
    return {
        "access_token": session.access_token,
        "refresh_token": session.refresh_token,
        "user_id": user.id,
        "email": user.email,
    }


def sign_in_with_password(email: str, password: str) -> Dict[str, Any]:
    err = _missing_config()
    if err:
        return {"error": err}
    try:
        resp = get_client().auth.sign_in_with_password(
            {"email": email, "password": password}
        )
        if not resp.session or not resp.user:
            return {"error": "Invalid credentials"}
        return _session_dict(resp.session, resp.user)
    except Exception as exc:
        logger.warning(f"sign_in_with_password failed: {exc}")
        return {"error": _humanize(exc)}


def sign_up_with_password(email: str, password: str) -> Dict[str, Any]:
    err = _missing_config()
    if err:
        return {"error": err}
    try:
        resp = get_client().auth.sign_up({"email": email, "password": password})
        if resp.session and resp.user:
            return _session_dict(resp.session, resp.user)
        if resp.user:
            return {"pending_confirmation": True, "email": email}
        return {"error": "Sign-Up failed"}
    except Exception as exc:
        logger.warning(f"sign_up failed: {exc}")
        return {"error": _humanize(exc)}


def google_oauth_url() -> Dict[str, Any]:
    err = _missing_config()
    if err:
        return {"error": err}
    try:
        resp = get_client().auth.sign_in_with_oauth(
            {
                "provider": "google",
                "options": {"redirect_to": _oauth_redirect_url()},
            }
        )
        return {"url": resp.url}
    except Exception as exc:
        logger.warning(f"oauth url generation failed: {exc}")
        return {"error": _humanize(exc)}


def exchange_code_for_session(auth_code: str) -> Dict[str, Any]:
    """Called once after the OAuth provider redirects back with `?code=...`."""
    err = _missing_config()
    if err:
        return {"error": err}
    client = get_client()
    try:
        resp = client.auth.exchange_code_for_session(
            {
                "auth_code": auth_code,
                "redirect_to": _oauth_redirect_url(),
            }
        )
        if not resp.session or not resp.user:
            return {"error": "OAuth exchange returned no session"}
        return _session_dict(resp.session, resp.user)
    except Exception as exc:
        logger.warning(f"exchange_code_for_session failed: {exc}")
        return {"error": _humanize(exc)}


def sign_out() -> None:
    if _missing_config():
        return
    try:
        get_client().auth.sign_out()
    except Exception as exc:
        logger.warning(f"sign_out failed: {exc}")


def _humanize(exc: Exception) -> str:
    msg = str(exc)
    if "invalid_grant" in msg.lower() or "invalid login" in msg.lower():
        return "Wrong email or password"
    if (
        "user already registered" in msg.lower()
        or "already been registered" in msg.lower()
    ):
        return "An account with this email already exists — try signing in"
    if "password should be at least" in msg.lower():
        return "Password too short (Supabase default is 6 characters)"
    return msg
