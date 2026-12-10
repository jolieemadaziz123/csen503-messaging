# Results: Format 1 (JSON) vs Format 2 (bars)

Measured by Laila with `python -m protocol.measure_formats`.
Setup: Python 3, one laptop, 1,000 messages in 4 text lengths (including Arabic), timings averaged over 5 runs.

| | Format 1 (JSON) | Format 2 (bars) |
|---|---|---|
| Average size (bytes per message) | 192.9 | 104.9 |
| Total size (bytes) | 192893 | 104893 |
| Encode 1000 messages (ms) | 2.64 | 0.53 |
| Decode 1000 messages (ms) | 2.40 | 1.05 |
| One Arabic message (bytes) | 260 | 88 |

Format 2 is 46% smaller, about 5 times faster to encode and about 2.3 times faster to decode.
Python's json writes each Arabic letter as a 6-byte escape such as \u0645, so an Arabic message is about 3 times smaller in Format 2.

Screenshot of the run: format-measurement.png