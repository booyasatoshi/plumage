// Display choices and rendering only; no device, HVAC or network actions.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
let Panel;
const context = {
  console, HTMLElement: class {}, customElements: { define: (_name, cls) => { Panel = cls; } },
  window: {}, URL, URLSearchParams, Date, Map, Set, setTimeout, clearTimeout,
  document: { createElement: () => ({ getContext: () => ({
    measureText(text) { return { width: String(text).length * Number((this.font || '20px').match(/([\d.]+)px/)[1]) * .52 }; },
  }) }) },
};
vm.runInNewContext(fs.readFileSync('custom_components/plumage/frontend/plumage-panel.js', 'utf8')
  .replaceAll('import.meta.url', JSON.stringify('https://ha.example/plumage_static/plumage-panel.js'))
  + '\nglobalThis.display={Face,FACES,thermostatReadings,thermostatCard};', context);
const { Face, FACES, thermostatReadings, thermostatCard } = context.display;
const card = { name: 'Dining Nest', mode: 'heat', action: 'heating', current: 69.5, target: 69.8, unit: '°F', min: 48, max: 90, fan_running: false };
const nest = { card, eta: '12 min' };
const textNode = (html, value) => html.match(new RegExp(`<text\\b[^>]*>${value}</text>`))?.[0];
for (const theme of ['nest', 'plumage', 'aurora', 'cobalt', 'juniper', 'ember']) {
  for (const photo of [null, { image: 'data:image/png;base64,Zml4dHVyZQ==' }]) {
    for (const choice of ['current', 'target']) {
      const face = new Face(theme);
      FACES.nest(face, { ...nest, photo, temperature_display: choice });
      const html = face.html();
      const primary = textNode(html, choice === 'current' ? '69.5' : '70');
      const secondary = textNode(html, choice === 'current' ? '70' : '69.5');
      assert.match(primary, /y="274"/); assert.match(primary, /font-size="110"/);
      assert.match(secondary, /y="386"/); assert.match(secondary, /font-size="76"/);
      assert.match(html, />Current</); assert.match(html, />Set to</);
      assert.match(html, /Time to temp · 12 min/);
      if (photo) { assert.ok(html.includes(photo.image)); assert.match(html, /stop-opacity=".68"/); }
    }
  }
}
for (const extra of [{ show_time_to_temperature: false }, { eta: null }, { card: { ...card, action: 'idle' } }]) {
  const face = new Face('aurora'); thermostatCard(face, { ...nest, ...extra });
  assert.doesNotMatch(face.html(), /Time to temp/);
}
for (const extra of [{ card: { ...card, mode: 'off' } }, { eco: true }]) {
  const readings = thermostatReadings({ ...nest, ...extra, temperature_display: 'target' });
  assert.equal(readings[0].value, 69.5); assert.equal(readings[1].label, 'Mode');
}
assert.equal(thermostatReadings({ card: { ...card, current: null } })[0].value, null);
assert.equal(thermostatReadings({ card: { ...card, current: NaN } })[0].value, null);
assert.equal(thermostatReadings({ card: { ...card, target: null } })[1].label, 'Set to');
assert.equal(thermostatReadings({ card: { ...card, mode: 'heat_cool', target_low: 66, target_high: 74 } })[1].value, '66–74');
assert.equal(thermostatReadings({ card: { ...card, mode: 'heat_cool', target_low: 66 } })[1].value, null);
{
  const rooms = ['Study', 'Kitchen', 'Bedroom'].map((name, i) => ({ name, current: 60 + i, colour: '#00aabb' }));
  const face = new Face('nest');
  thermostatCard(face, { ...nest, next: '18:00', boost: 20, card: { ...card, rooms } });
  const html = face.html();
  for (const label of ['Study', 'Kitchen', 'Bedroom', 'Until 18:00', 'Hot water boost']) assert.ok(html.includes(label));
  assert.doesNotMatch(html, /Time to temp/);
}
function fixture(options = {}) {
  const p = Object.create(Panel.prototype);
  p._thermostats = [{ entry_id: 'one', serial: 'unit', name: 'Nest', climate: 'climate.nest', own: ['sensor.nest_time_to_temperature'], protocol: 23, options }];
  p._index = p._sel = 0; p._statusEpoch = 0; p._liveStatus = new Map();
  p._candidateArtwork = new Map(); p._candidateArtworkRequest = p._previewRequest = 0;
  p._hass = { states: {}, connection: { connected: true }, callService: () => { throw Error('Unexpected physical action'); } };
  p._render = p._refreshMetadata = p._flash = () => {};
  p._facesOf = p._limitsFor = p._roomsFor = () => ({}); p._pinWrong = () => null;
  p._reset(); return p;
}
(async () => {
  const p = fixture();
  assert.equal(p._draft.temperature_display, 'current'); assert.equal(p._draft.show_time_to_temperature, true);
  assert.match(p._temperatureSettings(), /value="current" selected/);
  assert.match(p._temperatureSettings(), /Thaw 1.13.5/);
  p._input({ type: 'change', target: { dataset: { input: 'temperaturedisplay' }, value: 'target' } });
  p._click({ target: { closest: () => ({ dataset: { act: 'showtimetotemperature' } }) } });
  assert.equal(p._draft.temperature_display, 'target'); assert.equal(p._draft.show_time_to_temperature, false);
  let saved;
  p._hass.callWS = async request => { saved = request; return { options: request }; };
  await p._save(); assert.equal(p._error, '');
  assert.equal(saved.temperature_display, 'target'); assert.equal(saved.show_time_to_temperature, false);
  p._reset(); assert.equal(p._draft.temperature_display, 'target'); assert.equal(p._draft.show_time_to_temperature, false);
  p._current.options = {}; p._reset();
  assert.equal(p._draft.temperature_display, 'current'); assert.equal(p._draft.show_time_to_temperature, true);
  p._preview = { thermostat: card };
  const estimate = state => { p._hass.states['sensor.nest_time_to_temperature'] = { state }; return p._nest().eta; };
  assert.equal(estimate('unknown'), null); assert.equal(estimate('unavailable'), null);
  assert.equal(estimate(new Date(Date.now() - 60000).toISOString()), null);
  assert.match(estimate(new Date(Date.now() + 12 * 60000).toISOString()), /12 min/);
  p._preview.thermostat = { ...card, action: 'idle' };
  assert.equal(estimate(new Date(Date.now() + 12 * 60000).toISOString()), null);
  console.log('Passed temperature emphasis, estimate availability, dense footers, all appearances and save/reset checks.');
})().catch(error => { console.error(error); process.exitCode = 1; });
