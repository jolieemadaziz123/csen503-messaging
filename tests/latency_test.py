"""
latency_test.py  -  Measurement #1: latency
Author: Youanna

What it does
------------
Two fake phones, "LatA" and "LatB", connect to the server.
LatA sends N messages to LatB, ONE AT A TIME:

    LatA  --MSG-->  laptop  --MSG-->  LatB          one-way latency
    LatA  <--ACK--  laptop  <--ACK--  LatB          round trip (send -> "got it")

Both fake phones live in this one script, so they share the same clock
and the one-way time is exact (no clock sync problem between devices).

If the server does not pass ACKs back to the sender, the round-trip
column just shows "n/a" and the one-way result is still valid.

Run
---
    python tests/latency_test.py                       # server on this laptop
    python tests/latency_test.py --host 192.168.1.5    # from ANOTHER laptop on the
                                                       # same Wi-Fi = real network latency
    python tests/latency_test.py --format custom --count 200

Needs:  pip install websockets
Results are printed and saved to tests/results/.
"""

import argparse
import asyncio
import json
import os
import statistics
import time
import uuid

import websockets


def make_msg(fmt: str, msg_id: str, sender: str, to: str, text: str) -> str:
    """Build a MSG in Format 1 (JSON) or Format 2 (bars) - see PROTOCOL.md."""
    if fmt == "json":
        return json.dumps({"type": "MSG", "id": msg_id, "from": sender, "to": to, "seq": 0, "text": text})
    return f"MSG|{msg_id}|{sender}|{to}|0|{text}"


def make_ack(fmt: str, msg_id: str, sender: str) -> str:
    if fmt == "json":
        return json.dumps({"type": "ACK", "id": msg_id, "from": sender})
    return f"ACK|{msg_id}|{sender}"


def read_type_and_id(fmt: str, raw: str) -> tuple[str, str | None]:
    """Return (type, id) of an incoming message; id is None for USERS etc."""
    if fmt == "json":
        m = json.loads(raw)
        return m.get("type"), m.get("id")
    parts = raw.split("|", 5)
    return parts[0], parts[1] if parts[0] in ("MSG", "ACK") and len(parts) > 1 else None


def summary(values_ms: list[float]) -> dict:
    if not values_ms:
        return {"count": 0}
    s = sorted(values_ms)
    return {
        "count": len(s),
        "average_ms": round(statistics.mean(s), 2),
        "median_ms": round(statistics.median(s), 2),
        "min_ms": round(s[0], 2),
        "max_ms": round(s[-1], 2),
        "p95_ms": round(s[int(0.95 * (len(s) - 1))], 2),
    }


async def run(host: str, port: int, fmt: str, count: int, ack_timeout: float) -> dict:
    url = f"ws://{host}:{port}/ws?format={fmt}&name="
    a_name, b_name = "LatA", "LatB"

    async with websockets.connect(url + a_name) as a, websockets.connect(url + b_name) as b:
        await asyncio.sleep(0.5)  # let USERS messages settle

        one_way, round_trip = [], []
        lost = 0
        acks_work = True

        for i in range(count):
            msg_id = uuid.uuid4().hex[:8]
            text = f"latency test message number {i}"

            t_send = time.perf_counter()
            await a.send(make_msg(fmt, msg_id, a_name, b_name, text))

            # --- wait until LatB receives THIS message (skip USERS etc.) ---
            try:
                while True:
                    raw = await asyncio.wait_for(b.recv(), timeout=5)
                    typ, rid = read_type_and_id(fmt, raw)
                    if typ == "MSG" and rid == msg_id:
                        break
            except asyncio.TimeoutError:
                lost += 1
                continue
            t_received = time.perf_counter()
            one_way.append((t_received - t_send) * 1000)

            # --- LatB says "got it"; wait for the ACK to reach LatA ---
            await b.send(make_ack(fmt, msg_id, b_name))
            if acks_work:
                try:
                    while True:
                        raw = await asyncio.wait_for(a.recv(), timeout=ack_timeout)
                        typ, rid = read_type_and_id(fmt, raw)
                        if typ == "ACK" and rid == msg_id:
                            break
                    round_trip.append((time.perf_counter() - t_send) * 1000)
                except asyncio.TimeoutError:
                    acks_work = False  # server doesn't return ACKs; stop waiting for them

    return {
        "server": f"{host}:{port}",
        "format": fmt,
        "messages_sent": count,
        "messages_lost": lost,
        "one_way": summary(one_way),
        "round_trip": summary(round_trip) if round_trip else "n/a (server does not forward ACKs)",
    }


def main() -> None:
    p = argparse.ArgumentParser(description="Measure message latency")
    p.add_argument("--host", default="127.0.0.1", help="laptop IP, e.g. 192.168.1.5")
    p.add_argument("--port", type=int, default=3000)
    p.add_argument("--format", choices=["json", "custom"], default="json")
    p.add_argument("--count", type=int, default=100)
    p.add_argument("--ack-timeout", type=float, default=2.0)
    args = p.parse_args()

    result = asyncio.run(run(args.host, args.port, args.format, args.count, args.ack_timeout))
    print(json.dumps(result, indent=2))

    out_dir = os.path.join(os.path.dirname(__file__), "results")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"latency_{args.format}_{time.strftime('%Y%m%d_%H%M%S')}.json")
    with open(path, "w") as f:
        json.dump(result, f, indent=2)
    print("saved to", path)


if __name__ == "__main__":
    main()
