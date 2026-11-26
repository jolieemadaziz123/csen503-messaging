import os
from fastapi import FastAPI, WebSocket
from fastapi.responses import FileResponse, PlainTextResponse
import json
from server import storage

app = FastAPI()
storage.init_db()
clients = {}   # name -> websocket, only for people who are online right now

# --- Laila's formats plug in here later; for now JSON only ---
def decode(text, fmt):
    return json.loads(text)

def encode(msg, fmt):
    return json.dumps(msg)
# --------------------------------------------------------------

@app.get("/")
def index():
    # Serve Jolie's page if it exists, otherwise just show the server is alive
    if os.path.exists("client/index.html"):
        return FileResponse("client/index.html")
    return PlainTextResponse("Server is running")

async def send_to(name, msg, fmt="json"):
    """Send msg to one online person. If sending fails, treat her as gone."""
    ws = clients.get(name)
    if ws:
        try:
            await ws.send_text(encode(msg, fmt))
        except Exception:
            clients.pop(name, None)

async def broadcast_users():
    """Send the list of online names to everyone (for the contact list)."""
    for name in list(clients):
        await send_to(name, {"type": "USERS", "users": list(clients)})

@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket, name: str, format: str = "json"):
    await ws.accept()
    clients[name] = ws
    await broadcast_users()
    try:
        while True:
            msg = decode(await ws.receive_text(), format)

            if msg["type"] == "MSG":
                msg["seq"] = storage.save_message(msg["id"], msg["from"], msg["to"], msg["text"])
                await send_to(msg["to"], msg, format)      # only the right person

            elif msg["type"] == "SYNC":
                for old in storage.messages_after(name, msg["last_seq"]):
                    await send_to(name, old, format)       # catch-up

            # ACK needs no server action for now
    except Exception as e:
        print(f"{name} disconnected: {e}")   # phone left or sent junk: don't crash
    finally:
        if clients.get(name) is ws:          # only remove HER connection
            clients.pop(name, None)
        await broadcast_users()