import sqlite3

DB_FILE = "chat.db"   # created in the folder you run the server from

def _conn():
    return sqlite3.connect(DB_FILE)

def init_db():
    """Create the messages table if it doesn't exist yet."""
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS messages (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,  -- laptop's number: 1, 2, 3...
            id TEXT UNIQUE,                         -- id made by the sending phone
            sender TEXT, receiver TEXT, text TEXT)""")

def save_message(msg_id, sender, receiver, text):
    """Save a message, return its seq. A repeated id is not saved again."""
    with _conn() as c:
        c.execute("INSERT OR IGNORE INTO messages (id, sender, receiver, text) VALUES (?,?,?,?)",
                  (msg_id, sender, receiver, text))
        return c.execute("SELECT seq FROM messages WHERE id=?", (msg_id,)).fetchone()[0]

def messages_after(name, last_seq):
    """Everything sent to or by `name` after last_seq (used for SYNC)."""
    with _conn() as c:
        rows = c.execute("""SELECT id, sender, receiver, seq, text FROM messages
                            WHERE seq > ? AND (receiver = ? OR sender = ?)
                            ORDER BY seq""", (last_seq, name, name)).fetchall()
    return [{"type": "MSG", "id": r[0], "from": r[1], "to": r[2], "seq": r[3], "text": r[4]}
            for r in rows]