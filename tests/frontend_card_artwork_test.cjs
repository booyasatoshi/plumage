// Candidate and configuration thumbnails use supplied Nest artwork; no services.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
let Panel;
vm.runInNewContext(fs.readFileSync('custom_components/plumage/frontend/plumage-panel.js', 'utf8')
  .replaceAll('import.meta.url', JSON.stringify('https://ha.example/plumage_static/plumage-panel.js')), {
  console, HTMLElement: class {}, customElements: { define: (_name, cls) => { Panel = cls; } },
  URL, URLSearchParams, Date, Map, Set, setTimeout, clearTimeout,
});

const state = (id, value = 'on') => ({ entity_id: id, state: value, attributes: { friendly_name: id } });
const deferred = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b; }); return { promise, resolve, reject }; };
const tick = () => new Promise(resolve => setImmediate(resolve));
function fixture() {
  const p = Object.create(Panel.prototype);
  p._thermostats = [{ entry_id: 'nest-a', name: 'Dining Nest', loaded: true, own: [] },
    { entry_id: 'nest-b', name: 'Bedroom Nest', loaded: true, own: [] }];
  p._index = 0;
  p._draft = { order: [], faces: {}, names: {}, device_name: '', weather: 'weather.home', show_thermostat: true };
  p._preview = { cards: {} }; p._previewEntryId = 'nest-a'; p._previewSourceStates = {};
  p._candidateArtwork = new Map(); p._failedArtwork = new Set(); p._statusEpoch = 1;
  p._candidateArtworkRequest = 0; p._candidateArtworkBusy = false; p._candidateLimit = 450;
  p._adding = true; p._query = ''; p._cardFilter = 'all'; p._domains = ['light', 'cover', 'weather', 'media_player'];
  p._hass = { states: {}, callService() { throw Error('Artwork must never call a service'); } };
  p._updateCandidateArtwork = () => { p.updates = (p.updates || 0) + 1; };
  return p;
}
function switchNest(p, index = 1) {
  p._index = index; p._statusEpoch += 1; p._candidateArtworkRequest += 1;
  p._candidateArtworkBusy = false; p._candidateArtworkRetryAt = 0; p._candidateArtwork.clear();
}

async function main() {
  // Rows, editor thumbnails and previews all use the same already resolved slug.
  {
    const p = fixture();
    for (const [id, slug] of [['light.dining_chandelier', 'chandelier'], ['light.floods', 'flood-lights'],
      ['cover.blinds', 'blinds'], ['lock.front', 'door-lock'], ['media_player.den', 'sonos']]) {
      p._hass.states[id] = state(id);
      p._preview.cards[id] = { id, artwork: slug };
      assert.equal(p._artwork(id), slug);
      const thumbnail = p._thumbnail(id, { big: true, active: true });
      assert.match(thumbnail, /class="ico big active has-artwork"/);
      assert.ok(thumbnail.includes(`/plumage_static/artwork/${slug}.png`));
      assert.equal(p._visualContext(p._preview.cards[id]).art, `/plumage_static/artwork/${slug}.png`);
      assert.ok(p._row(0, id).includes(`/plumage_static/artwork/${slug}.png`));
      assert.match(thumbnail, /aria-hidden="true"/); assert.match(thumbnail, /alt="" draggable="false"/);
    }
    p._draft.show_thermostat = false;
    assert.equal(p._artwork('@thermostat'), 'thermostat');
    assert.match(p._row(0, '@thermostat'), /thermostat\.png/);
    assert.match(p._row(0, '@thermostat'), />Hidden</);
    p._previewEntryId = 'nest-b';
    assert.equal(p._artwork('light.dining_chandelier'), null, 'another Nest preview must not supply artwork');
  }
  // Weather faces follow the selected source and exact preview state; no guessed conditions.
  {
    const p = fixture(), id = 'plumage_face.weather';
    p._draft.faces[id] = { layout: 'weather' }; p._previewWeather = 'weather.home';
    const weather = state('weather.home', 'rainy');
    p._hass.states['weather.home'] = weather; p._previewSourceStates['weather.home'] = weather;
    p._preview.cards[id] = { glance: { layout: 'weather', weather: { condition: 'rainy' }, artwork: 'weather-rain' } };
    p._preview.cards['weather.home'] = { artwork: 'weather-rain' };
    assert.equal(p._artwork(id), 'weather-rain'); assert.equal(p._artwork('weather.home'), 'weather-rain');
    p._hass.states['weather.home'] = state('weather.home', 'sunny');
    assert.equal(p._artwork(id), null); assert.equal(p._artwork('weather.home'), null);
    const sunny = p._hass.states['weather.home'];
    p._candidateArtwork.set('weather.home', { state: sunny, slug: 'weather-sunny' });
    assert.equal(p._artwork('weather.home'), 'weather-sunny');
    p._previewSourceStates['weather.home'] = sunny;
    p._preview.cards[id].glance.weather.condition = 'sunny'; p._preview.cards[id].glance.artwork = 'weather-sunny';
    assert.equal(p._artwork(id), 'weather-sunny');
    p._draft.weather = 'weather.other'; assert.equal(p._artwork(id), null);
    p._draft.weather = 'weather.home';
    for (const value of ['unknown', 'unavailable']) {
      p._hass.states['weather.home'] = state('weather.home', value);
      assert.equal(p._artwork(id), null); assert.equal(p._artwork('weather.home'), null);
      assert.doesNotMatch(p._thumbnail(id), /<img/);
    }
  }
  // Missing/broken artwork, Focus and unsafe slugs retain the semantic symbol.
  {
    const p = fixture(), id = 'light.room'; p._hass.states[id] = state(id);
    assert.doesNotMatch(p._thumbnail(id), /<img/); assert.match(p._thumbnail(id), /<ha-icon/);
    assert.doesNotMatch(p._thumbnail('plumage_focus.focus'), /<img/);
    for (const slug of ['../secret', 'a/b', 'bad" onerror="x', 'data:image/png;base64,eA==', '', null]) {
      p._preview.cards[id] = { artwork: slug };
      assert.equal(p._artwork(id), null); assert.doesNotMatch(p._thumbnail(id), /<img/);
    }
    p._preview.cards[id] = { artwork: 'chandelier' }; p._failedArtwork.add('chandelier');
    assert.doesNotMatch(p._thumbnail(id), /<img|has-artwork/); assert.match(p._thumbnail(id), /<ha-icon/);
  }
  // Visible candidates batch at 200, cache omitted art, and keep saved options intact.
  {
    const p = fixture(), requests = [];
    for (let i = 0; i < 450; i++) { const id = `light.fixture_${String(i).padStart(3, '0')}`; p._hass.states[id] = state(id); }
    p._hass.callWS = async request => {
      requests.push(request); assert.equal(request.type, 'plumage/artwork');
      assert.equal(request.entry_id, 'nest-a'); assert.ok(request.entities.length <= 200);
      return { entry_id: request.entry_id, artwork: Object.fromEntries(request.entities.map(id => [id, id.endsWith('_000') ? null : 'lamp'])) };
    };
    const saved = JSON.stringify(p._draft);
    await p._refreshCandidateArtwork(); await tick();
    assert.equal(requests.length, 3); assert.equal(requests.map(r => r.entities.length).join(','), '200,200,50');
    assert.equal(p._candidateArtwork.size, 450); assert.equal(p._artwork('light.fixture_000'), null);
    await p._refreshCandidateArtwork(); assert.equal(requests.length, 3, 'unchanged/missing art is cached');
    const id = 'light.fixture_001'; p._hass.states[id] = state(id, 'off');
    assert.equal(p._artwork(id), null, 'old state cache must not carry forward');
    await p._refreshCandidateArtwork();
    assert.equal(requests.length, 4); assert.equal(requests[3].entities.join(','), id);
    assert.equal(p._artwork(id), 'lamp'); assert.equal(JSON.stringify(p._draft), saved);
    p._adding = false; p._candidateArtwork.clear(); await p._refreshCandidateArtwork(); assert.equal(requests.length, 4);
  }
  // State changes during a request discard that reply and fetch the new state.
  {
    const p = fixture(), id = 'weather.home', pending = [];
    p._hass.states[id] = state(id, 'rainy');
    p._hass.callWS = request => { const work = deferred(); pending.push({ ...work, request }); return work.promise; };
    const first = p._refreshCandidateArtwork();
    await p._refreshCandidateArtwork(); assert.equal(pending.length, 1, 'one request at a time');
    p._hass.states[id] = state(id, 'sunny');
    pending[0].resolve({ entry_id: 'nest-a', artwork: { [id]: 'weather-rain' } });
    await first; assert.equal(pending.length, 2); assert.equal(p._candidateArtwork.has(id), false);
    pending[1].resolve({ entry_id: 'nest-a', artwork: { [id]: 'weather-sunny' } });
    await tick(); assert.equal(p._artwork(id), 'weather-sunny');
  }
  // Registry changes refresh metadata even when the entity state object is unchanged.
  {
    const p = fixture(), id = 'media_player.den', pending = [];
    p._hass.states[id] = state(id); p._hass.areas = {}; p._hass.devices = {}; p._hass.entities = {};
    p._registrySeen = [p._hass.areas, p._hass.devices, p._hass.entities];
    p.shadowRoot = { querySelectorAll: () => [] }; p._refreshSoon = () => {};
    p._hass.callWS = request => { const work = deferred(); pending.push({ ...work, request }); return work.promise; };
    const first = p._refreshCandidateArtwork();
    p.hass = { ...p._hass, devices: {} };
    assert.equal(pending.length, 2, 'new registry metadata must start a fresh bounded request');
    pending[1].resolve({ entry_id: 'nest-a', artwork: { [id]: 'sonos' } }); await tick();
    pending[0].resolve({ entry_id: 'nest-a', artwork: { [id]: 'speaker' } }); await first;
    assert.equal(p._artwork(id), 'sonos', 'older registry result must not overwrite updated identity');
  }
  // The picker requests only visible search results, including newly revealed results.
  {
    const p = fixture(), requests = [];
    for (let i = 0; i < 40; i++) { const id = `light.fixture_${String(i).padStart(3, '0')}`; p._hass.states[id] = state(id); }
    p._candidateLimit = 10;
    p._hass.callWS = async request => { requests.push(request); return { entry_id: request.entry_id,
      artwork: Object.fromEntries(request.entities.map(id => [id, 'lamp'])) }; };
    await p._refreshCandidateArtwork(); assert.equal(requests[0].entities.length, 10);
    assert.equal(p._candidateArtwork.has('light.fixture_039'), false);
    p._query = 'fixture_039'; await p._refreshCandidateArtwork();
    assert.equal(requests[1].entities.join(','), 'light.fixture_039');
    assert.equal(p._artwork('light.fixture_039'), 'lamp');
  }
  // A switched Nest and out-of-order replies cannot replace the current cache.
  {
    const p = fixture(), id = 'light.room', pending = [];
    p._hass.states[id] = state(id);
    p._hass.callWS = request => { const work = deferred(); pending.push({ ...work, request }); return work.promise; };
    const first = p._refreshCandidateArtwork(); switchNest(p);
    const second = p._refreshCandidateArtwork();
    pending[1].resolve({ entry_id: 'nest-b', artwork: { [id]: 'chandelier' } }); await second;
    pending[0].resolve({ entry_id: 'nest-a', artwork: { [id]: 'lamp' } }); await first;
    assert.equal(p._artwork(id), 'chandelier'); assert.equal(p.updates, 1);
    p._candidateArtwork.clear(); const wrongEntry = p._refreshCandidateArtwork();
    pending[2].resolve({ entry_id: 'nest-a', artwork: { [id]: 'lamp' } }); await wrongEntry;
    assert.equal(p._candidateArtwork.size, 0, 'response entry binding must match');
  }
  // A rejected old request must not throttle a newly selected Nest.
  {
    const p = fixture(), id = 'light.room', old = deferred(); p._hass.states[id] = state(id);
    p._hass.callWS = () => old.promise;
    const first = p._refreshCandidateArtwork(); switchNest(p);
    old.reject(Error('old entry unloaded')); await first;
    assert.ok(!p._candidateArtworkRetryAt, 'stale rejection must not change the current retry state');
    p._hass.callWS = async () => ({ entry_id: 'nest-b', artwork: { [id]: 'lamp' } });
    await p._refreshCandidateArtwork(); assert.equal(p._artwork(id), 'lamp');
  }
  console.log('Passed shared device/weather artwork, fallbacks, batching/cache, state and Nest race checks.');
}
main().catch(error => { console.error(error); process.exitCode = 1; });
