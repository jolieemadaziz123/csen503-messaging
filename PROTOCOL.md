# Message rules (PROTOCOL)

Everyone uses exactly these rules. Nobody changes them without telling the whole group first.
Owner: Laila.

## 1. How a phone connects

```
ws://LAPTOP-IP:3000/ws?name=Jolie&format=json
ws://LAPTOP-IP:3000/ws?name=Jolie&format=custom
```

- `name` = the user's name (must be unique)
- `format` = `json` (Format 1) or `custom` (Format 2)

## 2. The 5 message types

- **MSG**: a chat message (phone -> laptop -> phone)
- **ACK**: "got it" reply (receiving phone -> laptop)
- **SYNC**: sent right after connecting: "the last message I saw was number N, send me the rest" (phone -> laptop)
- **USERS**: the list of who is online, for the contact list (laptop -> all phones)
- **GROUP**: create a group (phone -> laptop)

## 3. Format 1: JSON

```
{"type":"MSG","id":"a1b2","from":"Jolie","to":"Laila","seq":0,"text":"hi"}
{"type":"ACK","id":"a1b2","from":"Laila"}
{"type":"SYNC","from":"Laila","last_seq":6}
{"type":"USERS","users":["Jolie","Laila"]}
{"type":"GROUP","from":"Jolie","name":"#team","members":["Hala","Laila","Youanna"]}
```

## 4. Format 2: our own format, separated by bars

```
MSG|a1b2|Jolie|Laila|0|hi
ACK|a1b2|Laila
SYNC|Laila|6
USERS|Jolie;Laila
GROUP|Jolie|#team|Hala;Laila;Youanna
```

Order of the parts:

```
MSG   | id | from | to | seq | text
ACK   | id | from
SYNC  | from | last_seq
USERS | names separated by ;
GROUP | from | group name | members separated by ;
```

## 5. Extra rules

1. `id` = a unique code made by the sender. Used for "got it" and for ignoring duplicates.
2. `seq` = a number 1, 2, 3... given by the laptop when it saves the message. The sender puts 0. Used for catch-up after being offline.
3. A group name always starts with `#`. If `to` starts with `#`, it is a group message.
4. In Format 2 the text is always last. Cut only the first 5 bars, so a `|` inside the text is safe. In Python: `line.split("|", 5)`.
5. Lists inside a part use `;` so they never mix with the bars.
6. The text is encrypted on the phone before sending, so the laptop never reads it.

## 6. Reliable delivery rules

- The receiving phone replies with an ACK (same `id`) for every MSG, even for a repeat.
- No loss: every MSG is saved in the database (with a `seq`) BEFORE it is forwarded.
  WebSocket runs over TCP, which already resends lost packets on a live connection.
  If a phone was offline, it sends SYNC with its last `seq` and gets everything it missed.
- No repeats: each phone keeps the set of `id`s it has seen and ignores repeats.
  The server saves with INSERT OR IGNORE, so the same `id` is never stored twice.
- `resend.py` (resend after 2 s with no ACK) is written and tested but not connected
  to the server, because TCP + SYNC already cover the loss cases we test.

## 7. Code for Python (Hala)

```python
from protocol import encode, decode

msg = decode(text, "json")       # text -> dictionary
text = encode(msg, "custom")     # dictionary -> text
```
