"""
measure_formats.py  (Laila)  --  Measurement: Format 1 (JSON) vs Format 2 (bars)

For each format it:
  1. builds 1,000 messages (short, medium and long texts)
  2. ENCODES all of them  (dictionary -> text)   and times it
  3. DECODES all of them  (text -> dictionary)   and times it
  4. adds up the SIZE in bytes (what really travels over the Wi-Fi)
It repeats the timing 5 times and prints the average, because one run is noisy.

Run from the project folder with:   python -m protocol.measure_formats
"""
import time
from . import encode, decode
from .messages import make_msg

NUMBER_OF_MESSAGES = 1000
REPEATS = 5

# Build 1,000 messages: short, medium and long texts mixed.
texts = ["hi", "see you at the lab at 5, bring the laptop", "x" * 200,
         "مرحبا، هنتقابل في المعمل الساعة ٥"]   # Arabic text too
messages = []
for i in range(NUMBER_OF_MESSAGES):
    messages.append(make_msg("Jolie", "Laila", texts[i % len(texts)], msg_id=f"{i:08x}", seq=i + 1))


def measure(fmt):
    # SIZE: total bytes of all encoded messages (text -> bytes, as sent over Wi-Fi)
    encoded = [encode(m, fmt) for m in messages]
    total_bytes = sum(len(t.encode("utf-8")) for t in encoded)

    encode_times, decode_times = [], []
    for _ in range(REPEATS):
        start = time.perf_counter()                 # stopwatch start
        for m in messages:
            encode(m, fmt)
        encode_times.append(time.perf_counter() - start)

        start = time.perf_counter()
        for t in encoded:
            decode(t, fmt)
        decode_times.append(time.perf_counter() - start)

    return {
        "total_bytes": total_bytes,
        "avg_bytes": total_bytes / NUMBER_OF_MESSAGES,
        "encode_ms": 1000 * sum(encode_times) / REPEATS,
        "decode_ms": 1000 * sum(decode_times) / REPEATS,
    }


results = {fmt: measure(fmt) for fmt in ("json", "custom")}

print(f"{NUMBER_OF_MESSAGES} messages, timings averaged over {REPEATS} runs\n")
print(f"{'':28}{'Format 1 (JSON)':>18}{'Format 2 (bars)':>18}")
j, c = results["json"], results["custom"]
print(f"{'Average size (bytes/msg)':28}{j['avg_bytes']:>18.1f}{c['avg_bytes']:>18.1f}")
print(f"{'Total size (bytes)':28}{j['total_bytes']:>18}{c['total_bytes']:>18}")
print(f"{'Encode 1000 msgs (ms)':28}{j['encode_ms']:>18.2f}{c['encode_ms']:>18.2f}")
print(f"{'Decode 1000 msgs (ms)':28}{j['decode_ms']:>18.2f}{c['decode_ms']:>18.2f}")

saved = 100 * (1 - c["total_bytes"] / j["total_bytes"])
print(f"\nFormat 2 is {saved:.0f}% smaller than Format 1.")

# One Arabic message on its own (the rubric tests Arabic text)
arabic = make_msg("Jolie", "Laila", "مرحبا، هنتقابل في المعمل الساعة ٥", msg_id="ar000001", seq=1)
ja = len(encode(arabic, "json").encode("utf-8"))
ca = len(encode(arabic, "custom").encode("utf-8"))
print(f"One Arabic message: JSON {ja} bytes, bars {ca} bytes ({ja / ca:.1f}x smaller)")