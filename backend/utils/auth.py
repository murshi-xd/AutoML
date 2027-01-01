from flask import jsonify, request, session

# Everything else needs a logged-in user
PUBLIC_ENDPOINTS = {
    "health",
    "auth.login_google",
    "auth.google_callback",
    "auth.logout",
    "auth.get_user",
}


def current_user_id():
    """ID of the logged-in user, always taken from the session and never from the request."""
    return session.get("user", {}).get("_id")


def require_login():
    if request.method == "OPTIONS" or request.endpoint in PUBLIC_ENDPOINTS:
        return None
    if not current_user_id():
        return jsonify({"error": "Not logged in"}), 401
    return None
