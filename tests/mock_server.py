"""
mock_server.py  -  A small stand-in server so I can test MY parts alone
Author: Youanna

It is NOT our real server (that is Hala's server/main.py). It only does
enough to test groups, stats and the measurements:
  * phones connect with  /ws?name=...&format=json|custom
  * MSG  -> forwarded to the right person, or to every group member
  * ACK  -> forwarded back to whoever sent the original message
  * GROUP -> group created with groups.py, members are told
  * USERS -> sent to everyone when someone joins or leaves
  * /stats page from stats.py
No database for messages and no catch-up - that's Hala's job.

Run (from the project folder):
    uvicorn tests.mock_server:app --host 0.0.0.0 --port 3000
"""

import json
import os
import sys

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

# let "import groups, stats" find the files in server/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
import groups  # noqa: E402
import stats  # noqa: E402

app = FastAPI()
app.include_router(stats.router)
groups.init(os.environ.get("CHAT_DB", "chat.db"))

phones: dict[str, tuple[WebSocket, str]] = {}  # name -> (socket, format)
ack_to: dict[str, str] = {}  # message id -> who sent it (to return the ACK)


# --- the two formats from PROTOCOL.md (simplified copy of Laila's work) ---
def decode(raw: str, fmt: str) -> dict:
    if fmt == "json":
        return json.loads(raw)
    p = raw.split("|", 5)  # text is last, so a '|' inside the text is safe
    t = p[0]
    if t == "MSG":
        return {"type": t, "id": p[1], "from": p[2], "to": p[3], "seq": int(p[4]), "text": p[5]}
    if t == "ACK":
        return {"type": t, "id": p[1], "from": p[2]}
    if t == "GROUP":
        return {"type": t, "from": p[1], "name": p[2], "members": p[3].split(";") if p[3] else []}
    if t == "SYNC":
        return {"type": t, "from": p[1], "last_seq": int(p[2])}
    raise ValueError("unknown type " + t)


def encode(m: dict, fmt: str) -> str:
    if fmt == "json":
        return json.dumps(m)
    t = m["type"]
    if t == "MSG":
        return f"MSG|{m['id']}|{m['from']}|{m['to']}|{m['seq']}|{m['text']}"
    if t == "ACK":
        return f"ACK|{m['id']}|{m['from']}"
    if t == "USERS":
        return "USERS|" + ";".join(m["users"])
    if t == "GROUP":
        return f"GROUP|{m['from']}|{m['name']}|{';'.join(m['members'])}"
    raise ValueError(t)


async def send(name: str, m: dict) -> None:
    if name in phones:
        ws, fmt = phones[name]
        try:
            await ws.send_text(encode(m, fmt))
        except Exception:
            pass  # that phone just left; its own handler cleans up


async def broadcast_users() -> None:
    users = sorted(phones)
    for n in users:
        await send(n, {"type": "USERS", "users": users})


seq_counter = 0


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket, name: str, format: str = "json"):
    global seq_counter
    await ws.accept()
    phones[name] = (ws, format)
    stats.on_connect(name)
    await broadcast_users()
    # remind her phone of her groups
    for g in groups.groups_of(name):
        await send(name, {"type": "GROUP", "from": name, "name": g, "members": groups.get_members(g)})
    try:
        while True:
            raw = await ws.receive_text()
            m = decode(raw, format)
            if m["type"] == "MSG":
                stats.on_message(raw)
                seq_counter += 1
                m["seq"] = seq_counter
                ack_to[m["id"]] = m["from"]
                for r in groups.recipients(m["from"], m["to"]):
                    await send(r, m)
            elif m["type"] == "ACK":
                sender = ack_to.get(m["id"])
                if sender:
                    await send(sender, m)
            elif m["type"] == "GROUP":
                members = groups.create_group(m["from"], m["name"], m["members"])
                for r in members:
                    await send(r, {"type": "GROUP", "from": m["from"], "name": m["name"], "members": members})
    except WebSocketDisconnect:
        pass
    finally:
        # closed socket -> remove only this phone, others keep chatting
        if phones.get(name, (None,))[0] is ws:
            del phones[name]
        stats.on_disconnect(name)
        await broadcast_users()
