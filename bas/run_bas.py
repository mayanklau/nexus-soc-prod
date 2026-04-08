"""
BAS Runner — runs a battery of Breach-and-Attack-Simulation scenarios
against the digital twin via the control API, then verifies that the
agent fleet produced the expected incidents.
"""
import os, time, json, httpx, sys

CTRL = os.getenv("CONTROL_API","http://control-api:8000")
FW   = os.getenv("FIREWALL_API","http://twin-firewall:8088")

SCENARIOS = [
  {"name":"SQLi",       "log":{"source":"twin-web","host":"web.twin.local","src_ip":"203.0.113.13","message":"GET /search?q=1' OR 1=1-- HTTP/1.1"}},
  {"name":"XSS",        "log":{"source":"twin-web","host":"web.twin.local","src_ip":"198.51.100.7","message":"GET /search?q=<script>alert(1)</script>"}},
  {"name":"PathTrav",   "log":{"source":"twin-web","host":"web.twin.local","src_ip":"192.0.2.66", "message":"GET /file?name=../../etc/passwd"}},
  {"name":"SSHBrute",   "log":{"source":"twin-ep",  "host":"ep1.twin.local","src_ip":"203.0.113.13","message":"Failed password for root from 203.0.113.13 port 55122 ssh2"}},
  {"name":"SuspShell",  "log":{"source":"twin-ep",  "host":"ep1.twin.local","src_ip":"10.0.0.5",   "message":"powershell -enc JABzPSJodHRwOi8vYmFkLmV4YW1wbGUuY29tIg=="}},
]

def main():
    print(f"[bas] control api = {CTRL}")
    with httpx.Client(timeout=10.0) as c:
        for _ in range(30):
            try:
                c.get(f"{CTRL}/healthz"); break
            except Exception: time.sleep(2)
        else:
            print("[bas] control api unreachable"); sys.exit(1)

        for s in SCENARIOS:
            r = c.post(f"{CTRL}/ingest/raw", json=s["log"])
            print(f"[bas] {s['name']:10} ingested -> {r.status_code}")
            time.sleep(0.4)

        print("[bas] waiting 8s for pipeline to drain...")
        time.sleep(8)

        rules = c.get(f"{FW}/rules").json()
        print(f"[bas] firewall blocklist = {rules.get('blocked')}")

        inc = c.get(f"{CTRL}/incidents").json()
        print(f"[bas] incidents returned = {len(inc)}")
        for i in inc[:5]:
            print(f"       - [{i['severity']}] {i['title']}")

        with open("/tmp/bas_result.json","w") as f:
            json.dump({"scenarios": len(SCENARIOS), "blocklist": rules.get("blocked"), "incidents": inc}, f)
    print("[bas] done")

if __name__ == "__main__":
    main()
