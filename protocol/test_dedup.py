"""
test_dedup.py  (Laila)
Run from the project folder with:   python -m protocol.test_dedup
"""
from .dedup import DuplicateFilter

f = DuplicateFilter()
assert f.is_duplicate("a1b2") is False   # first time: new
assert f.is_duplicate("c3d4") is False   # another new message
assert f.is_duplicate("a1b2") is True    # a1b2 again: duplicate, ignore it
assert f.is_duplicate("a1b2") is True    # still a duplicate
assert f.is_duplicate("e5f6") is False   # new
print("Duplicate filter: all tests passed.")
