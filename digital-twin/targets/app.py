"""
Digital Twin Target — intentionally vulnerable web + endpoint service.
Emits structured logs to stdout (ingester tails + forwards) and exposes
vulnerable endpoints that the attacker container will probe.
NEVER expose this outside the `twin` docker network.
"""
import os, json, time, logging
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse

PROFILE = os.getenv("TARGET_PROFILE", "web-app")
app = FastAPI(title=f"twin-{PROFILE}")
log = logging.getLogger("twin")
logging.basicConfig(level=logging.INFO, format='%(message)s')

def emit(event, **kv):
    log.info(json.dumps({"ts": time.time(), "profile": PROFILE, "event": event, **kv}))

@app.get("/", response_class=HTMLResponse)
async def home(): return f"<h1>TWIN [{PROFILE}]</h1><p>lab target — do not deploy</p>"

@app.get("/search")
async def search(q: str, request: Request):
    ip = request.client.host
    emit("http.search", src_ip=ip, q=q)
    # deliberately reflects input (XSS sink) and logs raw SQL-ish query
    return HTMLResponse(f"<p>Results for: {q}</p>")

@app.get("/file")
async def file(name: str, request: Request):
    emit("http.file_access", src_ip=request.client.host, name=name)
    return {"requested": name}

@app.post("/login")
async def login(request: Request):
    body = await request.json()
    user = body.get("user", "")
    emit("auth.login_attempt", src_ip=request.client.host, user=user, result="failed")
    return JSONResponse({"ok": False}, status_code=401)

@app.get("/ssh-log")
async def ssh_log(): return {"log": "Failed password for root from 203.0.113.13 port 55122 ssh2"}
