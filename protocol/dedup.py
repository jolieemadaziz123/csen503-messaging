"""
dedup.py  (Laila)  --  "No message duplication"

PROBLEM: because we resend a message when the ACK is lost, the same message
can arrive twice. 
FIX: every message has a unique id. We remember the ids we already received,
and ignore a message whose id we have seen before.

Used by the receiver of messages (the server for messages from phones,
and Jolie's screen for messages from the server).
"""


class DuplicateFilter:
    def __init__(self):
        # A "set" is a collection that holds each value only once,
        # and can answer "is this value inside?" very quickly.
        self.seen_ids = set()

    def is_duplicate(self, msg_id):
        """Return True if we already received this id before.
        Return False if it is new, and remember it from now on."""
        if msg_id in self.seen_ids:
            return True
        self.seen_ids.add(msg_id)
        return False
