"""Triage Agent — scores raw detections, filters noise, adds priority."""
from _common.base_agent import BaseAgent

BASE_SCORES = {"low": 20, "medium": 50, "high": 75, "critical": 95}

class TriageAgent(BaseAgent):
    name = "triage"
    input_topic = "detections.raw"
    output_topic = "detections.triaged"

    async def handle(self, det):
        score = BASE_SCORES.get(det.get("severity", "low"), 20)
        score = int(score * det.get("confidence", 0.5))
        det["risk_score"] = score
        det["priority"] = "P1" if score >= 80 else "P2" if score >= 50 else "P3"
        return det if score >= 30 else None

if __name__ == "__main__":
    TriageAgent().serve()
