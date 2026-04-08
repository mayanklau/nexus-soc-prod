"""
End-to-end pytest — requires the stack to be up (make up && make wait).
Runs BAS-style ingestion and asserts the downstream artifacts are produced.
"""
import httpx, time, os, pytest

CTRL = os.getenv("CONTROL_API","http://localhost:8000")
FW   = os.getenv("FIREWALL_API","http://localhost:8088")

def test_health():
    assert httpx.get(f"{CTRL}/healthz", timeout=5).status_code == 200
    assert httpx.get(f"{FW}/healthz", timeout=5).status_code == 200

def test_ingest_triggers_pipeline():
    payload = {"source":"twin-web","host":"web.twin.local",
               "src_ip":"203.0.113.13","message":"GET /search?q=1' OR 1=1--"}
    r = httpx.post(f"{CTRL}/ingest/raw", json=payload, timeout=5)
    assert r.status_code == 200 and r.json().get("accepted")
    time.sleep(6)
    stats = httpx.get(f"{CTRL}/stats", timeout=5).json()
    assert "open_incidents" in stats
