/*
 * crypto.js  -  End-to-end encryption (extra feature #2)
 * Author: Youanna
 *
 * Idea
 * ----
 * The phone encrypts the TEXT before sending and the receiving phone
 * decrypts it. The laptop (server) only ever sees scrambled text, so it
 * cannot read our chats - protocol rule 6.
 *
 * Only the "text" field is encrypted. id / from / to / seq stay readable,
 * because the server needs them to deliver, save and catch up.
 *
 * Method: AES (symmetric = same secret key on every phone), from the
 * CryptoJS library. We do not use the browser's built-in crypto
 * (crypto.subtle) because browsers only allow it on https or localhost,
 * and our phones open plain http://192.168.x.x:3000.
 *
 * Load order in index.html (Jolie):
 *     <script src="lib/crypto-js.js"></script>   <!-- the library, saved locally -->
 *     <script src="crypto.js"></script>          <!-- this file -->
 *     <script src="app.js"></script>
 *
 * How app.js uses it
 * ------------------
 *     // sending
 *     msg.text = ChatCrypto.encrypt(typedText);   // does nothing if the switch is off
 *     // receiving
 *     shownText = ChatCrypto.decrypt(msg.text);   // plain text passes through untouched
 *     // the on/off switch on the screen
 *     ChatCrypto.setEnabled(checkbox.checked);
 */

(function (global) {
  "use strict";

  // In the browser CryptoJS is a global (from lib/crypto-js.js);
  // in Node (our tests) we load it with require.
  const CryptoJS = global.CryptoJS || require("./lib/crypto-js.js");

  // The shared secret. Every phone uses the same one (that is what
  // "symmetric" means). The server never receives it.
  // Limitation (say this if asked): the key is written in the code, so
  // anyone who downloads the page has it. A real app would exchange keys
  // (e.g. Diffie-Hellman) - out of scope for this project.
  const SECRET_KEY = "CSEN503-team-secret-change-me";

  // Every encrypted text starts with this mark, so a receiving phone
  // knows whether to decrypt. That way phones with encryption ON and
  // OFF can still talk to each other.
  // ':' never appears in AES output (base64 uses only A-Z a-z 0-9 + / =),
  // so the mark can't be confused with real ciphertext.
  const PREFIX = "ENC:";

  let enabled = true; // Jolie's on/off switch changes this

  /** Turn plain text into scrambled text (or leave it if encryption is off). */
  function encrypt(text) {
    if (!enabled || typeof text !== "string") return text;
    // AES.encrypt with a passphrase adds a random "salt", so the SAME
    // word encrypted twice gives DIFFERENT results - nobody can spot
    // repeated messages by looking at the server.
    const cipher = CryptoJS.AES.encrypt(text, SECRET_KEY).toString();
    return PREFIX + cipher;
  }

  /** Turn scrambled text back into plain text. Plain text is returned as-is. */
  function decrypt(text) {
    if (!isEncrypted(text)) return text;
    try {
      const bytes = CryptoJS.AES.decrypt(text.slice(PREFIX.length), SECRET_KEY);
      const plain = bytes.toString(CryptoJS.enc.Utf8); // supports Arabic, emoji...
      // Wrong key or damaged text gives an empty string or an error.
      if (plain === "") return "[could not decrypt]";
      return plain;
    } catch (e) {
      return "[could not decrypt]";
    }
  }

  function isEncrypted(text) {
    return typeof text === "string" && text.startsWith(PREFIX);
  }

  function setEnabled(on) {
    enabled = !!on;
  }

  function isEnabled() {
    return enabled;
  }

  const ChatCrypto = { encrypt, decrypt, isEncrypted, setEnabled, isEnabled, PREFIX };

  // Browser: make it available to app.js as ChatCrypto (and short names).
  global.ChatCrypto = ChatCrypto;
  global.encrypt = encrypt;
  global.decrypt = decrypt;

  // Node (tests): allow require("../client/crypto.js")
  if (typeof module !== "undefined" && module.exports) module.exports = ChatCrypto;
})(typeof window !== "undefined" ? window : globalThis);
