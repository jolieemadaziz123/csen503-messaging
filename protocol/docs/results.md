# Results: Format 1 (JSON) vs Format 2 (bars)

Measured by Laila with `python -m protocol.measure_formats`.
"Setup: Python 3, one laptop, 1,000 messages in 4 text lengths (including Arabic), timings averaged over 5 runs."

                               Format 1 (JSON)   Format 2 (bars)
Average size (bytes/msg)                 192.9             104.9
Total size (bytes)                      192893            104893
Encode 1000 msgs (ms)                     2.17              0.34
Decode 1000 msgs (ms)                     2.35              0.64

Format 2 is 46% smaller than Format 1.
One Arabic message: JSON 260 bytes, bars 88 bytes (3.0x smaller)