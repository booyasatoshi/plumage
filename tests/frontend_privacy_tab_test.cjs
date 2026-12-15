// Focused Privacy navigation and disclosure checks; no network or device actions.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
let Panel;
const shadow = () => ({ addEventListener() {}, querySelector: () => null, querySelectorAll: () => [] });
vm.runInNewContext(fs.readFileSync('custom_components/plumage/frontend/plumage-panel.js', 'utf8')
 .replaceAll('import.meta.url', JSON.stringify('https://ha.example/plumage_static/plumage-panel.js')), {
 console, HTMLElement: class { attachShadow() { this.shadowRoot = shadow(); } },
 customElements: { define: (_name, cls) => { Panel = cls; }, get: () => null },
 localStorage: { getItem: () => null }, document: { hidden: false },
 URL, URLSearchParams, Date, Map, Set, setTimeout, clearTimeout,
});
function fixture() {
 const p = new Panel();
 p._thermostats = [{ entry_id: 'nest-one', serial: 'SERIAL1', name: 'Kitchen Nest' },
  { entry_id: 'nest-two', serial: 'SERIAL2', name: 'Bedroom Nest' }];
 p._index = 0; p._hass = { user: { is_admin: true }, connection: { connected: true }, states: {} };
 return p;
}
const keys = ['hosts', 'details', 'time-sources', 'binary-scans', 'listeners'];
function disclosure(html, key) {
 return html.match(new RegExp(`<details\\b[^>]*data-privacy-disclosure="${key}"[^>]*>`))?.[0] || '';
}

// Privacy is its own selected top-level tab between Notifications and Device.
{
 const p = fixture(); p._tab = 'privacy';
 const tabs = p._tabs(), order = [...tabs.matchAll(/role="tab"[^>]*data-tab="([^"]+)"/g)].map(match => match[1]);
 assert.deepEqual(order, ['cards', 'display', 'notify', 'privacy', 'device']);
 assert.match(tabs, /aria-selected="true"[^>]*data-tab="privacy"/);
 p._privacySection = () => '<section data-privacy-fixture>Privacy report</section>';
 p._thermostatTab = () => { throw Error('Privacy must not route through Device'); };
 assert.match(p._tabBody(), /data-privacy-fixture/);
}

// All report sections, including nested details, are readable on first arrival.
{
 const p = fixture(), html = p._privacySection();
 for (const key of keys) assert.match(disclosure(html, key), /\sopen(?:\s|>)/, `${key} starts expanded`);
 assert.match(html, /Privacy has not been reported/);
 assert.match(html, /Not measured/);
 assert.match(html, /Waiting for a supported privacy report/);
 assert.doesNotMatch(html, /0\.0\.0\.0:\d+/);
}

// A user-collapsed section survives refresh; another Nest starts fully open.
{
 const p = fixture();
 const existing = { dataset: { entry: 'nest-one' }, querySelectorAll: () => keys.map(key => ({ dataset: { privacyDisclosure: key }, open: key !== 'hosts' })) };
 p.shadowRoot.querySelector = selector => selector === '[data-privacy-section]' ? existing : null;
 let html = p._privacySection();
 assert.doesNotMatch(disclosure(html, 'hosts'), /\sopen(?:\s|>)/);
 for (const key of keys.slice(1)) assert.match(disclosure(html, key), /\sopen(?:\s|>)/);
 p._index = 1;
 html = p._privacySection();
 for (const key of keys) assert.match(disclosure(html, key), /\sopen(?:\s|>)/, `${key} does not inherit another Nest's collapsed state`);
}

// Read-only live refresh targets the active Privacy tab and matching Nest only.
{
 const p = fixture(); p.isConnected = true; p._tab = 'privacy';
 const section = { dataset: { entry: 'nest-one' }, contains: () => false, querySelector: () => null, _privacyMarkup: 'same report' };
 p.shadowRoot.querySelector = () => section;
 let renders = 0;
 p._privacySection = () => { renders++; return 'same report'; };
 p._refreshPrivacy(); assert.equal(renders, 1);
 p._tab = 'device'; p._refreshPrivacy(); assert.equal(renders, 1);
 p._tab = 'privacy'; p._index = 1; p._refreshPrivacy(); assert.equal(renders, 1);
}
console.log('Passed Privacy tab order, routing, expanded defaults, unknown evidence, selected-Nest disclosures and live refresh checks.');
