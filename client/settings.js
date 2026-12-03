// jolie - settings.js
// this file: the extra buttons on the contacts screen
//   1. the format switch (json / bars)
//   2. encryption (lock before sending, unlock when receiving)
//   3. creating a group

// ========== 1. the format switch ==========
// runs when you change the json / bars dropdown (index.html)
function switchFormat(newFormat) {
  format = newFormat;   // remember the new format (state.js)
  // the server learns my format from the connection address (?format=...),
  // so to change it i have to close the line and connect again.
  // onclose = null: skip the normal "reconnect after 2 seconds",
  // otherwise i'd end up with 2 connections
  socket.onclose = null;
  socket.close();       // close the old line
  connect();            // open a new one right away with the new format (connection.js)
}

// ========== 2. encryption ==========
// encrypt and decrypt come from youanna's crypto.js.
// typeof ... === "function" checks that her file is loaded.
// if it's not there yet, the app still works, just without encryption.

// lock: before sending. encrypt only if the encrypt box is ticked
function lock(text) {
  if (encryptOn && typeof encrypt === "function") return encrypt(text);
  return text;   // switch off (or no crypto.js) -> send it as it is
}

// unlock: when receiving. ALWAYS try to decrypt,
// because the message doesn't say if it was encrypted or not
function unlock(text) {
  if (typeof decrypt === "function") {
    try {
      const plain = decrypt(text);
      if (plain) return plain;   // it worked -> it was encrypted, show the real text
    } catch (e) { }              // it failed -> it wasn't encrypted
  }
  return text;   // keep the text as it is
}

// ========== 3. create a group ==========
// runs when you press "create group" (index.html)
function createGroup() {
  // read the group name
  let name = document.getElementById("groupName").value.trim();
  // read the members: "Hala, Laila" -> ["Hala", "Laila"]
  //   split(",")  = cut at every comma
  //   map(trim)   = remove spaces around each name
  //   filter      = drop empty bits (e.g. if there's an extra comma)
  const members = document.getElementById("groupMembers").value
    .split(",").map(s => s.trim()).filter(s => s !== "");

  // no name or no members? stop
  if (name === "" || members.length === 0) return;
  // rule from PROTOCOL.md: group names start with #
  if (!name.startsWith("#")) name = "#" + name;
  // i'm in my own group too
  if (!members.includes(myName)) members.push(myName);

  // laila's makeGroup builds the GROUP message, then send it to the server
  send(Protocol.makeGroup(myName, name, members));

  // make an empty chat for the group so it shows in my list right away
  if (!chats[name]) chats[name] = [];
  saveMemory();
  drawContacts();

  // empty the two boxes
  document.getElementById("groupName").value = "";
  document.getElementById("groupMembers").value = "";
  // ========== 4. the encrypt switch ==========
// runs when you tick or untick "Encrypt" (index.html)
// asks for the shared password ON the phone, so the key never goes through the laptop
function toggleEncrypt(box) {
  if (box.checked) {
    const key = prompt("Shared password (same on every phone):");
    if (!key) { box.checked = false; return; }   // cancelled -> stay off
    setKey(key);                                  // youanna's crypto.js
  }
  encryptOn = box.checked;
}
}