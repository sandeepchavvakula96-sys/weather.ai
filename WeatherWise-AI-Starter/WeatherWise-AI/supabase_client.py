
import os
import requests
import streamlit as st


# =========================================
# SUPABASE CONFIGURATION
# =========================================

def get_setting(name):
    """Read configuration from Streamlit Secrets or environment."""

    value = os.environ.get(name)

    if value:
        return value

    try:
        return st.secrets.get(name)
    except Exception:
        return None


def get_supabase_config():
    url = get_setting("SUPABASE_URL")
    key = get_setting("SUPABASE_ANON_KEY")

    if not url or not key:
        raise RuntimeError(
            "Supabase credentials are missing. "
            "Configure SUPABASE_URL and SUPABASE_ANON_KEY "
            "in Streamlit Cloud Secrets."
        )

    return url.rstrip("/"), key


# =========================================
# REQUEST HEADERS
# =========================================

def _headers(access_token=None, prefer=None):
    _, key = get_supabase_config()

    headers = {
        "apikey": key,
        "Content-Type": "application/json",
    }

    # Use the authenticated user's token when available.
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"

    if prefer:
        headers["Prefer"] = prefer

    return headers


# =========================================
# AUTHENTICATION REQUEST
# =========================================

def auth_request(
    path,
    payload=None,
    method="POST",
    access_token=None,
):
    base, _ = get_supabase_config()

    response = requests.request(
        method=method,
        url=f"{base}/auth/v1/{path}",
        json=payload,
        headers=_headers(access_token),
        timeout=20,
    )

    if not response.ok:
        try:
            data = response.json()
            message = (
                data.get("msg")
                or data.get("message")
                or data.get("error_description")
                or data.get("error")
                or str(data)
            )
        except ValueError:
            message = response.text

        raise ValueError(f"Supabase authentication error: {message}")

    return response.json() if response.content else {}


# =========================================
# DATABASE REQUEST
# =========================================

def db_request(
    table,
    method="GET",
    params=None,
    payload=None,
    prefer=None,
):
    base, _ = get_supabase_config()

    # Streamlit session replaces Flask session.
    token = st.session_state.get("access_token")

    if not token:
        raise RuntimeError(
            "You must log in before accessing your saved data."
        )

    response = requests.request(
        method=method,
        url=f"{base}/rest/v1/{table}",
        params=params,
        json=payload,
        headers=_headers(token, prefer),
        timeout=20,
    )

    if not response.ok:
        try:
            data = response.json()
            message = (
                data.get("message")
                or data.get("details")
                or data.get("hint")
                or str(data)
            )
        except ValueError:
            message = response.text

        raise ValueError(f"Supabase database error: {message}")

    if response.status_code == 204 or not response.content:
        return []

    return response.json()
