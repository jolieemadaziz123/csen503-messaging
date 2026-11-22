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