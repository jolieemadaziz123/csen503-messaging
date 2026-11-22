/*
 * protocol.js  (Laila)  --  the SAME two formats as the Python protocol/ folder, for the phone page.
 *
 * Load it in index.html BEFORE app.js:
 *     <script src="/protocol.js"></script>
 * Then use the global object `Protocol`:
 *     const text = Protocol.encode(msg, "json");     // dictionary -> text
 *     const msg  = Protocol.decode(text, "custom");  // text -> dictionary
 *
 * A message is a plain JavaScript object with the field names from PROTOCOL.md:
 *     { type: "MSG", id: "a1b2c3d4", from: "Jolie", to: "Laila", seq: 0, text: "hi" }
 */
const Protocol = (function () {

  // ---------- helpers that build each message type ----------

  // Unique code (8 characters) made by the SENDER; used for ACKs and ignoring duplicates.
  function newId() {
    let id = "";
    for (let i = 0; i < 8; i++) id += Math.floor(Math.random() * 16).toString(16);
    return id;
  }

  // A normal chat message. seq is 0 until the server saves it and gives it a number.
  function makeMsg(from, to, text, id, seq) {
    return { type: "MSG", id: id || newId(), from: from, to: to,
             seq: seq || 0, text: text };
  }
  // "Got it" reply for message `id`.
  function makeAck(id, from) { return { type: "ACK", id: id, from: from }; }
  // Sent right after connecting: "the last message I saw was number lastSeq".
  function makeSync(from, lastSeq) { return { type: "SYNC", from: from, last_seq: lastSeq }; }
  // Who is online.
  function makeUsers(users) { return { type: "USERS", users: users }; }
  // Create a group (name must start with #).
  function makeGroup(from, name, members) {
    return { type: "GROUP", from: from, name: name, members: members };
  }

  // ---------- FORMAT 1: JSON ----------
  const json = {
    encode: function (msg) { return JSON.stringify(msg); },
    decode: function (text) {
      let msg;
      try { msg = JSON.parse(text); }
      catch (e) { throw new Error("bad JSON: " + e.message); }
      if (typeof msg !== "object" || msg === null || !("type" in msg))
        throw new Error("JSON message has no 'type'");
      return msg;
    }
  };

  // ---------- FORMAT 2: our own format, separated by bars | ----------
  //   MSG | id | from | to | seq | text
  //   ACK | id | from
  //   SYNC | from | last_seq
  //   USERS | names separated by ;
  //   GROUP | from | group name | members separated by ;

  // Cut `line` at the FIRST n bars only. Returns n+1 parts; the last part keeps
  // any extra bars. (JavaScript's split("|", n) would THROW AWAY the rest, so we do it by hand.)
  function splitFirst(line, n) {
    const parts = [];
    let rest = line;
    for (let i = 0; i < n; i++) {
      const bar = rest.indexOf("|");
      if (bar === -1) throw new Error("broken line: " + line);
      parts.push(rest.slice(0, bar));
      rest = rest.slice(bar + 1);
    }
    parts.push(rest);
    return parts;
  }

  // Turn "12" into the number 12; refuse anything that is not a whole number.
  function toInt(s, line) {
    const n = Number(s);
    if (s === "" || !Number.isInteger(n)) throw new Error("broken line: " + line);
    return n;
  }

  const custom = {
    encode: function (msg) {
      switch (msg.type) {
        case "MSG":   return ["MSG", msg.id, msg.from, msg.to, String(msg.seq), msg.text].join("|");
        case "ACK":   return ["ACK", msg.id, msg.from].join("|");
        case "SYNC":  return ["SYNC", msg.from, String(msg.last_seq)].join("|");
        case "USERS": return "USERS|" + msg.users.join(";");
        case "GROUP": return ["GROUP", msg.from, msg.name, msg.members.join(";")].join("|");
        default: throw new Error("unknown message type: " + msg.type);
      }
    },
    decode: function (line) {
      const type = line.split("|")[0];   // the type is everything before the first bar
      let p;
      switch (type) {
        case "MSG":
          p = splitFirst(line, 5);       // cut ONLY 5 bars: the text keeps its own bars
          return { type: "MSG", id: p[1], from: p[2], to: p[3],
                   seq: toInt(p[4], line), text: p[5] };
        case "ACK":
          p = line.split("|");
          if (p.length !== 3) throw new Error("broken line: " + line);
          return { type: "ACK", id: p[1], from: p[2] };
        case "SYNC":
          p = line.split("|");
          if (p.length !== 3) throw new Error("broken line: " + line);
          return { type: "SYNC", from: p[1], last_seq: toInt(p[2], line) };
        case "USERS":
          p = splitFirst(line, 1);
          return { type: "USERS", users: p[1] === "" ? [] : p[1].split(";") };
        case "GROUP":
          p = line.split("|");
          if (p.length !== 4) throw new Error("broken line: " + line);
          return { type: "GROUP", from: p[1], name: p[2],
                   members: p[3] === "" ? [] : p[3].split(";") };
        default:
          throw new Error("unknown message type: " + type);
      }
    }
  };

  const FORMATS = { json: json, custom: custom };

  // The two main functions. fmt is "json" or "custom".
  function encode(msg, fmt) { return FORMATS[fmt || "json"].encode(msg); }
  function decode(text, fmt) { return FORMATS[fmt || "json"].decode(text); }

  // ---------- duplicate filter (same idea as dedup.py) ----------
  // Remembers the ids already received, so a resent copy is ignored.
  // Remember: even for a duplicate, still send the ACK again!
  class DuplicateFilter {
    constructor() { this.seenIds = new Set(); }
    isDuplicate(id) {
      if (this.seenIds.has(id)) return true;
      this.seenIds.add(id);
      return false;
    }
  }

  return { newId, makeMsg, makeAck, makeSync, makeUsers, makeGroup,
           encode, decode, DuplicateFilter };
})();

// Lets us test this file with Node on a laptop. The browser ignores this line.
if (typeof module !== "undefined") module.exports = Protocol;
