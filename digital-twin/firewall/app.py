"""
Digital Twin Firewall — a tiny simulated firewall with:
  * REST API (/block, /unblock, /rules) that the Remediation Agent calls
  * Kafka producer that streams synthetic firewall logs to raw.logs

This lets you run full blue-team loops: attack -> detect -> block -> verify.
"""
import os, json, time, asyncio, logging
from fastapi import FastAPI
from pydantic import BaseModel
from aiokafka import AIOKafkaProducer
from contextlib import asynccontextmanager

KAFKA = os.getenv("KAFKA_BOOTSTRAP", "kafka:9092")
TOPIC = os.getenv("FIREWALL_LOG_TOPIC", "raw.logs")
BLOCKLIST: set[str] = set()
producer: AIOKafkaProducer | None = None
log = logging.getLogger("fw"); logging.basicConfig(level=logging.INFO)

@asynccontextmanager
async def lifespan(app):
    global producer
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA)
    for _ in range(30):
        try: await producer.start(); break
        except Exception: await asyncio.sleep(2)
    task = asyncio.create_task(heartbeat())
    yield
    task.cancel()
    if producer: await producer.stop()

app = FastAPI(title="twin-firewall", lifespan=lifespan)

class BlockReq(BaseModel):
    ip: str

async def heartbeat():
    while True:
        await asyncio.sleep(10)
        try:
            await producer.send_and_wait(TOPIC, json.dumps({
                "source": "twin-firewall", "message": "heartbeat", "blocked": list(BLOCKLIST),
            }).encode())
        except Exception: pass

@app.post("/block")
async def block(r: BlockReq):
    BLOCKLIST.add(r.ip)
    await producer.send_and_wait(TOPIC, json.dumps({
        "source": "twin-firewall", "message": f"blocked {r.ip}", "src_ip": r.ip, "action": "block",
    }).encode())
    log.info(f"blocked {r.ip}")
    return {"blocked": list(BLOCKLIST)}

@app.post("/unblock")
async def unblock(r: BlockReq):
    BLOCKLIST.discard(r.ip)
    return {"blocked": list(BLOCKLIST)}

@app.get("/rules")
async def rules(): return {"blocked": list(BLOCKLIST)}

@app.get("/healthz")
async def healthz(): return {"ok": True}
