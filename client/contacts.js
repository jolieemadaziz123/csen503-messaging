// jolie - switching screens + drawing the people list

// show one screen, hide the other two
function showScreen(id) {
  for (const s of ["login", "contacts", "chat"]) {
    document.getElementById(s).classList.toggle("hidden", s !== id);
  }
}

// go to the contacts screen
function showContacts() {
  currentChat = null;   // no chat open now
  showScreen("contacts");
  drawContacts();
}

// draw the list: everyone online + everyone i already chatted with
function drawContacts() {
  const list = document.getElementById("contactList");
  list.innerHTML = "";   // empty it, then draw again from the start
  const names = new Set([...onlineUsers, ...Object.keys(chats)]);
  names.delete(myName);  // i'm not in my own list

  for (const name of names) {
    const li = document.createElement("li");

    // dot: green if online (groups are always green)
    const dot = document.createElement("span");
    const online = name.startsWith("#") || onlineUsers.includes(name);
    dot.className = "dot " + (online ? "on" : "off");

    // the name
    const label = document.createElement("span");
    label.textContent = name;
    li.append(dot, label);

    // unread number, only if there are new messages
    if (unread[name] > 0) {
      const badge = document.createElement("span");
      badge.className = "badge";
      badge.textContent = unread[name];
      li.append(badge);
    }

    // tap the row -> open that chat
    li.onclick = () => openChat(name);
    list.append(li);
  }
}
