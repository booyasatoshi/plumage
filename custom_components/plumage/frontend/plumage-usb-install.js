// Authenticated Plumage host for the shared Thaw USB wizard. USB transport and
// installation remain in the signed Thaw web package, never in this module.
const REQUEST = "thaw-installer:request";
const RESPONSE = "thaw-installer:response";
const SESSION_KEY = "plumage.usb.install.session";
const ACTIONS = Object.freeze({
  bootstrap: "bootstrap", bind_device: "bind", configuration: "configuration",
  save_receipt: "receipt", new_attempt: "new_attempt", installed: "installed",
  enrollment: "status", cancel: "cancel",
});

class PlumageUsbInstall extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
    this._active = false;
    this._onMessage = event => this._message(event);
    this._beforeUnload = event => {
      if (!this._active) return;
      event.preventDefault(); event.returnValue = "";
    };
  }
  connectedCallback() {
    this.shadowRoot.innerHTML = `<style>
      :host{position:fixed;inset:0;z-index:1000;background:#102b39a8;display:grid;place-items:center;font-family:var(--primary-font-family,system-ui)}
      .dialog{background:var(--card-background-color,#fff);color:var(--primary-text-color,#17343e);width:min(1100px,96vw);height:min(94vh,1100px);border-radius:18px;overflow:hidden;display:flex;flex-direction:column;box-shadow:0 20px 70px #0004}
      header{display:flex;align-items:center;gap:12px;padding:13px 20px;border-bottom:1px solid var(--divider-color,#dde5e5)}
      h2{font-size:19px;margin:0;flex:1}button,a{font:600 14px system-ui;border:0;border-radius:8px;padding:10px 15px;cursor:pointer;background:var(--primary-color,#126b78);color:#fff;text-decoration:none}
      button:focus-visible,a:focus-visible{outline:3px solid #d69e35;outline-offset:3px}
      #body{flex:1;min-height:0;overflow:auto}iframe{display:block;width:100%;height:100%;border:0;background:#f5f7f5}
      .message{max-width:650px;margin:50px auto;padding:0 26px;line-height:1.6}p{color:var(--secondary-text-color,#526b73)}
      .message.busy h3::before{content:"";display:inline-block;width:17px;height:17px;margin-right:11px;vertical-align:-3px;border:3px solid #c6dcd8;border-top-color:var(--primary-color,#126b78);border-radius:50%;animation:usb-spin 1s linear infinite}
      @keyframes usb-spin{to{transform:rotate(360deg)}}
      @media(prefers-reduced-motion:reduce){.message.busy h3::before{animation:none}}
      #open[hidden],#new[hidden]{display:none}
      @media(max-width:650px){.dialog{width:100vw;height:100dvh;border-radius:0}}
    </style><section class="dialog" role="dialog" aria-modal="true" aria-labelledby="title">
      <header><h2 id="title">Set up a Nest over USB</h2><button id="new" hidden>Set up another Nest</button><a id="open" hidden>Open Nest</a><button id="close" aria-label="Close USB setup">Close</button></header>
      <div id="body"><div class="message busy" role="status" aria-busy="true"><h3>Preparing the installer</h3><p>Getting the verified Thaw wizard. Keep the Nest connected to this computer.</p></div></div>
    </section>`;
    this.shadowRoot.getElementById("close").onclick = () => this._close();
    this.shadowRoot.getElementById("new").onclick = () => this._start(true);
    this.shadowRoot.getElementById("open").onclick = event => {
      event.preventDefault();
      if (!this._entryId) return;
      this._active = false;
      history.pushState(null, "", `/plumage?entry=${encodeURIComponent(this._entryId)}`);
      window.dispatchEvent(new CustomEvent("location-changed", {detail: {replace: false}}));
      this._close();
    };
    window.addEventListener("message", this._onMessage);
    window.addEventListener("beforeunload", this._beforeUnload);
    this.shadowRoot.getElementById("close").focus();
    this._start();
  }
  disconnectedCallback() {
    window.removeEventListener("message", this._onMessage);
    window.removeEventListener("beforeunload", this._beforeUnload);
    this._frame = null;
  }
  _notice(title, detail, busy = false) {
    const section = document.createElement("div"); section.className = busy ? "message busy" : "message";
    section.ariaBusy = String(busy);
    const heading = document.createElement("h3"); heading.textContent = title;
    const text = document.createElement("p"); text.textContent = detail;
    section.append(heading, text); this.shadowRoot.getElementById("body").replaceChildren(section);
  }
  _savedSession() {
    try {
      const token = window.sessionStorage.getItem(`${SESSION_KEY}:${this.hass.user.id}`);
      return /^[0-9a-f]{32}$/.test(token || "") ? token : null;
    } catch { return null; }
  }
  _rememberSession(token) {
    try {
      const key = `${SESSION_KEY}:${this.hass.user.id}`;
      if (token) window.sessionStorage.setItem(key, token);
      else window.sessionStorage.removeItem(key);
    } catch { /* Enrollment also remains available from the authenticated server. */ }
  }
  async _start(fresh = false) {
    if (!this.hass?.user?.is_admin) {
      this._notice("Administrator access needed", "Sign in as a Home Assistant administrator to set up a Nest."); return;
    }
    if (!window.isSecureContext) {
      this._notice("Open Home Assistant over HTTPS", "Your browser requires a secure Home Assistant connection for USB setup. After HTTPS is enabled, open its HTTPS address and return to Set up a Nest over USB in Plumage."); return;
    }
    try {
      if (fresh) {
        this._rememberSession(null);
        this._active = false;
        this._frame = null;
        this._notice("Preparing a new setup", "Your previous verified installation will not be repeated.", true);
      }
      const token = fresh ? null : this._savedSession();
      const session = await this.hass.callWS({type: "plumage/usb_install", action: fresh ? "create" : "bootstrap",
        ...(token ? {session_id: token} : {})});
      if (!this.isConnected) return;
      if (!session?.session_id || typeof session.installer_url !== "string") throw new Error("The installer session was not prepared.");
      const url = new URL(session.installer_url, location.href);
      if (url.origin !== location.origin || !url.pathname.startsWith("/plumage_usb/")) throw new Error("The installer address was not verified.");
      this._sessionId = session.session_id;
      this._rememberSession(this._sessionId);
      this._active = session.enrollment?.status === "waiting" && session.enrollment?.verification?.installedFiles === true;
      this.shadowRoot.getElementById("new").hidden = !this._active;
      this._frame = document.createElement("iframe");
      this._frame.title = "Thaw Nest USB installation wizard";
      this._frame.allow = "usb; hid; serial";
      this._frame.referrerPolicy = "no-referrer";
      this.shadowRoot.getElementById("body").replaceChildren(this._frame);
      this._frame.src = url.href;
    } catch (error) {
      if (!fresh && this._savedSession() && /expired|belongs to another user/i.test(error.message || "")) {
        this._notice("Saved setup is no longer available", "This setup session has expired or belongs to another administrator. Your previous installation will not be repeated. Open a new wizard when you are ready.");
        const retry = document.createElement("button"); retry.textContent = "Start new setup";
        retry.onclick = () => this._start(true);
        this.shadowRoot.getElementById("body").firstElementChild.append(retry);
      } else this._notice("Could not prepare USB setup", error.message || "The verified installer could not be loaded. Try again from Plumage.");
    }
  }
  async _message(event) {
    if (event.origin !== location.origin || event.source !== this._frame?.contentWindow) return;
    const request = event.data;
    if (!request || request.type !== REQUEST || !Object.hasOwn(ACTIONS, request.method)) return;
    const validId = (typeof request.id === "string" && request.id.length > 0 && request.id.length <= 100) ||
      (Number.isSafeInteger(request.id) && request.id > 0 && request.id <= 1_000_000_000);
    if (!validId) return;
    const args = request.args ?? {};
    if (typeof args !== "object" || Array.isArray(args) || JSON.stringify(args).length > 262144) return;
    try {
      const result = await this.hass.callWS({type: "plumage/usb_install", action: ACTIONS[request.method], session_id: this._sessionId, payload: args});
      if (!this.isConnected || event.source !== this._frame?.contentWindow) return;
      if (request.method === "save_receipt" && args.receipt?.deviceWritesStarted) this._active = true;
      if (request.method === "installed") this._active = true;
      if (result?.entry_id && ["added", "complete", "enrolled"].includes(result.status)) {
        this._active = false; this._entryId = result.entry_id;
        this._rememberSession(null);
        this.shadowRoot.getElementById("new").hidden = true;
        this.shadowRoot.getElementById("title").textContent = "Nest added to Plumage";
        const link = this.shadowRoot.getElementById("open"); link.hidden = false;
        link.href = `/plumage?entry=${encodeURIComponent(this._entryId)}`;
        this.dispatchEvent(new CustomEvent("plumage-usb-enrolled", {detail: {entry_id: this._entryId},bubbles: true,composed: true}));
      }
      event.source.postMessage({type: RESPONSE, id: request.id, result}, event.origin);
    } catch (error) {
      if (this.isConnected && event.source === this._frame?.contentWindow)
        event.source.postMessage({type: RESPONSE, id: request.id, error: error.message || "Home Assistant could not complete this setup step."}, event.origin);
    }
  }
  _close() {
    if (this._active && !confirm("The Nest setup is still in progress. Keep this page open until Plumage confirms completion. Close it anyway?")) return;
    if (this._sessionId && !this._active && !this._entryId) {
      this.hass.callWS({type: "plumage/usb_install",action: "cancel",session_id: this._sessionId}).catch(() => {});
      this._rememberSession(null);
    }
    this.dispatchEvent(new Event("plumage-usb-closed")); this.remove();
  }
}

if (!customElements.get("plumage-usb-install")) customElements.define("plumage-usb-install", PlumageUsbInstall);

export function openUsbInstaller(hass) {
  const current = document.querySelector("plumage-usb-install");
  if (current) { current.hass = hass; return current; }
  const element = document.createElement("plumage-usb-install"); element.hass = hass;
  document.body.append(element); return element;
}
