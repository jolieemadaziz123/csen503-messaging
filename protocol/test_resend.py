"""
test_resend.py  (Laila)
Run from the project folder with:   python -m protocol.test_resend
Uses a short timeout (0.1 s) so the test is fast.
"""
import asyncio
from .resend import ResendTracker


async def main():
    # Test 1: nobody ever sends an ACK -> it is sent max_tries times, then stops
    sends = []
    async def send1(): sends.append(1)
    t = ResendTracker(timeout=0.1, max_tries=3)
    t.start("m1", send1)
    await asyncio.sleep(0.5)
    assert len(sends) == 3, sends
    assert "m1" not in t.pending
    print("Test 1 ok: no ACK -> resent 3 times, then gave up")

    # Test 2: ACK arrives quickly -> sent only ONCE
    sends = []
    async def send2(): sends.append(1)
    t = ResendTracker(timeout=0.1, max_tries=5)
    t.start("m2", send2)
    await asyncio.sleep(0.03)
    t.ack("m2")
    await asyncio.sleep(0.4)
    assert len(sends) == 1, sends
    print("Test 2 ok: ACK arrived -> sent only once")

    # Test 3: first ACK lost, ACK arrives after the resend -> sent TWICE
    sends = []
    async def send3(): sends.append(1)
    t = ResendTracker(timeout=0.1, max_tries=5)
    t.start("m3", send3)
    await asyncio.sleep(0.15)      # the first wait ended, so it was resent
    t.ack("m3")
    await asyncio.sleep(0.3)
    assert len(sends) == 2, sends
    print("Test 3 ok: ACK late -> sent twice, then stopped")

    # Test 4: the phone disconnected (sending raises an error) -> stops, no crash
    async def send4(): raise ConnectionError("phone closed")
    t = ResendTracker(timeout=0.1, max_tries=5)
    t.start("m4", send4)
    await asyncio.sleep(0.2)
    assert "m4" not in t.pending
    print("Test 4 ok: closed socket -> stopped without crashing")

    print("\nResend tracker: all tests passed.")

asyncio.run(main())
