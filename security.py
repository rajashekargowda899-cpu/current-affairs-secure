"""Shared password (HTTP Basic auth) and in-memory limits. Use one server process."""
import hmac, os, time
from urllib.parse import urlsplit
from flask import Response, request

hits = {}

def over(key, limit, seconds):
    now = time.time()
    hits[key] = [t for t in hits.get(key, []) if now - t < seconds]
    return len(hits[key]) >= limit

def check():
    password = os.getenv("APP_PASSWORD")
    if not password:
        if os.getenv("LLM_KEY") and request.remote_addr != "127.0.0.1":
            return "Set APP_PASSWORD before using an LLM key on a server.", 503
    else:
        fail = "fail:" + str(request.remote_addr)
        if over(fail, 10, 600):
            return "Too many wrong passwords. Try again in 10 minutes.", 429
        auth = request.authorization
        if not auth or not hmac.compare_digest((auth.password or "").encode(), password.encode()):
            if auth:
                hits[fail].append(time.time())
            return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="CurrentAffairs"'})
    if request.method == "POST":
        origin = request.headers.get("Origin")
        if origin and urlsplit(origin).netloc != request.host:
            return "Cross-site request blocked.", 403
        # Limits are shared by everyone, which caps the total LLM bill.
        if over("minute", 10, 60) or over("day", 200, 86400):
            return {"error": "Request limit reached. Try again later."}, 429
        hits["minute"].append(time.time())
        hits["day"].append(time.time())
