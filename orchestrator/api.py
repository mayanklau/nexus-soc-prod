"""NEXUS-SOC Control API — thin facade over Kafka + Postgres for the UI/BAS."""
import os, json, asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from aiokafka import AIOKafkaProducer
import psycopg
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, Counter
from fastapi.responses import Response

KAFKA = os.getenv("KAFKA_BOOTSTRAP", "kafka:9092")
PG_DSN = os.getenv("POSTGRES_DSN")

API_REQ = Counter("nexus_control_api_requests_total", "control api requests", ["endpoint"])

producer: AIOKafkaProducer | None = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global producer
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA)
    for _ in range(30):
        try: await producer.start(); break
        except Exception: await asyncio.sleep(2)
    yield
    if producer: await producer.stop()

app = FastAPI(title="NEXUS-SOC Control API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class RawLog(BaseModel):
    source: str
    host: str | None = None
    src_ip: str | None = None
    message: str
    raw: str | None = None

@app.get("/healthz")
async def health(): return {"ok": True}

@app.get("/metrics")
async def metrics(): return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.post("/ingest/raw")
async def ingest_raw(log: RawLog):
    API_REQ.labels("/ingest/raw").inc()
    await producer.send_and_wait("raw.logs", json.dumps(log.model_dump()).encode())
    return {"accepted": True}

@app.get("/incidents")
async def list_incidents(limit: int = 50):
    API_REQ.labels("/incidents").inc()
    with psycopg.connect(PG_DSN) as conn, conn.cursor() as cur:
        cur.execute("SELECT id,title,severity,status,created_at FROM incidents ORDER BY created_at DESC LIMIT %s", (limit,))
        rows = cur.fetchall()
    return [{"id": str(r[0]), "title": r[1], "severity": r[2], "status": r[3], "created_at": r[4].isoformat()} for r in rows]

@app.post("/hitl/callback")
async def hitl_callback(payload: dict):
    API_REQ.labels("/hitl/callback").inc()
    await producer.send_and_wait("remediation.approved", json.dumps(payload).encode())
    return {"ok": True}

@app.get("/stats")
async def stats():
    try:
        with psycopg.connect(PG_DSN) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM incidents WHERE status='open'")
            open_count = cur.fetchone()[0]
    except Exception:
        open_count = 0
    return {"open_incidents": open_count}
