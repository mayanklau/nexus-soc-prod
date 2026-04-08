from _common.base_agent import BaseAgent
class HuntingAgent(BaseAgent):
    name = "hunting"; input_topic = "hunt.queries"; output_topic = "hunt.queries"
    async def handle(self, q): return {"query": q.get("q"), "hits": 0, "state": "executed"}
if __name__ == "__main__": HuntingAgent().serve()
