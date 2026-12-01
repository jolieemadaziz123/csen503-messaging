## Extras: group chat, encryption, statistics and measurements (Youanna)

### Files
- `server/groups.py`: group chat
- `server/stats.py`: live statistics page `/stats` and benchmark page `/benchmark`
- `client/crypto.js` + `client/lib/crypto-js.js`: end-to-end encryption
- `tests/`: unit tests, latency test, encryption benchmark, stand-in server

### Group chat (extra feature 1)
- **What it does:** a phone sends `GROUP` with a name starting with `#` and a list of members. After that, a `MSG` whose `to` starts with `#` reaches every member.
- **How it works:**
  - Groups are kept in a dictionary (`"#team" → {members}`) for fast lookups and saved in SQLite (`group_members` table) so they survive a restart.
  - `recipients(from, to)`: a private message goes to 1 person; a group message goes to all members **except the sender**.
  - `is_for(user, from, to)`: used during catch-up (SYNC) so an offline member also gets the group messages she missed.
- **Decisions:**
  - The creator is added automatically. Sending GROUP again only adds people, so there are no duplicates.
  - Someone who isn't a member can't write into the group.
  - Group names can't contain `|` or `;` because those are Format 2 separators.
  - The server only reads `from`/`to`, never the text, so groups still work with encryption.

### Encryption (extra feature 2)
- **What it does:** the text is encrypted on the sending phone and decrypted on the receiving phone. The laptop only sees `ENC:U2FsdGVkX1...`.
- **How it works:** AES from CryptoJS with one shared secret key (symmetric). Only the `text` field is encrypted; `id`, `from`, `to` and `seq` stay readable so the server can deliver messages and run catch-up.
- **Decisions:**
  - We used CryptoJS because the browser's built-in `crypto.subtle` only works on https or localhost, and our phones use plain http.
  - The library is saved in the repo, so it works without internet.
  - Encrypted text starts with `ENC:`, so phones with encryption on and off can still talk to each other.
  - A random salt means the same message encrypts differently every time.
  - The output is base64, which never contains `|` or `;`, so it's safe in Format 2.
- **Limitation:** the key is written in the code. A real app would exchange keys (for example with Diffie-Hellman).

### Statistics (`/stats`)
- Shows how many phones are online right now (and who), total messages, messages per second, bytes per second (last 10 s), peak connections and uptime.
- The page reads `/stats.json` every second, so it updates live.
- Rates use a 10-second sliding window: old entries are dropped so memory stays small.

### Measurements
- **Latency** (`tests/latency_test.py`): two fake phones in one script share a clock. A sends 100 messages to B one at a time, and we record one-way time (A → laptop → B) and round trip (until the ACK comes back).
- **Encrypted vs not** (`/benchmark` opened on a phone): the same 100 messages are sent plain, then encrypted. The timing includes encrypting and decrypting, and the page also compares message size.
- Results: *(fill in from Saturday's run on the phones)*

| | plain | encrypted |
|---|---|---|
| average latency (ms) | | |
| message size (bytes) | | |
