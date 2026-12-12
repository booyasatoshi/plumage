// Focused editor regressions; no browser/network/device commands.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
let Panel;
const context = { console, HTMLElement: class {}, customElements: { define: (_name, cls) => { Panel = cls; } }, window: {}, document: { hidden: false }, URL, URLSearchParams, Date, Map, Set, setTimeout, clearTimeout, requestAnimationFrame: (fn) => fn() };
vm.runInNewContext(fs.readFileSync('custom_components/plumage/frontend/plumage-panel.js', 'utf8') + '\nglobalThis.THERMO_ID=THERMO;', context);
const THERMO = context.THERMO_ID;
function fixture(extra = {}) {
 const p = Object.create(Panel.prototype);
 const options = { entities: ['light.one', 'climate.other'], thermostat: 1, wake: 'thermostat', show_thermostat: true, room_sensor: 'sensor.room', ...extra };
 p._thermostats = [{ entry_id: 'nest', serial: 'unit', name: 'Coffee table', options, loaded: true, climate: 'climate.nest', thermostat_status: { mode: 'heat', action: 'idle' } }];
 p._index = 0; p._sel = 0; p._gface = null; p._statusEpoch = 0; p._seen = {};
 p._hass = { states: {}, connection: { connected: true }, callWS: async () => { throw Error('Unexpected network call'); }, callService: () => { throw Error('Native heating changed'); } };
 p._render = () => {}; p._refreshMetadata = () => {}; p._flash = () => {}; p._limitsFor = () => ({}); p._roomsFor = (_ids, d = p._draft) => d.rooms; p._facesOf = () => ({}); p._pinWrong = () => null;
 p._heatControl = () => ''; p._wwn = () => ''; p._roomTemperatureSection = () => '<room-source/>';
 p._reset(); return p;
}
(async () => {
 for (const use of [undefined, 'controller', 'thermostat', 'unassigned']) {
  const p = fixture(use ? { device_use: use } : {});
  assert.equal(p._cardIndices().length, 3); assert.equal(p._draft.order[1], THERMO); assert.equal(p._thermoShown(), true);
  assert.match(p._role(), /room-source/); assert.match(p._wakeTab(), /value="thermostat"/);
  const requests = []; p._acceptStatus = () => false; p._hass.callWS = async request => { requests.push(request); return request.type === 'plumage/save' ? { options: p._current.options } : {}; };
  await p._refresh(); await p._save();
  assert.equal(requests[0].climate, 'climate.nest'); assert.equal(Object.hasOwn(requests[0], 'device_use'), false);
  assert.equal(requests[1].wake, 'thermostat'); assert.equal(requests[1].room_sensor, 'sensor.room'); assert.equal(requests[1].thermostat, 1);
  assert.equal(requests[1].show_thermostat, true); assert.equal(Object.hasOwn(requests[1], 'device_use'), false);
 }
 const diagnostic = fixture({ device_use: 'controller' });
 diagnostic._current.hardware = { backplate_attached: true, hvac_wiring_detected: false, equipment_type: null, usb_power: false, backplate_input_voltage: null, hardware_evidence: { backplate_attached: { source: 'logical detect', reason: 'observed' }, hvac_wiring_detected: { source: 'fresh native wires', reason: 'no wire bits' } } };
 const hardware = diagnostic._hardwareSection(); assert.match(hardware, /Attached/); assert.match(hardware, /No wires detected/); assert.match(hardware, /VBUS not detected/); assert.match(hardware, /Unknown/); assert.match(hardware, /fresh native wires/); assert.doesNotMatch(hardware, /0\.00 V/);
 const hidden = fixture({ device_use: 'controller', show_thermostat: false }); assert.equal(hidden._thermoShown(), false);
 const empty = fixture({ device_use: 'controller', entities: [] }); assert.equal(empty._cardIndices().length, 1); assert.equal(empty._draft.order[0], THERMO);
 // Every page uses the same fixed top slot; full render retains content scroll.
 for (const tab of ['cards', 'display', 'notify', 'device']) {
  const p = fixture({ device_use: 'controller' }); p._tab = tab; p._draft.wake = 'chooser'; p._drag = null; p._pointerUntil = 0;
  p._picking = () => false; p._toolbar = () => '<header>Toolbar</header>'; p._tabs = () => '<nav>Tabs</nav>'; p._banner = () => ''; p._tabBody = () => `<main>${tab}</main>`;
  p._focusKey = () => null; p._wirePickers = () => {}; p._restoreFocus = () => {}; p._refreshFirmwareProgress = () => {};
  const content = { scrollTop: 321 }; let html = '';
  p.shadowRoot = { querySelector: key => key === '.content' ? content : null, querySelectorAll: () => [], set innerHTML(value) { html = value; content.scrollTop = 0; }, get innerHTML() { return html; } };
  Panel.prototype._render.call(p);
  assert.ok(html.indexOf('savebar-slot') < html.indexOf('<div class="content">')); assert.match(html, /Unsaved changes/); assert.equal(content.scrollTop, 321);
 }
 // Picker/pressed-target updates mutate existing Save/Revert buttons in place.
 const p = fixture(); p._draft.wake = 'chooser';
 const save = { disabled: false, textContent: 'Save' }, revert = { disabled: false };
 const bar = { querySelector: key => key.includes('save') ? save : revert };
 let replacements = 0;
 p.shadowRoot = { querySelector: key => key === '.savebar' ? bar : null, set innerHTML(_value) { replacements++; } };
 p._busy = true; p._saveBarOnly(); assert.equal(save.disabled, true); assert.equal(save.textContent, 'Saving…');
 p._busy = false; p._saveBarOnly(); assert.equal(save.disabled, false); assert.equal(save.textContent, 'Save'); assert.equal(replacements, 0);
 let saves = 0; p._save = () => { saves++; }; p._click({ target: { closest: () => ({ dataset: { act: 'save' } }) } }); assert.equal(saves, 1);
 assert.equal(p._panelEntries({ thermostats: [], receivers: [], beacon_managers: [] }).length, 0);
 console.log('Passed role-independent cards/feed payload, top-savebar, scroll and first-click regressions.');
})().catch(error => { console.error(error); process.exitCode = 1; });
