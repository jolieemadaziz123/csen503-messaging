# csen503-messaging
- Laila: message formats and reliable delivery



## Message formats and reliable delivery (Laila)

- All messages are Python dictionaries with the same field names (see PROTOCOL.md).
- Format 1 (JSON): written with Python's built-in json module. Easy to read, but longer, because every field name is repeated in each message.
- Format 2 (our own): the values are written in a fixed order, separated by bars, for example MSG|a1b2|Jolie|Laila|0|hi. The text is always last, so the reader cuts only the first 5 bars and a bar inside the text is safe. Lists use semicolons.
- No message loss: after sending a message, the sender waits 2 seconds for an ACK ("got it"). With no ACK it sends again, up to 5 times. If it gives up, the message is already saved in the database and is delivered by SYNC when the phone reconnects.
- No duplication: every message has a unique id. The receiver keeps a set of ids it has already seen and ignores repeats. It still sends an ACK for a repeat, because the sender only resent it when our first ACK was lost.

### Measurement: Format 1 vs Format 2 (1,000 messages, 5 runs averaged)
- Size: Format 2 averages 109.8 bytes per message and Format 1 averages 169.8 bytes, so Format 2 is 35% smaller.
- Encoding 1,000 messages: 0.22 ms (Format 2) and 1.56 ms (Format 1).
- Decoding 1,000 messages: 0.43 ms (Format 2) and 1.56 ms (Format 1).
- Conclusion: Format 2 is smaller and faster. Format 1 is easier to read and debug and needs no custom code.
- Limit: on a local Wi-Fi the time differences are tiny, so the size difference is the more meaningful result.
- Full table: docs/results.md

* Hala: server core and database

Server core and database (Hala)

* The server is a Python FastAPI app run by Uvicorn on the laptop (port 3000). Each phone connects through a WebSocket at ws://LAPTOP-IP:3000/ws?name=NAME&format=json (or format=custom). A WebSocket stays open in both directions, so the server can push messages without the phone asking.
* Online users: the server keeps a dictionary clients (name -> connection and format). A private message is looked up by the "to" name and sent only to that person.
* Many at once: every connected phone gets its own running handler, and the server uses async/await so waiting for one phone never blocks the others.
* Message formats: the server uses Laila's encode and decode functions. Each phone chooses its format when it connects, the server remembers it, decodes each incoming message in the sender's format and encodes each outgoing message in the receiver's format. So a JSON phone and a custom phone can chat with each other.
* Saving: every MSG is saved in an SQLite database file (chat.db) before it is forwarded. The database gives each message a seq number (1, 2, 3...) automatically. Saving first means a message is never lost if the receiver is offline.
* No duplication: the id column is UNIQUE and messages are saved with INSERT OR IGNORE, so a resent message with the same id is not stored twice and keeps its original seq.
* Catch-up: when a phone sends SYNC with last_seq, the server selects the messages involving that person with seq greater than last_seq, in order, and sends them. Nothing is lost while a phone is offline.
* USERS: whenever a phone connects or disconnects, the server sends the list of online names to everyone, for the contact list.
* Disconnects: if a phone leaves or sends bad data, the error is caught and a finally block removes only that phone from clients and broadcasts the new USERS list. Other phones keep chatting. A check makes sure a quick reconnect is not removed by the old connection's cleanup.
* Why SQLite: it is one file, needs no installation, and the data survives a server restart.
* Testing: with two clients (one json, one custom) we checked that both connect and see each other, a private message reaches only the receiver in the receiver's format, a phone that reconnects with SYNC receives what it