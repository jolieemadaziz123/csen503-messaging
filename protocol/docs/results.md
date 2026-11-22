# Results: Format 1 (JSON) vs Format 2 (bars)

Measured by Laila with `python -m protocol.measure_formats`.
1,000 messages, timings averaged over 5 runs.

| | Format 1 (JSON) | Format 2 (bars) |
|---|---|---|
| Average size (bytes per message) | 169.8 | 109.8 |
| Total size (bytes) | 169814 | 109814 |
| Encode 1000 messages (ms) | 1.56 | 0.22 |
| Decode 1000 messages (ms) | 1.56 | 0.43 |

Format 2 is 35% smaller, about 7 times faster to encode and about 3.6 times faster to decode.