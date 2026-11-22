"""
custom_format.py  (Laila)  --  FORMAT 2: our own format, separated by bars |

    MSG   | id | from | to | seq | text
    ACK   | id | from
    SYNC  | from | last_seq
    USERS | names separated by ;
    GROUP | from | group name | members separated by ;

Rules:
  - The text of a MSG is ALWAYS LAST, so we cut only the first 5 bars
    and a | typed inside the text does no harm.
  - Lists (names, members) are joined with ; instead of |.
"""


def encode(msg):
    """dictionary -> one line of text with bars."""
    t = msg["type"]
    if t == "MSG":
        return "|".join(["MSG", msg["id"], msg["from"], msg["to"],
                         str(msg["seq"]), msg["text"]])
    if t == "ACK":
        return "|".join(["ACK", msg["id"], msg["from"]])
    if t == "SYNC":
        return "|".join(["SYNC", msg["from"], str(msg["last_seq"])])
    if t == "USERS":
        return "USERS|" + ";".join(msg["users"])
    if t == "GROUP":
        return "|".join(["GROUP", msg["from"], msg["name"], ";".join(msg["members"])])
    raise ValueError("unknown message type: " + str(t))


def decode(line):
    """One line of text with bars -> dictionary. Raises ValueError if broken."""
    t = line.split("|", 1)[0]          # the type is everything before the first bar
    try:
        if t == "MSG":
            _, mid, sender, to, seq, text = line.split("|", 5)   # cut ONLY 5 bars
            return {"type": "MSG", "id": mid, "from": sender, "to": to,
                    "seq": int(seq), "text": text}
        if t == "ACK":
            _, mid, sender = line.split("|")
            return {"type": "ACK", "id": mid, "from": sender}
        if t == "SYNC":
            _, sender, last_seq = line.split("|")
            return {"type": "SYNC", "from": sender, "last_seq": int(last_seq)}
        if t == "USERS":
            _, names = line.split("|", 1)
            return {"type": "USERS", "users": names.split(";") if names else []}
        if t == "GROUP":
            _, sender, name, members = line.split("|")
            return {"type": "GROUP", "from": sender, "name": name,
                    "members": members.split(";") if members else []}
    except ValueError:
        raise ValueError("broken line: " + line)
    raise ValueError("unknown message type: " + t)
