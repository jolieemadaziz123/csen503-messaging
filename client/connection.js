// jolie - connection.js
// this file: connects the phone to the laptop, sends messages,
// and reconnects by itself if the wifi drops

// ---------- 1. the join button ----------
// runs when you press join on the login screen
function login() {
  // read the name from the box (trim = remove spaces at the ends)
  myName = document.getElementById("nameBox").value.trim();
  // no name typed? stop here, don't join
  if (myName === "") return;

  // read which format was picked (json or custom)
  format = document.getElementById("formatPick").value;
  // make the switch on the next screen show the same format
  document.getElementById("formatSwitch").value = format;
  // write my name in the top bar
  document.getElementById("meLabel").textContent = myName;

  loadMemory();     // bring back my old chats if i refreshed (storage.js)
  showContacts();   // move to the contacts screen (contacts.js)
  connect();        // open the line to the laptop (below)
}

// ---------- 2. open the line (websocket) ----------
function connect() {
  // the address looks like: ws://192.168.1.5:3000/ws?name=Jolie&format=json
  // ws:// = websocket, a line that stays open both ways
  // location.host = the laptop address i typed in the browser
  // after ? = telling the server my name and my format
  socket = new WebSocket("ws://" + location.host + "/ws?name=" + myName + "&format=" + format);

  // the browser runs these 3 by itself when something happens:

  // (a) the line opened
  socket.onopen = function () {
    setStatus(true);   // green dot
    // SYNC = "the last message i saw was number lastSeq, send me what i missed"
    send(Protocol.makeSync(myName, lastSeq));
    // send the messages that waited while i was offline
    const waiting = outbox;   // take them out
    outbox = [];              // empty the outbox first (in case the line drops again)
    waiting.forEach(send);    // send each one
  };

  // (b) a message arrived from the laptop
  socket.onmessage = function (event) {
    try {
      // event.data = the text that arrived
      // decode (laila's) turns the text into a message, handle (receive.js) deals with it
      handle(Protocol.decode(event.data, format));
    } catch (e) {
      // a broken message -> skip it and write it in the console, don't crash
      console.log("could not read:", event.data, e.message);
    }
  };

  // (c) the line closed (wifi dropped or server stopped)
  socket.onclose = function () {
    setStatus(false);            // grey dot
    setTimeout(connect, 2000);   // try again after 2 seconds (2000 ms) - no refresh needed
  };
}

// ---------- 3. sending ----------
// every file sends through here
function send(msg) {
  if (socket && socket.readyState === WebSocket.OPEN) {
    // line is open: turn the message into text (laila's encode) and send it
    socket.send(Protocol.encode(msg, format));
  } else {
    // line is down: keep it in the outbox, it goes when we reconnect (no loss)
    outbox.push(msg);
  }
}

// ---------- 4. the dot ----------
// true -> "dot on" (green), false -> "dot off" (grey)
function setStatus(connected) {
  document.getElementById("statusDot").className = "dot " + (connected ? "on" : "off");
}