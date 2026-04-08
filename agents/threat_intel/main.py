"""Threat Intel Agent — enriches triaged alerts with IOC / TTP context."""
from _common.base_agent import BaseAgent

KNOWN_BAD = {"192.0.2.66", "203.0.113.13", "evil.example.com"}

class ThreatIntelAgent(BaseAgent):
    name = "threat_intel"
    input_topic = "detections.triaged"
    output_topic = "alerts.enriched"

    async def handle(self, det):
        src_ip = det.get("source_event", {}).get("src_ip", "")
        det["ti_enrichment"] = {
            "ioc_match": src_ip in KNOWN_BAD,
            "reputation": "malicious" if src_ip in KNOWN_BAD else "unknown",
            "actor_hints": ["APT-Test"] if src_ip in KNOWN_BAD else [],
        }
        if det["ti_enrichment"]["ioc_match"]:
            det["risk_score"] = min(100, det.get("risk_score", 0) + 15)
        return det

if __name__ == "__main__":
    ThreatIntelAgent().serve()
