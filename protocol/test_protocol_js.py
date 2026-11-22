"""
test_protocol_js.py  (Laila)
Checks that protocol.js (JavaScript) and our Python formats understand EACH OTHER.
Needs Node.js installed:  node --version
Run from the project folder with:   python -m protocol.test_protocol_js
"""
import json, os, subprocess, tempfile
from . import encode
from .messages import make_msg, make_ack, make_sync, make_users, make_group

HERE = os.path.dirname(os.path.abspath(__file__))

examples = [
    make_msg("Jolie", "Laila", "hi", msg_id="a1b2"),
    make_msg("Jolie", "Laila", "a|b, c; {weird} \"quotes\" | end", msg_id="c3d4", seq=7),
    make_ack("a1b2", "Laila"),
    make_sync("Laila", 6),
    make_users(["Jolie", "Laila"]),
    make_users([]),
    make_group("Jolie", "#team", ["Hala", "Laila", "Youanna"]),
]
# Python writes every example in both formats; JavaScript must read them all
# and must write the "custom" ones exactly the same.
data = [{"msg": m, "json": encode(m, "json"), "custom": encode(m, "custom")} for m in examples]

js = r"""
const P = require(process.argv[2]);
const data = JSON.parse(require("fs").readFileSync(process.argv[3], "utf8"));
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
for (const d of data) {
  if (!same(P.decode(d.json, "json"), d.msg))     throw new Error("JS cannot read Python JSON: " + d.json);
  if (!same(P.decode(d.custom, "custom"), d.msg)) throw new Error("JS cannot read Python bars: " + d.custom);
  if (P.encode(d.msg, "custom") !== d.custom)     throw new Error("JS bars differ from Python: " + d.custom);
  if (!same(JSON.parse(P.encode(d.msg, "json")), d.msg)) throw new Error("JS JSON differs: " + d.json);
}
const f = new P.DuplicateFilter();
if (f.isDuplicate("x") !== false || f.isDuplicate("x") !== true) throw new Error("dedup broken");
if (P.newId().length !== 8) throw new Error("newId broken");
try { P.decode("MSG|a|b", "custom"); throw new Error("should fail"); } catch (e) { if (e.message === "should fail") throw e; }
console.log("JavaScript and Python understand each other: " + data.length + " messages x 2 formats ok.");
"""
with tempfile.TemporaryDirectory() as tmp:
    data_path = os.path.join(tmp, "data.json")
    js_path = os.path.join(tmp, "check.js")
    open(data_path, "w", encoding="utf-8").write(json.dumps(data))
    open(js_path, "w", encoding="utf-8").write(js)
    result = subprocess.run(["node", js_path, os.path.join(HERE, "protocol.js"), data_path],
                            capture_output=True, text=True)
    print(result.stdout.strip() or result.stderr.strip())
    assert result.returncode == 0
