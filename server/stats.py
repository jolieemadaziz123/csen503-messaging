"""
stats.py  -  Live server statistics  (/stats page)
Author: Youanna

Grading checklist item: "Server provides real-time metrics and statistics
(e.g. number of active connections, transmission rates)".

What it measures
----------------
* who is online right now  (active connections)
* total messages handled since the server started
* messages per second and bytes per second  (over the last 10 seconds)
* peak connections, total connects / disconnects, uptime

How the server (main.py) uses it
--------------------------------
    import stats
    app.include_router(stats.router)      # adds /stats, /stats.json, /benchmark

    stats.on_connect(name)                # phone connected
    stats.on_disconnect(name)             # phone left / socket closed
    stats.on_message(raw_text)            # every MSG the server receives

Then open  http://LAPTOP-IP:3000/stats  in any browser.
The page refreshes itself every second (no manual reload).
"""

import os
import threading
import time
from collections import deque

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

# How many seconds back we look when computing "per second" rates.
WINDOW_SECONDS = 10

_lock = threading.Lock()
_start_time = time.time()
_online: set[str] = set()
_total_messages = 0
_total_bytes = 0
_peak_online = 0
_connects = 0
_disconnects = 0

# One entry per message: (time it arrived, size in bytes).
# Old entries are thrown away, so this never grows forever.
_recent: deque[tuple[float, int]] = deque()


# ---------------------------------------------------------------------------
# Called by main.py
# ---------------------------------------------------------------------------
def on_connect(name: str) -> None:
    global _peak_online, _connects
    with _lock:
        _online.add(name)
        _connects += 1
        _peak_online = max(_peak_online, len(_online))


def on_disconnect(name: str) -> None:
    global _disconnects
    with _lock:
        _online.discard(name)  # discard = no error if she was already gone
        _disconnects += 1


def on_message(raw: str | bytes) -> None:
    """Count one message. `raw` is the text exactly as it came over the socket,
    so the byte count is the real size on the network (works for both formats)."""
    global _total_messages, _total_bytes
    size = len(raw.encode("utf-8")) if isinstance(raw, str) else len(raw)
    now = time.time()
    with _lock:
        _total_messages += 1
        _total_bytes += size
        _recent.append((now, size))
        _drop_old(now)


def _drop_old(now: float) -> None:
    """Remove entries older than the window (call while holding _lock)."""
    while _recent and now - _recent[0][0] > WINDOW_SECONDS:
        _recent.popleft()


def reset() -> None:
    """Start counting from zero (used by the tests)."""
    global _start_time, _total_messages, _total_bytes, _peak_online, _connects, _disconnects
    with _lock:
        _start_time = time.time()
        _online.clear()
        _recent.clear()
        _total_messages = _total_bytes = _peak_online = _connects = _disconnects = 0


def snapshot() -> dict:
    """All numbers at this moment, as a dictionary."""
    now = time.time()
    with _lock:
        _drop_old(now)
        uptime = now - _start_time
        # If the server is younger than 10 s, divide by its real age instead.
        window = min(WINDOW_SECONDS, max(uptime, 1e-9))
        recent_count = len(_recent)
        recent_bytes = sum(size for _, size in _recent)
        return {
            "online_now": len(_online),
            "online_users": sorted(_online),
            "peak_online": _peak_online,
            "connects": _connects,
            "disconnects": _disconnects,
            "total_messages": _total_messages,
            "total_bytes": _total_bytes,
            "messages_per_second": round(recent_count / window, 2),
            "bytes_per_second": round(recent_bytes / window, 1),
            "uptime_seconds": round(uptime, 1),
        }


# ---------------------------------------------------------------------------
# Web pages
# ---------------------------------------------------------------------------
router = APIRouter()


@router.get("/stats.json")
def stats_json() -> dict:
    """The raw numbers (the page below reads this every second)."""
    return snapshot()


@router.get("/stats", response_class=HTMLResponse)
def stats_page() -> str:
    return _PAGE


# --- Benchmark page for the measurements (tests/benchmark.html) ---
# Served from here so a PHONE can open it: http://LAPTOP-IP:3000/benchmark
# The page needs our crypto.js and the CryptoJS library, so we serve those too.
_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
_BENCH_FILES = {
    "benchmark": os.path.join(_ROOT, "tests", "benchmark.html"),
    "crypto-js.js": os.path.join(_ROOT, "client", "lib", "crypto-js.js"),
    "crypto.js": os.path.join(_ROOT, "client", "crypto.js"),
}


@router.get("/benchmark")
def benchmark_page():
    return FileResponse(_BENCH_FILES["benchmark"], media_type="text/html")


@router.get("/bench/{name}")
def benchmark_files(name: str):
    # only these two exact names are allowed (no other files can be read)
    if name not in ("crypto-js.js", "crypto.js"):
        raise HTTPException(status_code=404)
    return FileResponse(_BENCH_FILES[name], media_type="application/javascript")


# A tiny page: fetches /stats.json every second and fills the boxes.
_PAGE = """<!doctype html>
<html><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Server statistics</title>
<style>
  body { font-family: system-ui, sans-serif; margin: 16px; background: #f4f6f8; color: #222; }
  h1 { font-size: 20px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }
  .box { background: #fff; border-radius: 10px; padding: 12px; box-shadow: 0 1px 3px #0002; }
  .num { font-size: 26px; font-weight: 700; }
  .lbl { font-size: 13px; color: #666; }
  #users { margin-top: 12px; }
</style></head>
<body>
<h1>Server statistics <small id="t" style="color:#888;font-size:12px"></small></h1>
<div class="grid">
  <div class="box"><div class="num" id="online_now">-</div><div class="lbl">online now</div></div>
  <div class="box"><div class="num" id="total_messages">-</div><div class="lbl">total messages</div></div>
  <div class="box"><div class="num" id="messages_per_second">-</div><div class="lbl">messages / second (last 10 s)</div></div>
  <div class="box"><div class="num" id="bytes_per_second">-</div><div class="lbl">bytes / second (last 10 s)</div></div>
  <div class="box"><div class="num" id="peak_online">-</div><div class="lbl">peak online</div></div>
  <div class="box"><div class="num" id="uptime_seconds">-</div><div class="lbl">uptime (s)</div></div>
</div>
<div class="box" id="users">Online: <b id="online_users">-</b></div>
<script>
  async function refresh() {
    try {
      const s = await (await fetch('/stats.json')).json();
      for (const key in s) {
        const el = document.getElementById(key);
        if (el) el.textContent = Array.isArray(s[key]) ? (s[key].join(', ') || 'nobody') : s[key];
      }
      document.getElementById('t').textContent = new Date().toLocaleTimeString();
    } catch (e) { document.getElementById('t').textContent = 'server not reachable'; }
  }
  refresh();
  setInterval(refresh, 1000);   // live: update every second
</script>
</body></html>"""
