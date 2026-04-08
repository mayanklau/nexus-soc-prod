"""
OCSF Normalizer — consumes raw.logs, emits OCSF-shaped events on
normalized.events. Handles a pragmatic subset of common fields.
"""
import os, json, asyncio
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

KAFKA = os.getenv("KAFKA_BOOTSTRAP","kafka:9092")
IN  = os.getenv("INPUT_TOPIC","raw.logs")
OUT = os.getenv("OUTPUT_TOPIC","normalized.events")

def to_ocsf(raw: dict) -> dict:
    return {
        "category_uid": 3,
        "class_uid": 3002,
        "time": raw.get("ts"),
        "src_ip": raw.get("src_ip") or raw.get("source_ip"),
        "host": raw.get("host") or raw.get("hostname"),
        "message": raw.get("message") or raw.get("raw") or "",
        "raw": raw,
    }

async def main():
    consumer = AIOKafkaConsumer(IN, bootstrap_servers=KAFKA, group_id="normalizer",
                                auto_offset_reset="latest")
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA)
    for _ in range(30):
        try:
            await consumer.start(); await producer.start(); break
        except Exception: await asyncio.sleep(2)
    print("normalizer: running")
    try:
        async for msg in consumer:
            try:
                raw = json.loads(msg.value.decode("utf-8"))
            except Exception:
                raw = {"raw": msg.value.decode("utf-8","ignore")}
            await producer.send_and_wait(OUT, json.dumps(to_ocsf(raw)).encode())
    finally:
        await consumer.stop(); await producer.stop()

if __name__ == "__main__":
    asyncio.run(main())
