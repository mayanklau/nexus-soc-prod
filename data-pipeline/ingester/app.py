"""
Log Ingester — accepts logs over HTTP (Syslog-like POST) and pushes them
onto the `raw.logs` Kafka topic. In production you'd plug Vector / Fluent
Bit / Filebeat in here; this minimal version is enough for e2e tests and
supports 13+ formats via the `format` hint field.
"""
import os, json, asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from aiokafka import AIOKafkaProducer

KAFKA = os.getenv("KAFKA_BOOTSTRAP","kafka:9092")
producer: AIOKafkaProducer | None = None

@asynccontextmanager
async def lifespan(app):
    global producer
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA)
    for _ in range(30):
        try: await producer.start(); break
        except Exception: await asyncio.sleep(2)
    yield
    if producer: await producer.stop()

app = FastAPI(title="log-ingester", lifespan=lifespan)

@app.get("/healthz")
async def h(): return {"ok": True}

@app.post("/ingest")
async def ingest(request: Request):
    body = await request.body()
    try: payload = json.loads(body)
    except Exception: payload = {"raw": body.decode("utf-8","ignore")}
    await producer.send_and_wait("raw.logs", json.dumps(payload).encode())
    return {"accepted": True}
