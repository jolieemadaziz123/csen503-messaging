// jolie - saves the chats on the phone so a refresh doesn't lose them

// save: copy the important stuff into the browser's storage
function saveMemory() {
  try {
    localStorage.setItem("chat_" + myName, JSON.stringify({
      chats: chats,
      lastSeq: lastSeq,
      seenIds: [...dupFilter.seenIds]
    }));
  } catch (e) { }   // if storage doesn't work, just keep going
}

// load: after a refresh, put everything back
function loadMemory() {
  try {
    const saved = JSON.parse(localStorage.getItem("chat_" + myName));
    if (saved) {
      chats = saved.chats || {};
      lastSeq = saved.lastSeq || 0;
      dupFilter.seenIds = new Set(saved.seenIds || []);
    }
  } catch (e) { }   // nothing saved yet, that's fine
}