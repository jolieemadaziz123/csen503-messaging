// jolie - chat.js
// this file: one conversation.
// opening a chat, adding messages to it, drawing the bubbles, and the send button

// ---------- 1. open a chat ----------
// runs when you tap a name in the contact list
function openChat(name) {
  currentChat = name;    // remember who i'm talking to now
  unread[name] = 0;      // i'm reading this chat, so the unread number goes back to 0
  // write the person's name in the top bar of the chat screen
  document.getElementById("chatTitle").textContent = name;
  showScreen("chat");    // hide the contacts screen, show the chat screen (contacts.js)
  drawMessages();        // draw the old messages of this chat
}

// ---------- 2. add one message to a chat ----------
// used when i send a message AND when a message arrives (receive.js)
function addToChat(chatName, item) {
  // first message with this person? make an empty list for them
  // (! means "not": "if this chat does not exist yet")
  if (!chats[chatName]) chats[chatName] = [];
  // put the message at the end of that chat's list
  chats[chatName].push(item);
  // if this chat is open on the screen, redraw it so the new bubble shows
  // (if it's not open, the message is saved and shows when i open the chat)
  if (chatName === currentChat) drawMessages();
}

// ---------- 3. draw the bubbles ----------
function drawMessages() {
  // find the empty box where bubbles go (from index.html)
  const box = document.getElementById("messages");
  // clear it, then draw all the messages again from the start
  box.innerHTML = "";

  // go through every message in the open chat, one by one
  // (|| [] = if the chat has no messages yet, use an empty list)
  for (const m of chats[currentChat] || []) {
    // make one bubble
    const div = document.createElement("div");
    // did i send it? -> "mine" (right, blue). someone else? -> "theirs" (left, white)
    div.className = "bubble " + (m.from === myName ? "mine" : "theirs");

    // in a group chat (name starts with #), write who sent it above their bubble
    if (currentChat.startsWith("#") && m.from !== myName) {
      const who = document.createElement("small");
      who.textContent = m.from;
      div.append(who);
    }

    // put the message text in the bubble as PLAIN text
    // (so if someone types html code, it shows as text and doesn't run)
    div.append(document.createTextNode(m.text));
    // add the bubble to the box
    box.append(div);
  }

  // scroll to the bottom so the newest message is visible
  box.scrollTop = box.scrollHeight;
}

// ---------- 4. the send button ----------
// runs when you press send (or enter)
function sendMessage() {
  // read what i typed (trim = remove spaces at the ends)
  const box = document.getElementById("textBox");
    const text = box.value;
  // nothing typed (only spaces / empty lines), or no chat open? stop, don't send
  // i check with trim() but send the text exactly as typed (spaces and new lines kept)
  if (text.trim() === "" || currentChat === null) return;

  // build the message with laila's makeMsg:
  //   { type: "MSG", id: (new random id), from: me, to: currentChat, seq: 0, text }
  // seq is 0 because the server gives the real number when it saves it
  // lock = encrypt the text if the encrypt switch is on (settings.js)
  const msg = Protocol.makeMsg(myName, currentChat, lock(text));

  // remember my own message id, so if the server sends it back to me
  // (for example in catch-up after offline), it doesn't show twice
  dupFilter.isDuplicate(msg.id);

  // show my bubble right away with the normal text (not the encrypted one)
  addToChat(currentChat, { from: myName, text: text });

  send(msg);         // send it to the laptop, or keep it in the outbox if offline (connection.js)
  saveMemory();      // save the chats on the phone (storage.js)
  box.value = "";    // empty the text box for the next message
}