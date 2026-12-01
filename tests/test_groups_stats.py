"""
test_groups_stats.py  -  Unit tests for server/groups.py and server/stats.py
Author: Youanna

Run:   python -m pytest tests -v        (or:  python tests/test_groups_stats.py)
No server and no phones needed.
"""

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
import groups  # noqa: E402
import stats  # noqa: E402


def fresh_db() -> str:
    """A new empty database file for each test, so tests don't affect each other."""
    path = os.path.join(tempfile.mkdtemp(), "test.db")
    groups.init(path)
    return path


# ------------------------------ groups ------------------------------------
def test_group_names_start_with_hash():
    assert groups.is_group("#team")
    assert not groups.is_group("Laila")
    assert not groups.is_group("#")


def test_creator_is_added_automatically():
    fresh_db()
    members = groups.create_group("Jolie", "#team", ["Hala", "Laila"])
    assert members == ["Hala", "Jolie", "Laila"]


def test_group_message_goes_to_everyone_except_sender():
    fresh_db()
    groups.create_group("Jolie", "#team", ["Hala", "Laila", "Youanna"])
    assert groups.recipients("Jolie", "#team") == ["Hala", "Laila", "Youanna"]
    assert groups.recipients("Hala", "#team") == ["Jolie", "Laila", "Youanna"]


def test_private_message_goes_to_one_person():
    fresh_db()
    assert groups.recipients("Jolie", "Laila") == ["Laila"]


def test_outsider_cannot_write_to_group():
    fresh_db()
    groups.create_group("Jolie", "#team", ["Hala"])
    assert groups.recipients("Stranger", "#team") == []


def test_creating_twice_adds_no_duplicates():
    fresh_db()
    groups.create_group("Jolie", "#team", ["Hala"])
    groups.create_group("Jolie", "#team", ["Hala", "Laila"])
    assert groups.get_members("#team") == ["Hala", "Jolie", "Laila"]


def test_bad_group_name_rejected():
    fresh_db()
    for bad in ["team", "#a|b", "#a;b"]:
        try:
            groups.create_group("Jolie", bad, ["Hala"])
            assert False, "should have failed: " + bad
        except ValueError:
            pass


def test_groups_survive_restart():
    path = fresh_db()
    groups.create_group("Jolie", "#team", ["Hala"])
    groups.init(path)  # same as restarting the server: reload from the database
    assert groups.get_members("#team") == ["Hala", "Jolie"]


def test_catch_up_filter():
    fresh_db()
    groups.create_group("Jolie", "#team", ["Hala"])
    assert groups.is_for("Hala", "Jolie", "#team")  # member
    assert not groups.is_for("Laila", "Jolie", "#team")  # not a member
    assert groups.is_for("Laila", "Jolie", "Laila")  # private to her
    assert not groups.is_for("Hala", "Jolie", "Laila")  # someone else's private chat


def test_groups_of_user():
    fresh_db()
    groups.create_group("Jolie", "#team", ["Hala"])
    groups.create_group("Laila", "#study", ["Hala"])
    assert groups.groups_of("Hala") == ["#study", "#team"]
    assert groups.groups_of("Jolie") == ["#team"]


# ------------------------------ stats -------------------------------------
def test_online_count():
    stats.reset()
    stats.on_connect("Hala")
    stats.on_connect("Jolie")
    stats.on_disconnect("Hala")
    s = stats.snapshot()
    assert s["online_now"] == 1
    assert s["online_users"] == ["Jolie"]
    assert s["peak_online"] == 2


def test_message_counting_and_bytes():
    stats.reset()
    stats.on_message("MSG|a1|Jolie|Laila|0|hi")  # 23 bytes
    stats.on_message('{"type":"MSG"}')  # 14 bytes
    stats.on_message("مرحبا")  # 5 Arabic letters = 10 bytes (2 each)
    s = stats.snapshot()
    assert s["total_messages"] == 3
    assert s["total_bytes"] == 23 + 14 + 10
    assert s["messages_per_second"] > 0


def test_rate_forgets_old_messages():
    stats.reset()
    old = stats.WINDOW_SECONDS
    stats.WINDOW_SECONDS = 0.2  # shorten the window to keep the test fast
    try:
        stats.on_message("x")
        time.sleep(0.3)
        s = stats.snapshot()
        assert s["total_messages"] == 1  # still counted in the total
        assert s["messages_per_second"] == 0  # but not in the recent rate
    finally:
        stats.WINDOW_SECONDS = old


def test_disconnect_twice_is_safe():
    stats.reset()
    stats.on_connect("Hala")
    stats.on_disconnect("Hala")
    stats.on_disconnect("Hala")  # must not crash
    assert stats.snapshot()["online_now"] == 0


if __name__ == "__main__":
    # run without pytest
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok  ", name)
    print("all tests passed")
