# csen503-messaging
# CSEN 503 – Real-Time Messaging System
A WhatsApp-style chat: one laptop is the server, each team member's phone opens the chat page in the browser over the same Wi-Fi/hotspot.

**Team:** Hala (server + database) · Laila (message formats + delivery) · Jolie (chat screen) · Youanna (groups, encryption, statistics, measurements)

## How to run
1. `python -m pip install -r requirements.txt`
2. `python -m uvicorn server.main:app --host 0.0.0.0 --port 3000 --ws-ping-interval 5 --ws-ping-timeout 5`
3. Find the laptop IP: `ipconfig` → IPv4 Address
4. Phones (same Wi-Fi): open `http://LAPTOP-IP:3000`, type a name, press Join
5. Live statistics: `http://LAPTOP-IP:3000/stats`

## Folders
- `server/` – server, database, groups, statistics
- `client/` – the chat page the phones open
- `protocol/` – the two message formats and delivery rules
- `tests/` – tests and measurements





## Message formats and reliable delivery (Laila)

- All messages are Python dictionaries with the same field names (see PROTOCOL.md).
- Format 1 (JSON): written with Python's built-in json module. Easy to read, but longer, because every field name is repeated in each message.
- Format 2 (our own): the values are written in a fixed order, separated by bars, for example MSG|a1b2|Jolie|Laila|0|hi. The text is always last, so the reader cuts only the first 5 bars and a bar inside the text is safe. Lists use semicolons.
- - No message loss: every message is saved on the laptop before it is forwarded, and a phone that was offline sends SYNC with its last seq to get what it missed. TCP resends lost packets on a live connection. (resend.py is written and tested but not connected.)
- No duplication: every message has a unique id. The receiver keeps a set of ids it has already seen and ignores repeats. It still sends an ACK for a repeat, because the sender only resent it when our first ACK was lost.

### Measurement: Format 1 vs Format 2 (1,000 messages, 5 runs averaged)
- Size: Format 2 averages 104.9 bytes per message and Format 1 averages 192.9 bytes, so Format 2 is 46% smaller.
- Encoding 1,000 messages: 0.34 ms (Format 2) and 2.17 ms (Format 1).
- Decoding 1,000 messages: 0.64 ms (Format 2) and 2.35 ms (Format 1).
- "One Arabic message: JSON takes 260 bytes and bars take 88, because Python's JSON writes every Arabic letter as a 6-byte escape."
- Conclusion: Format 2 is smaller and faster. Format 1 is easier to read and debug and needs no custom code.
- Limit: on a local Wi-Fi the time differences are tiny, so the size difference is the more meaningful result.
- Full table: protocol/docs/results.md


## Server core and database (Hala)

Files: `server/main.py`, `server/storage.py`

### How to run the server
From the project folder, on the laptop:
```
pip install -r requirements.txt
python -m uvicorn server.main:app --host 0.0.0.0 --port 3000 --ws-ping-interval 5 --ws-ping-timeout 5
```
- Find the laptop's address with `ipconfig` (IPv4 Address), then every phone opens `http://LAPTOP-IP:3000`
- Live statistics: `http://LAPTOP-IP:3000/stats`
- Each chat message is printed in the server window as `[MSG #seq] from -> to: text`

### How it works
- The server is a Python FastAPI app run by Uvicorn on the laptop (port 3000). Each phone connects through a WebSocket at `ws://LAPTOP-IP:3000/ws?name=NAME&format=json` (or `format=custom`). A WebSocket stays open in both directions, so the server can push messages without the phone asking.
- The server also serves the phone page: `/` gives Jolie's `client/index.html`, `/client/...` gives her CSS and JS files, and `/protocol.js` gives Laila's formats.
- Online users: the server keeps a dictionary `clients` (name -> connection and format). A private message is looked up by the "to" name and sent only to that person.
- Many at once: every connected phone gets its own running handler, and the server uses async/await, so waiting for one phone never blocks the others.
- Message formats: the server uses Laila's `encode` and `decode`. Each phone chooses its format when it connects, the server remembers it, decodes each incoming message in the sender's format and encodes each outgoing message in the receiver's format. So a JSON phone and a custom phone can chat with each other.
- Saving: every MSG is saved in an SQLite database file (`chat.db`) before it is forwarded. The database gives each message a seq number (1, 2, 3...) automatically. Saving first means a message is never lost if the receiver is offline.
- No duplication: the id column is UNIQUE and messages are saved with INSERT OR IGNORE, so a resent message with the same id is not stored twice and keeps its original seq.
- Catch-up: when a phone sends SYNC with last_seq, the server sends, in order, every saved message with a higher seq that was sent by her, to her, or to one of her groups. It also re-sends her groups first, so a group made while she was offline appears in her list.
- USERS: whenever a phone connects or disconnects, the server sends the list of online names to everyone, for the contact list.
- Groups: the server calls Youanna's `groups.py`. On GROUP it saves the group and tells every member. On MSG it asks `groups.recipients()` who should get it: one person for a private message, or every member except the sender for `#group`.
- Statistics: the server calls Youanna's `stats.py` on every connect, disconnect and message, and adds her `/stats` page (online now, messages and bytes per second, totals).
- Server log: each MSG is printed with its seq, sender, receiver and text exactly as the laptop received it. With encryption on, the text is unreadable (`ENC:...`), which shows the server never sees the real message.

### Errors and disconnects
- A broken message (wrong format, missing field, bad group name) is skipped and logged as `[SKIPPED]`. The phone stays connected and can keep chatting.
- If a phone leaves, an error is caught and a finally block removes only that phone and broadcasts the new USERS list. Other phones keep chatting.
- A phone that disappears without closing (airplane mode) is detected with WebSocket pings every 5 seconds (`--ws-ping-interval 5 --ws-ping-timeout 5`), so it is removed after about 10 seconds instead of about 40 with Uvicorn's defaults.
- A quick reconnect is safe: a check makes sure the old connection's cleanup does not remove the new one.

### Decisions
- SQLite: one file, needs no installation, and the data survives a server restart.
- Save first, then forward: delivery can fail, but the message is already stored for catch-up.
- The server only reads `from` and `to`, never the meaning of `text`, so groups and catch-up still work when the text is encrypted.

### Known limits
- Names are not checked for being unique: if two phones join with the same name, the newer one replaces the older one.
- There are no passwords: anyone on the same network who knows the address can join.

### How I tested it
- Two clients (one json, one custom): both connect and see each other, and a private message reaches only the receiver, in the receiver's format.
- A phone that reconnects with SYNC receives the messages it missed, in order and only once.
- Groups: a member who was offline gets the group and all missed group messages; a non-member gets nothing.
- Closing a tab lowers the online count right away; a silent phone is removed after about 10 seconds.
- Five broken messages in a row are skipped, the phone stays connected, and the next normal message is delivered.


 ## Chat screen (jolie)

files: everything in the `client/` folder

this is the page every phone opens - basically everything you see and tap.
you log in with your name, see who's online, open a chat with someone
(or a group), and messages show up straight away, no refresh.
it runs in the phone's browser, so it's html, css and javascript.
for the two message formats i use laila's `protocol.js`.

### the screens
- there are 3 screens: login, contacts and chat
- login shows first. press join -> contacts. tap a name -> chat
- only one screen shows at a time, the others are just hidden

### what each file does
- **index.html** - the 3 screens and the buttons
- **style.css** - how it looks. my messages on the right (blue),
  theirs on the left (white). green dot = online, grey = offline
- **state.js** - everything the phone needs to remember
  (my name, the chats, who's online...). all my other files use it
- **storage.js** - saves the chats on the phone so a refresh doesn't lose them
- **contacts.js** - switches between screens and draws the people list
  (with the unread number next to each name)
- **connection.js** - connects to the laptop with a websocket,
  sends the messages, and if the wifi drops it tries again every 2 seconds
- **chat.js** - opens a chat, draws the bubbles, and the send button
- **receive.js** - decides what to do with anything that arrives
- **settings.js** - the json / bars switch, making a group, and the encrypt
  switch: when you tick it, it asks for the shared password on the phone
  and gives it to youanna's crypto.js

### how the phone reaches the laptop (the layers)
- **network:** all phones join the same hotspot and open `http://LAPTOP-IP:3000`.
  nothing is changed on the phone. the page connects to `location.host`
  (the address i typed), so the laptop's ip is never written in my code
- **transport:** one websocket per phone. it runs over tcp and stays open
  both ways, so the laptop can push messages to me without me asking
- if the line drops, the phone reconnects by itself every 2 seconds
- switching json / bars closes the line and opens a new one.
  `onclose = null` first, so i don't end up with 2 connections

### every message goes in the right chat
- `to` starts with `#` -> it goes in that group's chat
- someone else sent it -> it goes in the chat with them
- i sent it (coming back during catch-up) -> the chat with who i sent it to
- so each person and each group has their own separate chat log

### making sure nothing gets lost or shows twice
- every message i get, i send back an ACK ("got it") - even if it's a copy,
  because a copy means my last ACK didn't reach the server
- every message has its own id, so if the same one comes again it's ignored.
  my own ids are remembered when i send, so my messages never show twice either
- if i send something while i'm offline, it waits in an outbox
  and goes as soon as i'm back
- when i reconnect, the phone tells the server the last message number it saw
  (SYNC), and the server sends me everything i missed

### sending exactly what you typed
- the message box is a `textarea`, so a message can have several lines.
  enter sends, shift + enter makes a new line
- the text is sent exactly as typed. i only use `trim()` to check the box
  isn't empty, i don't cut the spaces off the real message
- bubbles use `white-space: pre-wrap`, so new lines show as new lines
- the text is shown as plain text (`createTextNode`), so if someone types
  html code it just shows as text and never runs

### encryption password
- everyone agrees on one password in person and types it on their phone
- it's never written in the code and never sent to the laptop,
  so the laptop can't read our messages

### known limits
- names must be unique
- the chats are saved per browser, so a new phone gets old messages through SYNC
- messages still in the outbox are lost if the tab is closed before reconnecting

### how i tested it
1. ran the server on my laptop
2. opened `localhost:3000` in chrome and joined as jolie
3. opened a private window (ctrl + shift + n) and joined as laila
4. sent messages both ways - each person gets their own chat
5. closed laila's window, sent her 2 messages, opened it again -
   both messages came by themselves
6. sent a message with 2 lines, quotes, `{ } | \`, `\n` typed as text and
   arabic - it came exactly the same on the other side
7. ticked encrypt on both with the same password - the server terminal
   showed `ENC:...`, but both chats showed the normal text