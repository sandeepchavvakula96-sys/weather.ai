import requests
from flask import current_app, session

def _headers(access_token=None, prefer=None):
    key = current_app.config["SUPABASE_ANON_KEY"]
    headers = {
        "apikey": key,
        "Content-Type": "application/json",
    }
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    else:
        headers["Authorization"] = f"Bearer {key}"
    if prefer:
        headers["Prefer"] = prefer
    return headers

def auth_request(path, payload=None, method="POST", access_token=None):
    base = current_app.config["SUPABASE_URL"]
    if not base or not current_app.config["SUPABASE_ANON_KEY"]:
        raise RuntimeError("Supabase settings are missing. Check your .env file.")
    response = requests.request(
        method,
        f"{base}/auth/v1/{path}",
        json=payload,
        headers=_headers(access_token),
        timeout=20,
    )
    if not response.ok:
        try:
            message = response.json().get("msg") or response.json().get("message") or response.text
        except ValueError:
            message = response.text
        raise ValueError(message)
    return response.json() if response.content else {}

def db_request(table, method="GET", params=None, payload=None, prefer=None):
    base = current_app.config["SUPABASE_URL"]
    token = session.get("access_token")
    if not base or not current_app.config["SUPABASE_ANON_KEY"]:
        raise RuntimeError("Supabase settings are missing. Check your .env file.")
    response = requests.request(
        method,
        f"{base}/rest/v1/{table}",
        params=params,
        json=payload,
        headers=_headers(token, prefer),
        timeout=20,
    )
    if not response.ok:
        try:
            message = response.json().get("message") or response.json().get("details") or response.text
        except ValueError:
            message = response.text
        raise ValueError(message)
    if response.status_code == 204 or not response.content:
        return []
    return response.json()
