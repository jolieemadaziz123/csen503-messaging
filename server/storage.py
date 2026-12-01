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
    _init_groups()

def save_message(msg_id, sender, receiver, text):
    """Save a message, return its seq. A repeated id is not saved again."""
    with _conn() as c:
        c.execute("INSERT OR IGNORE INTO messages (id, sender, receiver, text) VALUES (?,?,?,?)",
                  (msg_id, sender, receiver, text))
        return c.execute("SELECT seq FROM messages WHERE id=?", (msg_id,)).fetchone()[0]

def messages_after(name, last_seq):
    """Everything sent to or by `name`, or to one of her groups, after last_seq (used for SYNC)."""
    with _conn() as c:
        rows = c.execute("""SELECT id, sender, receiver, seq, text FROM messages
                            WHERE seq > ? AND (receiver = ? OR sender = ?
                               OR receiver IN (SELECT group_name FROM group_members
                                               WHERE member = ?))
                            ORDER BY seq""", (last_seq, name, name, name)).fetchall()
    return [{"type": "MSG", "id": r[0], "from": r[1], "to": r[2], "seq": r[3], "text": r[4]}
            for r in rows]

# ---------- groups ----------
# A group name starts with "#" (PROTOCOL.md rule 3). One row per member.

def _init_groups():
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS group_members (
            group_name TEXT, member TEXT,
            PRIMARY KEY (group_name, member))""")

def save_group(group_name, members):
    """Create (or replace) a group with exactly these members."""
    with _conn() as c:
        c.execute("DELETE FROM group_members WHERE group_name=?", (group_name,))
        c.executemany("INSERT OR IGNORE INTO group_members VALUES (?,?)",
                      [(group_name, m) for m in members])

def group_members(group_name):
    """Everyone in the group (empty list if the group doesn't exist)."""
    with _conn() as c:
        rows = c.execute("SELECT member FROM group_members WHERE group_name=? ORDER BY member",
                         (group_name,)).fetchall()
    return [r[0] for r in rows]

def groups_of(name):
    """Names of all groups this person is in."""
    with _conn() as c:
        rows = c.execute("SELECT group_name FROM group_members WHERE member=? ORDER BY group_name",
                         (name,)).fetchall()
    return [r[0] for r in rows]
