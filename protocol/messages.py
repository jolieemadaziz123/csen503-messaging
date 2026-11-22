"""
messages.py  (Laila)

A message in our project is just a Python DICTIONARY, e.g.
    {"type": "MSG", "id": "a1b2", "from": "Jolie", "to": "Laila", "seq": 0, "text": "hi"}

The keys are exactly the names written in PROTOCOL.md.
These small functions build each of the 5 message types, so nobody
has to remember the key names or make a spelling mistake.
"""
import uuid


def new_id():
    """Make a unique code for a message (8 random characters, e.g. 'a1b2c3d4').
    The SENDING phone/server makes it. It is used for ACKs and for ignoring duplicates."""
    return uuid.uuid4().hex[:8]


def make_msg(sender, to, text, msg_id=None, seq=0):
    """A normal chat message. seq is 0 until the server saves it and gives it a number."""
    return {"type": "MSG", "id": msg_id or new_id(), "from": sender,
            "to": to, "seq": seq, "text": text}


def make_ack(msg_id, sender):
    """'Got it' reply: `sender` confirms that message `msg_id` arrived."""
    return {"type": "ACK", "id": msg_id, "from": sender}


def make_sync(sender, last_seq):
    """Sent right after connecting: 'the last message I saw was number last_seq'."""
    return {"type": "SYNC", "from": sender, "last_seq": last_seq}


def make_users(users):
    """The list of who is online (sent by the server to everyone)."""
    return {"type": "USERS", "users": list(users)}


def make_group(sender, name, members):
    """Create a group. The name must start with #."""
    return {"type": "GROUP", "from": sender, "name": name, "members": list(members)}
