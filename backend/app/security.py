import base64, hashlib, hmac, json, secrets, time
from fastapi import HTTPException, Request
from .config import get_settings

COOKIE = "swa_admin"
SESSION_SECONDS = 8 * 60 * 60

def _key():
    key = get_settings().session_secret
    if len(key) < 32:
        raise HTTPException(503, "Admin authentication is not configured.")
    return key.encode()

def login(username: str, password: str):
    from .config import get_settings
    settings = get_settings()
    expected_hash = settings.admin_password_hash
    valid = bool(expected_hash)
    try:
        import bcrypt
        valid = valid and hmac.compare_digest(username, settings.admin_username) and bcrypt.checkpw(password.encode(), expected_hash.encode())
    except (ValueError, TypeError):
        valid = False
    if not valid:
        raise HTTPException(401, "Invalid credentials.")
    payload = base64.urlsafe_b64encode(json.dumps({"u": username, "e": int(time.time()) + SESSION_SECONDS, "n": secrets.token_hex(8)}).encode()).decode().rstrip("=")
    signature = hmac.new(_key(), payload.encode(), hashlib.sha256).hexdigest()
    return payload + "." + signature

def require_admin(request: Request):
    token = request.cookies.get(COOKIE, "")
    try:
        payload, signature = token.split(".", 1)
        expected = hmac.new(_key(), payload.encode(), hashlib.sha256).hexdigest()
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if not hmac.compare_digest(signature, expected) or data["e"] < time.time() or data["u"] != get_settings().admin_username:
            raise ValueError()
    except Exception as exc:
        raise HTTPException(401, "Administrator login required.") from exc
