"""Remediation Agent — FSM-driven execution of remediation actions."""
import httpx, os
from _common.base_agent import BaseAgent

FIREWALL_API = os.getenv("FIREWALL_API", "http://twin-firewall:8088")

class RemediationAgent(BaseAgent):
    name = "remediation"
    input_topic = "remediation.requested"
    output_topic = "remediation.executed"

    async def handle(self, req):
        state = "awaiting_hitl" if req.get("requires_hitl") else "approved"
        result = {"incident_id": req["incident_id"], "action": req["action"], "state": state}
        if state == "approved" and req["action"] == "block_ip" and req.get("target"):
            try:
                async with httpx.AsyncClient(timeout=5.0) as c:
                    r = await c.post(f"{FIREWALL_API}/block", json={"ip": req["target"]})
                    result["firewall_response"] = r.json()
                    result["state"] = "executed"
            except Exception as e:
                result["state"] = "failed"
                result["error"] = str(e)
        return result

if __name__ == "__main__":
    RemediationAgent().serve()
