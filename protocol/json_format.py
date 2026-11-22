"""
json_format.py  (Laila)  --  FORMAT 1: JSON

JSON is a standard way to write a dictionary as text. Python already knows it:
    json.dumps(dictionary) -> text
    json.loads(text)       -> dictionary
"""
import json


def encode(msg):
    """dictionary -> one line of JSON text."""
    return json.dumps(msg)


def decode(text):
    """JSON text -> dictionary. Raises ValueError if the text is broken."""
    try:
        msg = json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError("bad JSON: " + str(e))
    if not isinstance(msg, dict) or "type" not in msg:
        raise ValueError("JSON message has no 'type'")
    return msg
