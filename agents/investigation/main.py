"""Investigation Agent — correlates enriched alerts into incidents."""
import uuid
from _common.base_agent import BaseAgent

class InvestigationAgent(BaseAgent):
    name = "investigation"
    input_topic = "alerts.enriched"
    output_topic = "incidents.open"

    async def handle(self, alert):
        return {
            "incident_id": str(uuid.uuid4()),
            "title": f"{alert.get('rule','Unknown')} on {alert.get('source_event',{}).get('host','n/a')}",
            "severity": alert.get("priority", "P3"),
            "risk_score": alert.get("risk_score", 0),
            "mitre": [alert.get("mitre_technique")],
            "alerts": [alert],
        }

if __name__ == "__main__":
    InvestigationAgent().serve()
