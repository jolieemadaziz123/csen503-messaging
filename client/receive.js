// jolie - receive.js
// this file: what happens when something arrives from the laptop.
// connection.js turns the text into a message (laila's decode),
// then calls handle(msg) here.
//
// 3 types can arrive:
//   USERS = who's online now
//   GROUP = someone added me to a group
//   MSG   = a chat message (5 steps below)

function handle(msg) {

  // ========== USERS: the list of who's online ==========
  // the server sends this every time someone joins or leaves
  if (msg.type === "USERS") {
    onlineUsers = msg.users;   // save the new list (state.js)
    drawContacts();            // redraw the contacts so the green/grey dots update (contacts.js)
  }

  // ========== GROUP: someone added me to a group ==========
  else if (msg.type === "GROUP") {
    // no chat for this group yet? make an empty one,
    // so the group shows up in my contact list
    if (!chats[msg.name]) chats[msg.name] = [];
    saveMemory();      // save on the phone (storage.js)
    drawContacts();    // show the group in the list
  }

  // ========== MSG: a chat message ==========
  else if (msg.type === "MSG") {

    // ----- step 1: say "got it" (ACK) -----
    // tells the server the message arrived, so it stops resending it.
    // i send it EVEN if this is a copy: a copy means my last ACK got lost,
    // and without a new ACK the server would keep resending forever.
    // (no ACK for my own messages)
    if (msg.from !== myName) send(Protocol.makeAck(msg.id, myName));

    // ----- step 2: remember the biggest seq number -----
    // seq = the number the server gave this message (1, 2, 3...)
    // after being offline i tell the server "send me everything after lastSeq"
    if (msg.seq > lastSeq) lastSeq = msg.seq;

    // ----- step 3: is it a copy? -----
    // dupFilter remembers every id i already saw.
    // seen before -> it's a copy -> ignore it (no duplicates)
    if (dupFilter.isDuplicate(msg.id)) {
      saveMemory();   // still save, because lastSeq may have changed
      return;         // stop here, don't show it again
    }

    // ----- step 4: which chat does it go in? -----
    let chatName;
    if (msg.to.startsWith("#")) {
      chatName = msg.to;        // group message -> the group's chat (e.g. "#team")
    } else if (msg.from === myName) {
      chatName = msg.to;        // my own message coming back in catch-up -> chat with who i sent it to
    } else {
      chatName = msg.from;      // someone wrote to me -> chat with them
    }

    // ----- step 5: show it -----
    // unlock = decrypt the text if it was encrypted (settings.js)
    addToChat(chatName, { from: msg.from, text: unlock(msg.text) });   // (chat.js)

    // that chat isn't open right now? add 1 to its unread number
    // (|| 0 = if there's no number yet, start from 0)
         // count it as unread only if someone ELSE sent it and that chat isn't open
    // (my own messages coming back in catch-up are not "new" for me)
    if (chatName !== currentChat && msg.from !== myName) {
      unread[chatName] = (unread[chatName] || 0) + 1;
    }

    saveMemory();     // save on the phone
    drawContacts();   // update the list so the unread number shows
  }
}
