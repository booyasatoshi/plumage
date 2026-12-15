// Focused selected-Nest wiring rendering checks; no network or device actions.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
let Panel;
vm.runInNewContext(fs.readFileSync('custom_components/plumage/frontend/plumage-panel.js', 'utf8')
 .replaceAll('import.meta.url', JSON.stringify('https://ha.example/plumage_static/plumage-panel.js')), {
 console, HTMLElement: class {}, customElements: { define: (_name, cls) => { Panel = cls; } },
 URL, URLSearchParams, Date, Map, Set, setTimeout, clearTimeout,
});
function nest(entry_id, pins) {
 return { entry_id, serial: entry_id, name: `${entry_id} Nest`, thermostat_role: 'thermostat', role_reported: true,
  hardware: { backplate_attached: true, hvac_wiring_detected: true,
   hardware_evidence: { native_hvac_pins: pins } } };
}
function fixture(pins = 'Y1,C,Rc,G,OB,Aux') {
 const p = Object.create(Panel.prototype);
 p._thermostats = [nest('hallway', pins), nest('dining', 'W1,Y1,C,Rc,G')];
 p._index = 0; p._hass = { states: {}, connection: { connected: true } };
 p._draft = { show_thermostat: true, device_name: '' };
 return p;
}
function terminals(html) {
 return [...html.matchAll(/<g\b[^>]*data-terminal="([^"]+)"[^>]*>/g)].map(match => ({
  name: match[1], detected: /data-detected="true"/.test(match[0]),
 }));
}
const shown = html => terminals(html).filter(terminal => terminal.detected).map(terminal => terminal.name).sort();
const canonical = ['Y1', 'Y2', 'G', 'O/B', 'Rc', 'W1', 'W2/Aux', 'C', '*', 'Rh'];

// Explicit per-Nest terminal names drive the diagram and its accessible list.
{
 const p = fixture();
 let html = p._hardwareSection();
 assert.deepEqual(terminals(html).map(terminal => terminal.name), canonical);
 assert.deepEqual(shown(html), ['C', 'G', 'O/B', 'Rc', 'W2/Aux', 'Y1'].sort());
 assert.match(html, /<svg\b[^>]*role="img"/);
 assert.match(html, /Last reported connections/);
 const accessible = html.match(/<svg\b[^>]*aria-label="([^"]+)"/)?.[1] || '';
 assert.match(accessible, /hallway Nest/);
 for (const terminal of shown(html)) assert.ok(accessible.includes(terminal), `${terminal} is included in the accessible list`);
 assert.doesNotMatch(html, /freshly measured|live wiring/i);
 p._index = 1;
 html = p._hardwareSection();
 assert.deepEqual(shown(html), ['C', 'G', 'Rc', 'W1', 'Y1'].sort());
 p._index = 0;
 assert.deepEqual(shown(p._hardwareSection()), ['C', 'G', 'O/B', 'Rc', 'W2/Aux', 'Y1'].sort());
}

// Conventional diagram colors distinguish terminals without claiming insulation colors.
{
 const p = fixture('Y1,Y2,G,OB,Rc,W1,Aux,C,*,Rh'), html = p._hardwareSection();
 const colors = { Y1: 'yellow', Y2: 'dark-yellow', G: 'green', 'O/B': 'orange', Rc: 'red',
  W1: 'white', 'W2/Aux': 'brown', C: 'blue', '*': 'purple', Rh: 'red' };
 for (const match of html.matchAll(/<g\b[^>]*data-terminal="([^"]+)"[^>]*>/g)) {
  const color = match[0].match(/data-wire-color="([^"]+)"/)?.[1];
  assert.equal(color, colors[match[1]], `${match[1]} uses its conventional diagram color`);
 }
 assert.equal(shown(html).length, 10);
 assert.match(html, /(?:illustrative|conventional)\s+(?:wire\s+)?colou?rs/i);
 assert.doesNotMatch(html, /(?:actual|measured)\s+(?:wire\s+)?colou?rs\s+(?:are|shown|detected)/i);
}

// The shipped photoreal base is separate from the dynamic terminal data.
{
 const p = fixture(), html = p._hardwareSection();
 const asset = html.match(/<(?:image|img)\b[^>]*(?:href|src)="(\/plumage_static\/[^"?]+\.(?:png|webp))(?:\?[^\"]*)?"/i)?.[1];
 assert.ok(asset, 'diagram references its shipped raster base');
 assert.ok(fs.existsSync(`custom_components/plumage/frontend/${asset.slice('/plumage_static/'.length)}`), 'referenced base asset exists');
 const caption = html.match(/<figcaption\b[^>]*>([\s\S]*?)<\/figcaption>/)?.[1] || '';
 assert.match(caption, /Last reported connections/);
 for (const terminal of shown(html)) assert.ok(caption.includes(terminal), `${terminal} remains readable without the base image`);
}

// Alias normalization and duplicate reports preserve one physical connector.
{
 const p = fixture('Y1,Y1,C,Rc,G,OB,O/B,Aux,W2/Aux');
 const html = p._hardwareSection();
 assert.equal(terminals(html).length, 10);
 assert.deepEqual(shown(html), ['C', 'G', 'O/B', 'Rc', 'W2/Aux', 'Y1'].sort());
}

// Raw diagnostic masks, timestamps and descriptive wires never invent terminals.
{
 const p = fixture();
 const expected = shown(p._hardwareSection()), evidence = p._current.hardware.hardware_evidence;
 evidence.raw_pins = '00'; evidence.raw_wires = '00';
 evidence.native_hvac_wires = 'Heat'; evidence.wires_observed_at_ms = 0;
 assert.deepEqual(shown(p._hardwareSection()), expected);
 delete evidence.native_hvac_pins;
 evidence.raw_pins = 'ff'; evidence.raw_wires = '01 01 01 01 01 01 01 01 01 01 01 01 01';
 const html = p._hardwareSection();
 assert.doesNotMatch(html, /<svg\b/); assert.match(html, /Wires detected/);
 assert.doesNotMatch(html, /No wires detected/);
}

// Missing, empty, unsafe or unsupported labels cannot yield a partial diagram.
{
 for (const pins of [undefined, null, '', ' ', 'Y1,Unknown', 'Y1,<script>bad</script>', ['Y1'], 'Y1,'.repeat(200)]) {
  const p = fixture(); p._current.hardware.hardware_evidence.native_hvac_pins = pins;
  const html = p._hardwareSection();
  assert.doesNotMatch(html, /<svg\b/, `no diagram for ${String(pins).slice(0, 30)}`);
  assert.doesNotMatch(html, /<script>/);
  assert.match(html, /HVAC wiring detected/i);
 }
}

// Detached, unwired and explicitly disabled controller roles hide the diagram.
{
 const changes = [
  p => { p._current.hardware.backplate_attached = false; },
  p => { p._current.hardware.hvac_wiring_detected = false; },
  p => { p._current.thermostat_role = 'controller_only'; },
  p => { p._current.role_switch = 'switch.role'; p._hass.states['switch.role'] = { state: 'off' }; },
 ];
 for (const change of changes) {
  const p = fixture(); change(p);
  const html = p._hardwareSection();
  assert.doesNotMatch(html, /<svg\b|Last reported connections/);
  assert.doesNotMatch(html, /HVAC wiring detected/i);
 }
 const p = fixture(); p._current.hardware = {};
 const html = p._hardwareSection();
 assert.match(html, /HVAC wiring detected<\/span><span>Not reported<\/span>/i);
 assert.doesNotMatch(html, /<svg\b|No wires detected/);
}

// Hidden thermostat cards and unavailable legacy role toggles are independent.
{
 const p = fixture();
 p._draft.show_thermostat = false; p._current.capabilities = { acting: false };
 assert.equal(shown(p._hardwareSection()).length, 6);
 p._current.thermostat_role = 'unreported'; p._current.role_reported = false;
 assert.equal(shown(p._hardwareSection()).length, 6);
}
console.log('Passed selected-Nest wiring, labels, aliases, evidence fallbacks, visibility and controller-role checks.');
