from _common.base_agent import BaseAgent
class ComplianceAgent(BaseAgent):
    name = "compliance"; input_topic = "compliance.events"; output_topic = "compliance.events"
    async def handle(self, e):
        return {"framework": "DPDPA", "check": e.get("check","generic"), "status": "pass"}
if __name__ == "__main__": ComplianceAgent().serve()
