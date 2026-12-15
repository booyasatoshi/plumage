// Targeted removal UI lifecycle checks; no browser, network or device actions.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
let Panel;
const addresses = [];
const context = {
 console, HTMLElement: class {}, customElements: { define: (_name, cls) => { Panel = cls; } },
 window: { location: { href: 'https://ha.example/plumage?entry=nest-one&section=privacy' } },
 document: { hidden: false }, history: { replaceState: (_state, _title, address) => addresses.push(String(address)) },
 URL, URLSearchParams, Date, Map, Set, setTimeout, clearTimeout, requestAnimationFrame: fn => fn(),
};
const source = fs.readFileSync('custom_components/plumage/frontend/plumage-panel.js', 'utf8')
 .replaceAll('import.meta.url', JSON.stringify('https://ha.example/plumage_static/plumage-panel.js'));
vm.runInNewContext(source, context);
const deferred = () => { let resolve, reject; const promise = new Promise((yes, no) => { resolve = yes; reject = no; }); return { promise, resolve, reject }; };
const preview = () => ({ entry_id: 'nest-one', serial: 'SERIAL1', name: 'Kitchen Nest', confirmationToken: 'review-token',
 devices: [{ id: 'mqtt-one', name: 'Kitchen Nest' }, { id: 'cards-one', name: 'Kitchen Nest cards' }],
 entities: [{ entity_id: 'climate.kitchen' }, { entity_id: 'sensor.kitchen' }, { entity_id: 'select.kitchen' }],
 counts: { devices: 2, entities: 3 } });
function fixture() {
 const p = Object.create(Panel.prototype), requests = [];
 p._thermostats = [{ entry_id: 'nest-one', serial: 'SERIAL1', name: 'Kitchen Nest', options: {} },
  { entry_id: 'nest-two', serial: 'SERIAL2', name: 'Hallway Nest', options: {} }];
 p._index = 0; p._draft = { changed: true }; p._fingerprint = JSON.stringify; p._saved = '{}';
 p._removal = null; p._userEventDepth = 0; p._statusEpoch = 0; p._liveStatus = new Map();
 p._render = () => { assert.equal(p._userEventDepth, 1, 'own async responses bypass dialog poll deferral'); };
 p._reset = () => { p._draft = { loaded: p._current?.entry_id || null }; };
 p._load = async keep => { assert.equal(keep, true); };
 p._hass = { user: { is_admin: true }, callWS: async request => {
  requests.push(request);
  return request.action === 'preview' ? preview() : { removed: true, serial: 'SERIAL1' };
 } };
 addresses.length = 0;
 return { p, requests };
}
(async () => {
 // Removal is a separate action beside the tabs, scoped to actual thermostats.
 {
  const { p } = fixture(); p._tab = 'device';
  const html = p._tabs(), action = html.match(/<button\b[^>]*data-act="remove-thermostat"[^>]*>.*?<\/button>/s)?.[0];
  assert.ok(action); assert.match(action, /Remove thermostat/); assert.doesNotMatch(action, /role="tab"/);
  const tablist = html.match(/<([a-z]+)\b[^>]*role="tablist"[^>]*>(.*?)<\/\1>/s);
  assert.ok(tablist); assert.doesNotMatch(tablist[2], /data-act="remove-thermostat"/);
  assert.equal((tablist[2].match(/role="tab"/g) || []).length, 5);
  p._hass.user.is_admin = false;
  assert.match(p._tabs().match(/<button\b[^>]*data-act="remove-thermostat"[^>]*>/)?.[0] || '', /disabled/);
  p._current.receiver_only = true;
  assert.doesNotMatch(p._tabs(), /data-act="remove-thermostat"/);
  p._current.receiver_only = false; p._current.beacon_manager = true;
  assert.doesNotMatch(p._tabs(), /data-act="remove-thermostat"/);
  p._thermostats = [];
  assert.doesNotMatch(p._tabs(), /data-act="remove-thermostat"/);
 }
 // Opening and cancelling is read-only, even while preview is still arriving.
 {
  const { p, requests } = fixture(), pending = deferred(), draft = p._draft;
  p._hass.callWS = request => { requests.push(request); return pending.promise; };
  const opened = p._openRemoveThermostat();
  assert.equal(requests.length, 1); assert.equal(requests[0].action, 'preview');
  assert.match(p._removalDialog(), /Checking this Nest/); assert.match(p._removalDialog(), /theme-spinner/);
  assert.doesNotMatch(p._removalDialog(), /data-act="confirm-remove-thermostat"/);
  p._closeRemoveThermostat(); pending.resolve(preview()); await opened;
  assert.equal(p._removal, null); assert.equal(p._draft, draft); assert.equal(p._current.entry_id, 'nest-one');
  assert.equal(requests.length, 1); assert.equal(addresses.length, 0);
 }
 // Review names the exact selected Nest and inventories before a destructive action exists.
 {
  const { p, requests } = fixture(), draft = p._draft;
  await p._openRemoveThermostat();
  const review = p._removalDialog();
  assert.match(review, /Remove Kitchen Nest\?/); assert.match(review, /SERIAL1/);
  assert.match(review, /2 devices/); assert.match(review, /3 entities/); assert.match(review, /Unsaved changes/);
  assert.match(review, /data-act="confirm-remove-thermostat"/);
  assert.equal(p._draft, draft); assert.equal(requests.length, 1);
  p._removal.name = '<script>bad</script>'; assert.doesNotMatch(p._removalDialog(), /<script>/);
 }
 // One explicit confirmation sends the reviewed identity/token and cannot double-submit.
 {
  const { p, requests } = fixture(), pending = deferred();
  await p._openRemoveThermostat();
  p._hass.callWS = request => { requests.push(request); return pending.promise; };
  const removed = p._removeThermostat(); await p._removeThermostat();
  assert.equal(requests.length, 2);
  assert.equal(requests[1].type, 'plumage/remove_thermostat'); assert.equal(requests[1].action, 'remove');
  assert.equal(requests[1].serial, 'SERIAL1'); assert.equal(requests[1].entry_id, 'nest-one');
  assert.equal(requests[1].confirmationToken, 'review-token');
  assert.match(p._removalDialog(), /Removing this Nest/);
  p._closeRemoveThermostat(); assert.ok(p._removal, 'cannot dismiss an uncertain in-flight removal');
  pending.resolve({ removed: true, serial: 'SERIAL1' }); await removed;
  assert.equal(p._removal, null); assert.equal(p._thermostats.length, 1);
  assert.equal(p._current.entry_id, 'nest-two'); assert.equal(p._draft.loaded, 'nest-two');
  assert.match(addresses[0], /entry=nest-two/); assert.doesNotMatch(addresses[0], /section=/);
 }
 // Empty lists retain a usable setup page and no removed entry in the address.
 {
  const { p } = fixture(); p._thermostats.length = 1;
  await p._openRemoveThermostat(); await p._removeThermostat();
  assert.equal(p._thermostats.length, 0); assert.equal(p._current, undefined);
  assert.doesNotMatch(addresses[0], /entry=/);
 }
 // A failed or stale approval retains selection/draft and requires another review.
 {
  const { p, requests } = fixture(), draft = p._draft;
  await p._openRemoveThermostat();
  p._hass.callWS = async request => { requests.push(request); throw Error('Records changed. Review again.'); };
  await p._removeThermostat();
  assert.equal(p._current.entry_id, 'nest-one'); assert.equal(p._draft, draft); assert.equal(addresses.length, 0);
  assert.match(p._removalDialog(), /Records changed/);
  assert.match(p._removalDialog(), /Refresh removal details/);
  assert.doesNotMatch(p._removalDialog(), /data-act="confirm-remove-thermostat"/);
  await p._removeThermostat(); assert.equal(requests.length, 2, 'failed approval cannot be replayed without a fresh review');
 }
 // Invalid preview identity/token, receiver entries and non-admin users cannot remove.
 {
  const { p, requests } = fixture();
  p._hass.callWS = async request => { requests.push(request); return { ...preview(), serial: 'OTHER' }; };
  await p._openRemoveThermostat(); await p._removeThermostat();
  assert.equal(requests.length, 1); assert.match(p._removalDialog(), /did not match/);
  assert.doesNotMatch(p._removalDialog(), /data-act="confirm-remove-thermostat"/);
  p._closeRemoveThermostat(); p._current.receiver_only = true;
  await p._openRemoveThermostat(); assert.equal(requests.length, 1);
  p._current.receiver_only = false; p._hass.user.is_admin = false;
  await p._openRemoveThermostat(); assert.equal(requests.length, 1);
 }
 // Changing selection while review is open never targets the other Nest.
 {
  const { p, requests } = fixture(); await p._openRemoveThermostat(); p._index = 1;
  await p._removeThermostat(); assert.equal(requests.length, 1); assert.match(p._removal.error, /selected Nest changed/);
 }
 // Background metadata renders leave an open review mounted with its draft untouched.
 {
  const { p } = fixture(); await p._openRemoveThermostat(); const draft = p._draft;
  let saveUpdates = 0;
  p._drag = null; p._picking = () => false; p._pointerUntil = 0;
  p._saveBarOnly = () => { saveUpdates++; }; p._refreshFirmwareProgress = () => {};
  Panel.prototype._render.call(p);
  assert.equal(saveUpdates, 1); assert.equal(p._draft, draft); assert.ok(p._removal.preview);
 }
 console.log('Passed removal action placement, review, cancel, identity, double-submit, failure, empty-list and draft checks.');
})().catch(error => { console.error(error); process.exitCode = 1; });
