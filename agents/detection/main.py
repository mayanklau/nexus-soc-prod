"""Detection Agent — signature + heuristic detection over normalized events."""
import re
from _common.base_agent import BaseAgent

SUSPICIOUS_PATTERNS = [
    (re.compile(r"(?i)(union\s+select|or\s+1=1|--\s)"), "T1190", "SQLi attempt"),
    (re.compile(r"(?i)(<script|javascript:|onerror=)"), "T1059.007", "XSS attempt"),
    (re.compile(r"(?i)(/etc/passwd|\.\./)"),            "T1083", "Path traversal"),
    (re.compile(r"(?i)(powershell -enc|cmd\.exe /c)"),  "T1059.001", "Suspicious shell"),
    (re.compile(r"(?i)(failed password.*root)"),        "T1110", "SSH brute force"),
]

class DetectionAgent(BaseAgent):
    name = "detection"
    input_topic = "normalized.events"
    output_topic = "detections.raw"

    async def handle(self, event):
        blob = str(event.get("raw", "")) + " " + str(event.get("message", ""))
        for pat, technique, label in SUSPICIOUS_PATTERNS:
            if pat.search(blob):
                return {
                    "source_event": event,
                    "rule": label,
                    "mitre_technique": technique,
                    "severity": "high",
                    "confidence": 0.85,
                }
        return None

if __name__ == "__main__":
    DetectionAgent().serve()
