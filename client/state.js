// jolie - everything the phone needs to remember
// all my other files use these, so this file loads first

let myName = "";          // my name from login
let format = "json";      // choosing format "json" or "custom" (bars)
let encryptOn = false;    // encrypt switch on or off
let socket = null;        // the open line to the laptop
let currentChat = null;   // the chat open now (a name or "#group")
let chats = {};           // all chats, e.g. { "Laila": [ {from, text}, ... ] }
let unread = {};          // new messages per chat, e.g. { "Laila": 2 }
let onlineUsers = [];     // who's online now (from USERS)
let lastSeq = 0;          // biggest seq i got (for catch-up after offline)
let outbox = [];          // messages waiting while i'm offline
let dupFilter = new Protocol.DuplicateFilter();   // same msg not seen twice
