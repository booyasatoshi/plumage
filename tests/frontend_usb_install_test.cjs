const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const test = require("node:test");

function fixture(secure = true) {
  const registered = new Map();
  const context = {
    HTMLElement: class {attachShadow() {this.shadowRoot = {getElementById: () => ({})};}},
    customElements: {get: name => registered.get(name), define: (name, value) => registered.set(name, value)},
    location: {origin: "https://ha.example.test"}, window: {isSecureContext: secure}, URL, console,
  };
  vm.createContext(context);
  const code = fs.readFileSync("custom_components/plumage/frontend/plumage-usb-install.js", "utf8")
    .replace("export function openUsbInstaller", "function openUsbInstaller");
  vm.runInContext(code, context);
  const element = new (registered.get("plumage-usb-install"))();
  const calls = [], replies = [];
  const source = {postMessage: (message, origin) => replies.push({message, origin})};
  element._frame = {contentWindow: source}; element._sessionId = "bound-session"; element.isConnected = true;
  element.hass = {user: {is_admin: true}, callWS: async message => {calls.push(message); return {ok: true};}};
  return {element, calls, replies, source};
}

test("the host rejects messages from another origin or frame", async () => {
  const f = fixture();
  const data = {type: "thaw-installer:request", id: "1", method: "configuration", args: {}};
  await f.element._message({origin: "https://other.example.test", source: f.source, data});
  await f.element._message({origin: "https://ha.example.test", source: {}, data});
  assert.equal(f.calls.length, 0); assert.equal(f.replies.length, 0);
});

test("the verified frame receives a response only at its exact origin and bound session", async () => {
  const f = fixture();
  await f.element._message({origin: "https://ha.example.test", source: f.source,
    data: {type: "thaw-installer:request",id: 2,method: "save_receipt",
      args: {session_id: "forged",action: "cancel",receipt: {deviceWritesStarted: true}}}});
  assert.equal(f.calls.length, 1);
  assert.equal(f.calls[0].session_id, "bound-session");
  assert.equal(f.calls[0].action, "receipt");
  assert.equal(f.replies[0].origin, "https://ha.example.test");
  assert.equal(f.replies[0].message.type, "thaw-installer:response");
  assert.equal(f.replies[0].message.id, 2);
  assert.equal(f.element._active, true);
});

test("an insecure HA page explains HTTPS without creating a provisioning session", async () => {
  const f = fixture(false); let notice;
  f.element._notice = (...args) => {notice = args;};
  await f.element._start();
  assert.match(notice[0], /HTTPS/); assert.equal(f.calls.length, 0);
});

test("reset intent uses the bound session and protects an uncertain request", async () => {
  const f = fixture();
  let reject;
  f.element.hass.callWS = message => {
    f.calls.push(message);
    return new Promise((_resolve, fail) => {reject = fail;});
  };
  const pending = f.element._message({origin: "https://ha.example.test", source: f.source,
    data: {type: "thaw-installer:request", id: "reset-1", method: "reset_started",
      args: {serial: "09AB01AC441805VU", method: "google-usb-file", attemptId: "attempt"}}});
  assert.equal(f.calls[0].action, "reset_started");
  assert.equal(f.calls[0].session_id, "bound-session");
  assert.equal(f.element._active, true);
  reject(new Error("Connection lost before acknowledgement"));
  await pending;
  assert.equal(f.element._active, true);
  assert.match(f.replies[0].message.error, /Connection lost/);
});
