"""Incident Response Agent — drives containment playbooks for open incidents."""
from _common.base_agent import BaseAgent

class IRAgent(BaseAgent):
    name = "ir"
    input_topic = "incidents.open"
    output_topic = "remediation.requested"

    async def handle(self, incident):
        src_ip = (incident.get("alerts") or [{}])[0].get("source_event", {}).get("src_ip")
        return {
            "incident_id": incident["incident_id"],
            "action": "block_ip",
            "target": src_ip,
            "playbook": "ir.contain.block_source",
            "requires_hitl": incident.get("risk_score", 0) >= 80,
        }

if __name__ == "__main__":
    IRAgent().serve()
