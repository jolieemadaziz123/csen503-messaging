"""
protocol/__init__.py  (Laila)

The ONLY two functions Hala (server) and Jolie's helper code need:
    encode(msg, fmt)   dictionary -> text
    decode(text, fmt)  text -> dictionary
where fmt is "json" or "custom".
"""
from . import json_format, custom_format

FORMATS = {"json": json_format, "custom": custom_format}


def encode(msg, fmt="json"):
    return FORMATS[fmt].encode(msg)


def decode(text, fmt="json"):
    return FORMATS[fmt].decode(text)
