"""
resend.py  (Laila)  --  "No message loss"

PROBLEM: on Wi-Fi a message can get lost.
FIX: after sending a message we WAIT for its ACK ("got it").
     No ACK within `timeout` seconds -> send it again (up to `max_tries` times).

Used by the sender of messages (the server, when it forwards a MSG to a phone).

How to use (Hala, inside the server):
    tracker = ResendTracker()                       # once, when the server starts

    # when forwarding a message to a phone:
    tracker.start(msg["id"], lambda: websocket.send_text(text))

    # when an ACK arrives from the phone:
    tracker.ack(msg["id"])
"""
import asyncio


class ResendTracker:
    def __init__(self, timeout=2.0, max_tries=5):
        self.timeout = timeout          # seconds to wait for the ACK
        self.max_tries = max_tries      # give up after this many sends
        # Messages still waiting for their ACK.   id -> the background task
        self.pending = {}

    def start(self, msg_id, send_function):
        """Send the message now, and keep resending until its ACK arrives.
        send_function = an async function with no inputs that sends the message.
        Must be called from inside async code (it starts a background task)."""
        task = asyncio.create_task(self._send_until_acked(msg_id, send_function))
        self.pending[msg_id] = task

    def ack(self, msg_id):
        """The ACK for msg_id arrived: stop resending."""
        task = self.pending.pop(msg_id, None)   # remove it from the waiting list
        if task:
            task.cancel()                       # stop its background loop

    async def _send_until_acked(self, msg_id, send_function):
        """The background loop: send, wait, check, repeat."""
        try:
            for attempt in range(self.max_tries):
                try:
                    await send_function()       # (re)send the message
                except Exception:
                    # The phone is gone (closed socket). Stop; the message is saved
                    # in the database and will be delivered by SYNC when it returns.
                    return
                await asyncio.sleep(self.timeout)   # wait for the ACK
            # No ACK after max_tries sends: give up (SYNC will deliver it later).
        finally:
            # In every case (ACK, gave up, phone gone) it is no longer waiting.
            self.pending.pop(msg_id, None)
