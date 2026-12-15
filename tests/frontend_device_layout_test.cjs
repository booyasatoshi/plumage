// Focused Device-page rendering checks; no browser, network or device actions.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
let Panel;
vm.runInNewContext(fs.readFileSync('custom_components/plumage/frontend/plumage-panel.js', 'utf8')
 .replaceAll('import.meta.url', JSON.stringify('https://ha.example/plumage_static/plumage-panel.js')), {
 console, HTMLElement: class {}, customElements: { define: (_name, cls) => { Panel = cls; } },
 URL, URLSearchParams, Date, Map, Set, setTimeout, clearTimeout,
});
function fixture() {
 const p = Object.create(Panel.prototype);
 p._thermostats = [
  { entry_id: 'nest-one', serial: 'SERIAL1', name: 'Kitchen Nest', device_id: 'mqtt-kitchen', version: '1.23.1', paired_sensors: [] },
  { entry_id: 'nest-two', serial: 'SERIAL2', name: 'Bedroom Nest', device_id: 'mqtt-bedroom', paired_sensors: [{ id: 'sensor-one', name: 'Bedroom <sensor>', active: true }] },
 ];
 p._index = 0; p._hass = { user: { is_admin: true }, states: {} };
 p._draft = { device_name: '' };
 p._nameField = id => `<input id="${id}" data-input="devname">`;
 p._firmwareUpdateRow = () => '<div data-firmware-fixture>Existing update controls</div>';
 p._settingsSection = p._role = () => '';
 p._privacySection = () => { throw Error('Privacy reports belong in the Privacy tab'); };
 p._beaconShortcut = () => { throw Error('Thermostat Device pages must not render the shared beacon section'); };
 return p;
}

// The selected heading and existing Plumage label lead to their existing pages.
{
 const p = fixture();
 for (const [index, name, target] of [[0, 'Kitchen Nest', 'mqtt-kitchen'], [1, 'Bedroom Nest', 'mqtt-bedroom']]) {
  p._index = index;
  const html = p._thermostatTab(), heading = html.match(/<h2>.*?<\/h2>/s)?.[0];
  assert.match(heading, new RegExp(`href="/config/devices/device/${target}"`));
  assert.match(heading, new RegExp(name));
  assert.match(html, /<a\b[^>]*href="\/config\/integrations\/integration\/plumage"[^>]*>Plumage<\/a>/);
  assert.match(html, /id="devname"/);
  assert.doesNotMatch(html, /Advanced Home Assistant entities|Integration status|data-act="remove-thermostat"|Bluetooth beacons/);
  assert.equal((html.match(/data-firmware-fixture/g) || []).length, 1);
  assert.ok(html.indexOf('data-firmware-fixture') > html.indexOf('Thaw firmware'));
  assert.ok(html.indexOf('data-firmware-fixture') < html.indexOf('Nest software'));
 }
 delete p._current.device_id;
 const heading = p._thermostatTab().match(/<h2>.*?<\/h2>/s)?.[0];
 assert.equal(heading, '<h2>Bedroom Nest</h2>');
}

// Sensor visibility follows the selected Nest, including missing reports.
{
 const p = fixture();
 assert.equal(p._pairedSensors(), '');
 delete p._current.paired_sensors;
 assert.equal(p._pairedSensors(), '');
 p._index = 1;
 assert.match(p._pairedSensors(), /Bluetooth temperature sensors/);
 assert.match(p._pairedSensors(), /Bedroom &lt;sensor&gt;/);
 assert.match(p._pairedSensors(), /sensor-one/);
 assert.match(p._pairedSensors(), /In use/);
 p._index = 0;
 assert.equal(p._pairedSensors(), '');
}

// Long hardware evidence remains intact and escaped when rendered.
{
 const p = fixture();
 p._current.hardware = { backplate_attached: true, backplate_input_voltage: 24.3,
  hardware_evidence: { backplate_attached: { source: '/sys/devices/platform/' + 'unbroken-path'.repeat(20), reason: 'Observed <directly> & reported' } } };
 const html = p._hardwareSection();
 assert.match(html, /Attached/); assert.match(html, /24\.30 V/);
 assert.ok(html.includes(p._current.hardware.hardware_evidence.backplate_attached.source));
 assert.match(html, /Observed &lt;directly&gt; &amp; reported/);
 assert.match(html, /Unknown/);
 assert.match(html, /HVAC wiring detected/i);
 assert.doesNotMatch(html, /HVAC wiring evidence|Backplate attachment, wire detection and electrical power are independent reports/);
}

// Existing update action hooks, availability, details and busy disabling survive.
{
 const p = fixture();
 p._current.update = 'update.kitchen'; p._current.own = ['button.kitchen_check_update'];
 p._firmwareProgress = () => '<span>Existing progress</span>';
 const model = { t: p._current, entity: {}, summary: 'Up to date', canInstall: false, busy: false, disconnected: false };
 p._firmwareModel = () => model;
 const row = () => Panel.prototype._firmwareUpdateRow.call(p);
 let html = row();
 assert.match(html, /data-act="check"[^>]*data-firmware-check/);
 assert.match(html, /data-act="more"[^>]*data-id="update\.kitchen"/);
 assert.match(html, /data-firmware-summary/); assert.match(html, /data-firmware-progress/);
 assert.doesNotMatch(html, /Thaw firmware update/);
 model.canInstall = true;
 html = row(); assert.match(html, /data-act="install"[^>]*data-firmware-install/);
 model.busy = true;
 html = row(); assert.match(html, /data-firmware-check[^>]*disabled/); assert.match(html, /data-firmware-install[^>]*disabled/);
 model.busy = false; model.disconnected = true;
 html = row(); assert.match(html, /data-firmware-check[^>]*disabled/); assert.match(html, /data-firmware-install[^>]*disabled/);
}
console.log('Passed selected-Nest links, sensor visibility, hardware evidence and update-control rendering checks.');
