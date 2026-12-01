"""
groups.py  -  Group chat (extra feature #1)
Author: Youanna

What this file does
-------------------
* Remembers which groups exist and who is in each one.
* Saves groups in SQLite, so they survive a server restart.
* Tells the server WHO should receive a message:
    - "to" starts with "#"  -> group message -> every member except the sender
    - anything else         -> private message -> just that one person

How the server (main.py) uses it
--------------------------------
    import groups

    # when a GROUP message arrives:
    notify = groups.create_group(msg.from_, msg.name, msg.members)
    # -> send the same GROUP message to every name in `notify`,
    #    so their phones add "#team" to the contact list.

    # when a MSG arrives:
    for name in groups.recipients(msg.from_, msg.to):
        send to name (if online)

    # when a SYNC arrives (catch-up after being offline):
    only resend saved messages where groups.is_for(user, saved.from_, saved.to)

The laptop never needs to read the message text for any of this:
it only looks at the "from" and "to" fields. That is why groups
still work when the text is encrypted.
"""

import sqlite3
import threading

# Same database file as Hala's storage.py, but our OWN table,
# so we never touch her table.
DB_PATH = "chat.db"

# In-memory copy for fast lookups:  "#team" -> {"Hala", "Laila", ...}
_groups: dict[str, set[str]] = {}

# The server handles several phones at once; the lock stops two
# phones from changing the groups at exactly the same moment.
_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Database (load at start, save on change)
# ---------------------------------------------------------------------------
def init(db_path: str = DB_PATH) -> None:
    """Create the table if needed and load all saved groups into memory.
    Call once when the server starts."""
    global DB_PATH
    DB_PATH = db_path
    with sqlite3.connect(DB_PATH) as db:
        # One row per (group, member) pair.
        # PRIMARY KEY stops the same person being added twice.
        db.execute(
            """CREATE TABLE IF NOT EXISTS group_members (
                   group_name TEXT NOT NULL,
                   member     TEXT NOT NULL,
                   PRIMARY KEY (group_name, member)
               )"""
        )
        rows = db.execute("SELECT group_name, member FROM group_members").fetchall()

    with _lock:
        _groups.clear()
        for group_name, member in rows:
            _groups.setdefault(group_name, set()).add(member)


def _save(group_name: str, members: set[str]) -> None:
    """Write one group's members to the database."""
    with sqlite3.connect(DB_PATH) as db:
        db.executemany(
            "INSERT OR IGNORE INTO group_members (group_name, member) VALUES (?, ?)",
            [(group_name, m) for m in members],
        )


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------
def is_group(name: str) -> bool:
    """Protocol rule 3: group names start with '#'."""
    return isinstance(name, str) and name.startswith("#") and len(name) > 1


def create_group(creator: str, group_name: str, members: list[str]) -> list[str]:
    """Handle a GROUP message.

    * The creator is always added, even if she forgot to list herself.
    * If the group already exists, the new people are ADDED to it
      (so sending GROUP twice is harmless - no duplicates).
    * Names must not contain ';' or '|' because those are separators
      in Format 2.

    Returns the full member list (sorted), so the server can tell every
    member's phone that the group exists.
    Raises ValueError for a bad group name.
    """
    if not is_group(group_name):
        raise ValueError(f"group name must start with '#': {group_name!r}")
    if any(ch in group_name for ch in "|;"):
        raise ValueError("group name may not contain '|' or ';'")

    # strip spaces, drop empty names, add the creator
    clean = {m.strip() for m in members if m and m.strip()}
    clean.add(creator)

    with _lock:
        current = _groups.setdefault(group_name, set())
        current.update(clean)
        all_members = set(current)

    _save(group_name, all_members)
    return sorted(all_members)


def get_members(group_name: str) -> list[str]:
    """Everyone in the group (empty list if the group does not exist)."""
    with _lock:
        return sorted(_groups.get(group_name, set()))


def groups_of(user: str) -> list[str]:
    """All groups this user belongs to (used to re-send group info after login)."""
    with _lock:
        return sorted(g for g, members in _groups.items() if user in members)


def recipients(sender: str, to: str) -> list[str]:
    """Who should get this message?

    Private:  to = "Laila"  -> ["Laila"]
    Group:    to = "#team"  -> every member except the sender
                               (her own phone already shows what she typed)
    A sender who is NOT a member of the group gets [] - she cannot
    write into a group she was never added to.
    """
    if not is_group(to):
        return [to]
    with _lock:
        members = _groups.get(to, set())
        if sender not in members:
            return []
        # Go through every member and keep everyone except the sender.
        result = []
        for m in members:
            if m != sender:
                result.append(m)
        # A set has no fixed order, so sort the names alphabetically
        # (same answer every time - this keeps the tests reliable).
        return sorted(result)


def is_for(user: str, sender: str, to: str) -> bool:
    """Should `user` see this saved message during catch-up (SYNC)?
    True if she sent it, it was sent to her, or she is in the group."""
    if user == sender or user == to:
        return True
    if is_group(to):
        with _lock:
            return user in _groups.get(to, set())
    return False
