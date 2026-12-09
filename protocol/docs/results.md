# Results: Format 1 (JSON) vs Format 2 (bars)

Measured by Laila with `python -m protocol.measure_formats`.
Setup: Python 3, one laptop, 1,000 messages in 4 text lengths (including Arabic), timings averaged over 5 runs.

| | Format 1 (JSON) | Format 2 (bars) |
|---|---|---|
| Average size (bytes per message) | 192.9 | 104.9 |
| Total size (bytes) | 192893 | 104893 |
| Encode 1000 messages (ms) | 2.17 | 0.34 |
| Decode 1000 messages (ms) | 2.35 | 0.64 |
| One Arabic message (bytes) | 260 | 88 |

Screenshot of the run: format-measurement.png