import os
from fastapi import FastAPI, WebSocket
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from protocol import encode, decode      # Laila's formats: "json" or "custom"
from server import storage

# Project folder (one level above server/), so files are found from any start folder
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIENT_DIR = os.path.join(ROOT, "client")
PROTOCOL_JS = os.path.join(ROOT, "protocol", "protocol.js")

app = FastAPI()
storage.init_db()
clients = {}   # name -> (websocket, format), only people online right now

@app.get("/")
def index():
    # Serve Jolie's page if it exists, otherwise just show the server is alive
    page = os.path.join(CLIENT_DIR, "index.html")
    if os.path.exists(page):
        return FileResponse(page)
    return PlainTextResponse("Server is running")

@app.get("/protocol.js")
def protocol_js():
    # Laila's formats for the phone page (index.html loads <script src="/protocol.js">)
    return FileResponse(PROTOCOL_JS, media_type="text/javascript")

# Everything else the page loads: /client/style.css, /client/state.js, ...
if os.path.isdir(CLIENT_DIR):
    app.mount("/client", StaticFiles(directory=CLIENT_DIR), name="client")

async def send_to(name, msg):
    """Send msg to one online person, written in HER format."""
    entry = clients.get(name)
    if entry:
        ws, fmt = entry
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
    clients[name] = (ws, format)
    await broadcast_users()
    try:
        while True:
            msg = decode(await ws.receive_text(), format)   # decode in the SENDER's format

            if msg["type"] == "MSG":
                msg["seq"] = storage.save_message(msg["id"], msg["from"], msg["to"], msg["text"])
                if msg["to"].startswith("#"):       # group message: every member except the sender
                    for member in storage.group_members(msg["to"]):
                        if member != msg["from"]:
                            await send_to(member, msg)
                else:
                    await send_to(msg["to"], msg)   # encoded in the RECEIVER's format

            elif msg["type"] == "GROUP":
                members = list(dict.fromkeys(msg["members"] + [msg["from"]]))   # creator is in it too
                storage.save_group(msg["name"], members)
                msg["members"] = members
                for member in members:
                    if member != msg["from"]:
                        await send_to(member, msg)  # the group shows up in their contact list

            elif msg["type"] == "SYNC":
                for group in storage.groups_of(name):   # groups made while she was offline
                    await send_to(name, {"type": "GROUP", "from": name, "name": group,
                                         "members": storage.group_members(group)})
                for old in storage.messages_after(name, msg["last_seq"]):
                    await send_to(name, old)        # catch-up in her format (groups included)

            # ACK needs no server action for now
    except Exception as e:
        print(f"{name} disconnected: {e}")   # phone left or sent junk: don't crash
    finally:
        entry = clients.get(name)
        if entry and entry[0] is ws:         # only remove HER connection
            clients.pop(name, None)
        await broadcast_users()