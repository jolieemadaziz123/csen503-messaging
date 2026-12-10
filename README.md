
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
Files: protocol/ (Python), protocol/protocol.js (the same formats for the phone), PROTOCOL.md (the full rules)

### The two protocols
- Both are application-layer protocols that run over the same WebSocket (which runs over TCP). A phone picks one when it connects: `ws://LAPTOP-IP:3000/ws?name=NAME&format=json` or `format=custom`. The server decodes each message in the sender's format and encodes it in the receiver's format, so a JSON phone and a bars phone can chat.
- A message is a dictionary with the same field names in both formats. There are 5 message types:
  - MSG: a chat message. Fields: id (unique code made by the sender), from, to, seq (number given by the server when it saves the message; the sender puts 0), text. If `to` starts with `#`, it is a group message.
  - ACK: "got it". Fields: id (of the message being confirmed), from.
  - SYNC: sent right after connecting. Fields: from, last_seq (the last message number the phone saw). The server answers with everything newer.
  - USERS: the server tells everyone who is online. Field: users.
  - GROUP: create a group. Fields: from, name (starts with `#`), members.
- Format 1 (JSON): `{"type":"MSG","id":"a1b2","from":"Jolie","to":"Laila","seq":0,"text":"hi"}`. Every field is written with its name. Python's json module and JavaScript's JSON do the encoding.
- Format 2 (our own, bars): `MSG|a1b2|Jolie|Laila|0|hi`. Only the values are sent, in a fixed order, separated by `|`. Lists use `;`. We wrote the encoder and decoder ourselves, in both Python and JavaScript.
- Rule for bars: the text is always last, so the reader cuts only the first 5 bars and a `|` typed inside a message is safe. (JavaScript's `split("|", 5)` throws away the rest, so protocol.js cuts by hand.)

### How the two differ
- Size: Format 2 is 46% smaller, because JSON repeats every field name in every message.
- Speed: Format 2 encodes about 5 times and decodes about 2 times faster, because it does less work.
- Readability: JSON shows which value is which and is easier to debug; bars need the field order from PROTOCOL.md.
- Adding a field: easy in JSON, but in bars every sender and reader must change together.
- Arabic text: Python's JSON writes each Arabic letter as a 6-byte escape, so one Arabic message takes 260 bytes in JSON and 88 in bars.

### Reliable delivery
- No loss: every message is saved on the laptop before it is forwarded, and a phone that was offline sends SYNC to get what it missed. TCP resends lost packets on a live connection. (resend.py, a 2-second resend after no ACK, is written and tested but not connected, because ResendTracker remembers messages by id only, so group copies for different members would replace each other.)
- No duplication: every message has a unique id. A receiver keeps the set of ids it has seen and ignores repeats. It still sends an ACK for a repeat, because the sender only resent it if our first ACK was lost. The database also saves with INSERT OR IGNORE.

### Measurement: Format 1 vs Format 2
- Setup: Python 3, one laptop, 1,000 messages in 4 text lengths (including Arabic), timings averaged over 5 runs.
- Size: Format 2 averages 104.9 bytes per message and Format 1 averages 192.9 bytes.
- Encoding 1,000 messages: 0.53 ms (Format 2) and 2.64 ms (Format 1).
- Decoding 1,000 messages: 1.05 ms (Format 2) and 2.40 ms (Format 1).
- One Arabic message: 88 bytes (Format 2) and 260 bytes (Format 1).
- Conclusion: Format 2 is smaller and faster; Format 1 is easier to read and debug.
- Limit: on a local Wi-Fi the time differences are tiny, so the size difference matters more.
- Full table: protocol/docs/results.md

### Known limits
- Names must not contain `|` or `;`, because they would break the bars format.
- The set of seen ids grows while a phone stays open.
- The phones' JSON does not escape Arabic, so the size difference above only applies to messages the laptop encodes.

### How I tested it
- test_protocol.py: 7 messages in both formats, including a `|` inside the text, are encoded and decoded back to the same message.
- test_protocol_js.py: Python writes the messages and JavaScript reads them (and the other way round), so the phone and the laptop understand each other.
- test_dedup.py and test_resend.py: a repeated id is ignored; the resend tracker stops after an ACK, after 5 tries, or when the phone is gone.
- measure_formats.py: the measurement above.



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


   

## Groups, encryption, statistics and measurements (Youanna)

Files: `server/groups.py`, `server/stats.py`, `client/crypto.js` (+ the library `client/lib/crypto-js.js`), `tests/`

### Extra feature 1: group chat
- A phone sends GROUP with a name starting with `#` and a list of members. After that, a MSG whose `to` starts with `#` reaches every member.
- Groups are kept in a dictionary in memory (`"#team" -> {members}`) for fast lookups, and saved in SQLite (my own table `group_members` in `chat.db`), so they survive a server restart.
- `recipients(from, to)`: a private message goes to 1 person; a group message goes to every member except the sender (her own screen already shows it).
- The group exists only on the server as a list. The server sends a separate copy to each member over that member's own WebSocket. We do not use network broadcast or multicast.
- `groups_of()` and `is_for()` help catch-up (SYNC): a member who was offline still gets the group and the group messages she missed.

Decisions
- The creator is added automatically. Sending GROUP again only adds new people, so there are no duplicates (a set in memory, a PRIMARY KEY in the table).
- Someone who is not a member cannot write into the group: `recipients()` returns an empty list.
- Group names cannot contain `|` or `;`, because those are the separators in Format 2.
- A lock (`threading.Lock`) stops two phones from changing the groups at the same moment.

### Extra feature 2: end-to-end encryption
- The text is encrypted on the sending phone and decrypted on the receiving phone. The laptop only sees `ENC:U2FsdGVkX1...`, which is printed in the server window.
- Method: AES from the CryptoJS library. AES is symmetric: the same key locks and unlocks. The key is the password both phones type when they tick Encrypt (`setKey(password)`). It is never written in the code and never sent to the laptop.
- Only `text` is encrypted. `id`, `from`, `to` and `seq` stay readable, because the server needs them to deliver, save and run catch-up.

Decisions
- CryptoJS instead of the browser's built-in `crypto.subtle`: browsers only allow that on https or localhost, and our phones use plain http.
- The library is saved in the repo, so it works without internet.
- Encrypted text starts with `ENC:`. A phone only decrypts text with this mark, so a phone with encryption on and one with it off can still talk.
- A random salt is added each time, so the same message never looks the same twice (`U2FsdGVkX1` is "Salted__" in base64). The salt is not secret; only the password is.
- The result is base64, which never contains `|` or `;`, so it is safe in Format 2.
- A wrong password shows `[could not decrypt]` instead of crashing.

### Statistics page (`/stats`)
- The server calls `stats.on_connect`, `on_disconnect` and `on_message` (with the raw text, so the byte count is the real size on the network in either format).
- The page shows: online now (and who), total messages, total bytes, messages per second, bytes per second, peak online, uptime.
- The page reads `/stats.json` every second, so it updates live without a refresh.
- "Per second" uses only the last 10 seconds (a sliding window): old entries are dropped, so it shows the current speed and memory stays small.

### Known limits
- The friends must agree on the password outside the app (say it out loud). A real app would exchange keys automatically, for example with Diffie-Hellman.
- The laptop can still see who talks to whom (`from`, `to`), only not what they say.
- Group members can be added but not removed.

### How I tested it
- `tests/test_groups_stats.py`: 14 automatic checks (run `python tests/test_groups_stats.py`): group message reaches everyone except the sender, a private message reaches one person, an outsider is blocked, no duplicate members, bad names rejected, groups survive a restart, catch-up filter, online count, byte count with Arabic, the rate forgets old messages, a double disconnect does not crash.
- `tests/crypto_test.html` (open in Chrome): encrypt then decrypt gives the same text (also Arabic and `|`), the same word encrypts differently each time, the result has no `|` or `;`, plain text passes through, damaged text does not crash, and with the switch off nothing is encrypted.
- On the phones: two phones ticked Encrypt with the same password. The server window showed `ENC:...`, both chats showed normal text.

### Measurement: latency
- Laptop only (`tests/latency_test.py`, 100 messages per format): two test clients in one script on the server laptop share one clock. A sends to B one at a time; the time is sender -> server -> receiver, with no Wi-Fi.
- iPhone over the laptop's hotspot (`/benchmark`, 100 messages, plain): the page opens two test clients on the phone and times each message phone -> laptop -> phone, so it crosses the Wi-Fi twice.

| Path | average (ms) | median (ms) | 95% under (ms) | max (ms) | lost |
|---|---|---|---|---|---|
| laptop only, JSON | 4.25 | 4.00 | 5.34 | 11.41 | 0 |
| laptop only, bars | 3.93 | 3.88 | 4.38 | 10.21 | 0 |
| iPhone over hotspot, JSON | 16.88 | 11 | – | 84 | 0 |

- On one laptop a message takes about 4 ms. Over Wi-Fi the median is 11 ms, so the radio link adds about 7 ms.
- Rare Wi-Fi delays (max 84 ms) raise the average, so the median is the fairer number.
- JSON and bars differ by less than 0.4 ms, too little to notice.
- Round trip (until the ACK is back at the sender) is not measured: the server uses ACKs itself and does not forward them to the sender.
- Result files: `tests/results/latency_json_20261209_141456.json`, `tests/results/latency_custom_20261209_141501.json`

### Measurement: encrypted vs not encrypted
- `/benchmark` on an iPhone over the laptop's hotspot: the same normal-length message is sent 100 times plain, then 100 times encrypted. The time runs from encrypting on the sender to decrypting on the receiver.

| | average (ms) | median (ms) | min / max (ms) | size (bytes) | lost |
|---|---|---|---|---|---|
| plain | 16.88 | 11 | 7 / 84 | 153 | 0 |
| encrypted | 16.25 | 12 | 7 / 149 | 220 | 0 |

- Encrypt + decrypt alone takes 0.061 ms, far below the ~11 ms Wi-Fi trip, so the time difference is normal Wi-Fi noise.
- Size grows by 67 bytes (44%): the random salt, padding to 16-byte AES blocks, base64 (about +33%) and the `ENC:` mark.
- Conclusion: encryption costs size, not noticeable time.
- Safari rounds its timer to 1 ms, so the phone times are whole numbers.
