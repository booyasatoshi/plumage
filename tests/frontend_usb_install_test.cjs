const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const test = require("node:test");

function fixture(secure = true) {
  const registered = new Map();
  const storage = new Map();
  const context = {
    HTMLElement: class {attachShadow() {this.shadowRoot = {getElementById: () => ({})};}},
    customElements: {get: name => registered.get(name), define: (name, value) => registered.set(name, value)},
    location: {origin: "https://ha.example.test", href: "https://ha.example.test/plumage"},
    window: {isSecureContext: secure, sessionStorage: {
      getItem: key => storage.get(key) ?? null, setItem: (key, value) => storage.set(key, value), removeItem: key => storage.delete(key),
    }},
    document: {createElement: () => ({})}, URL, console,
  };
  vm.createContext(context);
  const code = fs.readFileSync("custom_components/plumage/frontend/plumage-usb-install.js", "utf8")
    .replace("export function openUsbInstaller", "function openUsbInstaller");
  vm.runInContext(code, context);
  const element = new (registered.get("plumage-usb-install"))();
  const calls = [], replies = [];
  const source = {postMessage: (message, origin) => replies.push({message, origin})};
  element._frame = {contentWindow: source}; element._sessionId = "bound-session"; element.isConnected = true;
  element.hass = {user: {is_admin: true, id: "owner"}, callWS: async message => {calls.push(message); return {ok: true};}};
  return {element, calls, replies, source, storage};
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

test("the host ignores the removed reset action", async () => {
  const f = fixture();
  await f.element._message({origin: "https://ha.example.test", source: f.source,
    data: {type: "thaw-installer:request", id: "reset-1", method: "reset_started",
      args: {serial: "09AB01AC441805VU", method: "google-usb-file", attemptId: "attempt"}}});
  assert.equal(f.calls.length, 0);
  assert.equal(f.replies.length, 0);
  assert.equal(f.element._active, false);
});

test("reopening a saved session bootstraps enrollment and stores only its token", async () => {
  const f = fixture();
  const token = "a".repeat(32);
  f.element._rememberSession(token);
  f.element.shadowRoot.getElementById = () => ({replaceChildren() {}});
  f.element.hass.callWS = async message => {
    f.calls.push(message);
    return {session_id: token, installer_url: "/plumage_usb/verified/web/index.html",
      enrollment: {status: "waiting", verification: {installedFiles: true}}};
  };
  await f.element._start();
  assert.equal(f.calls.length, 1);
  assert.equal(f.calls[0].action, "bootstrap");
  assert.equal(f.calls[0].session_id, token);
  assert.equal(f.element._active, true);
  assert.deepEqual([...f.storage], [["plumage.usb.install.session:owner", token]]);
});

test("Wi-Fi credentials have no host bridge action", async () => {
  const f = fixture();
  await f.element._message({origin: "https://ha.example.test", source: f.source,
    data: {type: "thaw-installer:request", id: "wifi-1", method: "configure_wifi",
      args: {ssid: "private-network", password: "private-password"}}});
  assert.equal(f.calls.length, 0);
  assert.equal(f.replies.length, 0);
  assert.equal(f.storage.size, 0);
});

test("an expired token offers explicit new setup without automatically replaying installation", async () => {
  const f = fixture();
  const oldToken = "b".repeat(32), newToken = "c".repeat(32);
  f.element._rememberSession(oldToken);
  let notice, retry;
  f.element._notice = (...args) => {notice = args;};
  f.element.shadowRoot.getElementById = () => ({replaceChildren() {}, firstElementChild: {append(button) {retry = button;}}});
  f.element.hass.callWS = async message => {
    f.calls.push(message);
    if (message.session_id === oldToken) throw new Error("This installation session has expired or belongs to another user");
    return {session_id: newToken, installer_url: "/plumage_usb/verified/web/index.html", enrollment: {status: "ready"}};
  };
  await f.element._start();
  assert.match(notice[0], /no longer available/);
  assert.equal(f.calls.length, 1);
  assert.equal(retry.textContent, "Start new setup");
  await retry.onclick();
  assert.equal(f.calls.length, 2);
  assert.equal(f.calls[1].action, "create");
  assert.equal(f.calls[1].session_id, undefined);
  assert.equal(f.element._savedSession(), newToken);
  assert.equal(f.element._active, false);
});
