"""
test_protocol.py  (Laila)
Run from the project folder with:   python -m protocol.test_protocol
Checks that encode then decode gives back the SAME message, in both formats.
"""
from . import encode, decode
from .messages import make_msg, make_ack, make_sync, make_users, make_group

examples = [
    make_msg("Jolie", "Laila", "hi", msg_id="a1b2"),
    make_msg("Jolie", "Laila", "a|b, c; {weird} \"quotes\"", msg_id="c3d4"),  # bar inside text
    make_ack("a1b2", "Laila"),
    make_sync("Laila", 6),
    make_users(["Jolie", "Laila"]),
    make_users([]),
    make_group("Jolie", "#team", ["Hala", "Laila", "Youanna"]),
]

for fmt in ("json", "custom"):
    for m in examples:
        text = encode(m, fmt)
        assert decode(text, fmt) == m, (fmt, m, text)
        print(f"{fmt:7}", text)
print("\nAll tests passed.")
