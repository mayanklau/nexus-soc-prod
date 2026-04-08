from _common.base_agent import BaseAgent
class ForensicsAgent(BaseAgent):
    name = "forensics"; input_topic = "forensics.jobs"; output_topic = "forensics.jobs"
    async def handle(self, job):
        return {"job_id": job.get("id"), "artifacts_collected": ["memdump", "process_tree"], "state": "done"}
if __name__ == "__main__": ForensicsAgent().serve()
