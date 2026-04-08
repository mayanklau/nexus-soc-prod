"""
Digital Twin Attacker — runs a sequence of benign simulated attacks against
the twin targets so the agent fleet has something to detect, triage, and
respond to. All traffic stays inside the `twin` docker network.
"""
import os, time, httpx

TARGET = os.getenv("TARGET_WEB", "http://web.twin.local")

SCENARIOS = [
    ("sqli",    "/search?q=1' OR 1=1--"),
    ("xss",     "/search?q=<script>alert(1)</script>"),
    ("travers", "/file?name=../../etc/passwd"),
    ("scan",    "/admin"),
    ("scan",    "/.git/config"),
]

def run():
    with httpx.Client(timeout=5.0) as c:
        for label, path in SCENARIOS:
            try:
                r = c.get(TARGET + path)
                print(f"[attacker] {label:8} {path:40} -> {r.status_code}")
            except Exception as e:
                print(f"[attacker] {label:8} {path:40} -> err {e}")
            time.sleep(0.5)
        for i in range(5):
            try:
                c.post(TARGET + "/login", json={"user":"root","password":f"pwn{i}"})
                print(f"[attacker] brute    /login attempt {i}")
            except Exception: pass
            time.sleep(0.3)
    print("[attacker] done")

if __name__ == "__main__":
    run()
