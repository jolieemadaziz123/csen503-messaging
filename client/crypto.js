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
  // The browser has no "require", so we only call it when it exists -
  // otherwise this line would crash the whole page.
  const CryptoJS =
    global.CryptoJS ||
    (typeof require === "function" ? require("./lib/crypto-js.js") : null);

  // The shared secret. Every phone uses the same one (that is what
  // "symmetric" means). The server never receives it.
  // The key is the password the user types when she ticks "Encrypt"
  // (see setKey below). It is NOT written in the code: it starts as null,
  // and without a password nothing can be encrypted.
  // Limitation (say this if asked): the friends must agree on the password
  // outside the app (e.g. say it out loud). A real app would exchange keys
  // automatically (e.g. Diffie-Hellman) - out of scope for this project.
  // `let` (not const) because setKey() replaces it.
  let SECRET_KEY = null;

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
    if (SECRET_KEY === null) return text; // no password typed yet -> cannot encrypt
    // AES.encrypt with a passphrase adds a random "salt", so the SAME
    // word encrypted twice gives DIFFERENT results - nobody can spot
    // repeated messages by looking at the server.
    const cipher = CryptoJS.AES.encrypt(text, SECRET_KEY).toString();
    return PREFIX + cipher;
  }

  /** Turn scrambled text back into plain text. Plain text is returned as-is. */
  function decrypt(text) {
    if (!isEncrypted(text)) return text;
    if (SECRET_KEY === null) return "[could not decrypt]"; // no password typed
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

  /** Use the password the user typed as the shared key.
   *  Both phones must type the SAME password, or they cannot read each
   *  other (they will see "[could not decrypt]").
   *  An empty password is ignored, so the old key stays. */
  function setKey(key) {
    if (typeof key === "string" && key.trim() !== "") {
      SECRET_KEY = key.trim();
      return true;
    }
    return false;
  }

  const ChatCrypto = { encrypt, decrypt, isEncrypted, setEnabled, isEnabled, setKey, PREFIX };

  // Browser: make it available to app.js as ChatCrypto (and short names).
  global.ChatCrypto = ChatCrypto;
  global.encrypt = encrypt;
  global.decrypt = decrypt;
  global.setKey = setKey; // Jolie's settings.js calls setKey(password)

  // Node (tests): allow require("../client/crypto.js")
  if (typeof module !== "undefined" && module.exports) module.exports = ChatCrypto;
})(typeof window !== "undefined" ? window : globalThis);
