
import os
import requests
import streamlit as st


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
            "Supabase credentials are missing. Add "
            "SUPABASE_URL and SUPABASE_ANON_KEY "
            "to Streamlit Cloud Secrets."
        )

    return url.rstrip("/"), key


def _headers(access_token=None, prefer=None):
    _, key = get_supabase_config()

    headers = {
        "apikey": key,
        "Content-Type": "application/json",
    }

    headers["Authorization"] = (
        f"Bearer {access_token}" if access_token else f"Bearer {key}"
    )

    if prefer:
        headers["Prefer"] = prefer

    return headers


def _request_error(response):
    try:
        data = response.json()
        message = (
            data.get("msg")
            or data.get("message")
            or data.get("error_description")
            or data.get("error")
            or data.get("details")
            or str(data)
        )
    except (ValueError, AttributeError):
        message = response.text or "Unknown Supabase error"

    return ValueError(f"Supabase error: {message}")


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
        raise _request_error(response)

    if response.content:
        return response.json()

    return {}


def refresh_session(refresh_token):
    """Get a new access token using the refresh token."""
    return auth_request(
        "token?grant_type=refresh_token",
        {"refresh_token": refresh_token},
    )


def get_current_user(access_token):
    """Validate the access token and retrieve the Supabase user."""
    base, _ = get_supabase_config()

    response = requests.get(
        f"{base}/auth/v1/user",
        headers=_headers(access_token),
        timeout=20,
    )

    if not response.ok:
        raise _request_error(response)

    return response.json()


def db_request(
    table,
    method="GET",
    params=None,
    payload=None,
    prefer=None,
    access_token=None,
):
    base, _ = get_supabase_config()

    token = (
        access_token
        or st.session_state.get("access_token")
    )

    if not token:
        raise RuntimeError("Please log in to access saved data.")

    response = requests.request(
        method=method,
        url=f"{base}/rest/v1/{table}",
        params=params,
        json=payload,
        headers=_headers(token, prefer),
        timeout=20,
    )

    if not response.ok:
        raise _request_error(response)

    if response.status_code == 204 or not response.content:
        return []

    return response.json()
