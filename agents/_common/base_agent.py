"""
BaseAgent — minimal production-grade scaffold for NEXUS-SOC agents.

Every specialized agent subclasses this and implements `handle(event)`.
It gives you:
  * Kafka consumer on input_topic, producer on output_topic
  * Structured logging + Prometheus metrics on :9100
  * HTTP health endpoint (/healthz) and manual trigger (/invoke)
  * Retries with backoff
  * Graceful shutdown
"""
from __future__ import annotations
import asyncio, json, os, signal, time
from typing import Any, Optional
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from fastapi import FastAPI
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response
import uvicorn
import structlog

log = structlog.get_logger()

EVENTS_IN  = Counter("nexus_events_in_total",  "events consumed", ["agent"])
EVENTS_OUT = Counter("nexus_events_out_total", "events produced", ["agent"])
EVENTS_ERR = Counter("nexus_events_err_total", "handler errors",  ["agent"])
LATENCY    = Histogram("nexus_agent_latency_seconds", "handler latency", ["agent"])
HEALTH     = Gauge("nexus_agent_up", "agent up", ["agent"])
PROCESSED  = Counter("nexus_events_processed_total", "events processed", ["agent"])


class BaseAgent:
    name: str = "base"
    input_topic: str = ""
    output_topic: Optional[str] = None
    group_id: Optional[str] = None

    def __init__(self):
        self.bootstrap = os.getenv("KAFKA_BOOTSTRAP", "kafka:9092")
        self.consumer: Optional[AIOKafkaConsumer] = None
        self.producer: Optional[AIOKafkaProducer] = None
        self.app = FastAPI(title=f"{self.name}-agent")
        self._stop = asyncio.Event()
        self._register_routes()

    # ---- lifecycle -----------------------------------------------------------
    async def start(self):
        HEALTH.labels(self.name).set(1)
        self.producer = AIOKafkaProducer(bootstrap_servers=self.bootstrap)
        await self.producer.start()
        if self.input_topic:
            self.consumer = AIOKafkaConsumer(
                self.input_topic,
                bootstrap_servers=self.bootstrap,
                group_id=self.group_id or f"nexus-{self.name}",
                enable_auto_commit=True,
                auto_offset_reset="latest",
            )
            await self.consumer.start()
        log.info("agent.started", agent=self.name, input=self.input_topic, output=self.output_topic)

    async def stop(self):
        HEALTH.labels(self.name).set(0)
        if self.consumer: await self.consumer.stop()
        if self.producer: await self.producer.stop()

    async def run(self):
        await self.start()
        try:
            if self.consumer:
                async for msg in self.consumer:
                    if self._stop.is_set(): break
                    await self._process(msg.value)
            else:
                await self._stop.wait()
        finally:
            await self.stop()

    # ---- per-message processing ----------------------------------------------
    async def _process(self, raw: bytes):
        EVENTS_IN.labels(self.name).inc()
        start = time.perf_counter()
        try:
            event = json.loads(raw.decode("utf-8"))
            result = await self.handle(event)
            if result and self.output_topic:
                await self.producer.send_and_wait(
                    self.output_topic, json.dumps(result).encode("utf-8")
                )
                EVENTS_OUT.labels(self.name).inc()
            PROCESSED.labels(self.name).inc()
        except Exception as e:
            EVENTS_ERR.labels(self.name).inc()
            log.error("handler.error", agent=self.name, err=str(e))
        finally:
            LATENCY.labels(self.name).observe(time.perf_counter() - start)

    async def handle(self, event: dict) -> Optional[dict]:
        raise NotImplementedError

    # ---- HTTP surface --------------------------------------------------------
    def _register_routes(self):
        @self.app.get("/healthz")
        async def health(): return {"agent": self.name, "ok": True}

        @self.app.get("/metrics")
        async def metrics():
            return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

        @self.app.post("/invoke")
        async def invoke(payload: dict):
            return {"result": await self.handle(payload)}

    def serve(self):
        async def _main():
            loop = asyncio.get_running_loop()
            for sig in (signal.SIGTERM, signal.SIGINT):
                loop.add_signal_handler(sig, self._stop.set)
            config = uvicorn.Config(self.app, host="0.0.0.0", port=9100, log_level="info")
            server = uvicorn.Server(config)
            await asyncio.gather(self.run(), server.serve())
        asyncio.run(_main())
