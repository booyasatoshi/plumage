// Plumage's panel in Home Assistant's sidebar: a thermostat's cards in the
// ring's order, previewed as the Nest shows them, and its wake, glance and
// notifications. Plain custom element, no build step; it talks to the
// integration over the plumage/* websocket commands (panel.py).

// Plumage's documentation, and the page for each of the panel's tabs.
const DOCS = "https://github.com/booyasatoshi/plumage/blob/main/docs/PLUMAGE.md#";
// Optional live station readings; forecast providers remain available separately.
const WEATHER_SENSOR_FIELDS = [
  ["temperature", "Outside temperature"],
  ["humidity", "Outside humidity"],
  ["apparent_temperature", "Feels like"],
  ["dew_point", "Dew point"],
  ["pressure", "Barometric pressure"],
  ["wind_speed", "Wind speed"],
  ["wind_gust_speed", "Wind gust speed"],
  ["wind_bearing", "Wind direction"],
  ["uv_index", "UV index"],
  ["solar_irradiance", "Solar irradiance"],
  ["rain_rate", "Rain rate"],
  ["rain_total", "Rain total"],
  ["cloud_coverage", "Cloud cover"],
];
const DOC_PAGES = {
  cards: "cards",
  display: "wake-presence-and-glance",
  wake: "wake-presence-and-glance",
  glance: "wake-presence-and-glance",
  notify: "notifications-and-actions",
  privacy: "device-privacy-and-connections",
  device: "thermostat-details",
  thermostat: "thermostat-details",
};
const ICONS = {
  light: "mdi:lightbulb",
  switch: "mdi:toggle-switch-variant",
  fan: "mdi:fan",
  input_boolean: "mdi:toggle-switch-outline",
  climate: "mdi:thermostat",
  media_player: "mdi:speaker",
  scene: "mdi:palette",
  script: "mdi:script-text-play",
  button: "mdi:gesture-tap-button",
  input_button: "mdi:gesture-tap-button",
  camera: "mdi:cctv",
  select: "mdi:format-list-bulleted",
  input_select: "mdi:format-list-bulleted",
  cover: "mdi:blinds",
  alarm_control_panel: "mdi:shield-home",
  lock: "mdi:lock-smart",
  sensor: "mdi:gauge",
  binary_sensor: "mdi:checkbox-marked-circle-outline",
  weather: "mdi:weather-partly-cloudy",
  vacuum: "mdi:robot-vacuum", water_heater: "mdi:water-boiler", person: "mdi:account-marker",
  device_tracker: "mdi:map-marker", remote: "mdi:remote", calendar: "mdi:calendar",
  todo: "mdi:format-list-checks", valve: "mdi:valve", humidifier: "mdi:air-humidifier",
  siren: "mdi:alarm-light", update: "mdi:update", event: "mdi:bell", number: "mdi:numeric", counter: "mdi:counter",
};
const KINDS = {
  light: "Light",
  switch: "Switch",
  fan: "Fan",
  input_boolean: "Toggle",
  climate: "Thermostat",
  media_player: "Speaker",
  scene: "Scene",
  script: "Script",
  button: "Button",
  input_button: "Button",
  camera: "Camera",
  select: "Options",
  input_select: "Options",
  cover: "Cover",
  alarm_control_panel: "Alarm",
  lock: "Lock",
  sensor: "Sensor",
  binary_sensor: "Status",
  weather: "Weather",
  vacuum: "Vacuum", water_heater: "Water heater", person: "Person", device_tracker: "Tracker",
  remote: "Remote", calendar: "Calendar", todo: "Shopping list", valve: "Valve", humidifier: "Humidifier",
  siren: "Siren", update: "Update", event: "Event", number: "Number", counter: "Counter",
};
// What the ring does on each kind of card.
const RING = {
  light: [
    ["Press once", "Open brightness or power controls"],
    ["Turn", "Adjust brightness, where supported"],
    ["Press again", "Finish adjusting"],
    ["Long press", "Additional power, color, warmth and individual-light controls, where supported"],
  ],
  switch: [
    ["Press once", "Open power controls"],
    ["Long press", "Additional controls"],
  ],
  input_boolean: [
    ["Press once", "Open power controls"],
    ["Long press", "Additional controls"],
  ],
  fan: [
    ["Press once", "Open speed or power controls"],
    ["Turn", "Adjust speed, where supported"],
    ["Press again", "Finish adjusting"],
    ["Long press", "Power, direction, oscillation and presets where supported"],
  ],
  climate: [
    ["Press once", "Open temperature adjustment"],
    ["Turn", "Adjust target temperature"],
    ["Press again", "Finish adjusting"],
    ["Long press", "Mode, presets, fan and swing where supported"],
  ],
  media_player: [
    ["Press once", "Open volume or playback controls"],
    ["Turn", "Adjust volume, where supported"],
    ["Press again", "Finish adjusting"],
    ["Long press", "Playback and power controls where supported"],
    ["Behind the dial", "Album art"],
  ],
  scene: [
    ["Press", "Opens it: press again for Run"],
    ["Hold, open", "Runs it"],
  ],
  script: [
    ["Press", "Opens it: press again for Run"],
    ["Hold, open", "Runs it"],
  ],
  button: [
    ["Press", "Opens it: press again for Run"],
    ["Hold, open", "Presses it"],
  ],
  input_button: [
    ["Press", "Opens it: press again for Run"],
    ["Hold, open", "Presses it"],
  ],
  camera: [
    ["Press", "Full screen"],
    ["Full screen", "A new picture every 3 s"],
  ],
  select: [["Press", "Its options: turn to one, press to choose it"]],
  input_select: [["Press", "Its options: turn to one, press to choose it"]],
  cover: [
    ["Press once", "Open shade controls"],
    ["Turn", "Adjust position, where supported"],
    ["Press again", "Finish adjusting"],
    ["Long press", "Additional Open and Close controls"],
  ],
  alarm_control_panel: [
    ["Press", "Opens it: press again to arm or disarm"],
    ["Code", "Turn to each digit, press to enter it, hold to rub out"],
    ["Entry delay", "Takes the screen, straight to the code"],
  ],
  lock: [
    ["Press", "Its Lock and Unlock options"],
    ["Turn", "Choose an option, then press to confirm"],
  ],
  sensor: [
    ["Display", "The live reading and its unit"],
    ["Press", "Opens the reading full screen"],
  ],
  binary_sensor: [
    ["Display", "The current status, updated by Home Assistant"],
    ["Press", "Opens the status full screen"],
  ],
  weather: [
    ["Display", "Current conditions and temperature"],
    ["Press", "Opens the weather full screen"],
  ],
};
const READING_DOMAINS = new Set([
  "sensor", "binary_sensor", "weather", "vacuum", "water_heater", "person", "device_tracker",
  "remote", "calendar", "todo", "valve", "humidifier", "siren", "update", "event", "number", "counter",
]);
// What a card's ring sets that can be limited, by domain (cards.py LIMITS):
// key, label, unit, and its widest range from the entity (else fixed).
const LIMITS = {
  climate: [["temperature", "Temperature", "°", (a) => [a.min_temp ?? 7, a.max_temp ?? 30], 0.5]],
  media_player: [["volume", "Volume", "%", () => [0, 100], 1]],
  cover: [["position", "Position", "%", () => [0, 100], 1]],
  light: [
    ["brightness", "Brightness", "%", () => [1, 100], 1],
    ["kelvin", "Warmth", "K", (a) => [a.min_color_temp_kelvin, a.max_color_temp_kelvin], 50],
  ],
  fan: [["percentage", "Speed", "%", () => [1, 100], 1]],
};
// An alarm's modes, in the ring's order, with Home Assistant's names (cards.py ALARM_MODES).
const ALARM_MODES = [
  ["home", "Home"],
  ["away", "Away"],
  ["night", "Night"],
  ["vacation", "Vacation"],
  ["custom_bypass", "Custom"],
];
const ALARM_ICONS = {
  home: "mdi:shield-home",
  night: "mdi:shield-moon",
  vacation: "mdi:airplane",
  custom_bypass: "mdi:shield-star",
};
const ALARM_ARMED = [154, 134, 255];
const ALARM_RED = [255, 59, 59];
const THERMOSTAT_RING = [
  ["Turn", "Target temperature"],
  ["Press", "Its dial; press again for eco, off and hot water"],
];
const WAKES = [
  ["auto", "Automatic", "The speaker that's playing, else after sunset a light that's on, else the chooser"],
  ["chooser", "Card chooser", "Browse all the cards selected in the Cards tab"],
  ["thermostat", "Thermostat controls", "Open this Nest's temperature and mode"],
];
// Someone across the room (the Nest's Farsight) and someone close (its
// approach reading), as Plumage's options name them.
const FARS = [
  ["glance", "Glance", "Clock, weather and read-only information designed in Glance"],
  ["wake", "Controls selected above", "Open the view chosen in step 1"],
  ["dark", "Nothing", "The screen stays dark"],
];
const NEARS = [
  ["wake", "Controls selected above", "Open the view chosen in step 1 without a touch"],
  ["glance", "Glance", "Show the read-only information screen instead of controls"],
  ["none", "Keep the distant view", "Keep whatever step 2 shows, including a dark screen"],
];
const ACTIVE = ["on", "playing", "open", "heat", "cool", "heat_cool", "auto"];

// The glance (glance.py): its layouts, the lines each has room for and
// where (nestlocal's screens.rs slots: baseline, style, width), and what a
// line can show.
const GLANCE_LAYOUTS = [
  ["clock", "Clock", "Time, date and lines"],
  ["temp", "Temperature", "The room, big"],
  ["weather", "Weather", "Outside, big"],
  ["analog", "Analog", "A clock face"],
  ["number", "Big number", "Any sensor"],
  ["agenda", "Up next", "Your next event"],
  ["battery", "Battery", "A car, a home battery"],
];
const GLANCE_PLACES = {
  clock: [
    [290, "quiet", 380],
    [352, "main", 330],
    [404, "pill", 290],
  ],
  temp: [
    [352, "main", 330],
    [402, "quiet", 300],
  ],
  weather: [
    [352, "main", 330],
    [402, "quiet", 300],
  ],
  analog: [[350, "quiet", 320]],
  number: [
    [370, "quiet", 320],
    [418, "pill", 230],
  ],
  agenda: [[370, "main", 320]],
  battery: [[398, "quiet", 280]],
};
const GLANCE_DEFAULTS = {
  clock: ["date", "weather", "whats_on"],
  temp: ["heating", "weather"],
  weather: ["forecast", "rain"],
  analog: ["date"],
  number: ["time", "none"],
  agenda: ["weather"],
  battery: ["none"],
};
const GLANCE_SOURCES = [
  [
    "On the Nest",
    [
      ["date", "Date"],
      ["date_short", "Short date"],
      ["time", "Time"],
      ["inside", "Inside temperature and humidity"],
      ["heating", "Heating and time to temperature"],
      ["whats_on", "What's on"],
      ["weather", "Weather now"],
    ],
  ],
  [
    "From Home Assistant",
    [
      ["forecast", "Today's high and low"],
      ["rain", "When rain arrives"],
      ["sun", "Sunrise or sunset"],
      ["playing", "Now playing"],
      ["calendar", "Next calendar event"],
      ["people", "Who's home"],
      ["entity", "A sensor or other entity…"],
    ],
  ],
  ["Advanced", [["template", "A template…"]]],
];
// Words for each kind of line where the preview has none yet (the layouts' thumbnails).
const GLANCE_SAMPLES = {
  date: ["Wednesday 11 November"],
  date_short: ["Wed 11 Nov"],
  time: ["14:05", "mdi:clock-outline"],
  inside: ["Inside 20.5° · 48%", "mdi:thermometer"],
  heating: ["Heating to 21°", "mdi:fire"],
  whats_on: ["2 lights on"],
  weather: ["9° · Partly cloudy", "mdi:weather-partly-cloudy"],
  forecast: ["High 12° · Low 5°", "mdi:thermometer"],
  rain: ["Rain from 15:00", "mdi:weather-rainy"],
  sun: ["Sunset 16:21", "mdi:weather-sunset-down"],
  playing: ["Dreams · Fleetwood Mac", "mdi:play"],
  calendar: ["16:30 Dentist", "mdi:calendar"],
  people: ["Alex home", "mdi:account"],
  entity: ["Electricity 24.3 p/kWh", "mdi:flash"],
  template: ["Your words"],
};
// What a line with nothing to say can show instead (glance.FALLBACKS).
const GLANCE_FALLBACKS = [
  ["none", "Nothing: the lines below move up"],
  ["date", "Date"],
  ["date_short", "Short date"],
  ["time", "Time"],
  ["inside", "Inside temperature and humidity"],
  ["heating", "Heating and time to temperature"],
  ["whats_on", "What's on"],
  ["weather", "Weather now"],
  ["forecast", "Today's high and low"],
  ["rain", "When rain arrives"],
  ["sun", "Sunrise or sunset"],
  ["playing", "Now playing"],
  ["calendar", "Next calendar event"],
  ["people", "Who's home"],
];
// The lines that can have nothing to say.
const GLANCE_CAN_BE_EMPTY = [
  "playing",
  "calendar",
  "entity",
  "template",
  "rain",
  "forecast",
  "weather",
  "sun",
  "people",
  "inside",
  "heating",
];
// When an entity's line shows (glance.WHENS).
const GLANCE_WHENS = [
  ["always", "Always"],
  ["on", "Only while it's on"],
  ["off", "Only while it's off"],
  ["is", "Only while it is…"],
  ["is_not", "Only while it isn't…"],
  ["above", "Only above…"],
  ["below", "Only below…"],
];

// Glance faces as cards (faces.py): their ids in the cards' order, what
// they're called until named, their icons, and what their actions can be.
const FACE = "plumage_face.";
const isFace = (id) => typeof id === "string" && id.startsWith(FACE);
// The Focus card (protocol 16): no entity, its timer on the Nest.
const FOCUS = "plumage_focus.focus";
const isFocus = (id) => id === FOCUS;
const FOCUS_PROTOCOL = 16;
// A camera's name left off, the notifications' sound, and Settings locked or
// hidden (nestlocal ui::PROTOCOL).
const LOCK_PROTOCOL = 17;
// Other rooms on a climate dial (#26, cards.py ROOM_COLOURS): at most three,
// each in one of these colours, its tick cased in black to show on any face.
const ROOMS_PROTOCOL = 18;
const ROOMS_MAX = 3;
const ROOM_COLOURS = [
  ["#F0E442", "Yellow"],
  ["#F49AC8", "Pink"],
  ["#4C9AFF", "Blue"],
];
// A notification's sound on the Nest.
const ALERT_SOUNDS = [
  ["chime", "Chime", "As now: the Nest's notification chime"],
  ["click", "Click", "Just the Nest's click"],
  ["none", "None", "Silent: it only lights up"],
];
const FOCUS_DEFAULTS = {
  focus: 25,
  short_break: 5,
  long_break: 15,
  every: 4,
  straight_on: false,
  keep_on: true,
  wake_to: true,
  sound: "three",
  busy_when: [],
  busy_end_after: 60,
  busy_status: "",
};
// Its lengths, as the panel lets them be set: [key, label, unit, min, max].
const FOCUS_LENGTHS = [
  ["focus", "Focus", "min", 5, 90],
  ["short_break", "Short break", "min", 1, 60],
  ["long_break", "Long break", "min", 1, 120],
  ["every", "Long break after", "blocks", 1, 12],
];
const FOCUS_SWITCHES = [
  [
    "keep_on",
    "Keep the screen on",
    "While a block runs or you're busy, the card stays on screen and other cards come back to it.",
  ],
  ["wake_to", "Wake to this card while it runs", "Takes the place of Wake to until it's back to ready."],
  [
    "straight_on",
    "Start the next block by itself",
    "Off: when a block ends it waits for a hold, so a break never starts while you're away.",
  ],
];
const FOCUS_SOUNDS = [
  ["three", "Three tones"],
  ["one", "One tone"],
  ["off", "Off"],
];
const FOCUS_ORANGE = [255, 138, 61];
const BREAK_TEAL = [77, 208, 225];
const BUSY_RED = [240, 68, 56];
const FACE_NAMES = {
  clock: "Clock",
  temp: "Temperature",
  weather: "Weather",
  analog: "Clock",
  number: "Number",
  agenda: "Up next",
  battery: "Battery",
};
const FACE_ICONS = {
  clock: "mdi:clock-outline",
  temp: "mdi:thermometer",
  weather: "mdi:weather-partly-cloudy",
  analog: "mdi:clock-time-four-outline",
  number: "mdi:numeric",
  agenda: "mdi:calendar",
  battery: "mdi:battery",
};
const FACE_ACTIONS = "light,switch,fan,input_boolean,scene,script,button,input_button";
const FACE_MAX_ACTIONS = 4;
// The card protocol that has faces (nestlocal ui::PROTOCOL).
const FACES_PROTOCOL = 13;
const newFaceId = () =>
  FACE + Array.from(crypto.getRandomValues(new Uint8Array(3)), (b) => b.toString(16).padStart(2, "0")).join("");

// The date's words in `language`, as the browser names them: days from
// Sunday, months as they read after a day's number; null where they aren't
// in the Latin alphabet, which is all the Nest's fonts draw.
function dateWords(language) {
  try {
    const part = (options, date, type) =>
      new Intl.DateTimeFormat(language, { ...options, timeZone: "UTC" })
        .formatToParts(date)
        .find((p) => p.type === type)?.value || "";
    const day = (i) => new Date(Date.UTC(2023, 0, 1 + i));
    const month = (i) => new Date(Date.UTC(2023, i, 11));
    const seven = [0, 1, 2, 3, 4, 5, 6];
    const twelve = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
    const words = {
      days: seven.map((i) => part({ weekday: "long" }, day(i), "weekday")),
      days_short: seven.map((i) => part({ weekday: "short" }, day(i), "weekday")),
      months: twelve.map((i) => part({ day: "numeric", month: "long" }, month(i), "month")),
      months_short: twelve.map((i) => part({ day: "numeric", month: "short" }, month(i), "month")),
    };
    const all = Object.values(words).flat();
    if (all.some((name) => !name || name.length > 24 || !/^[\p{Script=Latin}\p{M}\s.\-'’]+$/u.test(name))) return null;
    return words;
  } catch (_) {
    return null;
  }
}

function languageName(language) {
  try {
    return capitalise(new Intl.DisplayNames([language], { type: "language" }).of(language));
  } catch (_) {
    return language;
  }
}

// What a line (or the night) can follow.
const GLANCE_ENTITIES =
  "sensor,binary_sensor,input_number,input_text,input_boolean,input_datetime,counter,number,select,input_select,person,device_tracker,climate,weather,sun,lock,cover,timer,alarm_control_panel";
const GLANCE_QUIET = [196, 203, 211];
const PLUMAGE_ON = [255, 211, 154];
const GLANCE_NIGHT = [
  ["off", "Never: the same glance all day"],
  ["sun", "Sunset to sunrise"],
  ["hours", "Between set times"],
  ["sensor", "When a sensor says so"],
];
const DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const CONDITION_ICONS = {
  sunny: "weather-sunny",
  "clear-night": "weather-night",
  partlycloudy: "weather-partly-cloudy",
  rainy: "weather-rainy",
  pouring: "weather-pouring",
  snowy: "weather-snowy",
  "snowy-rainy": "weather-snowy",
  fog: "weather-fog",
  windy: "weather-windy",
  "windy-variant": "weather-windy",
  lightning: "weather-lightning",
  "lightning-rainy": "weather-lightning",
  hail: "weather-hail",
};
const CONDITION_NAMES = {
  partlycloudy: "Partly cloudy",
  "clear-night": "Clear",
  "snowy-rainy": "Sleet",
  "lightning-rainy": "Thunderstorms",
  "windy-variant": "Windy",
  exceptional: "",
};

// A layout's lines, as many as it has room for: as chosen, else its
// defaults (the night's, only the first): glance.lines_for.
function glanceLines(chosen, layout, night) {
  let lines = chosen?.[layout];
  if (!lines) lines = GLANCE_DEFAULTS[layout].map((s, i) => ({ source: i === 0 || !night ? s : "none" }));
  lines = lines.slice(0, GLANCE_PLACES[layout].length).map((l) => ({ ...l }));
  while (lines.length < GLANCE_PLACES[layout].length) lines.push({ source: "none" });
  return lines;
}

// "14:05", or "2:05" with " PM" where asked.
function glanceTime(minutes, twelve, ampm) {
  const h = Math.floor((((minutes % 1440) + 1440) % 1440) / 60);
  const m = ((minutes % 60) + 60) % 60;
  if (!twelve) return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
  return `${((h + 11) % 12) + 1}:${String(m).padStart(2, "0")}${ampm ? ` ${h < 12 ? "AM" : "PM"}` : ""}`;
}

// The Up next layout's "16:30 · in 2 h" (screens::event_when).
function glanceWhen(event, g, now) {
  const offset = g.offset || 0;
  const local = event.start + offset;
  const days = Math.floor(local / 86400) - Math.floor((now + offset) / 86400);
  const at = new Date(local * 1000);
  const day =
    days <= 0
      ? "today"
      : days === 1
        ? "tomorrow"
        : days <= 6
          ? DAY_NAMES[at.getUTCDay()]
          : `${DAY_NAMES[at.getUTCDay()].slice(0, 3)} ${at.getUTCDate()} ${MONTH_NAMES[at.getUTCMonth()]}`;
  if (event.all_day) return `All day · ${day}`;
  const time = glanceTime(Math.floor((local % 86400) / 60), g.clock?.hours === 12, true);
  const away = Math.ceil((event.start - now) / 60);
  const soon = away <= 0 ? "now" : away < 60 ? `in ${away} min` : days === 0 ? `in ${Math.round(away / 60)} h` : day;
  return `${time} · ${soon}`;
}

const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const domainOf = (id) => id.split(".")[0];

// The Nest's screens as Thaw draws them (booyasatoshi/thaw:
// crates/nestlocal/src/ui/screens.rs and paint.rs), at 480 × 480, as SVG:
// sizes and colours, in either of its looks (Nest's ticks, Plumage's arc).
const N = {
  WHITE: [255, 255, 255],
  GREY: [168, 173, 181],
  DIM: [92, 96, 104],
  BLACK: [0, 0, 0],
  HEAT: [241, 90, 0],
  COOL: [26, 111, 216],
  MEDIA: [63, 209, 195],
  AMBER: [246, 136, 0],
  NOW: [255, 246, 214],
  ACTION: [255, 196, 87],
  COVER: [120, 170, 255],
  FAN: [126, 196, 220],
  ECO: [76, 175, 80],
  WARM: [255, 169, 87],
  TRACK: [34, 34, 37],
  FACE: [0, 0, 0],
  COOL_GLOW: [20, 160, 255],
  SOFT: [255, 225, 205],
  UNDER: [163, 173, 184],
};
// Porcelain is shared with the thermostat's paint.rs. Keep the Nest palette
// above separate: its original preview still draws its original colours.
const P = {
  INK: [30, 44, 65],
  MUTED: [105, 119, 135],
  SURFACE: [246, 244, 238],
  CARD: [255, 255, 252],
  MIST: [232, 240, 241],
  BORDER: [215, 224, 224],
  LIGHT: [20, 137, 142],
  MEDIA: [92, 91, 166],
  CLIMATE: [187, 91, 112],
  COOL: [66, 121, 186],
  SECURITY: [115, 103, 160],
  COVER: [69, 123, 164],
  FAN: [43, 139, 143],
  SCENE: [149, 104, 165],
  DANGER: [178, 65, 81],
};
// A separate preset: Porcelain's colours and saved selection stay intact.
const A = {
  INK: [242, 246, 255],
  MUTED: [155, 177, 209],
  SURFACE: [13, 18, 42],
  CARD: [28, 40, 72],
  MIST: [20, 31, 62],
  BORDER: [66, 87, 127],
  LIGHT: [44, 231, 205],
  MEDIA: [173, 139, 255],
  CLIMATE: [255, 168, 120],
  COOL: [90, 169, 255],
  SECURITY: [118, 237, 183],
  COVER: [103, 173, 255],
  FAN: [75, 219, 247],
  SCENE: [245, 136, 207],
  DANGER: [255, 103, 137],
};
const PLUMAGE_THEMES = {
  cobalt: {
    name: 'Cobalt', finish: 'Blue glaze · porcelain · amber', dark: true,
    palette: {
      INK:[249,248,239], MUTED:[221,234,250], SURFACE:[24,64,140], CARD:[31,73,146],
      MIST:[27,74,151], BORDER:[84,125,188], LIGHT:[162,237,216], MEDIA:[226,202,255],
      CLIMATE:[255,207,151], COOL:[176,225,255], SECURITY:[180,237,198],
      COVER:[191,222,255], FAN:[169,236,239], SCENE:[255,203,229], DANGER:[255,187,196]
    }
  },
  juniper: {
    name: 'Juniper', finish: 'Celadon · forest · clay', dark: false,
    palette: {
      INK:[29,54,46], MUTED:[35,64,47], SURFACE:[233,239,224], CARD:[247,248,236],
      MIST:[211,225,205], BORDER:[176,196,175], LIGHT:[28,83,64], MEDIA:[84,66,107],
      CLIMATE:[116,57,34], COOL:[35,76,113], SECURITY:[31,83,58],
      COVER:[40,79,88], FAN:[25,82,78], SCENE:[103,60,85], DANGER:[131,41,51]
    }
  },
  ember: {
    name: 'Ember', finish: 'Smoked plum · copper · dusk', dark: true,
    palette: {
      INK:[255,239,224], MUTED:[244,218,195], SURFACE:[38,22,33], CARD:[67,39,47],
      MIST:[61,31,39], BORDER:[112,71,76], LIGHT:[151,218,183], MEDIA:[224,177,225],
      CLIMATE:[255,177,114], COOL:[153,202,241], SECURITY:[159,220,183],
      COVER:[180,198,230], FAN:[147,213,211], SCENE:[245,176,179], DANGER:[255,135,153]
    }
  }
};

// Visible material gradients are shared by every screen and shared by previews and firmware.
// The diagonal color travel is deliberate; radial highlights add depth without motion.
const PLUMAGE_GRADIENTS = {
  cobalt: {
    name: 'Azure into cobalt and indigo',
    from: [0, 0], to: [1, 1],
    stops: [
      [0, [24,94,196]], [.26, [22,70,169]], [.56, [19,48,133]],
      [.80, [29,30,107]], [1, [16,24,77]]
    ],
    highlights: [
      { color:[79,184,255], x:50, y:80, radius:300, strength:.20 },
      { color:[49,159,255], x:430, y:380, radius:300, strength:.45 }
    ],
    stateGlow: .045
  },
  juniper: {
    name: 'Warm cream into eucalyptus glaze',
    from: [0, 0], to: [1, 1],
    stops: [
      [0, [255,247,214]], [.24, [239,242,215]], [.50, [219,234,208]],
      [.78, [180,208,174]], [1, [132,181,148]]
    ],
    highlights: [
      { color:[255,213,129], x:70, y:80, radius:300, strength:.21 },
      { color:[58,135,104], x:450, y:390, radius:240, strength:.20 }
    ],
    stateGlow: .025
  },
  ember: {
    name: 'Raspberry plum into copper light',
    from: [0, 0], to: [1, 1],
    stops: [
      [0, [88,26,87]], [.28, [72,22,65]], [.52, [51,23,48]],
      [.74, [97,39,49]], [1, [120,54,35]]
    ],
    highlights: [
      { color:[203,63,132], x:80, y:90, radius:330, strength:.30 },
      { color:[255,150,65], x:440, y:400, radius:280, strength:.30 }
    ],
    stateGlow: .045
  }
};


const mixRgb = (from, to, amount) => from.map((value, i) => Math.round(value + (to[i] - value) * amount));
const porcelainInk = (c, palette = P) => {
  const mapped = [
    [N.WHITE, P.INK],
    [N.GREY, P.MUTED],
    [N.DIM, P.BORDER],
    [N.BLACK, P.SURFACE],
    [N.HEAT, P.CLIMATE],
    [N.COOL, P.COOL],
    [N.MEDIA, P.MEDIA],
    [N.AMBER, P.CLIMATE],
    [N.ACTION, P.SCENE],
    [N.COVER, P.COVER],
    [N.FAN, P.FAN],
    [N.ECO, P.LIGHT],
    [N.WARM, P.LIGHT],
    [N.TRACK, P.BORDER],
    [N.SOFT, P.MUTED],
    [N.UNDER, P.MUTED],
    [GLANCE_QUIET, P.MUTED],
    [PLUMAGE_ON, P.LIGHT],
    [[255, 232, 218], P.MUTED],
    [[255, 154, 92], P.CLIMATE],
    [[130, 178, 255], P.COOL],
  ];
  const base = mapped.find(([from]) => sameRgb(c, from))?.[1] || c;
  if (palette === P) return base;
  const key = Object.keys(P).find((name) => sameRgb(P[name], base));
  return key ? palette[key] : base;
};
const DEVICE_ICONS = {
  media_player: { tv: "mdi:television", receiver: "mdi:audio-video", speaker: "mdi:speaker", soundbar: "mdi:soundbar" },
  switch: { outlet: "mdi:power-socket-us", switch: "mdi:toggle-switch-variant" },
  cover: {
    garage: "mdi:garage",
    gate: "mdi:gate",
    door: "mdi:door",
    window: "mdi:window-closed",
    blind: "mdi:blinds",
    curtain: "mdi:curtains",
    shutter: "mdi:window-shutter",
    awning: "mdi:awning",
    shade: "mdi:roller-shade",
  },
  sensor: {
    temperature: "mdi:thermometer",
    humidity: "mdi:water-percent",
    pressure: "mdi:gauge",
    atmospheric_pressure: "mdi:gauge",
    wind_speed: "mdi:weather-windy",
    wind_direction: "mdi:compass",
    precipitation: "mdi:weather-rainy",
    illuminance: "mdi:brightness-6",
    power: "mdi:flash",
    energy: "mdi:lightning-bolt",
    battery: "mdi:battery",
    voltage: "mdi:flash",
    current: "mdi:current-ac",
    carbon_dioxide: "mdi:molecule-co2",
    pm25: "mdi:air-filter",
  },
  binary_sensor: {
    door: "mdi:door",
    window: "mdi:window-closed",
    motion: "mdi:motion-sensor",
    occupancy: "mdi:home-account",
    moisture: "mdi:water-alert",
    smoke: "mdi:smoke-detector",
    battery: "mdi:battery-alert",
    connectivity: "mdi:lan-connect",
    lock: "mdi:lock",
    opening: "mdi:door-open",
  },
};
function entityIcon(id, state, given = "") {
  if (given || state?.attributes?.icon) return given || state.attributes.icon;
  const domain = domainOf(id || "");
  const deviceClass = state?.attributes?.device_class;
  if (DEVICE_ICONS[domain]?.[deviceClass]) return DEVICE_ICONS[domain][deviceClass];
  if (domain === "light") {
    const name = `${id} ${state?.attributes?.friendly_name || ""}`.toLowerCase();
    if (/strip|led/.test(name)) return "mdi:led-strip-variant";
    if (/pendant/.test(name)) return "mdi:ceiling-light";
    if (/ceiling|downlight|recessed/.test(name)) return "mdi:ceiling-light";
    if (/lamp|reading|bedside/.test(name)) return "mdi:floor-lamp";
    if (/wall|sconce/.test(name)) return "mdi:wall-sconce-flat";
  }
  return ICONS[domain] || "mdi:gesture-tap-button";
}
// Referenced catalogue PNGs are sent to the Nest; Thaw also has base fallbacks.
// Unrecognised custom icons
// still use Home Assistant's own icon renderer below.
function illustrationAsset(icon, hint = "") {
  const key = String(icon || "").toLowerCase();
  const all = `${key} ${hint}`.toLowerCase();
  if (key.includes("weather") || key.includes("clear-night")) {
    const weather = /snow.*rain|rain.*snow|sleet/.test(key)
      ? "sleet"
      : /lightning|thunder/.test(key)
        ? "thunder"
        : /partly|partlycloudy/.test(key)
          ? "partly-cloudy"
          : /clear-night|night/.test(key)
            ? "clear-night"
            : /sunny/.test(key)
              ? "sunny"
              : /hail/.test(key)
                ? "hail"
                : /snow/.test(key)
                  ? "snow"
                  : /rain|pouring/.test(key)
                    ? "rain"
                    : /fog|mist/.test(key)
                      ? "fog"
                      : /wind/.test(key)
                        ? "wind"
                        : "cloudy";
    return `weather-${weather}.png`;
  }
  const asset = /television|chromecast|\btv\b/.test(all)
    ? "tv"
    : /camera|cctv|doorbell/.test(all)
      ? "camera"
      : /blinds|shutter|curtain|cover/.test(all)
        ? "blinds"
        : /thermostat|radiator|heating|climate/.test(all)
          ? "thermostat"
          : /lock/.test(all)
            ? "door-lock"
            : /shield|security|alarm/.test(all)
            ? "security"
            : /speaker|soundbar|music|audio|sonos|media_player/.test(all)
              ? "speaker"
              : /fan/.test(all)
                ? "fan"
                : /light|lamp|bulb/.test(all)
                  ? /outside|outdoor|exterior|porch|garden|patio/.test(all)
                    ? "outdoor-light"
                    : /lamp|reading|bedside/.test(all) ? "lamp" : "light-bulb"
                  : /scene|script|automation/.test(all)
                    ? "scene"
                    : null;
  return asset ? `${asset}.png` : null;
}
function artworkState(kind, card) {
  if (kind === "lights") {
    const lights = card.lights || [];
    const active = lights.filter((light) => light.on);
    return {
      kind: "light",
      powered: active.length > 0,
      active: active.length > 0,
      level: active.length ? active.reduce((sum, light) => sum + (light.brightness ?? 100), 0) / active.length : 0,
    };
  }
  if (kind === "fan")
    return { kind, powered: !!card.on, active: !!card.on, level: card.on ? (card.percentage ?? 100) : 0 };
  if (kind === "media")
    return {
      kind,
      powered: !["off", "standby", "unavailable", "unknown"].includes(card.state),
      active: card.state === "playing",
      level: 100,
    };
  if (kind === "climate")
    return {
      kind,
      powered: card.mode !== "off",
      active: ["heating", "preheating", "cooling"].includes(card.action),
      level: 100,
    };
  if (kind === "alarm")
    return {
      kind,
      powered: card.state !== "unavailable",
      active: !!card.state && card.state !== "disarmed",
      level: 100,
    };
  return { kind, powered: kind !== "missing", active: ["opening", "closing"].includes(card.state), level: 100 };
}
// paint::fade_edge: the face's glow darkens to black from radius 150 to 226
// (of the display's 240), smoothly, so the glass meets the device's bezel.
const FADE = [150, 226];
const TICKS = 147;
const SPAN = 292;
const NUMBER = 299;
const NEST_ICONS = {
  light: "mdi:lightbulb",
  switch: "mdi:toggle-switch-variant",
  input_boolean: "mdi:toggle-switch-variant",
  fan: "mdi:fan",
  climate: "mdi:thermostat",
  media_player: "mdi:speaker",
};
const sameRgb = (a, b) => a[0] === b[0] && a[1] === b[1] && a[2] === b[2];
const css = (c, a = 1) => (a >= 1 ? `rgb(${c.join(",")})` : `rgba(${c.join(",")},${Math.round(a * 1000) / 1000})`);
// Where a value sits along a ring that stops at its limits ([lowest,
// highest], from the card), 0..1; without any, along 0 to 100.
const alongRing = (value, limits) => {
  const [low, high] = Array.isArray(limits) && limits[0] < limits[1] ? limits : [0, 100];
  return (value - low) / (high - low);
};
const tickAt = (f) => Math.round(Math.max(0, Math.min(1, f)) * (TICKS - 1));
const tickAngle = (i) => -SPAN / 2 + (SPAN * i) / (TICKS - 1);
const onCircle = (deg, r) => {
  const a = (deg * Math.PI) / 180;
  return [240 + r * Math.sin(a), 240 - r * Math.cos(a)];
};
const r1 = (n) => Math.round(n * 10) / 10;
const capitalise = (s) => (s ? s[0].toUpperCase() + s.slice(1) : "");
let faceIds = 0;

class Face {
  constructor(look = "plumage") {
    this.look = typeof look === "string" ? look : look ? "plumage" : "nest";
    this.plumage = this.look !== "nest";
    this.preset = PLUMAGE_THEMES[this.look] || null;
    this.aurora = this.preset ? this.preset.dark : this.look === "aurora";
    this.palette = this.preset?.palette || (this.aurora ? A : P);
    this.defs = [];
    this.svg = [];
    this.icons = [];
  }

  id() {
    faceIds += 1;
    return `nf${faceIds}`;
  }

  // paint::face: black (or the Nest's heating orange), or Plumage's black
  // face glowing from the middle with what's on (heating's amber, cooling's
  // lighter blue), black again by the glass's edge.
  face(bg) {
    if (!this.plumage) {
      this.svg.push(`<rect width="480" height="480" fill="${css(bg)}"/>`);
      return;
    }
    if (this.preset) {
      const material = PLUMAGE_GRADIENTS[this.look];
      const id = this.id();
      const stops = material.stops
        .map(([at, colour]) => `<stop offset="${at}" stop-color="${css(colour)}"/>`)
        .join("");
      this.defs.push(
        `<linearGradient id="${id}" x1="${material.from[0]}" y1="${material.from[1]}" x2="${material.to[0]}" y2="${material.to[1]}">${stops}</linearGradient>`,
      );
      this.svg.push(`<rect width="480" height="480" fill="url(#${id})"/>`);
      material.highlights.forEach((light) =>
        this.glow(light.color, light.x, light.y, light.radius, light.strength),
      );
      if (!sameRgb(bg, N.BLACK)) this.glow(porcelainInk(bg, this.palette), 240, 310, 270, material.stateGlow);
      return;
    }
    if (this.aurora) {
      const accent = sameRgb(bg, N.BLACK) ? A.LIGHT : porcelainInk(bg, A);
      this.accent = accent;
      const companion = [A.LIGHT, A.FAN, A.SECURITY].some((colour) => sameRgb(colour, accent))
        ? A.MEDIA
        : [A.MEDIA, A.SCENE].some((colour) => sameRgb(colour, accent))
          ? A.COOL
          : sameRgb(accent, A.CLIMATE)
            ? A.SCENE
            : A.FAN;
      const id = this.id();
      this.defs.push(
        `<linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${css(mixRgb([12, 22, 47], accent, 0.3))}"/><stop offset=".5" stop-color="${css(mixRgb([17, 25, 55], accent, 0.14))}"/><stop offset="1" stop-color="${css(mixRgb([23, 18, 48], companion, 0.3))}"/></linearGradient>`,
      );
      this.svg.push(`<rect width="480" height="480" fill="url(#${id})"/>`);
      this.glow(accent, 75, 115, 410, 0.28);
      this.glow(companion, 390, 395, 390, 0.24);
      return;
    }
    const id = this.id();
    this.defs.push(
      `<linearGradient id="${id}" x1="0" y1="0" x2="0.7" y2="1"><stop offset="0" stop-color="${css(P.SURFACE)}"/><stop offset="0.6" stop-color="${css(P.SURFACE)}"/><stop offset="1" stop-color="${css(P.MIST)}"/></linearGradient>`,
    );
    this.svg.push(`<rect width="480" height="480" fill="url(#${id})"/>`);
  }

  // Black over the glow from FADE[0] out, wholly by FADE[1]: smoothstep's
  // curve, as nestlocal works it out pixel by pixel.
  fadeEdge() {
    const id = this.id();
    const [inner, outer] = FADE;
    const stops = [0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1]
      .map((t) => {
        const a = t * t * (3 - 2 * t);
        return `<stop offset="${r1(((inner + t * (outer - inner)) / outer) * 1000) / 1000}" stop-color="#000" stop-opacity="${r1(a * 1000) / 1000}"/>`;
      })
      .join("");
    this.defs.push(
      `<radialGradient id="${id}" cx="240" cy="240" r="${outer}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#000" stop-opacity="0"/>${stops}</radialGradient>`,
    );
    this.svg.push(`<rect width="480" height="480" fill="url(#${id})"/>`);
  }

  glow(c, cx, cy, r, strength) {
    const id = this.id();
    const stops = [0, 0.2, 0.4, 0.6, 0.8, 1]
      .map(
        (d) =>
          `<stop offset="${d}" stop-color="${css(c)}" stop-opacity="${r1(strength * (1 - d) * (1 - d) * 100) / 100}"/>`,
      )
      .join("");
    this.defs.push(
      `<radialGradient id="${id}" cx="${cx}" cy="${cy}" r="${r}" gradientUnits="userSpaceOnUse">${stops}</radialGradient>`,
    );
    this.svg.push(`<circle cx="${cx}" cy="${cy}" r="${r}" fill="url(#${id})"/>`);
  }

  // paint::ring_shaped: `of(i)` gives each tick { c, a, shape }; shape
  // "short" (the ring's), "long" (a set value), "wide" (the temperature
  // now). `gap` ticks are left out (under the temperature now's number).
  ring(of, gap = null) {
    if (this.plumage) {
      this.arc(of);
      return;
    }
    const plain = [];
    const marks = [];
    for (let i = 0; i < TICKS; i++) {
      const t = of(i);
      if (gap && t.shape === "short" && i >= gap[0] && i <= gap[1]) continue;
      const [length, inner, rim] =
        t.shape === "long" ? [73, 2.3, 4.3] : t.shape === "wide" ? [54, 2.8, 3.3] : [54, 1.2, 1.2];
      (t.shape === "short" ? plain : marks).push(
        `<path d="${wedge(tickAngle(i), 233 - length, 233, inner, rim)}" fill="${css(t.c, t.a ?? 1)}"/>`,
      );
    }
    this.svg.push(plain.join(""), marks.join(""));
  }

  // paint::arc: one band on a faint track, lit slices glowing, a set value
  // a white knob, the temperature now a dot.
  arc(of) {
    const P = this.palette;
    const radius = 216;
    const ticks = Array.from({ length: TICKS }, (_, i) => of(i));
    this.svg.push(
      `<path d="${arcPath(-0.5, TICKS - 0.5, radius)}" stroke="${css(P.BORDER)}" stroke-width="7" fill="none" stroke-linecap="round"/>`,
    );
    const lit = (tick) => tick && (tick.a ?? 1) >= 0.03 && !sameRgb(tick.c, N.DIM);
    ticks.forEach((tick, i) => {
      if (!lit(tick) || tick.shape !== "short") return;
      this.svg.push(
        `<path d="${arcPath(i - 0.5, i + 0.56, radius)}" stroke="${css(porcelainInk(tick.c, this.palette), tick.a ?? 1)}" stroke-width="7" fill="none"/>`,
      );
    });
    ticks.forEach((tick, i) => {
      if (tick.shape === "short") return;
      const [x, y] = onArc(i, radius).map(r1);
      this.svg.push(
        `<circle cx="${x}" cy="${y}" r="${tick.shape === "long" ? 6 : 3.5}" fill="${css(porcelainInk(tick.c, this.palette))}" stroke="${css(P.CARD)}" stroke-width="2"/>`,
      );
    });
  }

  font(kind) {
    if (this.plumage)
      return kind === "digits"
        ? "'Plumage Outfit','Plumage DM Sans',system-ui,sans-serif"
        : "'Plumage DM Sans',system-ui,sans-serif";
    return "'Akkurat','Helvetica Neue',Roboto,system-ui,sans-serif";
  }

  // paint::text, centred on x (or from it), fitted to `max` px.
  text(
    x,
    y,
    s,
    size,
    { weight = 400, c = N.WHITE, a = 1, spacing = 0, anchor = "middle", kind = "regular", max = 340 } = {},
  ) {
    const w = kind === "digits" ? 300 : weight;
    const fitted = this.plumage
      ? previewFit(String(s ?? ""), size, spacing, max, w, this.font(kind))
      : fit(String(s ?? ""), size, spacing, max);
    this.svg.push(
      `<text x="${r1(x)}" y="${r1(y)}" text-anchor="${anchor}" font-family="${this.font(kind)}" font-size="${size}" font-weight="${w}"${spacing ? ` letter-spacing="${spacing}"` : ""} fill="${css(this.plumage ? porcelainInk(c, this.palette) : c, a)}">${esc(fitted)}</text>`,
    );
  }

  // A card's name: the Nest's capitals, or as written on Plumage's.
  label(y, s, c) {
    if (this.plumage) this.text(240, y, s, 22, { weight: 500, c, max: 300 });
    else this.text(240, y, String(s ?? "").toUpperCase(), 22, { weight: 500, c, spacing: 1.5, max: 300 });
  }

  line(y, s, c) {
    if (s) this.text(240, y, s, 20, { c, max: 320 });
  }

  // Words above or under a dial's number.
  dialWords(y, s, c, icon = null) {
    if (!this.plumage) {
      this.text(240, y, String(s).toUpperCase(), 25, { weight: 500, c, spacing: 1.5, max: 300 });
      return;
    }
    if (y >= NUMBER) {
      this.text(240, y, s, 21, { c: N.UNDER });
      return;
    }
    const mid = y - 9;
    const words = Math.min(estimate(s, 18, 0), 260);
    const room = icon ? 26 : 0;
    const width = words + room + 34;
    const left = 240 - width / 2;
    this.pill(left, mid - 19, width, 38, c, 0.18);
    if (icon) this.icon(icon, left + 27, mid, 20, c);
    this.text(left + 17 + room, mid + 6.5, s, 18, { weight: 500, c, anchor: "start", max: 260 });
  }

  // A dial's number: 21, with the Nest's raised 5 (Plumage's .5) for a half.
  big(value, half, unit, c = N.WHITE) {
    const whole = half ? Math.floor(value) : Math.round(value);
    const small = half && value - Math.floor(value) >= 0.25 ? (this.plumage ? ".5" : "5") : unit;
    const tail = small ? `<tspan font-size="52" dx="4" dy="-82" letter-spacing="0">${esc(small)}</tspan>` : "";
    this.svg.push(
      `<text x="240" y="${NUMBER}" text-anchor="middle" font-family="${this.font("digits")}" font-size="170" font-weight="300" letter-spacing="-4" fill="${css(this.plumage ? porcelainInk(c, this.palette) : c)}">${whole}${tail}</text>`,
    );
  }

  icon(name, cx, cy, size, c, hint = "") {
    if (name) {
      const fallback = this.plumage ? illustrationAsset(name, hint) : null;
      const illustration = this.plumage && size >= 100 && /^[a-z0-9-]+$/.test(this.cardArtwork || "")
        ? `${this.cardArtwork}.png`
        : fallback;
      const state = illustration?.startsWith("weather-")
        ? { kind: "weather", powered: true, active: true, level: 100 }
        : this.artState || { kind: "device", powered: true, active: false, level: 100 };
      this.icons.push({ name, cx, cy, size, c: this.plumage ? porcelainInk(c, this.palette) : c, illustration, fallback, state });
    }
  }

  pill(x, y, w, h, c, a = 1) {
    this.svg.push(
      `<rect x="${r1(x)}" y="${r1(y)}" width="${r1(w)}" height="${h}" rx="${h / 2}" fill="${css(this.plumage ? porcelainInk(c, this.palette) : c, a)}"/>`,
    );
  }

  picture(url, cx, cy, size, radius) {
    const id = this.id();
    const [x, y] = [cx - size / 2, cy - size / 2];
    this.defs.push(
      `<clipPath id="${id}"><rect x="${x}" y="${y}" width="${size}" height="${size}" rx="${radius}"/></clipPath>`,
    );
    this.svg.push(
      `<rect x="${x}" y="${y}" width="${size}" height="${size}" rx="${radius}" fill="#222"/>`,
      `<image href="${esc(url)}" x="${x}" y="${y}" width="${size}" height="${size}" preserveAspectRatio="xMidYMid slice" clip-path="url(#${id})"/>`,
    );
  }

  html() {
    const icons = this.icons
      .map((i) =>
        i.illustration
          ? `<img class="nart asset-${i.illustration.replace(".png", "")} ${i.state.powered ? "is-on" : "is-off"} ${i.state.active ? "is-active" : ""} kind-${i.state.kind}" src="${esc(`/plumage_static/artwork/${i.illustration}`)}" data-art-fallback="${esc(`/plumage_static/artwork/${i.fallback || "thermostat.png"}`)}" alt="" style="left:${r1((i.cx - i.size / 2) / 4.8)}%;top:${r1((i.cy - i.size / 2) / 4.8)}%;width:${r1(i.size / 4.8)}%;height:${r1(i.size / 4.8)}%;--art-brightness:${i.state.powered ? r1(0.72 + (Math.max(0, Math.min(100, i.state.level)) / 100) * 0.34) : 0.48};--art-saturation:${i.state.powered ? 1 : 0.4};--art-glow:${i.state.active ? 8 : 0}px;--art-glow-colour:${css(i.c, 0.25)}">`
          : `<ha-icon class="nicon" icon="${esc(i.name)}" style="left:${r1(i.cx / 4.8)}%;top:${r1(i.cy / 4.8)}%;--s:${r1(i.size / 4.8)};color:${css(i.c)}"></ha-icon>`,
      )
      .join("");
    return `<svg class="nface${this.aurora ? " aurora" : this.plumage ? " porcelain" : ""}" viewBox="0 0 480 480" aria-hidden="true"><defs>${this.defs.join("")}</defs>${this.svg.join("")}</svg>${icons}`;
  }
}

// Renderer API 1 consumes the same bounded JSON scenes installed on the Nest.
// Native nodes retain the established complex screen; every other node comes
// directly from the package rather than another theme-specific JS renderer.
const PACK_MAX_BYTES = 1048576;
const packTemplate = (value, bindings) => String(value ?? "").replace(/\{([a-z0-9_.]+)\}/gi, (_, key) => String(bindings[key] ?? ""));
async function packSha256(buffer) {
  if (globalThis.crypto?.subtle) {
    const hash = await crypto.subtle.digest("SHA-256", buffer);
    return Array.from(new Uint8Array(hash), (b) => b.toString(16).padStart(2, "0")).join("");
  }
  // Local Home Assistant HTTP pages may have no WebCrypto secure context.
  const k = [0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
  const h = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
  const bytes = new Uint8Array(buffer);
  const padded = new Uint8Array(Math.ceil((bytes.length + 9) / 64) * 64);
  padded.set(bytes); padded[bytes.length] = 0x80;
  const view = new DataView(padded.buffer);
  view.setUint32(padded.length - 4, bytes.length * 8);
  const rotr = (x, n) => (x >>> n) | (x << (32 - n));
  const w = new Uint32Array(64);
  for (let offset = 0; offset < padded.length; offset += 64) {
    for (let i = 0; i < 16; i++) w[i] = view.getUint32(offset + i * 4);
    for (let i = 16; i < 64; i++) {
      const s0 = rotr(w[i-15],7) ^ rotr(w[i-15],18) ^ (w[i-15] >>> 3);
      const s1 = rotr(w[i-2],17) ^ rotr(w[i-2],19) ^ (w[i-2] >>> 10);
      w[i] = (w[i-16] + s0 + w[i-7] + s1) >>> 0;
    }
    let [a,b,c,d,e,f,g,z] = h;
    for (let i = 0; i < 64; i++) {
      const s1 = rotr(e,6) ^ rotr(e,11) ^ rotr(e,25);
      const t1 = (z + s1 + ((e & f) ^ (~e & g)) + k[i] + w[i]) >>> 0;
      const s0 = rotr(a,2) ^ rotr(a,13) ^ rotr(a,22);
      const t2 = (s0 + ((a & b) ^ (a & c) ^ (b & c))) >>> 0;
      z=g;g=f;f=e;e=(d+t1)>>>0;d=c;c=b;b=a;a=(t1+t2)>>>0;
    }
    [a,b,c,d,e,f,g,z].forEach((value, i) => { h[i] = (h[i] + value) >>> 0; });
  }
  return h.map((value) => value.toString(16).padStart(8,"0")).join("");
}
function packColour(value, pack) {
  const colour = String(value || "").startsWith("$") ? pack.palette?.[String(value).slice(1)] : value;
  return /^#[0-9a-f]{6}$/i.test(colour || "") ? colour : "#ffffff";
}
function packFont(pack, key) {
  if (pack.fonts?.[key]) return `PlumagePack-${pack._hash}-${Object.keys(pack.fonts).indexOf(key)}`;
  return ["digits", "clock"].includes(key) ? "Plumage Outfit" : "Plumage DM Sans";
}
function visualPackFace(pack, scene, context, native) {
  const nodes = pack?.scenes?.[scene]?.nodes;
  if (!nodes) return null;
  const svg = (body) => `<svg class="nface visual-pack-layer" viewBox="0 0 480 480" aria-hidden="true">${body}</svg>`;
  const bindings = context.bindings || {};
  const parts = [svg(`<rect width="480" height="480" fill="${packColour("$background", pack)}"/>`)];
  for (const node of nodes) {
    const n = Object.fromEntries(Object.entries(node).map(([key, value]) => [key, typeof value === "string" && ["text", "name", "source"].includes(key) ? packTemplate(value, bindings) : value]));
    if (n.when) {
      const inverse = n.when.startsWith("!");
      const key = inverse ? n.when.slice(1) : n.when;
      const value = key === "art" ? context.art : key === "photo" ? context.photo : bindings[key];
      const truth = value != null && value !== "" && ![false, "false", 0, "0", "off"].includes(value);
      if (truth === inverse) continue;
    }
    for (const field of ["x", "y", "x2", "y2", "width", "height", "radius", "size", "box_size", "opacity", "spacing", "max_width"])
      if (n[field] != null && !Number.isFinite(n[field])) n[field] = 0;
    const opacity = Math.max(0, Math.min(1, n.opacity ?? 1));
    const fill = packColour(n.color, pack);
    let body = "";
    if (n.op === "native") {
      parts.length = 0;
      parts.push(`<div class="visual-pack-native">${native()}</div>`);
      continue;
    }
    if (n.op === "rect") body = `<rect x="${n.x}" y="${n.y}" width="${n.width}" height="${n.height}" rx="${n.radius || 0}" fill="${fill}"/>`;
    else if (n.op === "circle") body = `<circle cx="${n.x}" cy="${n.y}" r="${n.radius}" fill="${fill}"/>`;
    else if (n.op === "line") body = `<line x1="${n.x}" y1="${n.y}" x2="${n.x2}" y2="${n.y2}" stroke="${fill}" stroke-width="${n.width}"/>`;
    else if (n.op === "text") {
      const family = packFont(pack, n.font || "regular");
      const weight = n.font === "medium" ? 500 : ["digits", "clock"].includes(n.font) ? 300 : 400;
      const text = previewFit(n.text, n.size, n.spacing || 0, n.max_width ?? 400, weight, `'${family}'`);
      const anchor = n.align === "left" ? "start" : n.align === "right" ? "end" : "middle";
      body = `<text x="${n.x}" y="${n.y}" text-anchor="${anchor}" font-family="${esc(family)}" font-weight="${weight}" font-size="${n.size}" letter-spacing="${n.spacing || 0}" fill="${fill}">${esc(text)}</text>`;
    } else if (n.op === "path" || n.op === "icon") {
      const glyph = n.op === "path" ? n : pack.glyphs?.[n.name];
      if (glyph) {
        const box = glyph.box_size || 24;
        const offset = box === 960 ? box : 0;
        body = `<path d="${esc(glyph.path)}" transform="translate(${n.x - n.size / 2} ${n.y - n.size / 2}) scale(${n.size / box}) translate(0 ${offset})" fill="${fill}"/>`;
      } else if (n.op === "icon" && n.name) {
        parts.push(`<ha-icon class="nicon visual-pack-icon" icon="${esc(n.name)}" style="left:${n.x / 4.8}%;top:${n.y / 4.8}%;--s:${n.size / 4.8};color:${fill};opacity:${opacity}"></ha-icon>`);
      }
    } else if (n.op === "image") {
      const url = n.source === "$art" ? context.art : n.source === "$photo" ? context.photo : pack.images?.[n.source] ? `data:image/png;base64,${pack.images[n.source]}` : null;
      if (url) body = `<image href="${esc(url)}" x="${n.x - n.size / 2}" y="${n.y - n.size / 2}" width="${n.size}" height="${n.size}" preserveAspectRatio="xMidYMid meet"/>`;
    }
    if (body) parts.push(svg(`<g opacity="${opacity}">${body}</g>`));
  }
  if (context.dim != null) {
    const id = `pack-dim-${++faceIds}`;
    const level = Math.max(.1, Math.min(1, context.dim));
    const matrix = `${level} 0 0 0 0 0 ${level * .774} 0 0 0 0 0 ${level * .516} 0 0 0 0 0 1 0`;
    return `<svg width="0" height="0" aria-hidden="true"><defs><filter id="${id}" color-interpolation-filters="sRGB"><feColorMatrix values="${matrix}"/></filter></defs></svg><div class="visual-pack-face" style="filter:url(#${id})">${parts.join("")}</div>`;
  }
  return `<div class="visual-pack-face">${parts.join("")}</div>`;
}

// Porcelain's card hierarchy mirrors native screens.rs: a category, semantic
// icon, device name, state chip, value plate and quiet lower progress rail.
let previewMeasure;
function previewWidth(text, size, weight = 500, spacing = 0, family = "'Plumage DM Sans',system-ui,sans-serif") {
  try {
    previewMeasure ||= document.createElement("canvas").getContext("2d");
    previewMeasure.font = `${weight} ${size}px ${family}`;
    return previewMeasure.measureText(String(text)).width + Math.max(0, String(text).length - 1) * spacing;
  } catch (_) {
    return estimate(text, size, spacing);
  }
}

function previewFit(text, size, spacing, width, weight = 500, family = "'Plumage DM Sans',system-ui,sans-serif") {
  let out = String(text);
  if (previewWidth(out, size, weight, spacing, family) <= width) return out;
  while (out.length > 1 && previewWidth(`${out}…`, size, weight, spacing, family) > width) out = out.slice(0, -1);
  return `${out.trimEnd()}…`;
}

function previewLines(text, size, width, maximum = 2) {
  const words = String(text || "").split(/\s+/);
  const lines = [];
  while (words.length && lines.length < maximum) {
    let line = words.shift();
    while (words.length && previewWidth(`${line} ${words[0]}`, size) <= width) line += ` ${words.shift()}`;
    if (lines.length === maximum - 1 && words.length) {
      line += ` ${words.join(" ")}`;
      words.length = 0;
    }
    lines.push(previewFit(line, size, 0, width));
  }
  return lines;
}

function porcelainHeader(f, _category, icon, name, status, accent, hint = "") {
  const P = f.palette;
  f.face(f.aurora ? accent : N.BLACK);
  f.accent = accent;
  const lines = previewLines(name || "Device", 32, 300);
  lines.forEach((line, i) => {
    f.text(240, (lines.length > 1 ? 70 : 86) + 36 * i, line, 32, { weight: 500, c: P.INK, max: 300 });
  });
  f.icon(icon, 240, 187, 156, accent, `${hint} ${name || ""}`);
  if (status === null) return;
  const state = previewFit(String(status || "Ready"), 24, 0, 280);
  const width = Math.max(74, previewWidth(state, 24) + 34);
  if (f.aurora) {
    f.pill(240 - width / 2, 269, width, 32, accent, 0.42);
    f.pill(241 - width / 2, 270, width - 2, 30, P.CARD, 0.8);
  } else f.pill(240 - width / 2, 269, width, 32, accent, 0.1);
  f.text(240, 293, state, 24, { weight: 500, c: accent, max: 280 });
}

function porcelainValueSurface(_f) {
  // Values sit directly on the selected theme: no enclosing plates or rails.
}

function porcelainValue(f, value, unit = "", baseline = 391, colour = f.palette.INK) {
  porcelainValueSurface(f);
  const word = String(value ?? "—");
  const numeric = /^[-−]?\d+(?:[.:]\d+)*$/.test(word);
  if (!numeric) {
    const size = word.length > 10 ? 42 : word.length > 6 ? 58 : 80;
    f.text(240, baseline - 10, word, size, { weight: 500, c: colour, max: 300 });
    return;
  }
  const unitWidth = unit ? previewWidth(unit, 38) + 11 : 0;
  let size = 120;
  const measured = previewWidth(word, size, 500, -2);
  if (measured + unitWidth > 300) size *= (300 - unitWidth) / Math.max(1, measured);
  const width = previewWidth(word, size, 500, -2);
  const left = 240 - (width + unitWidth) / 2;
  f.svg.push(
    `<text x="${r1(left)}" y="${baseline}" text-anchor="start" font-family="${f.font("regular")}" font-size="${r1(size)}" font-weight="500" letter-spacing="-2" fill="${css(colour)}">${esc(word)}</text>`,
  );
  if (unit) f.text(left + width + 11, baseline - 7, unit, 38, { weight: 500, c: colour, anchor: "start", max: 90 });
}

function porcelainRail(f, fraction, accent, marker = null, active = true) {
  const P = f.palette;
  const colour = active ? accent : P.MUTED;
  const amount = Math.max(0, Math.min(1, Number.isFinite(fraction) ? fraction : 0));
  f.svg.push(`<rect x="138" y="421" width="204" height="8" rx="4" fill="${css(P.BORDER)}"/>`);
  if (amount > 0)
    f.svg.push(
      `<rect class="progress-fill" x="138" y="421" width="${r1(Math.max(8, 204 * amount))}" height="8" rx="4" fill="${css(colour)}"/>`,
    );
  const at = r1(138 + 204 * amount);
  if (f.aurora) f.svg.push(`<circle cx="${at}" cy="425" r="10" fill="${css(colour, 0.22)}"/>`);
  f.svg.push(
    `<circle class="progress-knob" cx="${at}" cy="425" r="8" fill="${css(P.CARD)}"/><circle cx="${at}" cy="425" r="5" fill="${css(colour)}"/>`,
  );
  if (marker != null && Number.isFinite(marker))
    f.svg.push(
      `<circle cx="${r1(138 + 204 * Math.max(0, Math.min(1, marker)))}" cy="425" r="3" fill="${css(P.INK)}" stroke="${css(P.CARD)}" stroke-width="1.5"/>`,
    );
}

function climateMode(card) {
  if (card.emergency_heat === true && ["heat", "heat_cool", "emergency_heat", "aux_heat"].includes(card.mode))
    return "Emergency heat";
  return {
    heat: "Heat", cool: "Cool", heat_cool: "Heat/cool", auto: "Auto",
    dry: "Dry", fan_only: "Fan only", off: "Off", emergency_heat: "Emergency heat",
  }[card.mode] || capitalise(String(card.mode || "Unknown").replace(/_/g, " "));
}

function climateStatus(f, card, baseline = 296) {
  const P = f.palette;
  const mode = climateMode(card);
  const action = capitalise(String(card.action || "").replace(/_/g, " "));
  const label = action && action.toLowerCase() !== mode.toLowerCase() ? `${mode} · ${action}` : mode;
  const colour = f.plumage ? P.INK : N.WHITE;
  f.text(205, baseline, label, 20, { weight: 500, c: colour, max: 250 });
  const on = card.fan_running === true;
  const known = typeof card.fan_running === "boolean";
  const fanColour = f.plumage ? on ? P.FAN : P.MUTED : on ? N.WHITE : N.GREY;
  const fanLabel = known ? on ? "On" : "Off" : "—";
  const blade = "M0,-3C-7,-7 -9,-17 -1,-19C7,-21 13,-13 6,-5L3,-1Z";
  f.svg.push(
    `<g transform="translate(350 ${baseline - 8}) scale(.57)" fill="${css(fanColour)}"><title>${known ? `Fan ${on ? "on" : "off"}` : "Fan status unreported"}</title><g${on ? ' class="climate-fan-spin"' : ""}><rect x="-22" y="-22" width="44" height="44" fill="transparent"/>${[0, 120, 240].map((angle) => `<path d="${blade}" transform="rotate(${angle})"/>`).join("")}<circle r="3.5"/></g></g>`,
  );
  f.text(380, baseline - 1, fanLabel, 18, { c: fanColour, max: 40 });
}

// The own thermostat card keeps both readings legible; adjustment views still
// show the value the ring changes. Missing measurements never become zero.
function thermostatReadings(nest) {
  const card = nest.card;
  const current = Number.isFinite(card.current) ? card.current : null;
  const hasTarget = card.mode !== "off" && !nest.eco && !nest.asked;
  const range = card.mode === "heat_cool";
  // Native Fahrenheit setpoints use whole degrees; measured current stays precise.
  const setpoint = (value) => String(card.unit || "").includes("F") ? Math.round(value) : value;
  const target = range
    ? Number.isFinite(card.target_low) && Number.isFinite(card.target_high)
      ? `${Number(setpoint(card.target_low).toFixed(1))}–${Number(setpoint(card.target_high).toFixed(1))}` : null
    : Number.isFinite(card.target) ? setpoint(card.target) : null;
  const actual = { label: "Current", value: current, unit: current != null ? card.unit || "°" : "" };
  const setting = hasTarget
    ? { label: "Set to", value: target, unit: target != null ? card.unit || "°" : "" }
    : { label: nest.asked ? "Control" : "Mode", value: nest.asked ? "Home Assistant" : nest.eco ? "Eco" : "Off", unit: "" };
  return nest.temperature_display === "target" && hasTarget
    ? [setting, actual]
    : [actual, setting];
}

function thermostatValue(f, reading, baseline, size, colour) {
  const word = typeof reading.value === "number" ? String(Number(reading.value.toFixed(1))) : reading.value ?? "—";
  const unitSize = size > 90 ? 34 : 27;
  const unitWidth = reading.unit ? previewWidth(reading.unit, unitSize, 500) + 9 : 0;
  const numeric = typeof reading.value === "number" || /^-?[\d.]+–-?[\d.]+$/.test(word);
  if (!numeric) size = Math.min(size, word.length > 8 ? 32 : 64);
  size = Math.min(size, size * (320 - unitWidth) / Math.max(1, previewWidth(word, size, 500, -2)));
  const width = previewWidth(word, size, 500, -2);
  const left = 240 - (width + unitWidth) / 2;
  f.svg.push(`<text x="${r1(left)}" y="${baseline}" text-anchor="start" font-family="${f.font("regular")}" font-size="${r1(size)}" font-weight="500" letter-spacing="-2" fill="${css(colour)}">${esc(word)}</text>`);
  if (reading.unit) f.text(left + width + 9, baseline - 5, reading.unit, unitSize, { c: colour, weight: 500, anchor: "start", max: 80 });
}

function thermostatFooterRows(nest) {
  const rows = [];
  const rooms = (nest.card.rooms || []).filter((room) => Number.isFinite(room.current));
  if (nest.next) rows.push({ text: `Until ${nest.next}` });
  if (nest.boost) rows.push({ text: `Hot water boost · ${nest.boost} min` });
  if (nest.asked?.reason) rows.push({ text: nest.asked.reason });
  if (nest.water) {
    const water = nest.water;
    rows.push({ text: `Hot water ${water.on || nest.boost ? "on" : "off"}${!water.schedule ? " · Schedule off" : water.next ? ` · ${water.on ? "Until" : "Next at"} ${water.next}` : ""}` });
  }
  rooms.forEach((room) => rows.push({ text: room.name, colour: room.colour }));
  // The native estimate is optional, and gives way to existing room/status rows.
  if (nest.show_time_to_temperature !== false && nest.eta && ["heating", "cooling"].includes(nest.card.action) && rows.length < 3)
    rows.unshift({ text: `Time to temp · ${nest.eta}` });
  return rows;
}

function thermostatFooter(f, rows, colour) {
  const ys = rows.length > 3 ? rows.map((_, i) => 378 + 80 * i / (rows.length - 1))
    : rows.length === 3 ? [408, 433, 458] : rows.length === 2 ? [418, 448] : [423];
  const size = rows.length > 3 ? 16 : 19;
  rows.forEach((row, i) => {
    const max = ys[i] > 445 ? 200 : 270;
    if (row.colour) {
      const fitted = previewFit(row.text, size, 0, max - 16);
      const left = 240 - (previewWidth(fitted, size) + 16) / 2;
      f.svg.push(`<circle cx="${r1(left + 4)}" cy="${r1(ys[i] - 6)}" r="4" fill="${esc(row.colour)}"/>`);
      f.text(left + 16, ys[i], fitted, size, { c: colour, max: max - 16, anchor: "start" });
    } else f.text(240, ys[i], row.text, size, { c: colour, max });
  });
}

function thermostatCard(f, nest) {
  const card = nest.card;
  const photo = nest.photo || card.area_photo;
  const photographed = !!photo?.image;
  const P = f.palette;
  const accent = f.plumage ? card.action === "cooling" ? P.COOL : P.CLIMATE : climateColours(card)[0];
  const colour = photographed || !f.plumage ? N.WHITE : P.INK;
  f.face(f.plumage ? f.aurora ? accent : N.BLACK : climateColours(card)[0]);
  if (photographed) {
    f.svg.push(`<image class="climate-room-photo" href="${esc(photo.image)}" x="0" y="0" width="480" height="480" preserveAspectRatio="xMidYMid slice"/>`);
    const scrim = f.id();
    f.defs.push(`<linearGradient id="${scrim}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity=".58"/><stop offset=".28" stop-color="#000" stop-opacity=".52"/><stop offset="1" stop-color="#000" stop-opacity=".68"/></linearGradient>`);
    f.svg.push(`<rect width="480" height="480" fill="url(#${scrim})"/>`);
  } else climateRing(f, card, card.mode !== "off" && !nest.eco && !nest.asked ? card.target : null, false);
  const foreground = Object.create(f);
  if (photographed) foreground.palette = { ...P, INK: N.WHITE, MUTED: N.WHITE, FAN: N.WHITE };
  foreground.text(240, 72, card.name || "Thermostat", 30, { c: colour, weight: 500, max: 310 });
  climateStatus(foreground, { ...card, ...(nest.eco ? { mode: "eco" } : {}) }, 122);
  const [primary, secondary] = thermostatReadings(nest);
  const rows = thermostatFooterRows(nest);
  const dense = rows.length > 3;
  foreground.text(240, 174, primary.label, 22, { c: colour });
  thermostatValue(foreground, primary, 274, 110, colour);
  foreground.text(240, dense ? 295 : 307, secondary.label, dense ? 18 : 20, { c: colour });
  thermostatValue(foreground, secondary, dense ? 356 : 386, dense ? 64 : 76, colour);
  thermostatFooter(foreground, rows, colour);
}

function climatePhoto(f, card, ctx = {}) {
  const photo = card.area_photo || ctx.nest?.photo;
  // Only the decoded, prepared image from Home Assistant is a room background.
  if (!photo?.image) return false;
  const P = f.palette;
  const cooling = card.action === "cooling" || card.mode === "cool";
  const accent = f.plumage ? cooling ? P.COOL : P.CLIMATE : cooling ? N.COOL : N.HEAT;
  f.face(f.plumage ? f.aurora ? accent : N.BLACK : climateColours(card)[0]);
  f.svg.push(`<image class="climate-room-photo" href="${esc(photo.image)}" x="0" y="0" width="480" height="480" preserveAspectRatio="xMidYMid slice"/>`);
  const scrim = f.id();
  // One shared photographic scrim: white room names stay readable on any photo.
  const scrimStops = [0, 96, ...Array.from({ length: 37 }, (_, i) => 98 + i * 2), 170]
    .map((y) => {
      const t = Math.max(0, Math.min(1, (y - 96) / 74));
      return `<stop offset="${y / 170}" stop-color="#000" stop-opacity="${.64 * (1 - t * t * (3 - 2 * t))}"/>`;
    }).join("");
  f.defs.push(`<linearGradient id="${scrim}" x1="0" y1="0" x2="0" y2="170" gradientUnits="userSpaceOnUse">${scrimStops}</linearGradient>`);
  f.svg.push(`<rect width="480" height="170" fill="url(#${scrim})"/>`);
  const name = previewFit(card.name || photo.name || "Thermostat", 30, 0, 310);
  f.svg.push(`<text x="240" y="72" text-anchor="middle" font-family="${f.font("regular")}" font-size="30" font-weight="500" fill="#fff">${esc(name)}</text>`);
  // Photo foregrounds stay white across every theme. A thin glyph outline
  // preserves contrast without covering the picture with another panel.
  const foreground = Object.create(f);
  foreground.palette = { ...f.palette, INK: N.WHITE, MUTED: N.WHITE, FAN: N.WHITE };
  foreground.text = (x, y, words, size, options = {}) =>
    f.text.call(foreground, x, y, words, size, { ...options, c: N.WHITE });
  const outlined = (draw, width = 2) => {
    const start = f.svg.length;
    draw();
    const content = f.svg.splice(start).join("");
    f.svg.push(`<g stroke="#000" stroke-opacity=".72" stroke-width="${width}" stroke-linejoin="round" paint-order="stroke fill">${content}</g>`);
  };
  outlined(() => climateStatus(foreground, card));
  const off = card.mode === "off";
  const controlled = ctx.nest?.asked;
  const value = off ? "Off" : ctx.nest?.eco ? "Eco" : controlled ? card.action === "heating" ? "Heating" : "Idle" : card.target ?? "—";
  const unit = off || ctx.nest?.eco || controlled || card.target == null ? "" : card.unit || "°";
  outlined(() => porcelainValue(foreground, value, unit, 398, N.WHITE), 3);
  if (f.plumage) {
    const fraction = off || card.target == null ? 0 : (card.target - card.min) / Math.max(.5, card.max - card.min);
    const marker = card.current == null ? null : (card.current - card.min) / Math.max(.5, card.max - card.min);
    porcelainRail(f, fraction, accent, marker);
  }
  if (card.current != null) outlined(() => foreground.text(240, 450, `${Number(card.current.toFixed(1))}${card.unit || "°"} in the room`, 23, { max: 250 }));
  return true;
}

function porcelainCard(f, card, ctx = {}) {
  const P = f.palette;
  const kind = card.kind || "action";
  f.artState = artworkState(kind, card);
  f.cardArtwork = card.artwork || card.lights?.[0]?.artwork || null;
  if (kind === "climate" && climatePhoto(f, card, ctx)) return;
  if (kind === "media") {
    const accent = P.MEDIA;
    const playing = card.state === "playing";
    if (ctx.art) {
      f.face(f.aurora ? accent : N.BLACK);
      f.text(240, 38, "NOW PLAYING", 18, { weight: 500, c: P.MUTED, spacing: 2, max: 260 });
      f.text(240, 84, card.name, 32, { weight: 500, c: P.INK, max: 340 });
      f.svg.push(
        `<rect x="146" y="100" width="188" height="188" rx="26" fill="${f.aurora ? "rgba(0,0,0,.24)" : css(P.INK, 0.07)}"/>`,
      );
      f.picture(ctx.art, 240, 190, 176, 22);
      f.text(240, 328, card.title || capitalise(card.state || "Idle"), 32, { weight: 500, c: P.INK, max: 340 });
      if (card.artist) f.text(240, 361, card.artist, 24, { c: P.MUTED, max: 320 });
    } else {
      porcelainHeader(
        f,
        "Audio",
        card.icon || "mdi:speaker",
        card.name,
        capitalise(card.state || "Idle"),
        accent,
        card.id,
      );
      porcelainValueSurface(f);
      const title = previewLines(card.title || capitalise(card.state || "Idle"), 32, 316);
      title.forEach((line, i) => {
        f.text(240, (title.length > 1 ? 333 : 351) + i * 34, line, 32, { weight: 500, c: P.INK, max: 316 });
      });
      if (card.artist) f.text(240, 391, card.artist, 22, { c: P.MUTED, max: 308 });
    }
    const position =
      card.position == null
        ? null
        : card.position + (playing && card.position_at ? Math.max(0, ctx.now - card.position_at) : 0);
    const progress =
      card.duration > 0 && position != null ? position / card.duration : card.volume == null ? 0 : card.volume / 100;
    porcelainRail(f, progress, accent, null, playing);
    if (card.volume != null) f.text(240, 450, `${card.volume}%`, 24, { c: P.MUTED, max: 240 });
    return;
  }
  let category = "Control",
    icon = card.icon || "mdi:gesture-tap-button",
    name = card.name;
  let status = "Ready",
    value = "—",
    unit = "",
    secondary = "",
    footer = "Press for options";
  let accent = P.SCENE,
    fraction = null,
    marker = null;
  if (kind === "reading") {
    category = "Reading";
    icon = card.icon || "mdi:gauge";
    const big = card.glance?.big || {};
    status = card.status || "Live";
    value = big.value || "—";
    unit = big.unit || "";
    accent = P.LIGHT;
    footer = card.glance?.lines?.[0]?.text || "";
  } else if (kind === "lights") {
    const lights = card.lights || [];
    const light = lights[0] || {};
    const group = lights.length > 1;
    const on = lights.filter((item) => item.on);
    const level = on.length ? Math.round(on.reduce((sum, item) => sum + (item.brightness ?? 100), 0) / on.length) : 0;
    category =
      domainOf(light.id || "") === "switch" || domainOf(light.id || "") === "input_boolean" ? "Switch" : "Lighting";
    icon = group ? card.icon || "mdi:lightbulb-group" : light.icon || card.icon || "mdi:lightbulb";
    name = group ? card.name : light.name || card.name;
    status = group ? `${on.length} of ${lights.length} on` : light.on ? "On" : "Off";
    const dimmable = group || light.dimmable;
    value = dimmable && on.length ? level : on.length ? "On" : "Off";
    unit = dimmable && on.length ? "%" : "";
    accent =
      light.rgb && Math.max(...light.rgb) - Math.min(...light.rgb) >= 45
        ? light.rgb.map((value) => (f.aurora ? Math.floor((value * 4 + 255) / 5) : Math.floor((value * 3 + 28) / 4)))
        : P.LIGHT;
    fraction = dimmable ? (on.length ? alongRing(level, light.brightness_limits) : 0) : light.on ? 1 : 0;
    footer = dimmable ? "Press once · Turn for brightness" : "Press once for power controls";
  } else if (kind === "climate") {
    category = "Climate";
    const cooling = card.action === "cooling" || card.mode === "cool";
    accent = cooling ? P.COOL : P.CLIMATE;
    icon = card.icon || (cooling ? "mdi:snowflake" : "mdi:thermostat");
    status = capitalise(String(card.action || card.mode || "Ready").replace(/_/g, " "));
    const off = card.mode === "off";
    value = off ? "Off" : (card.target ?? "—");
    unit = off || card.target == null ? "" : card.unit || "°";
    secondary = card.current == null ? "" : `${Number(card.current.toFixed(1))}${card.unit || "°"} in the room`;
    fraction = off || card.target == null ? 0 : (card.target - card.min) / Math.max(0.5, card.max - card.min);
    marker = card.current == null ? null : (card.current - card.min) / Math.max(0.5, card.max - card.min);
    footer = ctx.nest?.next ? `Until ${ctx.nest.next}` : "Turn to adjust temperature";
    if (ctx.nest?.eco) {
      value = "Eco";
      unit = "";
      status = "Energy saving";
      accent = P.LIGHT;
    }
    if (ctx.nest?.asked) {
      value = card.action === "heating" ? "Heating" : "Idle";
      unit = "";
      secondary = "Home Assistant control";
      footer = ctx.nest.asked.reason || "Following your rooms";
    }
  } else if (kind === "media") {
    category = "Audio";
    accent = P.MEDIA;
    icon = card.icon || "mdi:speaker";
    status = capitalise(card.state || "Idle");
    value = card.volume == null ? "—" : card.volume;
    unit = card.volume == null ? "" : "%";
    secondary = "Volume";
    fraction = card.volume == null ? null : alongRing(card.volume, card.volume_limits);
    footer = card.title || (card.volume != null ? "Press once, then turn for volume" : "Press for playback controls");
    if (card.artist && card.title) footer = `${card.title} · ${card.artist}`;
  } else if (kind === "fan") {
    category = "Airflow";
    icon = card.icon || "mdi:fan";
    accent = P.FAN;
    status = card.on ? "On" : "Off";
    value = card.on && card.speedable && card.percentage != null ? card.percentage : card.on ? "On" : "Off";
    unit = typeof value === "number" ? "%" : "";
    const stop = card.on && card.speeds?.find((speed) => (card.percentage ?? 0) <= speed.value);
    secondary = stop ? capitalise(stop.label) : "";
    fraction = !card.on ? 0 : card.percentage == null ? 1 : alongRing(card.percentage, card.percentage_limits);
    footer = card.speedable ? "Press once, then turn for speed" : "Press for power controls";
  } else if (kind === "cover") {
    category = "Shades & access";
    icon = card.icon || "mdi:blinds";
    accent = P.COVER;
    status = capitalise(card.state || "Ready");
    const open = ["open", "opening"].includes(card.state);
    value = card.positionable && card.position != null ? card.position : status;
    unit = typeof value === "number" ? "%" : "";
    secondary = unit ? "Open position" : "";
    fraction = alongRing(card.position ?? (open ? 100 : 0), card.position_limits);
    footer = card.positionable ? "Press once · Turn for position" : "Press once for shade controls";
  } else if (kind === "options") {
    const lock = domainOf(card.id || "") === "lock";
    category = lock ? "Security" : "Options";
    icon = card.icon || (lock ? "mdi:lock-smart" : "mdi:format-list-bulleted");
    accent = lock ? P.SECURITY : P.MEDIA;
    value = card.current || "Choose";
    status = lock ? "Live status" : "Selected";
    secondary = lock ? "Press for Lock / Unlock" : `${card.options?.length || 0} options`;
    footer = "Press to choose an option";
  } else if (kind === "alarm") {
    category = "Security";
    icon = card.icon || "mdi:shield-home";
    accent = P.SECURITY;
    const state = card.state || "unavailable";
    const armed = state.startsWith("armed_");
    value = armed ? "Armed" : state === "disarmed" ? "Disarmed" : capitalise(state.replace(/_/g, " "));
    status = armed ? capitalise(state.slice(6).replace(/_/g, " ")) : state === "disarmed" ? "All clear" : "Attention";
    if (state === "triggered") {
      value = "Alarm";
      accent = P.DANGER;
    }
    footer = state === "pending" ? "Press to enter your code" : "Press for security options";
    fraction = armed ? 1 : null;
  } else if (kind === "camera") {
    category = "Camera";
    icon = card.icon || "mdi:cctv";
    accent = P.COVER;
    status = ctx.art ? "Latest image" : "Ready";
    value = "View";
    footer = "Press to open camera";
  } else if (kind === "focus") {
    category = "Focus";
    icon = "mdi:timer-outline";
    accent = P.MEDIA;
    const current = ctx.current || { state: "ready" };
    const minutes = current.focus_minutes || card.focus || 25;
    const seconds = current.state === "ready" ? minutes * 60 : current.left || 0;
    value = `${Math.floor(seconds / 60)}:${String(Math.max(0, Math.floor(seconds % 60))).padStart(2, "0")}`;
    status = capitalise(String(current.state || "Ready").replace(/_/g, " "));
    if (["short_break", "long_break"].includes(current.state)) accent = P.LIGHT;
    secondary = current.block
      ? `Block ${current.block} of ${current.blocks || card.every || 4}`
      : "Make room to concentrate";
    fraction = current.state === "ready" ? minutes / 90 : seconds / Math.max(1, current.length || minutes * 60);
    footer =
      current.state === "ready" ? "Hold to start" : current.state === "paused" ? "Hold to continue" : "Hold to pause";
  } else if (kind === "settings") {
    category = "Device";
    icon = "mdi:cog-outline";
    accent = P.MUTED;
    name = "Settings";
    value = "Manage";
    status = "Your Nest";
    footer = "Press to open settings";
  } else if (kind === "missing") {
    category = "Device";
    icon = "mdi:cloud-off-outline";
    accent = P.MUTED;
    status = "Unavailable";
    value = "—";
    footer = ctx.why || "Waiting for Home Assistant";
  } else {
    const domain = domainOf(card.id || "");
    category = KINDS[domain] || "Action";
    icon = card.icon || ICONS[domain] || "mdi:gesture-tap-button";
    value = "Run";
    status = "Ready";
    accent = P.SCENE;
    footer = "Open, then hold to run";
  }
  porcelainHeader(f, category, icon, name, kind === "climate" ? null : status, accent, card.id || "");
  if (kind === "climate") climateStatus(f, card);
  if (kind === "camera" && ctx.art) {
    const clip = f.id();
    f.defs.push(`<clipPath id="${clip}"><rect x="60" y="310" width="360" height="94" rx="30"/></clipPath>`);
    f.svg.push(
      `<image href="${esc(ctx.art)}" x="60" y="310" width="360" height="94" preserveAspectRatio="xMidYMid slice" clip-path="url(#${clip})"/>`,
    );
  } else porcelainValue(f, value, unit);
  if (fraction != null) porcelainRail(f, fraction, accent, marker);
  f.text(240, 450, secondary || footer, 24, { c: P.MUTED, max: 240 });
}

function wedge(deg, rIn, rOut, hIn, hOut) {
  const a = (deg * Math.PI) / 180;
  const [px, py] = [Math.cos(a), Math.sin(a)];
  const [ix, iy] = onCircle(deg, rIn);
  const [ox, oy] = onCircle(deg, rOut);
  const pts = [
    [ix - px * hIn, iy - py * hIn],
    [ox - px * hOut, oy - py * hOut],
    [ox + px * hOut, oy + py * hOut],
    [ix + px * hIn, iy + py * hIn],
  ];
  return `M${pts.map(([x, y]) => `${r1(x)} ${r1(y)}`).join("L")}Z`;
}

function onArc(at, r) {
  return onCircle(-SPAN / 2 + (SPAN * at) / (TICKS - 1), r);
}

function arcPath(from, to, r) {
  const [x0, y0] = onArc(from, r).map(r1);
  const [x1, y1] = onArc(to, r).map(r1);
  const large = ((to - from) * SPAN) / (TICKS - 1) > 180 ? 1 : 0;
  return `M${x0} ${y0}A${r} ${r} 0 ${large} 1 ${x1} ${y1}`;
}

// Roughly how wide text is: the screen's own fonts aren't the browser's.
function estimate(s, size, spacing) {
  let w = 0;
  for (const ch of String(s))
    w +=
      (/[ilI.,'·:;|!]/.test(ch) ? 0.28 : /[mwMW@%]/.test(ch) ? 0.82 : /[A-Z0-9]/.test(ch) ? 0.64 : 0.54) * size +
      spacing;
  return w;
}

function fit(s, size, spacing, max) {
  if (estimate(s, size, spacing) <= max) return s;
  let out = s;
  while (out.length > 1 && estimate(`${out}…`, size, spacing) > max) out = out.slice(0, -1);
  return `${out.trimEnd()}…`;
}

// model::Light::colour: its rgb (or a 2700 K lamp's), lifted to read on black.
function lightColour(light) {
  const [r, g, b] = light.rgb || N.WARM;
  const top = Math.max(r, g, b, 1);
  if (top >= 170) return [r, g, b];
  return [r, g, b].map((c) => Math.min(255, Math.floor((c * 200) / top)));
}

function climateColours(card) {
  if (card.action === "heating" || card.action === "preheating") return [N.HEAT, true];
  if (card.action === "cooling") return [N.COOL, true];
  return [N.BLACK, false];
}

function climateRing(f, card, target, readings = true) {
  const [, active] = climateColours(card);
  const fraction = (t) => (t - card.min) / Math.max(card.max - card.min, 0.5);
  const mark = target != null ? tickAt(fraction(target)) : null;
  const now = card.current != null ? tickAt(fraction(card.current)) : null;
  const range =
    active && now != null && mark != null && now !== mark ? [Math.min(now, mark), Math.max(now, mark), now] : null;
  const base = f.plumage || !active ? N.DIM : card.action === "cooling" ? [96, 160, 240] : N.AMBER;
  const label = readings && card.mode !== "off" ? nowPlace(f, card, target) : null;
  f.ring(
    (i) => {
      if (i === mark) return { c: N.WHITE, shape: "long" };
      if (i === now) return { c: active ? N.NOW : N.GREY, shape: "wide" };
      if (range && i >= range[0] && i <= range[1]) {
        const along = Math.abs(i - range[2]) / (range[1] - range[0]);
        if (f.plumage) {
          const [from, to] =
            card.action === "cooling"
              ? [
                  [60, 140, 240],
                  [150, 205, 255],
                ]
              : [
                  [255, 106, 43],
                  [255, 179, 92],
                ];
          const t = 0.35 * (1 - along);
          return { c: from.map((v, k) => Math.round(v + (to[k] - v) * t)), shape: "short" };
        }
        return { c: N.WHITE, a: 0.62, shape: "short" };
      }
      return { c: base, shape: "short" };
    },
    label && !f.plumage ? label.gap : null,
  );
  roomTicks(f, card, target);
  if (label) nowLabel(f, card, label);
  if (readings && target != null && card.mode !== "off") f.big(target, (card.step || 0.5) < 1, "");
}

// Other rooms on the dial (#26; the Nest's screens.rs): a coloured tick,
// cased in black, at each room's temperature. The target and the
// temperature now keep their ticks; rooms, coolest first, keep a clear tick
// from every mark placed before them, moving the way their value lies (a
// tie, away from the range between target and now). A room off the dial is
// an arrow just past that end.
function roomPlaces(f, card, target) {
  const rooms = (card.rooms || []).filter((r) => typeof r.current === "number");
  const span = Math.max(card.max - card.min, 0.5);
  const tickOf = (t) => tickAt((t - card.min) / span);
  const taken = [];
  const set = target != null && card.mode !== "off";
  if (set) taken.push({ tick: tickOf(target), temp: target, kind: "target" });
  if (card.current != null) taken.push({ tick: tickOf(card.current), temp: card.current, kind: "now" });
  const blocked = (t) =>
    t < 0 || t > TICKS - 1 || taken.some((m) => Math.abs(m.tick - t) < (f.plumage && m.kind === "target" ? 3 : 2));
  const places = [];
  for (const r of [...rooms].sort((a, b) => a.current - b.current)) {
    const out = r.current < card.min ? -1 : r.current > card.max ? 1 : 0;
    if (out) {
      places.push({ out, colour: r.colour });
      continue;
    }
    let tick = tickOf(r.current);
    if (blocked(tick)) {
      const near = [...taken].sort((a, b) => Math.abs(a.tick - tick) - Math.abs(b.tick - tick))[0];
      const side =
        r.current > near.temp
          ? 1
          : r.current < near.temp
            ? -1
            : near.kind === "target"
              ? (card.current ?? target) <= target
                ? 1
                : -1
              : near.kind === "now" && set
                ? target >= card.current
                  ? -1
                  : 1
                : 1;
      let found = null;
      for (let d = 1; d <= 4 && found === null; d++) if (!blocked(tick + side * d)) found = tick + side * d;
      for (let d = 1; d <= 4 && found === null; d++) if (!blocked(tick - side * d)) found = tick - side * d;
      if (found !== null) tick = found;
    }
    taken.push({ tick, temp: r.current });
    places.push({ tick, colour: r.colour });
  }
  return places;
}

function roomTicks(f, card, target) {
  const marks = [];
  for (const r of roomPlaces(f, card, target)) {
    const { out, tick } = r;
    if (out) {
      const at = out < 0 ? -1 : TICKS;
      const [tx, ty] = onCircle(tickAngle(at + out * 2.5), 206);
      const [ax, ay] = onCircle(tickAngle(at), 196);
      const [bx, by] = onCircle(tickAngle(at), 216);
      marks.push(
        `<polygon points="${[tx, ty, ax, ay, bx, by].map(r1).join(",")}" fill="${r.colour}" stroke="rgba(0,0,0,.85)" stroke-width="2" stroke-linejoin="round"/>`,
      );
      continue;
    }
    const [inner, outer] = f.plumage ? [197, 227] : [171, 233];
    const [x1, y1] = onCircle(tickAngle(tick), inner).map(r1);
    const [x2, y2] = onCircle(tickAngle(tick), outer).map(r1);
    marks.push(
      `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="rgba(0,0,0,.85)" stroke-width="8" stroke-linecap="round"/>`,
      `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${r.colour}" stroke-width="4.5" stroke-linecap="round"/>`,
    );
  }
  f.svg.push(marks.join(""));
}

// Whether the rooms' names go one under another: in one row they'd run
// into the ring (screens.rs rooms_stack).
function roomsStack(rooms) {
  rooms = (rooms || []).filter((r) => typeof r.current === "number");
  return (
    rooms.length > 1 && rooms.reduce((s, r) => s + 19 + estimate(r.name, 20, 0) * 0.9, 20 * (rooms.length - 1)) > 256
  );
}

// The rooms' names under the number, each after a dot in its tick's colour.
function roomLegend(f, rooms, y, c) {
  rooms = (rooms || []).filter((r) => typeof r.current === "number");
  if (!rooms.length) return;
  const widths = rooms.map((r) => 19 + estimate(r.name, 20, 0));
  const gap = 20;
  const dot = (x, y, r) =>
    f.svg.push(
      `<circle cx="${r1(x + 6)}" cy="${y - 7}" r="7" fill="rgba(0,0,0,.85)"/>`,
      `<circle cx="${r1(x + 6)}" cy="${y - 7}" r="5.5" fill="${r.colour}"/>`,
    );
  if (roomsStack(rooms)) {
    const left = 240 - Math.min(209, Math.max(...widths)) / 2;
    rooms.forEach((r, k) => {
      dot(left, 331 + 25 * k, r);
      f.text(left + 19, 331 + 25 * k, r.name, 20, { anchor: "start", c, max: 190 });
    });
    return;
  }
  let x = 240 - (widths.reduce((s, w) => s + w, 0) + gap * (rooms.length - 1)) / 2;
  rooms.forEach((r, k) => {
    dot(x, y, r);
    f.text(x + 19, y, r.name, 20, { anchor: "start", c, max: 140 });
    x += widths[k] + gap;
  });
}

// The temperature now, small beside its tick, away from the target: shown
// only while the target is another.
function nowPlace(f, card, target) {
  const now = card.current;
  if (now == null || target == null || Math.abs(now - target) < (card.step || 0.5) / 2) return null;
  const tick = tickAt((now - card.min) / Math.max(card.max - card.min, 0.5));
  const away = target < now ? 1 : -1;
  const centre = tick + away * 4.5;
  const gap = [Math.round(centre - 5), Math.round(centre + 5)];
  // Further in, off the ticks, where a room's tick would run through it.
  const inside = !f.plumage && roomPlaces(f, card, target).some((r) => r.tick >= gap[0] && r.tick <= gap[1]);
  const [x, y] = onCircle(tickAngle(tick) + away * 9, f.plumage ? 178 : inside ? 150 : 212);
  return { x, y, gap: inside ? null : gap };
}

function nowLabel(f, card, place) {
  const now = card.current;
  const half = (card.step || 0.5) < 1 && Math.abs(now - Math.floor(now) - 0.5) < 0.25;
  const whole = half ? Math.floor(now) : Math.round(now);
  const tail = half ? `<tspan font-size="16" dx="2" dy="-12">5</tspan>` : "";
  f.svg.push(
    `<text x="${r1(place.x)}" y="${r1(place.y + 10)}" text-anchor="middle" font-family="${f.font("medium")}" font-size="28" font-weight="500" fill="#fff">${whole}${tail}</text>`,
  );
}

const FACES = {
  lights(f, card) {
    if (f.plumage) return porcelainCard(f, { ...card, kind: "lights" });
    if (card.lights?.length === 1) return FACES.light(f, card, card.lights[0]);
    f.face(N.BLACK);
    const lights = card.lights || [];
    const on = lights.filter((l) => l.on).map((l) => [Math.max(l.brightness ?? 100, 1), lightColour(l)]);
    let room = null;
    if (on.length) {
      const weight = on.reduce((s, [b]) => s + b, 0);
      room = [
        Math.round(weight / on.length),
        [0, 1, 2].map((k) => Math.floor(on.reduce((s, [b, c]) => s + b * c[k], 0) / weight)),
      ];
    }
    const top = room ? tickAt(room[0] / 100) : -1;
    f.ring((i) => ({ c: room && i <= top ? room[1] : N.DIM, shape: "short" }));
    const accent = room ? room[1] : N.GREY;
    f.icon(card.icon || "mdi:lightbulb-group", 240, 132, 72, accent);
    f.label(214, card.name, accent);
    if (!room) {
      f.text(240, 320, "Off", 96);
      f.line(366, `${lights.length} lights`, N.GREY);
    } else {
      f.text(240, 322, String(on.length), 112);
      f.line(366, `of ${lights.length} on · ${room[0]}%`, N.GREY);
    }
  },
  light(f, card, light) {
    if (f.plumage) return porcelainCard(f, { ...card, kind: "lights", lights: [light] });
    const on = light.on;
    const accent = on ? lightColour(light) : N.GREY;
    const value = light.brightness ?? 100;
    f.face(N.BLACK);
    if (light.dimmable) {
      const top = tickAt(alongRing(value, light.brightness_limits));
      f.ring((i) =>
        on && i === top ? { c: N.WHITE, shape: "long" } : { c: on && i <= top ? accent : N.DIM, shape: "short" },
      );
    } else {
      f.ring(() => ({ c: on ? accent : N.DIM, shape: "short" }));
    }
    f.icon(light.icon || card.icon || NEST_ICONS[domainOf(light.id || "")], 240, 98, 40, accent);
    f.label(150, light.name, accent);
    if (!on || !light.dimmable) f.text(240, NUMBER - 8, on ? "On" : "Off", 96);
    f.line(366, light.dimmable ? "Press once · Turn for brightness" : "Press once for power controls", N.GREY);
    if (light.dimmable && on) f.big(value, false, "%");
  },
  climate(f, card) {
    if (f.plumage) return porcelainCard(f, { ...card, kind: "climate" });
    if (climatePhoto(f, card)) return;
    const [bg, active] = climateColours(card);
    f.face(bg);
    climateStatus(f, card, 105);
    const target = card.target;
    f.label(150, card.name, active ? N.WHITE : N.GREY);
    if (target == null || card.mode === "off") f.text(240, 300, "OFF", 96, { kind: "digits" });
    const now = card.current != null ? `${card.current.toFixed(1)}° now` : "";
    const state = card.action || String(card.mode || "").replace(/_/g, " ");
    const stacked = target != null && card.mode !== "off" && roomsStack(card.rooms);
    f.line(
      stacked ? 360 + 25 * ((card.rooms || []).filter((r) => typeof r.current === "number").length - 1) : 366,
      [now, state].filter(Boolean).join(" · "),
      active ? N.SOFT : N.GREY,
    );
    climateRing(f, card, target);
    if (target != null && card.mode !== "off") roomLegend(f, card.rooms, 336, active ? N.SOFT : N.GREY);
  },
  media(f, card, ctx) {
    if (f.plumage) return porcelainCard(f, { ...card, kind: "media" }, ctx);
    f.face(N.BLACK);
    const playing = card.state === "playing";
    const lit = card.volume != null ? tickAt(alongRing(card.volume, card.volume_limits)) : -1;
    f.ring((i) => (i <= lit ? { c: N.MEDIA, a: playing ? 1 : 0.45, shape: "short" } : { c: N.DIM, shape: "short" }));
    const accent = playing ? N.MEDIA : N.GREY;
    let top;
    if (ctx.art) {
      const [y, radius] = f.plumage ? [186, 24] : [194, 14];
      f.picture(ctx.art, 240, y, 168, radius);
      top = y + 84;
    } else {
      f.label(124, card.name, accent);
      f.icon(card.icon || "mdi:speaker", 240, 210, 92, accent);
      top = 270;
    }
    f.text(240, top + 42, card.title || capitalise(card.state), 28, { weight: 500, max: 300 });
    let below = top + 76;
    let done = null;
    if (card.duration > 0 && card.position != null) {
      const at = card.position + (playing && card.position_at ? Math.max(0, ctx.now - card.position_at) : 0);
      done = Math.max(0, Math.min(1, at / card.duration));
    }
    if (done != null) {
      f.pill(150, top + 58, 180, 5, N.DIM);
      f.pill(150, top + 58, Math.max(180 * done, 5), 5, playing ? N.MEDIA : N.GREY);
      below += 14;
    }
    f.line(below, card.artist, N.GREY);
  },
  action(f, card) {
    if (f.plumage) return porcelainCard(f, { ...card, kind: "action" });
    f.face(N.BLACK);
    f.icon(card.icon || "mdi:play-circle-outline", 240, 178, 104, N.WHITE);
    f.text(240, 288, card.name, 40, { max: 330 });
  },
  camera(f, card, ctx) {
    if (f.plumage) return porcelainCard(f, { ...card, kind: "camera" }, ctx);
    f.face(N.BLACK);
    if (ctx.art) {
      f.picture(ctx.art, 240, 240, 480, 0);
      return;
    }
    f.ring(() => ({ c: N.DIM, shape: "short" }));
    f.icon(card.icon || "mdi:cctv", 240, 178, 96, N.WHITE);
    f.text(240, 286, card.name, 36, { max: 330 });
    f.line(328, "Press for a picture", N.GREY);
  },
  options(f, card) {
    if (f.plumage) return porcelainCard(f, { ...card, kind: "options" });
    f.face(N.BLACK);
    f.icon(card.icon || "mdi:format-list-bulleted", 240, 150, 84, N.WHITE);
    f.label(232, card.name, N.GREY);
    f.text(240, 292, card.current ?? "—", 40, { max: 330 });
    f.line(334, "Press to choose", N.GREY);
  },
  fan(f, card) {
    if (f.plumage) return porcelainCard(f, { ...card, kind: "fan" });
    const on = card.on;
    const accent = on ? N.FAN : N.GREY;
    const value = card.speedable ? card.percentage : null;
    const stop = value != null && card.speeds ? card.speeds.find((s) => value <= s.value) : null;
    const word = stop ? stop.label : "";
    f.face(N.BLACK);
    if (value == null) f.ring(() => ({ c: on ? accent : N.DIM, shape: "short" }));
    else {
      const top = tickAt(alongRing(value, card.percentage_limits));
      f.ring((i) => (i === top ? { c: N.WHITE, shape: "long" } : { c: i <= top ? accent : N.DIM, shape: "short" }));
    }
    f.icon(card.icon || "mdi:fan", 240, 98, 40, accent);
    f.label(150, card.name, accent);
    if (word) f.text(240, NUMBER - 12, capitalise(word), 64);
    else if (value != null) f.big(value, false, "%");
    else f.text(240, NUMBER - 12, on ? "On" : "Off", 80);
  },
  cover(f, card) {
    if (f.plumage) return porcelainCard(f, { ...card, kind: "cover" });
    const open = card.state === "open" || card.state === "opening";
    const value = card.position ?? (open ? 100 : 0);
    f.face(N.BLACK);
    const top = tickAt(alongRing(value, card.position_limits));
    f.ring((i) =>
      i === top ? { c: N.WHITE, shape: "long" } : { c: i <= top && value > 0 ? N.COVER : N.DIM, shape: "short" },
    );
    f.icon(card.icon || (open ? "mdi:window-shutter-open" : "mdi:window-shutter"), 240, 98, 40, N.COVER);
    f.label(150, card.name, N.COVER);
    if (!card.positionable) f.text(240, NUMBER - 12, capitalise(card.state), 80);
    f.line(366, card.positionable ? "Press once · Turn for position" : "Press once for shade controls", N.GREY);
    if (card.positionable) f.big(value, false, "%");
  },
  // screens.rs alarm_screen, as its card shows it among the others: its
  // state the large word in its colour, the whole ring lit the same.
  alarm(f, card) {
    if (f.plumage) return porcelainCard(f, { ...card, kind: "alarm" });
    const name = card.name || "Alarm";
    const modeName = (mode) =>
      card.modes.find((m) => m.mode === mode)?.name || ALARM_MODES.find(([m]) => m === mode)?.[1] || mode;
    const armed = card.state.startsWith("armed_") ? card.state.slice(6) : null;
    const [accent, icon, word, under] = armed
      ? [ALARM_ARMED, ALARM_ICONS[armed] || "mdi:shield-lock", "Armed", modeName(armed)]
      : card.state === "disarmed"
        ? [N.ECO, "mdi:shield-lock-open-outline", "Disarmed", ""]
        : card.state === "arming"
          ? [N.AMBER, "mdi:home-export-outline", "Arming", "Leave now"]
          : card.state === "pending"
            ? [N.AMBER, "mdi:door-open", "Entry delay", card.code === "number" ? "Enter the code" : ""]
            : card.state === "triggered"
              ? [ALARM_RED, "mdi:alarm-light", "Alarm", card.sensors?.[0] || ""]
              : card.state === "disarming"
                ? [N.AMBER, "mdi:shield-lock-open-outline", "Disarming", ""]
                : [N.DIM, "mdi:shield-lock-open-outline", "Unavailable", ""];
    const triggered = card.state === "triggered";
    f.face(f.plumage || triggered ? (sameRgb(accent, N.DIM) ? N.BLACK : accent) : N.BLACK);
    f.ring(() => ({ c: triggered && !f.plumage ? N.WHITE : accent, shape: "short" }));
    const white = triggered;
    f.icon(icon, 240, 136, 76, white ? N.WHITE : accent);
    f.text(240, 216, name, 22, { weight: 500, kind: "medium", c: white && !f.plumage ? N.WHITE : N.GREY, max: 300 });
    f.text(240, 284, word, 52, { weight: 500, kind: "medium", c: white ? N.WHITE : accent, max: 340 });
    if (under) f.text(240, 326, under, 24, { max: 320 });
  },
  // This thermostat's card while Home Assistant decides when to heat
  // (screens.rs nest_status): whether it's heating and the hot water is on,
  // and why. No setpoint: the rooms are set elsewhere.
  nestStatus(f, nest) {
    if (f.plumage) return porcelainCard(f, { ...nest.card, kind: "climate" }, { nest });
    if (climatePhoto(f, nest.card, { nest })) return;
    f.face(N.BLACK);
    climateStatus(f, nest.card, 76);
    const row = (y, icon, doing, why, on) => {
      f.icon(icon, 240, y - 58, 44, on ? HEAT_ON : N.GREY);
      f.text(240, y, doing, 34, { weight: 500, kind: "medium" });
      f.line(y + 36, why, N.GREY);
    };
    const heating = nest.card.action === "heating";
    row(
      nest.water ? 168 : 252,
      heating ? "mdi:fire" : "mdi:radiator-off",
      heating ? "Heating" : "Not heating",
      nest.asked.reason,
      heating,
    );
    if (nest.water) {
      const w = nest.water;
      const on = w.on || nest.boost != null;
      const why =
        nest.boost != null
          ? "Boost"
          : !w.schedule
            ? "Schedule off"
            : w.next
              ? on
                ? `Until ${w.next}`
                : `Next at ${w.next}`
              : "";
      row(330, on ? "mdi:water-boiler" : "mdi:water-boiler-off", on ? "Hot water on" : "Hot water off", why, on);
    }
  },
  // This thermostat's own card (screens.rs nest_card).
  nest(f, nest) {
    if (nest.asked) return FACES.nestStatus(f, nest);
    thermostatCard(f, nest);
  },
  settings(f) {
    if (f.plumage) return porcelainCard(f, { kind: "settings" });
    f.face(N.BLACK);
    f.icon("mdi:cog", 240, 168, 96, N.WHITE);
    f.text(240, 278, "Settings", 40);
    f.line(316, "Eco · Home/Away · Plumage", N.GREY);
  },
  // The Focus card (screens.rs focus_screen): as the Nest last said its
  // timer is, else ready with the length set.
  focus(f, settings, now, name) {
    if (f.plumage) return porcelainCard(f, { ...settings, kind: "focus", name }, { current: now });
    const s = now || { state: "ready", focus_minutes: settings.focus, block: 0, blocks: settings.every };
    const busy = s.state === "busy";
    const running = ["focus", "short_break", "long_break"].includes(s.state);
    const breakTime = ["short_break", "long_break"].includes(s.phase || s.state);
    const c = busy
      ? BUSY_RED
      : s.state === "waiting"
        ? breakTime
          ? BREAK_TEAL
          : FOCUS_ORANGE
        : running
          ? breakTime
            ? BREAK_TEAL
            : FOCUS_ORANGE
          : N.GREY;
    f.face(running || busy ? c : N.BLACK);
    const minutes = s.focus_minutes || settings.focus;
    const fraction =
      s.state === "ready"
        ? minutes / 90
        : busy || s.state === "waiting"
          ? 1
          : (s.left || 0) / Math.max(1, s.length || 1);
    const top = tickAt(fraction);
    f.ring((i) => ({ c: i <= top ? c : N.DIM, a: i <= top ? 1 : 0.45, shape: "short" }));
    const clock = (secs) => {
      const t = Math.max(0, Math.round(secs));
      const h = Math.floor(t / 3600),
        m = Math.floor(t / 60) % 60,
        sec = t % 60;
      return h
        ? `${h}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`
        : `${m}:${String(sec).padStart(2, "0")}`;
    };
    if (s.state === "waiting") {
      f.icon("mdi:bell-ring", 240, 128, 64, c);
      f.text(240, 228, breakTime ? "Focus done" : "Break over", 44, { weight: 500 });
      f.line(272, `${s.today || 0} done today`, N.GREY);
      f.line(
        308,
        breakTime
          ? `Next: a ${Math.round((s.length || 300) / 60)} min break`
          : `Next: ${Math.round((s.length || 1500) / 60)} min of focus`,
        N.WHITE,
      );
      return;
    }
    const label =
      s.state === "ready"
        ? name
        : busy
          ? s.status
            ? `Busy · ${s.status}`
            : "Busy"
          : s.state === "paused"
            ? "Paused"
            : s.state === "focus"
              ? `Focus ${s.block} of ${s.blocks}`
              : s.state === "long_break"
                ? "Long break"
                : "Break";
    f.dialWords(
      150,
      label,
      sameRgb(c, N.GREY) ? N.WHITE : c,
      busy ? "mdi:minus-circle" : breakTime ? "mdi:coffee" : "mdi:timer-outline",
    );
    const since = busy && s.since ? Date.now() / 1000 - s.since : 0;
    const time = s.state === "ready" ? clock(minutes * 60) : busy ? clock(since) : clock(s.left || 0);
    f.text(240, 296, time, time.length > 5 ? 104 : 128, { kind: "digits", spacing: -3 });
    f.line(
      346,
      s.state === "ready"
        ? "Hold to start"
        : s.state === "paused"
          ? "Hold to carry on"
          : busy
            ? ""
            : "Running on the Nest",
      N.GREY,
    );
    if (!busy) {
      const every = Math.max(1, Math.min(12, s.blocks || settings.every));
      const done = Math.max(0, (s.block || 1) - (s.state === "focus" || s.state === "paused" ? 1 : 0));
      for (let i = 0; i < every; i += 1) {
        const x = 240 - (22 * (every - 1)) / 2 + 22 * i;
        const fill = i < done ? css(FOCUS_ORANGE) : css(N.DIM, 0.7);
        f.svg.push(`<circle cx="${r1(x)}" cy="398" r="5.5" fill="${fill}"/>`);
      }
    }
  },
  // Not a card on the Nest: Home Assistant doesn't know it.
  missing(f, name, why) {
    if (f.plumage) return porcelainCard(f, { kind: "missing", name }, { why });
    f.face(N.BLACK);
    f.ring(() => ({ c: N.DIM, a: 0.35, shape: "short" }));
    f.icon("mdi:help-circle-outline", 240, 178, 80, N.DIM);
    f.text(240, 278, name, 32, { c: N.GREY, max: 320 });
    f.line(318, why, N.DIM);
  },
};

// The thermostat's own card in the ring order, among Home Assistant's.
// The glance as nestlocal draws it (screens.rs glance_still): `g` as the
// Nest takes it, `lines` in words ({text, icon, kind}), `nest` the
// thermostat's {current, action, fahrenheit}, `now` Unix seconds.
const BATTERY_CHARGING = [14, 140, 69];
const BATTERY_RING = [
  [72, 214, 130],
  [255, 59, 59],
  [246, 136, 0],
];
const BATTERY_WORDS = [
  [123, 227, 164],
  [255, 122, 122],
  [255, 176, 82],
];

function glanceFace(f, g, lines, nest, now) {
  const P = f.palette;
  const layout = g.layout || "clock";
  f.cardArtwork = g.artwork || g.big?.artwork || f.cardArtwork || null;
  if (f.plumage && layout === "number" && f.cardArtwork) {
    porcelainCard(f, {
      kind: "reading", name: g.big?.label || "Reading", icon: g.icon || "mdi:gauge",
      artwork: f.cardArtwork, glance: g,
    });
    return;
  }
  const heating = nest && ["heating", "preheating"].includes(nest.action);
  // Charging fills the Nest's face, as heating does (screens.rs battery_face).
  const cell = layout === "battery" ? g.battery : null;
  const cellLevel = cell?.level == null ? null : Math.max(0, Math.min(100, cell.level));
  const mood = !cell
    ? null
    : cell.status === "charging"
      ? 0
      : (cellLevel ?? 100) <= (cell.critical ?? 10)
        ? 1
        : (cellLevel ?? 100) <= (cell.low ?? 20)
          ? 2
          : null;
  const bg =
    layout === "battery"
      ? !f.plumage && mood === 0
        ? BATTERY_CHARGING
        : N.BLACK
      : layout === "temp" && g.colour !== false && nest
        ? heating
          ? N.HEAT
          : nest.action === "cooling"
            ? N.COOL
            : N.BLACK
        : N.BLACK;
  const coloured = !sameRgb(bg, N.BLACK);
  f.face(bg);
  const offset = g.offset || 0;
  const minutes = Math.floor(((((now + offset) % 86400) + 86400) % 86400) / 60);
  const twelve = g.clock?.hours === 12;
  const ampm = g.clock?.ampm !== false;
  const digits = f.font("digits");
  const raw = (x, y, s, size, c, { weight = 300, spacing = 0, anchor = "middle", font = digits } = {}) =>
    f.svg.push(
      `<text x="${r1(x)}" y="${r1(y)}" text-anchor="${anchor}" font-family="${font}" font-size="${r1(size)}" font-weight="${weight}"${spacing ? ` letter-spacing="${spacing}"` : ""} fill="${css(f.plumage ? porcelainInk(c, f.palette) : c)}">${s}</text>`,
    );
  // A small label over something large (screens::glance_label).
  const label = (y, s) =>
    f.plumage
      ? f.text(240, y, s, 22, { weight: 500, spacing: 1, c: GLANCE_QUIET, max: 300 })
      : f.text(240, y, String(s).toUpperCase(), 20, { weight: 500, spacing: 3, c: GLANCE_QUIET, max: 300 });
  // Large words shrunk to fit `room`, as hero and big_time do.
  const sized = (s, size, room, spacing = -3) =>
    Math.min(size, (size * room) / Math.max(1, estimate(s, size, spacing) * 0.92));
  if (layout === "clock") {
    const size0 = f.plumage ? 196 : 160;
    const time = glanceTime(minutes, twelve, false);
    const half = twelve && ampm ? (minutes < 720 ? "AM" : "PM") : "";
    const size = sized(time + (half ? "  " : ""), size0, 430);
    const tail = half
      ? `<tspan font-family="${f.font("regular")}" font-weight="500" font-size="${r1(size * 0.2)}" letter-spacing="1" dx="10" fill="${css(f.plumage ? P.MUTED : GLANCE_QUIET)}">${half}</tspan>`
      : "";
    raw(240, 236, `${esc(time)}${tail}`, size, N.WHITE, { spacing: -3 });
  } else if (layout === "temp") {
    f.text(240, 150, f.plumage ? "Inside" : "INSIDE", 22, {
      weight: 500,
      spacing: f.plumage ? 1 : 2,
      c: coloured ? [255, 232, 218] : GLANCE_QUIET,
    });
    if (nest?.current != null) {
      const value = nest.fahrenheit ? Math.round(nest.current) : Math.round(nest.current * 2) / 2;
      f.big(value, !nest.fahrenheit, "");
    } else raw(240, NUMBER, "–", 170, N.WHITE);
  } else if (layout === "weather") {
    const w = g.weather;
    if (w) {
      f.icon(
        `mdi:${CONDITION_ICONS[w.condition] || "weather-cloudy"}`,
        240,
        f.plumage ? 145 : 112,
        f.plumage ? 192 : 64,
        N.WHITE,
      );
      f.text(
        240,
        f.plumage ? 294 : 178,
        CONDITION_NAMES[w.condition] ?? capitalise(String(w.condition || "").replace(/-/g, " ")),
        f.plumage ? 34 : 26,
        { c: GLANCE_QUIET, max: 300 },
      );
      const t = w.temperature == null ? "–" : `${Math.round(w.temperature)}°`;
      raw(240, f.plumage ? 420 : 300, esc(t), sized(t, f.plumage ? 144 : 128, 400), N.WHITE, {
        weight: 300,
        spacing: -3,
      });
    } else {
      f.text(240, f.plumage ? 294 : 178, "No weather chosen", f.plumage ? 34 : 26, { c: GLANCE_QUIET });
      raw(240, f.plumage ? 420 : 300, "–", f.plumage ? 144 : 128, N.WHITE);
    }
    if (f.plumage) return;
  } else if (layout === "analog") {
    for (let i = 0; i < 60; i += 1) {
      const hour = i % 5 === 0;
      const [x1, y1] = onCircle(i * 6, hour ? 194 : 210);
      const [x2, y2] = onCircle(i * 6, 226);
      f.svg.push(
        `<line x1="${r1(x1)}" y1="${r1(y1)}" x2="${r1(x2)}" y2="${r1(y2)}" stroke="${css(f.plumage ? (hour ? P.INK : P.BORDER) : hour ? N.WHITE : N.DIM)}" stroke-width="${hour ? 5 : 2.5}" stroke-linecap="round"/>`,
      );
    }
  } else if (layout === "number") {
    const big = g.big || {};
    label(132, big.label || "");
    const value = String(big.value || "").trim() || "–";
    raw(240, 270, esc(value), sized(value, f.plumage ? 170 : 140, 400), N.WHITE, {
      weight: f.plumage ? 200 : 300,
      spacing: -3,
    });
    if (big.unit) f.text(240, 316, big.unit, 28, { c: PLUMAGE_ON, max: 280 });
  } else if (layout === "battery") {
    if (!cell) {
      label(150, "Battery");
      raw(240, NUMBER, "–", 170, N.WHITE);
      f.text(240, 352, "No battery chosen", 26, { c: GLANCE_QUIET });
    } else {
      const ring = coloured ? N.WHITE : mood == null ? (f.plumage ? GLANCE_QUIET : N.WHITE) : BATTERY_RING[mood];
      const words = coloured || mood == null ? N.WHITE : BATTERY_WORDS[mood];
      const top = cellLevel > 0 ? tickAt(cellLevel / 100) : -1;
      const limit = cell.limit > 0 && cell.limit < 100 ? tickAt(cell.limit / 100) : -1;
      f.ring((i) =>
        i === limit && !f.plumage
          ? { c: N.WHITE, shape: "long" }
          : i <= top
            ? { c: ring, shape: "short" }
            : { c: coloured ? N.WHITE : N.DIM, a: coloured ? 0.38 : 1, shape: "short" },
      );
      if (limit >= 0 && f.plumage) {
        const [x1, y1] = onCircle(-146 + (292 * cell.limit) / 100, 199);
        const [x2, y2] = onCircle(-146 + (292 * cell.limit) / 100, 225);
        f.svg.push(
          `<line x1="${r1(x1)}" y1="${r1(y1)}" x2="${r1(x2)}" y2="${r1(y2)}" stroke="${css(f.plumage ? P.INK : N.WHITE)}" stroke-opacity="0.85" stroke-width="3" stroke-linecap="round"/>`,
        );
      }
      // Its picture, fitted whole into the icon's place (art.py cutout), else its icon.
      if (cell.image)
        f.svg.push(
          `<image href="${esc(cell.image)}" x="174" y="62.5" width="132" height="59" preserveAspectRatio="xMidYMid meet"/>`,
        );
      else f.icon(cell.icon || "mdi:battery", 240, 96, 52, coloured || mood == null ? N.WHITE : ring);
      label(156, cell.label || "");
      if (cellLevel == null) raw(240, NUMBER, "–", 170, N.WHITE);
      else f.big(Math.round(cellLevel), false, "%");
      if (cell.text) {
        const doing =
          { charging: "mdi:flash", plugged: "mdi:power-plug", discharging: "mdi:lightning-bolt" }[cell.status] ||
          "mdi:battery";
        const size = Math.max(26, Math.min(34, (34 * 244) / Math.max(1, estimate(cell.text, 34, 0))));
        // A touch over the width the size was worked out for: at exactly that
        // width, rounding cut a line that fits.
        const text = fit(cell.text, size, 0, 245);
        const left = 240 - (estimate(text, size, 0) + 56) / 2;
        f.icon(doing, left + 21, 338, 44, words);
        f.text(left + 56, 350, text, size, { c: words, anchor: "start", max: 260 });
      }
    }
  } else if (layout === "agenda") {
    raw(240, 122, esc(glanceTime(minutes, twelve, ampm)), 56, N.WHITE, { spacing: -1 });
    label(178, "Up next");
    if (g.event?.title) {
      const title = g.event.title.trim();
      f.text(240, 250, title, Math.max(40, Math.min(64, (64 * 380) / Math.max(1, estimate(title, 64, 0)))), {
        weight: 500,
        max: 380,
      });
      f.text(240, 300, glanceWhen(g.event, g, now), 28, { c: PLUMAGE_ON, max: 340 });
    } else f.text(240, 250, "Nothing coming up", 40, { weight: 500 });
  }
  if (layout === "analog") {
    const h = (minutes % 720) / 60;
    const m = minutes % 60;
    const hand = (deg, length, width) => {
      const [x1, y1] = onCircle(deg + 180, 18);
      const [x2, y2] = onCircle(deg, length);
      f.svg.push(
        `<line x1="${r1(x1)}" y1="${r1(y1)}" x2="${r1(x2)}" y2="${r1(y2)}" stroke="${css(f.plumage ? P.INK : N.WHITE)}" stroke-width="${width}" stroke-linecap="round"/>`,
      );
    };
    hand(h * 30, 112, 11);
    hand(m * 6, 170, 6);
    f.svg.push(`<circle cx="240" cy="240" r="9" fill="${css(f.plumage ? P.LIGHT : PLUMAGE_ON)}"/>`);
  }
  const places = GLANCE_PLACES[layout] || GLANCE_PLACES.clock;
  places.forEach(([y0, style, room], i) => {
    const line = lines[i];
    if (!line?.text) return;
    // The analog clock's line keeps clear of the hands (screens::analog_line).
    let y = y0;
    if (layout === "analog") {
      const hands = [(minutes % 720) / 2, (minutes % 60) * 6];
      if (hands.some((a) => a >= 130 && a <= 230) && !hands.some((a) => a >= 310 || a <= 50)) y = 152;
    }
    let c = line.icon === "mdi:fire" ? [255, 154, 92] : line.icon === "mdi:snowflake" ? [130, 178, 255] : null;
    if (layout === "analog") {
      // On a plate over the hands, as a watch's date window.
      const width = Math.min(room, estimate(line.text, 30, 0) * 0.95) + 36;
      f.pill(240 - width / 2, y - 30 * 0.36 - 23, width, 46, f.plumage ? N.FACE : N.BLACK, 0.82);
    }
    if (style === "quiet") {
      const size = Math.max(26, Math.min(30, (30 * room) / Math.max(1, estimate(line.text, 30, 0))));
      // (The estimate runs wide: a little more room than the Nest's, which measures.)
      f.text(240, y, line.text, size, { c: coloured ? [255, 232, 218] : c || GLANCE_QUIET, max: room * 1.08 });
    } else if (style === "main") {
      c = coloured ? N.WHITE : c || N.WHITE;
      const iconRoom = line.icon ? 56 : 0;
      const size = Math.max(26, Math.min(34, (34 * (room - iconRoom)) / Math.max(1, estimate(line.text, 34, 0))));
      const text = fit(line.text, size, 0, room - iconRoom);
      const left = 240 - (estimate(text, size, 0) + iconRoom) / 2;
      if (line.icon) f.icon(line.icon, left + 21, y - 12, 44, c);
      f.text(left + iconRoom, y, text, size, { c, anchor: "start", max: room });
    } else if (!f.plumage) {
      f.text(240, y - 2, line.text, 24, { weight: 500, c: c || N.ACTION, max: room + 10 });
    } else {
      c = c || PLUMAGE_ON;
      const text = fit(line.text, 23, 0, room);
      const iconRoom = line.icon ? 23 * 1.45 : 0;
      const width = estimate(text, 23, 0) + iconRoom + 2 * 23 * 0.95;
      const left = 240 - width / 2;
      f.pill(left, y - 24, width, 48, c, 0.18);
      if (line.icon) f.icon(line.icon, left + 23 * 0.95 + 23 * 0.55, y, 25, c);
      f.text(left + 23 * 0.95 + iconRoom, y + 23 * 0.36, text, 23, { weight: 500, c, anchor: "start", max: room });
    }
  });
}

const THERMO = "@thermostat";
// The Nest's own card among the limits (const.py OWN_LIMITS), and the card
// protocol that has them (nestlocal ui::PROTOCOL).
const OWN_LIMITS = "climate.plumage_own_card";
const OWN_LIMITS_PROTOCOL = 15;
const TEMPERATURE_DISPLAY_PROTOCOL = 24;
// Thaw firmware and its update check live among the Nest's own entities.
// Heating's (and hot water's) orange on the status card (screens.rs ON_ORANGE).
const HEAT_ON = [255, 154, 92];
// The Nest's heating control phases (nestlocal demand.rs), in words.
const HEAT_PHASES = {
  nest: "Off: the Nest runs its own schedule",
  on_its_own: "On, nothing asking: the Nest runs its own schedule",
  heating: "Home Assistant is calling for heat",
  idle: "Home Assistant wants no heat",
};
// Why the Nest is heating or not, as its status card says it (model.rs Asked::reason).
function heatReason(phase, rooms) {
  if (phase === "heating")
    return !rooms.length
      ? "Heat wanted"
      : rooms.length === 1
        ? `${rooms[0]} wants heat`
        : `${rooms.length} rooms want heat`;
  if (phase === "idle") return "No rooms want heat";
  return "On its own schedule";
}
// The next "HH:MM" after `clock` among a day's hot water periods ({on, off}).
function nextEdge(periods, clock) {
  return (
    (Array.isArray(periods) ? periods : [])
      .flatMap((p) => [p?.on, p?.off])
      .filter((x) => typeof x === "string" && x > clock)
      .sort()[0] || null
  );
}
const own = (t, domain, end) => (t.own || []).find((id) => id.startsWith(`${domain}.`) && id.endsWith(end)) || null;
// The card protocol that puts the thermostat anywhere (nestlocal ui::PROTOCOL).
const ANYWHERE = 5;
const LOOK_KEY = "plumage-panel-look";
const DEVICE_THEMES = {
  cobalt: "Cobalt", juniper: "Juniper", ember: "Ember", aurora: "Aurora", plumage: "Porcelain", nest: "Nest",
};
const themeLook = (option) =>
  ({
    aurora: "aurora",
    porcelain: "plumage",
    plumage: "plumage",
    nest: "nest",
    "classic nest": "nest",
    cobalt: "cobalt",
    juniper: "juniper",
    ember: "ember",
  })[
    String(option || "")
      .toLowerCase()
      .trim()
  ] || null;
function firmwareBytes(value) {
  if (value < 1024) return `${Math.trunc(value).toLocaleString()} B`;
  const units = ["KiB", "MiB", "GiB"];
  const index = Math.min(2, Math.floor(Math.log(value) / Math.log(1024)) - 1);
  return `${(value / 1024 ** (index + 1)).toFixed(1)} ${units[index]}`;
}
function firmwareAge(seconds) {
  const value = Math.max(0, Math.floor(seconds));
  if (value < 60) return `${value}s`;
  if (value < 3600) return `${Math.floor(value / 60)}m ${value % 60}s`;
  return `${Math.floor(value / 3600)}h ${Math.floor(value % 3600 / 60)}m`;
}
const DAYS = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"];

class PlumagePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._thermostats = null;
    this._domains = [];
    this._index = 0;
    this._draft = null;
    this._saved = "";
    this._sel = 0;
    this._tab = "cards";
    this._displaySection = "wake";
    this._preview = { cards: {}, thermostat: null };
    this._previewEntryId = null;
    this._previewRequest = 0;
    this._candidateArtwork = new Map();
    this._candidateArtworkRequest = 0;
    this._failedArtwork = new Set();
    this._adding = false;
    this._roleAsk = false;
    this._query = "";
    this._cardFilter = "all";
    this._candidateLimit = 80;
    this._busy = false;
    this._themeRequests = new Map();
    this._themeTimers = new Map();
    this._visualDefinitions = new Map();
    this._liveStatus = new Map();
    this._statusInFlight = false;
    this._renderPending = false;
    this._userEventDepth = 0;
    this._pointerUntil = 0;
    this._controlUntil = 0;
    this._openPickers = new Set();
    this._statusEpoch = 0;
    this._firmwareSnapshots = new Map();
    this._firmwareRequests = new Map();
    this._firmwarePollErrors = new Map();
    this._beaconBusy = false;
    this._beaconNotices = new Map();
    this._beaconAddResults = new Map();
    this._beaconCalibrationInputs = new Map();
    this._beaconPersonInputs = new Map();
    this._beaconStatusAt = new Map();
    this._beaconSelected = null;
    this._beaconReceiver = null;
    this._phoneOpen = false;
    this._phoneSetup = null;
    this._phoneBusy = false;
    this._phonePolling = false;
    this._phoneRequest = 0;
    this._phoneEntryId = null;
    this._phoneName = "iPhone";
    this._phoneSource = null;
    this._phoneNotice = "";
    this._phoneEpoch = 0;
    this._phoneStatusAt = 0;
    this._beaconIdentify = null;
    this._entryLink = () => this._followEntryLink();
    this._pointerReleased = () => {
      // Native input dispatch can put click in a later task than pointerup.
      // Keep its original target mounted until click arrives, or cancel safely.
      this._pointerUntil = Date.now() + 300;
      this._queueRender(350);
    };
    this._windowBlurred = () => {
      this._pointerUntil = 0;
      this._controlUntil = 0;
      this._queueRender(0);
    };
    this._statusVisible = () => {
      if (!document.hidden) {
        this._liveStatus.clear();
        this._statusAt = 0;
        this._pollStatus();
      }
    };
    this._error = "";
    this._notice = "";
    this._removal = null;
    // The Glance tab's preview: night or day, close or across the room, and
    // what Home Assistant would send now (plumage/glance_preview).
    this._gview = { night: false, far: false };
    this._gpreview = null;
    // The face card being designed on the Glance tab (its id), else the glance.
    this._gface = null;
    this._note = {
      title: "Washing's done",
      message: "The washing machine has finished.",
      camera: "",
      sound: "",
      timeout: 30,
    };
    this._seen = {};
    this._drag = null;
    this._pickers = !!customElements.get("ha-entity-picker");
    try {
      const saved = localStorage.getItem(LOOK_KEY);
      this._look = Object.hasOwn(DEVICE_THEMES, saved) ? saved : "aurora";
    } catch (_) {
      this._look = "aurora";
    }
    this.shadowRoot.addEventListener("click", (e) => this._userEvent(e, () => this._click(e)));
    this.shadowRoot.addEventListener("input", (e) => this._userEvent(e, () => this._input(e)));
    this.shadowRoot.addEventListener("change", (e) => this._userEvent(e, () => this._input(e)));
    this.shadowRoot.addEventListener("value-changed", (e) => this._userEvent(e, () => this._picked(e)));
    this.shadowRoot.addEventListener("keydown", (e) => this._userEvent(e, () => this._key(e)));
    this.shadowRoot.addEventListener("pointerdown", (e) => {
      this._pointerUntil = Date.now() + 30000;
      this._pointerOrigin = e.composedPath().find((element) => element.dataset?.pick || element.dataset?.input || element.dataset?.act) || e.target;
      this._rememberControl(e);
    }, { capture: true });
    this.shadowRoot.addEventListener("focusin", (e) => this._rememberControl(e));
    this.shadowRoot.addEventListener("picker-opened", (e) => {
      const picker = e.composedPath().find((element) => element.dataset?.pick);
      if (picker) this._openPickers.add(picker);
    });
    this.shadowRoot.addEventListener("picker-closed", (e) => {
      const picker = e.composedPath().find((element) => element.dataset?.pick);
      if (picker) this._openPickers.delete(picker);
      this._controlUntil = 0;
      this._queueRender(0);
    });
    this.shadowRoot.addEventListener("dragstart", (e) => this._dragStart(e));
    this.shadowRoot.addEventListener("dragover", (e) => this._dragOver(e));
    this.shadowRoot.addEventListener("drop", (e) => this._dropped(e));
    this.shadowRoot.addEventListener("dragend", () => this._dragEnd());
    // Capture also covers images inserted by the Add dialog's search results.
    this.shadowRoot.addEventListener("error", (event) => {
      const image = event.target;
      if (!image.matches?.("img[data-card-artwork]")) return;
      this._failedArtwork.add(image.dataset.cardArtwork);
      image.parentElement.classList.add("artwork-missing");
      image.hidden = true;
    }, true);
    // Let the browser finish a click/choice before applying queued live updates.
    this.shadowRoot.addEventListener("focusout", () => this._queueRender(0));
  }

  set hass(hass) {
    const first = !this._hass;
    const registries = [hass.areas, hass.devices, hass.entities];
    const registryChanged = this._registrySeen && registries.some((value, index) => value !== this._registrySeen[index]);
    this._registrySeen = registries;
    this._hass = hass;
    if (this._usbInstaller?.isConnected) this._usbInstaller.hass = hass;
    if (first) {
      this._loadPickers();
      this._load();
      if (new URLSearchParams(location.search).get("install") === "usb") this._openUsbInstaller();
      return;
    }
    for (const picker of this.shadowRoot.querySelectorAll("ha-entity-picker")) picker.hass = hass;
    if (!this._current) return;
    if (this._isBeaconManager()) {
      if (registryChanged) this._refreshMetadata();
      return;
    }
    if (!this._draft) return;
    if (registryChanged) {
      this._candidateArtworkRequest += 1;
      this._candidateArtworkBusy = false;
      this._candidateArtworkRetryAt = 0;
      this._candidateArtwork.clear();
      this._refreshCandidateArtwork();
      this._refreshSoon();
      return;
    }
    this._refreshCandidateArtwork();
    const themeEntity = this._themeEntity();
    if (themeEntity && hass.states[themeEntity] !== this._seen[themeEntity]) {
      this._seen[themeEntity] = hass.states[themeEntity];
      this._reconcileTheme();
      this._render();
    }
    if (this._tab === "display" && Date.now() - (this._gat || 0) > 30000) {
      this._gat = Date.now();
      this._glanceSoon();
    }
    // Only what the panel shows: the cards' devices (a face's actions), and the Nest's own.
    const t = this._current;
    const cards = this._previewSources();
    if (cards.some((id) => hass.states[id] !== this._seen[id])) {
      this._refreshSoon();
      return;
    }
    const mine = [...(t.own || []), ...Object.values(t.entities || {})].filter(Boolean);
    if (mine.some((id) => hass.states[id] !== this._seen[id])) {
      for (const id of mine) this._seen[id] = hass.states[id];
      this._refreshMetadata();
      this._render();
    }
  }

  get hass() {
    return this._hass;
  }

  set narrow(value) {
    this._narrow = value;
    if (this._thermostats) this._render();
  }

  get _current() {
    return this._thermostats?.[this._index];
  }

  _isBeaconManager(entry = this._current) {
    return entry?.beacon_manager === true || entry?.entry_role === "beacons";
  }

  _panelEntries(result) {
    const entries = [...(result.thermostats || []), ...(result.receivers || []), ...(result.beacon_managers || [])];
    return entries;
  }

  connectedCallback() {
    clearInterval(this._statusTimer);
    clearInterval(this._firmwareTimer);
    this._liveStatus.clear();
    this._statusAt = 0;
    document.addEventListener("visibilitychange", this._statusVisible);
    window.addEventListener("location-changed", this._entryLink);
    document.addEventListener("pointerup", this._pointerReleased, true);
    document.addEventListener("pointercancel", this._pointerReleased, true);
    window.addEventListener("blur", this._windowBlurred);
    this._statusTimer = setInterval(() => {
      this._pollStatus();
      this._pollPhoneSetup();
    }, 2000);
    this._firmwareTimer = setInterval(() => {
      this._refreshFirmwareProgress();
      this._refreshBeacons();
    }, 1000);
    this._pollStatus();
  }

  disconnectedCallback() {
    this._closePhoneSetup(false);
    clearInterval(this._statusTimer);
    clearInterval(this._firmwareTimer);
    document.removeEventListener("visibilitychange", this._statusVisible);
    window.removeEventListener("location-changed", this._entryLink);
    document.removeEventListener("pointerup", this._pointerReleased, true);
    document.removeEventListener("pointercancel", this._pointerReleased, true);
    window.removeEventListener("blur", this._windowBlurred);
    clearTimeout(this._renderTimer);
    this._renderTimer = null;
    this._pointerUntil = 0;
    this._controlUntil = 0;
    this._openPickers.clear();
    this._statusEpoch += 1;
    this._liveStatus.clear();
    for (const timer of this._themeTimers.values()) clearTimeout(timer);
    this._themeTimers.clear();
    this._themeRequests.clear();
  }

  async _followEntryLink() {
    const requested = new URLSearchParams(window.location.search).get("entry");
    const index = this._thermostats?.findIndex((item) => item.entry_id === requested) ?? -1;
    if (index < 0) return;
    if (index === this._index) {
      if (this._beaconLink(true)) {
        this._render();
        this._scrollToBeacons();
      }
      return;
    }
    if (this._dirty && !confirm("Leave this Nest's unsaved changes?")) return;
    this._index = index;
    this._gpreview = null;
    this._gkey = "";
    this._reset();
    const beacons = this._beaconLink(true);
    await this._refresh();
    if (beacons) this._scrollToBeacons();
    if (this._tab === "display") this._glanceRefresh();
  }

  _beaconLink(force = false) {
    const query = new URLSearchParams(window.location.search);
    if (query.get("tab") !== "device" || query.get("section") !== "beacons") return false;
    if (!force && this._beaconLinkSeen === window.location.search) return false;
    const manager = this._thermostats?.findIndex((entry) => this._isBeaconManager(entry)) ?? -1;
    if (manager >= 0 && manager !== this._index) {
      if (this._dirty && !confirm("Leave this Nest's unsaved changes?")) return false;
      this._index = manager;
      this._reset();
      const address = new URL(window.location.href);
      address.searchParams.set("entry", this._current.entry_id);
      history.replaceState(null, "", address);
    }
    this._beaconLinkSeen = window.location.search;
    this._tab = "device";
    return true;
  }

  _scrollToBeacons() {
    requestAnimationFrame(() => this.shadowRoot.querySelector("[data-beacons-section]")?.scrollIntoView({ block: "start" }));
  }

  _themeEntity() {
    const t = this._current;
    if (!t) return null;
    if (t.theme_select) return t.theme_select;
    const registered = own(t, "select", "_ui_theme");
    if (registered) return registered;
    // Discovery can arrive while this panel is already open, before its
    // device metadata is reloaded. The normal MQTT object ID carries serial.
    const serial = String(t.serial || "").toLowerCase();
    return (
      Object.keys(this._hass?.states || {}).find(
        (id) => id.startsWith("select.") && id.endsWith("_ui_theme") && serial && id.toLowerCase().includes(serial),
      ) || null
    );
  }

  _deviceTheme() {
    const entity = this._themeEntity();
    const state = entity && this._hass.states[entity];
    const options = state?.attributes.options || [];
    return {
      entity,
      supported: !!entity,
      available: !!state && !["unavailable", "unknown"].includes(state.state),
      look: themeLook(state?.state),
      raw: state?.state,
      options,
    };
  }

  _previewLook() {
    // Capable devices are always drawn in their acknowledged real theme.
    // The saved local preference is only a preview fallback for older units.
    return themeLook(this._visualView().active?.name) || this._deviceTheme().look || this._look;
  }

  _reconcileTheme() {
    const serial = this._current?.serial;
    const request = this._themeRequests.get(serial);
    if (request && this._deviceTheme().look === request.look) {
      clearTimeout(this._themeTimers.get(serial));
      this._themeTimers.delete(serial);
      this._themeRequests.delete(serial);
    }
  }

  async _setDeviceTheme(look) {
    const serial = this._current?.serial;
    const device = this._deviceTheme();
    if (!serial || !device.supported || !device.available) return;
    if (device.look === look) {
      clearTimeout(this._themeTimers.get(serial));
      this._themeTimers.delete(serial);
      this._themeRequests.delete(serial);
      this._render();
      return;
    }
    const option = device.options.find((value) => themeLook(value) === look);
    if (!option) return;
    clearTimeout(this._themeTimers.get(serial));
    const request = { look, option, state: "waiting" };
    this._themeRequests.set(serial, request);
    this._render();
    this._themeTimers.set(
      serial,
      setTimeout(() => {
        if (this._themeRequests.get(serial) !== request) return;
        if (this._current?.serial === serial && this._deviceTheme().look === look) this._reconcileTheme();
        else request.state = "unconfirmed";
        this._render();
      }, 15000),
    );
    try {
      await this._hass.callService("select", "select_option", { entity_id: device.entity, option });
      // A successful service call only sent the command. The state echo
      // above decides when the selected button and preview change.
      if (this._current?.serial === serial) this._reconcileTheme();
      this._render();
    } catch (_) {
      clearTimeout(this._themeTimers.get(serial));
      this._themeTimers.delete(serial);
      if (this._themeRequests.get(serial) === request) request.state = "failed";
      this._render();
    }
  }

  // Home Assistant's own entity picker, which it loads with its editors.
  async _loadPickers() {
    if (this._pickers) return;
    try {
      const helpers = await window.loadCardHelpers?.();
      const card = helpers && (await helpers.createCardElement({ type: "entities", entities: [] }));
      await card?.constructor?.getConfigElement?.();
      // Its icon picker comes with the button card's editor.
      const button = helpers && (await helpers.createCardElement({ type: "button" }));
      await button?.constructor?.getConfigElement?.();
      await Promise.race([customElements.whenDefined("ha-entity-picker"), new Promise((r) => setTimeout(r, 4000))]);
    } catch (_) {
      /* the plain list then */
    }
    if (customElements.get("ha-entity-picker")) {
      this._pickers = true;
      if (this._thermostats) this._render();
    }
  }

  // Loading and saving

  async _load(keepSelection = false) {
    try {
      const result = await this._hass.callWS({ type: "plumage/thermostats" });
      this._thermostats = this._panelEntries(result);
      this._rememberBeaconReports();
      this._domains = result.domains;
      if (!keepSelection) {
        const requested = new URLSearchParams(window.location.search).get("entry");
        const index = this._thermostats.findIndex((item) => item.entry_id === requested);
        if (index >= 0) this._index = index;
      }
      if (this._index >= this._thermostats.length) this._index = 0;
      this._reset(keepSelection);
      const beacons = this._beaconLink();
      await this._refresh();
      if (beacons) this._scrollToBeacons();
      if (this._tab === "display") await this._glanceRefresh();
    } catch (err) {
      this._error = err?.message || String(err);
      this._thermostats = this._thermostats || [];
      this._render();
    }
  }

  _reset(keepSelection = false) {
    const t = this._current;
    this._candidateArtworkRequest += 1;
    this._candidateArtworkBusy = false;
    this._candidateArtworkRetryAt = 0;
    this._candidateArtwork.clear();
    this._previewRequest += 1;
    if (this._previewEntryId !== t?.entry_id) {
      this._preview = { cards: {}, thermostat: null };
      this._previewEntryId = null;
    }
    if (this._phoneOpen && this._phoneEntryId !== t?.entry_id) this._closePhoneSetup(false);
    if (this._isBeaconManager(t)) {
      this._tab = "device";
      this._draft = null;
      this._draftEntryId = t.entry_id;
      this._saved = "";
      this._adding = false;
      this._roleAsk = false;
      this._preview = null;
      return;
    }
    if (t?.receiver_only) this._tab = "device";
    const options = t?.options || {};
    const entities = [...(options.entities || [])];
    const order = [...entities];
    order.splice(Math.min(options.thermostat || 0, entities.length), 0, THERMO);
    this._draft = {
      order,
      wake: options.wake || "chooser",
      wake_device: options.wake_device || null,
      far: options.far || (options.glance ? "glance" : "wake"),
      near: options.near || "wake",
      card_idle: options.card_idle || 20,
      dim_off: options.dim_off !== false,
      show_thermostat: options.show_thermostat !== false,
      temperature_display: options.temperature_display === "target" ? "target" : "current",
      show_time_to_temperature: options.show_time_to_temperature !== false,
      weather: options.weather || null,
      weather_sensors: { ...(options.weather_sensors || {}) },
      outdoor_temperature: options.outdoor_temperature || null,
      room_sensor: options.room_sensor || null,
      names: { ...(options.names || {}) },
      alarms: JSON.parse(JSON.stringify(options.alarms || {})),
      limits: JSON.parse(JSON.stringify(options.limits || {})),
      cameras: JSON.parse(JSON.stringify(options.cameras || {})),
      rooms: JSON.parse(JSON.stringify(options.rooms || {})),
      alert_sound: options.alert_sound || "chime",
      show_settings: options.show_settings !== false,
      // The Settings PIN: whether one is kept (never the PIN itself), a new
      // one being typed twice, or the kept one to be removed.
      pin_set: !!options.settings_pin,
      pin_new: "",
      pin_again: "",
      pin_remove: false,
      device_name: t?.name_by_user || "",
      glance: JSON.parse(
        JSON.stringify(
          t?.glance || {
            layout: "clock",
            hours: "auto",
            ampm: true,
            lines: {},
            colour: true,
            night: {
              mode: "off",
              after: 30,
              before: 0,
              from: "22:00",
              until: "07:00",
              state: "on",
              layout: "analog",
              dim: true,
              lines: {},
            },
          },
        ),
      ),
      faces: JSON.parse(JSON.stringify(t?.faces || {})),
      focus: { ...FOCUS_DEFAULTS, ...JSON.parse(JSON.stringify(t?.focus || {})) },
    };
    if (!this._draft.faces[this._gface]) this._gface = null;
    // One calendar, from before there could be several.
    const g = this._draft.glance;
    if (!g.calendars) g.calendars = g.calendar ? [g.calendar] : [];
    delete g.calendar;
    if (g.night.level == null) g.night.level = 60;
    this._draftEntryId = t?.entry_id;
    this._saved = this._fingerprint(this._draft);
    if (!keepSelection) this._sel = order.indexOf(THERMO);
    this._sel = Math.max(0, Math.min(this._sel, order.length - 1));
    this._normalizeCardSelection();
  }

  _cardIndices(draft = this._draft) {
    return (draft?.order || []).map((_id, index) => index);
  }

  _normalizeCardSelection() {
    const indices = this._cardIndices();
    if (!indices.includes(this._sel)) this._sel = indices[0] ?? -1;
  }

  // Whether the Nest acts as a thermostat: unless its switch is off.
  _acting() {
    const id = this._current?.role_switch;
    return this._current?.thermostat_role !== "controller_only" && (!id || this._hass.states[id]?.state !== "off");
  }

  // Whether the Nest shows its own card: it acts as a thermostat and it isn't hidden.
  _thermoShown() {
    return this._acting() && this._draft.show_thermostat;
  }

  _entities(draft = this._draft) {
    return draft.order.filter((id) => id !== THERMO);
  }

  _place(draft = this._draft) {
    return draft.order.indexOf(THERMO);
  }

  _fingerprint(draft) {
    const entities = this._entities(draft);
    const names = Object.fromEntries(
      Object.entries(draft.names)
        .filter(([k, v]) => v.trim() && entities.includes(k))
        .sort(),
    );
    const alarms = Object.fromEntries(
      Object.entries(draft.alarms || {})
        .filter(([k]) => entities.includes(k))
        .sort(),
    );
    const limits = this._limitsFor(entities, draft);
    return JSON.stringify({
      ...draft,
      device_name: draft.device_name.trim(),
      names,
      alarms,
      limits,
      faces: this._facesOf(draft),
      wake_device: entities.includes(draft.wake_device) ? draft.wake_device : null,
    });
  }

  // The faces among the cards, in their order, as saved.
  _facesOf(draft = this._draft) {
    return Object.fromEntries(
      this._entities(draft)
        .filter(isFace)
        .map((id) => {
          const f = draft.faces[id] || {};
          return [
            id,
            {
              layout: f.layout || "clock",
              lines: f.lines || {},
              big: f.big || null,
              big_label: f.big_label || null,
              battery: f.battery || null,
              colour: f.colour !== false,
              actions: f.actions || [],
              hold: (f.actions || []).includes(f.hold) ? f.hold : null,
            },
          ];
        }),
    );
  }

  // Every face's actions: entities the panel follows for them.
  _faceActions() {
    return [...new Set(Object.values(this._facesOf()).flatMap((f) => f.actions))];
  }

  // A face's glance settings for the preview and Try on the Nest: its own
  // layout and lines with the glance's shared settings, and no night.
  _faceGlance(face) {
    const g = this._draft.glance;
    return {
      ...g,
      layout: face.layout || "clock",
      lines: face.lines || {},
      big: face.big || null,
      big_label: face.big_label || null,
      battery: face.battery || null,
      colour: face.colour !== false,
      night: { ...g.night, mode: "off" },
    };
  }

  // Whose limits the selected card's are kept under: its entity's, or the
  // Nest's own card's.
  _limitId() {
    const id = this._draft.order[this._sel];
    return id === THERMO ? OWN_LIMITS : id;
  }

  // The cards' limits as saved: only cards shown (and the Nest's own), only ends given, sorted.
  _limitsFor(entities, draft = this._draft) {
    const out = {};
    for (const id of [...entities, OWN_LIMITS].sort()) {
      const one = {};
      for (const [what, pair] of Object.entries(draft.limits?.[id] || {}).sort()) {
        if (what.endsWith("_push")) continue;
        if (!pair || (pair[0] == null && pair[1] == null)) continue;
        one[what] = [pair[0] ?? null, pair[1] ?? null];
        // Whether each limit gives way to being turned on past: only one that's set.
        const push = (draft.limits[id][`${what}_push`] || []).map((on, end) => !!on && pair[end] != null);
        if (push.some(Boolean)) one[`${what}_push`] = [!!push[0], !!push[1]];
      }
      if (Object.keys(one).length) out[id] = one;
    }
    return out;
  }

  get _dirty() {
    return !this._isBeaconManager() && !this._current?.receiver_only && !!this._draft && this._fingerprint(this._draft) !== this._saved;
  }

  // Rooms on the dials as saved: climates among `entities` and the Nest's
  // own card, rows with a sensor chosen.
  _roomsFor(entities, draft = this._draft) {
    return Object.fromEntries(
      Object.entries(draft.rooms || {})
        .filter(([k]) => k === OWN_LIMITS || entities.includes(k))
        .map(([k, rows]) => [
          k,
          rows
            .filter((r) => r.entity)
            .map((r) => ({ entity: r.entity, name: (r.name || "").trim(), colour: r.colour })),
        ])
        .filter(([, rows]) => rows.length),
    );
  }

  _refreshSoon() {
    clearTimeout(this._timer);
    this._timer = setTimeout(() => this._refresh(), 400);
  }

  _acceptStatus(entryId, status) {
    if (!status || !Number.isFinite(status.status_revision)) return false;
    const previous = this._liveStatus.get(entryId);
    if (previous && status.status_revision < previous.status_revision) return false;
    const next = { status_revision: status.status_revision };
    const fields = ["fan_running", "emergency_heat", "mode", "action"];
    for (const field of fields) if (Object.hasOwn(status, field)) next[field] = status[field];
    const changed = !previous || fields.some((field) => next[field] !== previous[field]);
    this._liveStatus.set(entryId, next);
    if (this._current?.entry_id === entryId) this._current.thermostat_status = next;
    return changed;
  }

  async _pollStatus() {
    const t = this._current;
    if (!this.isConnected || document.hidden || !t || !this._hass) return;
    if (!t.loaded) {
      this._refreshMetadata();
      return;
    }
    if (this._hass.connection?.connected === false) {
      this._liveStatus.clear();
      return;
    }
    if (this._statusInFlight || Date.now() - (this._statusAt || 0) < 2000) return;
    this._statusInFlight = true;
    this._statusAt = Date.now();
    const entryId = t.entry_id;
    const epoch = this._statusEpoch;
    try {
      const status = await this._hass.callWS({ type: "plumage/status", entry_id: entryId });
      if (!this.isConnected || document.hidden || epoch !== this._statusEpoch || this._current?.entry_id !== entryId)
        return;
      const current = this._current;
      const lifecycleFields = ["loaded", "reloading", "entry_state", "entry_disabled", "setup_error", "thermostat_role", "role_reported"];
      const lifecycleChanged = lifecycleFields.some((field) => Object.hasOwn(status, field) && current[field] !== status[field]);
      for (const field of lifecycleFields)
        if (Object.hasOwn(status, field)) current[field] = status[field];
      if (!current.loaded) {
        this._refreshMetadata();
        this._render();
        return;
      }
      const hardwareChanged = Object.hasOwn(status, "hardware") && JSON.stringify(current.hardware) !== JSON.stringify(status.hardware);
      if (Object.hasOwn(status, "hardware")) current.hardware = status.hardware;
      const packChanged = status.visual_packs && JSON.stringify(current.visual_packs) !== JSON.stringify(status.visual_packs);
      if (status.visual_packs) current.visual_packs = status.visual_packs;
      if (Object.hasOwn(status, "firmware_update")) current.firmware_update = status.firmware_update;
      if (Object.hasOwn(status, "privacy")) {
        current.privacy = status.privacy;
        this._refreshPrivacy();
      }
      if (Object.hasOwn(status, "beacons")) {
        current.beacons = status.beacons;
        this._beaconStatusAt.set(entryId, Date.now());
        this._refreshBeacons();
      }
      this._firmwarePollErrors.delete(entryId);
      if (this._acceptStatus(entryId, status) || packChanged || lifecycleChanged || hardwareChanged) this._render();
      else this._refreshFirmwareProgress();
    } catch (_) {
      this._firmwarePollErrors.set(entryId, Date.now());
      this._refreshMetadata();
      this._refreshFirmwareProgress();
      // Keep the last report during a temporary connection interruption.
    } finally {
      this._statusInFlight = false;
    }
  }

  async _refreshMetadata() {
    if (this._metadataBusy || Date.now() - (this._metadataAt || 0) < 2000) return;
    this._metadataBusy = true;
    this._metadataAt = Date.now();
    const settingsRevision = this._settingsRevision || 0;
    try {
      const result = await this._hass.callWS({ type: "plumage/thermostats" });
      if (settingsRevision !== (this._settingsRevision || 0)) return;
      const entryId = this._current?.entry_id;
      const wasLoaded = this._current?.loaded;
      if (result.thermostats?.length || result.receivers?.length || result.beacon_managers?.length) {
        this._thermostats = this._panelEntries(result);
        this._rememberBeaconReports();
        const selected = this._thermostats.findIndex((item) => item.entry_id === entryId);
        if (selected >= 0) this._index = selected;
        else {
          if (this._index >= this._thermostats.length) this._index = 0;
          this._reset();
        }
      }
      this._render();
      if (!wasLoaded && this._current?.loaded) {
        this._gpreview = null;
        this._gkey = "";
        this._refresh();
        if (this._tab === "display") this._glanceRefresh();
      }
    } catch (_) {
      // Existing card controls remain usable during a metadata refresh.
    } finally {
      this._metadataBusy = false;
      if (settingsRevision !== (this._settingsRevision || 0) && this.isConnected) {
        this._metadataAt = 0;
        setTimeout(() => this._refreshMetadata(), 0);
      }
    }
  }

  async _refresh() {
    if (!this._draft || !this._current || this._current.receiver_only || this._isBeaconManager()) {
      this._render();
      return;
    }
    const climate = this._current.climate;
    const entryId = this._current.entry_id;
    const epoch = this._statusEpoch;
    const request = ++this._previewRequest;
    const sources = this._previewSources();
    const seen = Object.fromEntries(sources.map((id) => [id, this._hass.states[id]]));
    const d = this._draft;
    const weather = d.weather;
    this._refreshMetadata();
    try {
      const preview = await this._hass.callWS({
        type: "plumage/preview",
        entities: this._entities(),
        climate: climate || null,
        entry_id: entryId,
        faces: this._facesOf(),
        glance: d.glance,
        weather: weather || null,
        weather_sensors: d.weather_sensors,
        limits: this._limitsFor(this._entities()),
        focus: d.focus,
        cameras: d.cameras,
        rooms: this._roomsFor(this._entities()),
        names: Object.fromEntries(Object.entries(d.names).filter(([k, v]) => (isFace(k) || isFocus(k)) && v.trim())),
      });
      if (this._current?.entry_id !== entryId || epoch !== this._statusEpoch || request !== this._previewRequest) return;
      this._preview = preview;
      this._previewEntryId = entryId;
      this._previewSourceStates = seen;
      this._previewWeather = weather;
      this._acceptStatus(entryId, preview.thermostat);
    } catch (err) {
      if (this._current?.entry_id !== entryId || epoch !== this._statusEpoch || request !== this._previewRequest) return;
      this._error = err?.message || String(err);
    }
    Object.assign(this._seen, seen);
    this._render();
    if (sources.some((id) => this._hass.states[id] !== seen[id])) this._refreshSoon();
  }

  _previewSources() {
    const d = this._draft;
    const weather = d.weather ? [d.weather] : Object.keys(this._hass.states).filter((id) => domainOf(id) === "weather");
    return [...new Set([
      ...this._entities().filter((id) => !isFace(id) && !isFocus(id)),
      ...this._faceActions(), this._current.climate,
      ...weather, ...Object.values(d.weather_sensors || {}),
      ...Object.values(d.faces || {}).map((face) => face.big),
    ].filter(Boolean))];
  }

  async _save() {
    const t = this._current;
    if (!t || this._busy) return;
    this._busy = true;
    this._error = "";
    this._render();
    const d = JSON.parse(JSON.stringify(this._draft));
    const entities = this._entities(d);
    this._settingsRevision = (this._settingsRevision || 0) + 1;
    const pinWrong = this._pinWrong();
    if (pinWrong) {
      this._busy = false;
      this._error = pinWrong;
      this._render();
      return;
    }
    try {
      const saved = await this._hass.callWS({
        type: "plumage/save",
        entry_id: t.entry_id,
        entities,
        wake: d.wake,
        thermostat: this._place(d),
        wake_device: entities.includes(d.wake_device) ? d.wake_device : null,
        glance: d.far === "glance",
        far: d.far,
        near: d.near,
        card_idle: d.card_idle,
        dim_off: d.dim_off,
        show_thermostat: d.show_thermostat,
        temperature_display: d.temperature_display,
        show_time_to_temperature: d.show_time_to_temperature,
        weather: d.weather || null,
        weather_sensors: d.weather_sensors,
        outdoor_temperature: d.outdoor_temperature || null,
        room_sensor: d.room_sensor || null,
        names: Object.fromEntries(Object.entries(d.names).filter(([, v]) => v.trim())),
        alarms: Object.fromEntries(
          Object.entries(d.alarms)
            .filter(([k]) => entities.includes(k))
            .map(([k, v]) => [
              k,
              {
                names: Object.fromEntries(Object.entries(v.names || {}).filter(([, n]) => n.trim())),
                hidden: v.hidden || [],
                code_length: v.code_length || null,
                takeover: v.takeover !== false,
              },
            ]),
        ),
        limits: this._limitsFor(entities, d),
        glance_settings: d.glance,
        faces: this._facesOf(d),
        focus: d.focus,
        cameras: Object.fromEntries(
          Object.entries(d.cameras).filter(([k, v]) => entities.includes(k) && v.show_name === false),
        ),
        alert_sound: d.alert_sound,
        show_settings: d.show_settings,
        rooms: this._roomsFor(entities, d),
        ...(d.pin_remove ? { settings_pin: null } : d.pin_new ? { settings_pin: d.pin_new } : {}),
      });
      const name = d.device_name.trim();
      if (t.device_id && name !== (t.name_by_user || "")) {
        await this._hass.callWS({
          type: "config/device_registry/update",
          device_id: t.device_id,
          name_by_user: name || null,
        });
      }
      const target = this._thermostats?.find((item) => item.entry_id === t.entry_id);
      if (target && saved.options) {
        target.options = saved.options;
        target.glance = JSON.parse(JSON.stringify(saved.options.glance_settings || d.glance));
        target.faces = JSON.parse(JSON.stringify(saved.options.faces || d.faces));
        target.focus = JSON.parse(JSON.stringify(saved.options.focus || d.focus));
        target.name_by_user = name || null;
      }
      this._busy = false;
      if (this._current?.entry_id === t.entry_id && this._draftEntryId === t.entry_id) {
        // Acknowledge the submitted snapshot, never reset edits made while saving.
        const baseline = { ...d, pin_set: !!saved.options?.settings_pin, pin_new: "", pin_again: "", pin_remove: false };
        if (this._draft.pin_new === d.pin_new && this._draft.pin_again === d.pin_again && this._draft.pin_remove === d.pin_remove) {
          this._draft.pin_set = baseline.pin_set;
          this._draft.pin_new = "";
          this._draft.pin_again = "";
          this._draft.pin_remove = false;
        }
        this._saved = this._fingerprint(baseline);
        this._flash(saved.reloading ? "Settings saved. Reconnecting Plumage…" : "Settings saved. Plumage will send them to the Nest.", 5000);
      }
      this._settingsRevision += 1;
      this._metadataAt = 0;
      this._refreshMetadata();
      this._render();
    } catch (err) {
      this._busy = false;
      this._error = err?.message || String(err);
      this._render();
    }
  }

  // What's shown

  _name(id) {
    if (id === THERMO) return this._thermostatName();
    const mine = this._draft.names[id];
    if (mine?.trim()) return mine;
    if (isFace(id)) return FACE_NAMES[this._draft.faces[id]?.layout] || "Glance";
    if (isFocus(id)) return "Focus";
    return this._hass.states[id]?.attributes.friendly_name || id;
  }

  _thermostatName() {
    const t = this._current;
    return this._draft.device_name.trim() || t.default_name || t.name || "This Nest";
  }

  _icon(id) {
    if (id === THERMO) return "mdi:thermostat";
    if (isFace(id)) return FACE_ICONS[this._draft.faces[id]?.layout] || "mdi:clock-outline";
    if (isFocus(id)) return "mdi:timer-outline";
    return entityIcon(id, this._hass.states[id]);
  }

  _artwork(id) {
    if (id === THERMO) return "thermostat";
    let card = this._previewEntryId === this._current?.entry_id ? this._preview?.cards?.[id] : null;
    const face = isFace(id) && this._draft.faces[id];
    if (face && card?.glance?.layout !== face.layout) card = null;
    const weather = domainOf(id) === "weather" || face?.layout === "weather";
    if (weather) {
      const source = face ? this._draft.weather : id;
      const state = source && this._hass.states[source];
      if (source && (!state || ["unknown", "unavailable"].includes(state.state))) return null;
      if (face && (this._previewWeather !== this._draft.weather || !card?.glance?.weather?.condition)) card = null;
      if (source && this._previewSourceStates?.[source] !== state) card = null;
    }
    const cached = this._candidateArtwork.get(id);
    const slug = card?.artwork || card?.glance?.artwork || card?.glance?.big?.artwork || card?.lights?.[0]?.artwork ||
      (cached && cached.state === this._hass.states[id] ? cached.slug : null);
    return typeof slug === "string" && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug) ? slug : null;
  }

  _thumbnail(id, { big = false, active = false } = {}) {
    const slug = this._artwork(id);
    const art = slug && !this._failedArtwork.has(slug);
    return `<span class="ico${big ? " big" : ""}${active ? " active" : ""}${art ? " has-artwork" : ""}" data-artwork-id="${esc(id)}" aria-hidden="true"><ha-icon icon="${esc(this._icon(id))}"></ha-icon>${art ? `<img src="/plumage_static/artwork/${encodeURIComponent(slug)}.png" data-card-artwork="${esc(slug)}" alt="" draggable="false" decoding="async">` : ""}</span>`;
  }

  _updateCandidateArtwork() {
    // Update only image slots; keep the search caret, scroll and buttons intact.
    for (const element of this.shadowRoot.querySelectorAll(".results [data-artwork-id]")) {
      const html = this._thumbnail(element.dataset.artworkId);
      const holder = document.createElement("div");
      holder.innerHTML = html;
      element.replaceWith(holder.firstElementChild);
    }
  }

  async _refreshCandidateArtwork() {
    if (!this._adding || !this._current?.loaded || this._candidateArtworkBusy || Date.now() < (this._candidateArtworkRetryAt || 0)) return;
    const ids = this._candidates().slice(0, this._candidateLimit)
      .filter(({ id }) => this._candidateArtwork.get(id)?.state !== this._hass.states[id])
      .slice(0, 200).map(({ id }) => id);
    if (!ids.length) return;
    const entryId = this._current.entry_id;
    const epoch = this._statusEpoch;
    const request = ++this._candidateArtworkRequest;
    const states = Object.fromEntries(ids.map((id) => [id, this._hass.states[id]]));
    this._candidateArtworkBusy = true;
    let received = false;
    try {
      const result = await this._hass.callWS({ type: "plumage/artwork", entry_id: entryId, entities: ids });
      if (request !== this._candidateArtworkRequest || epoch !== this._statusEpoch || this._current?.entry_id !== entryId || result.entry_id !== entryId) return;
      for (const id of ids) {
        if (this._hass.states[id] === states[id])
          this._candidateArtwork.set(id, { state: states[id], slug: result.artwork?.[id] || null });
      }
      received = true;
      if (this._adding) this._updateCandidateArtwork();
    } catch (_) {
      // The existing symbol remains available during an integration reload.
      if (request === this._candidateArtworkRequest && epoch === this._statusEpoch && this._current?.entry_id === entryId)
        this._candidateArtworkRetryAt = Date.now() + 5000;
    } finally {
      if (request === this._candidateArtworkRequest) {
        this._candidateArtworkBusy = false;
        if (received) this._refreshCandidateArtwork();
      }
    }
  }

  // Thaw runs on the Nest; Plumage and its bundled frontend use t.version.
  _build(short = false) {
    const t = this._current;
    const update = t.update && this._hass.states[t.update];
    const version = update?.attributes.installed_version;
    if (!version) return null;
    return short ? version.split("-")[0] : version;
  }

  // How far the Nest's own ring goes, as its heating entity says (else as
  // the Nest does in Celsius), for its limits' fields.
  _ownRange() {
    const a = this._hass.states[this._current.climate]?.attributes || {};
    return { min_temp: a.min_temp ?? 9, max_temp: a.max_temp ?? 32 };
  }

  // What the Nest's own card shows, from its entities in Home Assistant.
  _nest() {
    const t = this._current;
    const card = this._preview.thermostat;
    if (!card) return null;
    const climate = t.climate && this._hass.states[t.climate];
    const state = (end, domain = "sensor") => {
      const id = own(t, domain, end);
      return id ? this._hass.states[id] : null;
    };
    const now = new Date();
    let eta = null;
    const ttt = state("_time_to_temperature");
    const at = ttt && Date.parse(ttt.state);
    if (at && at > now.getTime() && ["heating", "cooling"].includes(card.action)) {
      const minutes = Math.max(1, Math.ceil((at - now.getTime()) / 60000));
      eta = minutes < 60 ? `${minutes} min` : `${Math.floor(minutes / 60)} h ${minutes % 60} min`;
    }
    let next = null;
    const times = state("_heating_times")?.attributes[DAYS[now.getDay()]];
    if (Array.isArray(times)) {
      const clock = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
      next =
        times
          .map((x) => x?.time)
          .filter((x) => typeof x === "string" && x > clock)
          .sort()[0] || null;
    }
    const boost = state("_hot_water_boost", "select")?.state;
    // As the Nest names its own card: the name given here, else "Thermostat".
    const named = {
      ...card,
      ...this._liveStatus.get(t.entry_id),
      // Heat/cool has two setpoints; never display a guessed single endpoint.
      ...(card.mode === "heat_cool" ? {
        target_low: climate?.attributes.target_temp_low ?? null,
        target_high: climate?.attributes.target_temp_high ?? null,
      } : {}),
      name: this._draft.device_name.trim() || "Thermostat",
      rooms: this._preview.thermostat_rooms || [],
    };
    const clock = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
    // While Home Assistant decides when to heat (nestlocal demand.rs), its
    // card is a status: what it's doing and why, and the hot water.
    let asked = null;
    let water = null;
    const phase = state("_heat_control_phase");
    if (phase && ["heating", "idle", "on_its_own"].includes(phase.state)) {
      asked = { phase: phase.state, reason: heatReason(phase.state, phase.attributes.rooms || []) };
      const schedule = state("_hot_water_schedule", "switch");
      if (schedule) {
        const active = state("_hot_water_active", "binary_sensor") || state("_hot_water", "binary_sensor");
        const times = state("_hot_water_times")?.attributes || {};
        const next = nextEdge(times[DAYS[now.getDay()]], clock) || nextEdge(times[DAYS[(now.getDay() + 1) % 7]], "");
        water = { on: active?.state === "on", schedule: schedule.state === "on", next };
      }
    }
    return {
      card: named,
      temperature_display: this._draft.temperature_display,
      show_time_to_temperature: this._draft.show_time_to_temperature,
      photo: this._preview.thermostat_photo || card.area_photo || null,
      eco: climate?.attributes.preset_mode === "eco",
      eta,
      next,
      boost: /^\d+$/.test(boost || "") ? Number(boost) : null,
      asked,
      water,
    };
  }

  _card(id) {
    let card = this._preview.cards[id];
    if (!card) return null;
    if (card.kind === "alarm") {
      // As the integration gives it (cards.alarm): modes left off, named.
      const settings = this._draft.alarms[id] || {};
      const modes = card.modes
        .filter((m) => !(settings.hidden || []).includes(m.mode))
        .map((m) => ({ ...m, name: settings.names?.[m.mode]?.trim() || "" }));
      card = { ...card, modes, code_length: settings.code_length || null };
    }
    // As the integration names it for the Nest (cards.named).
    const name = this._draft.names[id]?.trim();
    if (!name) return card;
    const named = { ...card, name };
    if (card.kind === "lights" && card.lights?.length === 1) named.lights = [{ ...card.lights[0], name }];
    if (card.kind === "face" && READING_DOMAINS.has(domainOf(id)) && card.glance?.big)
      named.glance = { ...card.glance, big: { ...card.glance.big, label: name } };
    return named;
  }

  _visualView() {
    return this._current?.visual_packs || {};
  }

  _packDefinition() {
    const view = this._visualView();
    const active = view.active;
    if (!active?.sha256) return null;
    const descriptor = (view.available || []).find((item) => item.sha256 === active.sha256);
    if (!descriptor) return null;
    const cached = this._visualDefinitions.get(active.sha256);
    if (cached?.definition) return cached.definition;
    if (!cached) this._loadVisualDefinition(descriptor);
    return null;
  }

  async _loadVisualDefinition(descriptor) {
    const record = { loading: true };
    this._visualDefinitions.set(descriptor.sha256, record);
    try {
      if (!/^[a-f0-9]{64}$/.test(descriptor.sha256) || descriptor.bytes > PACK_MAX_BYTES || !descriptor.url.startsWith("/plumage_static/visual-packs/"))
        throw new Error("Invalid visual package descriptor");
      const response = await fetch(descriptor.url, { credentials: "same-origin" });
      if (!response.ok || Number(response.headers.get("content-length")) > PACK_MAX_BYTES) throw new Error("Visual definition unavailable");
      const bytes = await response.arrayBuffer();
      if (bytes.byteLength > PACK_MAX_BYTES || bytes.byteLength !== descriptor.bytes) throw new Error("Visual definition size changed; reload Plumage");
      const hash = await packSha256(bytes);
      if (hash !== descriptor.sha256) throw new Error("Visual definition changed; reload Plumage to refresh its catalogue");
      const definition = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
      if (definition.api !== 1 || definition.id !== descriptor.id || !definition.scenes) throw new Error("Unsupported visual definition");
      Object.defineProperty(definition, "_hash", { value: hash });
      const fonts = Object.entries(definition.fonts || {});
      for (const [key, data] of fonts) {
        if (!/^[A-Za-z0-9+/]*={0,2}$/.test(data) || data.length > 700000) throw new Error("Invalid visual font");
        const font = new FontFace(packFont(definition, key), `url(data:font/ttf;base64,${data})`, { weight: key === "medium" ? "500" : ["digits", "clock"].includes(key) ? "300" : "400" });
        await font.load();
        document.fonts.add(font);
      }
      record.definition = definition;
    } catch (error) {
      record.error = error?.message || String(error);
    } finally {
      record.loading = false;
      if (this.isConnected) this._render();
    }
  }

  _makeFace() {
    const f = new Face(this._previewLook());
    const pack = this._packDefinition();
    if (!pack) return f;
    f.plumage = pack.native_style !== "stock";
    f.aurora = pack.native_style === "dark";
    f.preset = null;
    const tokens = { INK: "text", MUTED: "muted", SURFACE: "surface", CARD: "surface_card", MIST: "surface_mist", BORDER: "border", LIGHT: "accent", MEDIA: "media", CLIMATE: "climate", COOL: "cool", SECURITY: "security", COVER: "cover", FAN: "fan", SCENE: "scene", DANGER: "error" };
    f.palette = { ...f.palette };
    for (const [key, token] of Object.entries(tokens)) {
      const value = pack.palette?.[token];
      if (/^#[0-9a-f]{6}$/i.test(value || "")) f.palette[key] = [1, 3, 5].map((at) => parseInt(value.slice(at, at + 2), 16));
    }
    f.face = () => {
      f.svg.push(`<rect width="480" height="480" fill="${packColour("$background", pack)}"/>`);
      const background = pack.images?.["native-background"];
      if (background)
        f.svg.push(`<image href="data:image/png;base64,${esc(background)}" width="480" height="480" preserveAspectRatio="none"/>`);
    };
    const nativeIcon = f.icon.bind(f);
    f.icon = (name, x, y, size, colour = N.WHITE, hint = "") => {
      const glyph = pack.glyphs?.[name];
      if (!glyph) return nativeIcon(name, x, y, size, colour, hint);
      const box = glyph.box_size || 24;
      f.svg.push(`<path d="${esc(glyph.path)}" transform="translate(${x - size / 2} ${y - size / 2}) scale(${size / box}) translate(0 ${box === 960 ? box : 0})" fill="${css(f.plumage ? porcelainInk(colour, f.palette) : colour)}"/>`);
    };
    return f;
  }

  _visualContext(card = {}, extra = {}) {
    const number = (value) => Number.isFinite(value) ? Number(value.toFixed(1)).toString() : "";
    const bindings = { id: card.id || "", name: card.name || "", icon: card.icon || "", state: card.state || "", value: "", ...extra.bindings };
    let art = card.artwork ? `/plumage_static/artwork/${encodeURIComponent(card.artwork)}.png` : null;
    const photo = extra.photo?.image || card.area_photo?.image || null;
    let scene = `${card.kind || "action"}.card`;
    if (card.kind === "climate") Object.assign(bindings, { current: number(card.current), target: number(card.target), value: number(card.target), mode: card.mode || "", action: card.action || "", state: card.action || "", unit: card.unit || "", fan: String(card.fan_running === true), fan_state: card.fan_running === true ? "Running" : card.fan_running === false ? "Stopped" : "" });
    else if (card.kind === "lights") {
      const on = (card.lights || []).filter((light) => light.on).length;
      Object.assign(bindings, { value: String(on), state: on ? "On" : "Off", on: String(on > 0) });
    } else if (card.kind === "media") {
      Object.assign(bindings, { value: card.volume == null ? "" : String(card.volume), unit: "%", title: card.title || "", artist: card.artist || "" });
      art = extra.art || art;
    } else if (card.kind === "fan") Object.assign(bindings, { value: card.percentage == null ? "" : String(card.percentage), unit: "%", state: card.on ? "On" : "Off", on: String(!!card.on) });
    else if (card.kind === "cover") Object.assign(bindings, { value: card.position == null ? "" : String(card.position), unit: "%" });
    else if (card.kind === "options") Object.assign(bindings, { value: card.current || "" });
    else if (card.kind === "action") Object.assign(bindings, { state: "Press to run", done: "false", opened: "false" });
    else if (card.kind === "camera") art = extra.art || art;
    return { scene, bindings, art, photo };
  }

  _glanceVisualContext(g, lines = []) {
    const at = Date.now() / 1000;
    const minutes = Math.floor(((((at + (g.offset || 0)) % 86400) + 86400) % 86400) / 60);
    const nest = this._glanceNest();
    const bindings = { name: "Glance", time: glanceTime(minutes, g.clock?.hours === 12, g.clock?.ampm !== false), current: nest?.current ?? "", target: nest?.target ?? "", state: nest?.action || "", unit: nest?.fahrenheit ? "°F" : "°C", weather: g.weather?.condition || "", weather_temperature: g.weather?.temperature ?? "", weather_unit: g.weather?.unit || "" };
    if (g.big) Object.assign(bindings, { value: g.big.value || "", label: g.big.label || "", unit: g.big.unit || "" });
    if (g.battery) Object.assign(bindings, { value: g.battery.level == null ? "" : String(Math.round(g.battery.level)), label: g.battery.label || "", unit: "%" });
    lines.filter((line) => line.text).slice(0, 4).forEach((line, index) => { bindings[`line${index}`] = line.text; });
    return { scene: "glance", bindings, dim: g.dim ? g.dim_level ?? .62 : null, art: g.artwork ? `/plumage_static/artwork/${encodeURIComponent(g.artwork)}.png` : null, photo: g.area_photo?.image || null };
  }

  _screen(sel) {
    if (this._draft.order[sel] == null) {
      const face = this._makeFace();
      FACES.missing(face, "Home Assistant controls", "Add a card in Plumage");
      return face.html();
    }
    const native = () => this._nativeScreen(sel);
    const pack = this._packDefinition();
    if (!pack) {
      if (this._visualView().active || this._visualView().supported && this._visualView().historical) {
        const f = this._makeFace();
        FACES.missing(f, "Package preview", this._visualView().historical ? "Waiting for this Nest to confirm" : "Waiting for its exact definition");
        return f.html();
      }
      return native();
    }
    const id = this._draft.order[sel];
    let context;
    if (id === THERMO) {
      const nest = this._nest();
      if (!nest || !this._thermoShown() || nest.asked) return native();
      context = this._visualContext({ ...nest.card, kind: "climate" }, { photo: nest.photo });
    } else if (isFocus(id)) {
      const state = this._current.focus_state || {};
      const seconds = state.state === "ready" || !state.state ? (state.focus_minutes || this._draft.focus.focus || 25) * 60 : state.left || 0;
      context = { scene: "focus", bindings: { id, name: this._name(id), state: state.state || "ready", value: `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`, opened: "false", far: "false" } };
    } else {
      const card = this._card(id);
      if (!card || this._hass.states[id]?.state === "unavailable") return native();
      if (card.glance) context = this._glanceVisualContext(card.glance, card.said || card.glance.lines || []);
      else context = this._visualContext(card, { art: this._hass.states[id]?.attributes.entity_picture });
    }
    return visualPackFace(pack, context.scene, context, () => this._nativeScreen(sel, true)) || native();
  }

  _glanceScreen() {
    const native = () => this._nativeGlanceScreen();
    const pack = this._packDefinition();
    const p = this._glanceShown();
    if (!pack || !p) {
      if (!pack && (this._visualView().active || this._visualView().historical)) {
        const f = this._makeFace();
        FACES.missing(f, "Appearance preview", "Waiting for this Nest's appearance");
        return f.html();
      }
      return native();
    }
    const context = this._glanceVisualContext(p.glance, p.lines || []);
    return visualPackFace(pack, "glance", context, () => this._nativeGlanceScreen(true)) || native();
  }

  async _setVisualPack(id) {
    const t = this._current;
    if (!t || !this._visualView().supported) return;
    try {
      const result = await this._hass.callWS({ type: "plumage/visual_pack", entry_id: t.entry_id, pack: id || null });
      t.visual_packs = result;
      this._render();
    } catch (error) {
      this._error = error?.message || String(error);
      this._render();
    }
  }

  _visualPackControls() {
    const view = this._visualView();
    if (!view.supported) return "";
    const active = view.active;
    const desired = (view.available || []).find((item) => item.id === view.desired);
    const pending = view.desired ? active?.sha256 !== desired?.sha256 : view.managed && !!active;
    const selection = view.managed ? view.desired : active?.id;
    const descriptor = (view.available || []).find((item) => item.sha256 === active?.sha256);
    const definition = active?.sha256 && this._visualDefinitions.get(active.sha256);
    const installed = (view.installed || []).map((item) => item.name || item.id).join(", ") || "None reported";
    const options = (view.available || []).map((item) => `<option value="${esc(item.id)}" ${selection === item.id ? "selected" : ""}>${esc(item.name)}</option>`).join("");
    let note = active ? `<strong>${esc(active.name || active.id)} is active on this Nest.</strong>` : view.historical || ["unreported", "checking"].includes(view.state) ? "Waiting for this Nest to report its appearance." : "Standard appearance is active on this Nest.";
    if (view.historical && view.last_active) note += `<br>Last reported: ${esc(view.last_active.name || view.last_active.id)}.`;
    if (view.state === "error") note += `<br>${esc(view.error || "The appearance could not be applied. The previous appearance is still available.")}`;
    else if (pending || ["receiving", "installing", "transferring"].includes(view.state)) note += `<br>Applying ${esc(desired?.name || view.desired || "Standard appearance")}… waiting for the Nest to confirm.`;
    if (active && !descriptor) note += "<br>This appearance is not in the current catalogue, so its preview is unavailable.";
    else if (definition?.error) note += `<br>Preview unavailable: ${esc(definition.error)}.`;
    else if (active && !definition?.definition) note += "<br>Loading its preview…";
    return `<div class="theme-controls visual-pack-controls"><div class="muted small">Screen appearance</div><div class="field"><select class="pick" data-input="visualpack" aria-label="Screen appearance"><option value="" ${selection ? "" : "selected"}>Standard appearance</option>${selection && !(view.available || []).some((item) => item.id === selection) ? `<option selected disabled>${esc(selection)} · unavailable</option>` : ""}${options}</select></div><p class="preview-theme-note" role="status" aria-live="polite">${note}</p>${view.error ? '<button class="btn ghost" data-act="packretry">Try again</button>' : ""}${definition?.error ? '<button class="btn ghost" data-act="previewpackretry">Retry preview</button>' : ""}<details class="appearance-diagnostics"><summary>Appearance details</summary><div class="pack-inventory muted">Renderer API: ${view.renderer_api ?? "unreported"}<br>Active version: ${esc(active?.version || "Not reported")}<br>Installed: ${esc(installed)}${view.catalog_errors?.length ? `<br>${view.catalog_errors.map(esc).join("<br>")}` : ""}</div></details></div>`;
  }

  _nativeScreen(sel, undim = false) {
    const f = this._makeFace();
    const id = this._draft.order[sel];
    if (id === THERMO) {
      const nest = this._nest();
      if (!this._thermoShown())
        FACES.missing(
          f,
          this._thermostatName(),
          this._acting() ? "Hidden: not on the Nest" : "Thermostat controls disabled",
        );
      else if (nest) FACES.nest(f, nest);
      else FACES.missing(f, this._thermostatName(), "Not reporting");
      return f.html();
    }
    const card = this._card(id);
    const state = this._hass.states[id];
    if (isFocus(id)) {
      FACES.focus(f, this._draft.focus, this._current.focus_state, this._name(id));
      return f.html();
    }
    if (isFace(id)) {
      // Drawn as the glance is, from what Home Assistant would send now.
      if (card?.glance)
        glanceFace(
          f,
          undim ? { ...card.glance, dim: false } : card.glance,
          (card.said || []).filter((l) => l.text),
          this._glanceNest(),
          Date.now() / 1000,
        );
      else FACES.missing(f, this._name(id), this._current.loaded ? "Drawing…" : this._current.reloading ? "Reconnecting…" : "Waiting for Plumage");
      return f.html();
    }
    if (!card) FACES.missing(f, this._name(id), "Not in Home Assistant, so not on the Nest");
    else if (state?.state === "unavailable") FACES.missing(f, this._name(id), "Unavailable");
    else if (card.kind === "face" && card.glance) {
      f.cardArtwork = card.artwork || null;
      glanceFace(f, undim ? { ...card.glance, dim: false } : card.glance, card.glance.lines || [], this._glanceNest(), Date.now() / 1000);
    }
    else {
      const playing = ["playing", "paused"].includes(state?.state);
      const art =
        card.kind === "camera"
          ? state?.attributes.entity_picture
          : card.kind === "media" && playing
            ? state?.attributes.entity_picture
            : null;
      (FACES[card.kind] || FACES.action)(f, card, { art, now: Date.now() / 1000 });
    }
    return f.html();
  }

  // Rendering

  _activeElements() {
    const elements = [];
    let active = this.shadowRoot.activeElement;
    while (active) {
      elements.push(active);
      active = active.shadowRoot?.activeElement;
    }
    return elements;
  }

  _selectionControl(element) {
    return element?.matches?.("select,input[list],[role=combobox],[role=listbox]") ||
      /^(HA-.*(?:PICKER|SELECT|COMBO-BOX)|MWC-SELECT|VAADIN-COMBO-BOX)$/.test(element?.tagName || "");
  }

  _rememberControl(event) {
    const path = event.composedPath?.() || [event.target];
    const control = path.find((element) => this._selectionControl(element));
    const picker = path.find((element) => element.dataset?.pick);
    if (picker && ["pointerdown", "keydown"].includes(event.type))
      this._pickerGesture = { picker, at: Date.now() };
    if (control) {
      this._interactionControl = control;
      if (control.tagName !== "SELECT" || event.type === "pointerdown" ||
          (event.type === "keydown" && ["ArrowDown", "ArrowUp", " ", "Enter", "F4"].includes(event.key))) {
        this._controlUntil = Date.now() + 30000;
        if (control.tagName === "SELECT") this._nativeSelectActive = control;
      }
    }
  }

  _controlOpen(control) {
    if (!control?.isConnected) return false;
    if (this._openPickers.has(control)) return true;
    // :open follows the actual native popup, even while the pointer is in it.
    try { if (control.matches(":open")) return true; } catch (_) { /* older browsers */ }
    const opened = (element) => element?.getAttribute?.("aria-expanded") === "true" ||
      ["expanded", "opened", "open"].some((name) => element?.hasAttribute?.(name));
    if (opened(control)) return true;
    const visit = (root) => {
      if (!root) return false;
      for (const element of root.querySelectorAll("*")) {
        if (opened(element) || (element.shadowRoot && visit(element.shadowRoot))) return true;
      }
      return false;
    };
    return visit(control.shadowRoot);
  }

  // The selection popup is kept intact; closed focused controls can refresh.
  _picking() {
    const active = this._activeElements();
    const controls = active.filter((element) => this._selectionControl(element));
    for (const picker of this._openPickers) {
      if (picker.isConnected) controls.push(picker);
      else this._openPickers.delete(picker);
    }
    if (this._interactionControl?.isConnected && !controls.includes(this._interactionControl))
      controls.push(this._interactionControl);
    for (const control of controls) {
      if (this._controlOpen(control)) return true;
      if (control.tagName === "SELECT") {
        try {
          // Supported browsers need no focus timeout after the menu closes.
          control.matches(":open");
          continue;
        } catch (_) { /* focus/choice events cover older native select menus */ }
        if (this._nativeSelectActive === control && active.includes(control) && Date.now() < this._controlUntil) return true;
        continue;
      }
      if (active.includes(control) && Date.now() < this._controlUntil) return true;
    }
    return false;
  }

  _userEvent(event, callback) {
    this._rememberControl(event);
    if (event.type === "click" || (["change", "value-changed"].includes(event.type) && event.target === this._pointerOrigin))
      this._pointerUntil = 0;
    if (["change", "value-changed"].includes(event.type)) { this._controlUntil = 0; this._nativeSelectActive = null; }
    if (event.type === "keydown" && ["Escape", "Enter", "Tab"].includes(event.key)) { this._controlUntil = 0; this._nativeSelectActive = null; }
    this._userEventDepth += 1;
    try { return callback(); }
    finally {
      this._userEventDepth -= 1;
      this._queueRender(0);
    }
  }

  _queueRender(delay = 200) {
    if (!this._renderPending || this._renderTimer != null || !this.isConnected) return;
    this._renderTimer = setTimeout(() => {
      this._renderTimer = null;
      if (this._renderPending && this.isConnected) this._render();
    }, delay);
  }

  // Lets go of a picker after its choice, so the page can be drawn again.
  _letGo() {
    this._controlUntil = 0;
    this._interactionControl = null;
    this._pickerGesture = null;
    const active = this._activeElements();
    active.at(-1)?.blur?.();
    this._queueRender(0);
  }

  _render() {
    if (!this._hass || this._drag != null) return;
    this._refreshCandidateArtwork();
    const popup = this._picking();
    const gesture = Date.now() < this._pointerUntil;
    const dialog = this._adding || this._roleAsk || this._removal;
    // Polls keep models fresh without replacing a menu, dialog or pressed row.
    // User actions may update the dialog itself after their choice completes.
    if (popup || gesture || (dialog && !this._userEventDepth)) {
      this._renderPending = true;
      this._saveBarOnly();
      this._refreshFirmwareProgress();
      if (!dialog || popup || gesture) this._queueRender();
      return;
    }
    this._renderPending = false;
    const t = this._current;
    let body;
    if (!this._thermostats) body = `<div class="empty">Loading…</div>`;
    else if (!t)
      body = `<div class="empty"><h2>No Plumage entries yet</h2><p>Add the Plumage integration to get started.</p>
      <button class="btn solid" data-act="usb-install">Set up a Nest over USB</button>
      <a class="btn ghost" href="/config/integrations/integration/plumage" data-act="nav" data-href="/config/integrations/integration/plumage">Plumage integration</a></div>`;
    else if (this._isBeaconManager(t)) body = this._banner() + this._beaconManagerTab();
    else if (t.receiver_only) body = this._banner() + this._receiverTab();
    else body = this._tabs() + this._banner() + this._tabBody();
    const markup = `<style>${STYLE}</style>${this._toolbar()}<div class="savebar-slot">${this._saveBar()}</div><div class="content">${body}</div>${this._adding ? this._addDialog() : ""}${this._roleAsk ? this._roleDialog() : ""}${this._removal ? this._removalDialog() : ""}`;
    if (markup === this._renderedMarkup) {
      this._refreshFirmwareProgress();
      return;
    }
    const scroll = this.shadowRoot.querySelector(".content")?.scrollTop || 0;
    const dialogKey = JSON.stringify([this._query, this._cardFilter, this._domains]);
    const resultsScroll = dialogKey === this._renderedDialogKey ? this.shadowRoot.querySelector(".results")?.scrollTop : 0;
    const disclosures = [...this.shadowRoot.querySelectorAll("details:not([data-privacy-disclosure])")].map((element) => ({
      label: element.querySelector("summary")?.textContent,
      open: element.open,
    }));
    const focus = this._focusKey();
    this.shadowRoot.innerHTML = markup;
    this._renderedMarkup = markup;
    this._renderedDialogKey = dialogKey;
    const content = this.shadowRoot.querySelector(".content");
    if (content) content.scrollTop = scroll;
    const results = this.shadowRoot.querySelector(".results");
    if (results && resultsScroll != null) results.scrollTop = resultsScroll;
    for (const element of this.shadowRoot.querySelectorAll("details:not([data-privacy-disclosure])")) {
      const previous = disclosures.find((item) => item.label === element.querySelector("summary")?.textContent);
      if (previous) element.open = previous.open;
    }
    this._wirePickers();
    for (const image of this.shadowRoot.querySelectorAll("img[data-art-fallback]")) {
      const fallback = () => {
        const url = image.dataset.artFallback;
        if (!url) return;
        delete image.dataset.artFallback;
        image.src = url;
      };
      image.addEventListener("error", fallback, { once: true });
      if (image.complete && image.naturalWidth === 0) fallback();
    }
    this._restoreFocus(focus);
    this._refreshFirmwareProgress();
  }

  // A picker's value and domains can't be attributes: set once drawn.
  _wirePickers() {
    this._wiringPickers = true;
    try {
    for (const picker of this.shadowRoot.querySelectorAll("ha-entity-picker[data-pick]")) {
      picker.hass = this._hass;
      picker.includeDomains = picker.dataset.domain.split(",");
      if (picker.dataset.class) {
        picker.entityFilter = (state) => this._matchesDeviceClass(state, picker.dataset.class);
      }
      if (picker.value !== (picker.dataset.value || "")) picker.value = picker.dataset.value || "";
      picker.label = picker.dataset.label;
      picker.disabled = picker.hasAttribute("data-disabled");
    }
    for (const picker of this.shadowRoot.querySelectorAll("ha-icon-picker[data-pick]")) {
      picker.hass = this._hass;
      if (picker.value !== (picker.dataset.value || "")) picker.value = picker.dataset.value || "";
      picker.label = picker.dataset.label;
      // Its value-changed doesn't bubble (unlike the entity picker's), so
      // the panel's own listener never hears it: heard on the picker itself.
      if (!picker._plumageHeard) {
        picker._plumageHeard = true;
        picker.addEventListener("value-changed", (e) => this._userEvent(e, () => this._picked(e)));
      }
    }
    } finally { this._wiringPickers = false; }
  }

  _matchesDeviceClass(state, deviceClass) {
    if (!deviceClass) return true;
    if (state?.attributes.device_class === deviceClass) return true;
    return deviceClass === "temperature" && ["°C", "°F", "C", "F", "K"].includes(state?.attributes.unit_of_measurement);
  }

  // An entity choice: Home Assistant's picker when it's loaded, else a list.
  _entityField(key, domain, label, value, disabled = false, deviceClass = "") {
    if (this._pickers) {
      return `<ha-entity-picker data-pick="${key}" data-domain="${domain}" data-class="${esc(deviceClass)}" data-label="${esc(label)}" data-value="${esc(value || "")}" ${disabled ? "data-disabled" : ""}></ha-entity-picker>`;
    }
    const domains = domain.split(",");
    const ids = Object.keys(this._hass.states)
      .filter(
        (id) =>
          domains.includes(domainOf(id)) &&
          this._matchesDeviceClass(this._hass.states[id], deviceClass),
      )
      .sort();
    return `<div class="field"><label for="pick-${key}">${esc(label)}</label><select id="pick-${key}" class="pick wide" data-input="pick" data-key="${key}" ${disabled ? "disabled" : ""}>
      <option value="">None</option>${ids.map((id) => `<option value="${esc(id)}" ${value === id ? "selected" : ""}>${esc(this._hass.states[id].attributes.friendly_name || id)}</option>`).join("")}</select></div>`;
  }

  _focusKey() {
    const el = this.shadowRoot.activeElement;
    if (!el) return null;
    return { id: el.id, tag: el.tagName, data: { ...el.dataset }, start: el.selectionStart, end: el.selectionEnd };
  }

  _restoreFocus(f) {
    if (!f) return;
    let el = f.id ? this.shadowRoot.getElementById(f.id) : null;
    if (!el && f.tag && Object.keys(f.data || {}).length)
      el = [...this.shadowRoot.querySelectorAll(f.tag)].find((candidate) =>
        Object.entries(f.data).every(([key, value]) => candidate.dataset[key] === value));
    if (!el) return;
    el.focus({ preventScroll: true });
    if (f.start != null && el.setSelectionRange) {
      try {
        el.setSelectionRange(f.start, f.end);
      } catch (_) {
        /* not a text field */
      }
    }
  }

  /** Whether the Nest is online: any entity of its own device available,
   * as they all share its availability (nestlocal/<serial>/availability), so
   * one that isn't a thermostat (no climate entity) still shows online. A
   * drop of under a minute is a reconnect after the Nest slept, not offline. */
  _online(t) {
    if (this._isBeaconManager(t)) return t.loaded === true && this._hass?.connection?.connected !== false;
    if (t.receiver_only) return t.loaded && t.beacons?.broker_connected === true && t.beacons?.online === true && !t.beacons?.state_stale && t.beacons?.state_retained === false;
    const up = (t.own || []).some((id) => {
      const state = this._hass.states[id];
      return state && state.state !== "unavailable";
    });
    this._down = this._down || {};
    if (up) {
      delete this._down[t.serial];
      return true;
    }
    this._down[t.serial] ??= Date.now();
    const since = this._down[t.serial];
    if (Date.now() - since < 60_000) {
      // Shown again once the minute is up, if still down.
      clearTimeout(this._downTimer);
      this._downTimer = setTimeout(() => this._render?.(), 60_000 - (Date.now() - since) + 100);
      return true;
    }
    return false;
  }

  _toolbar() {
    const t = this._current;
    const menu = this._narrow
      ? `<button class="icon" data-act="menu" aria-label="Sidebar"><ha-icon icon="mdi:menu"></ha-icon></button>`
      : "";
    let picker = "";
    if (this._thermostats?.length > 1) {
      const groups = [
        ["Beacon management", (entry) => this._isBeaconManager(entry)],
        ["Nest thermostats", (entry) => !this._isBeaconManager(entry) && !entry.receiver_only],
        ["Bluetooth receivers", (entry) => !this._isBeaconManager(entry) && entry.receiver_only],
      ];
      picker = `<label class="hidden" for="which">Plumage view</label><select id="which" class="pick" data-input="which">${groups.map(([label, matches]) => {
        const entries = this._thermostats.map((entry, index) => ({ entry, index })).filter(({ entry }) => matches(entry));
        return entries.length ? `<optgroup label="${label}">${entries.map(({ entry, index }) => `<option value="${index}" ${index === this._index ? "selected" : ""}>${esc(entry.name || entry.title)}</option>`).join("")}</optgroup>` : "";
      }).join("")}</select>`;
    } else if (t) picker = `<span class="muted">${esc(t.name || t.title)}</span>`;
    let status = "";
    if (t) {
      const online = this._online(t);
      const build = t.version;
      status = `<span class="pill ${online ? "ok" : "bad"}"><span class="dotlet"></span>${this._isBeaconManager(t) ? online ? "Ready" : "Unavailable" : online ? "Online" : "Offline"}${build ? ` · Plumage ${esc(build)}` : ""}</span>`;
    }
    const wake = t?.entities?.wake_screen ? `<button class="btn ghost" data-act="wakenow">Wake screen</button>` : "";
    const help = `<a class="icon" href="${DOCS}${this._isBeaconManager(t) ? "bluetooth-beacons" : DOC_PAGES[this._tab] || "installation"}" target="_blank" rel="noopener" title="Documentation" aria-label="Documentation for this view"><ha-icon icon="mdi:help-circle-outline"></ha-icon></a>`;
    const setup = `<button class="btn ghost" data-act="usb-install" title="Set up a Nest connected to this computer"><ha-icon icon="mdi:usb"></ha-icon>Set up a Nest</button>`;
    return `<header class="toolbar">${menu}<img src="/plumage_static/plumage-logo.png?v=${esc(t?.version || "")}" width="36" height="36" alt="" style="object-fit:contain"><h1>Plumage</h1>${picker}<span class="grow"></span>${status}${setup}${wake}${help}</header>`;
  }

  async _openUsbInstaller() {
    if (this._usbOpening || !this._hass) return;
    this._usbOpening = true;
    try {
      const moduleUrl = new URL("./plumage-usb-install.js", import.meta.url);
      moduleUrl.search = new URL(import.meta.url).search;
      const {openUsbInstaller} = await import(moduleUrl.href);
      this._usbInstaller = openUsbInstaller(this._hass);
      this._usbInstaller.addEventListener("plumage-usb-enrolled", () => this._refreshUsbEntries(), {once: true});
    } catch (error) {
      this._error = error.message || "USB setup could not be opened.";
      this._render();
    } finally { this._usbOpening = false; }
  }

  async _refreshUsbEntries() {
    const currentId = this._current?.entry_id;
    if (!currentId) { await this._load(); return; }
    try {
      const result = await this._hass.callWS({type: "plumage/thermostats"});
      this._thermostats = this._panelEntries(result);
      this._domains = result.domains;
      const index = this._thermostats.findIndex(entry => entry.entry_id === currentId);
      if (index >= 0) this._index = index;
      // Adding another Nest must not replace this editor's unsaved draft.
      this._render();
    } catch (error) {
      this._error = error.message || "The new Nest list could not be refreshed.";
      this._render();
    }
  }

  _tabs() {
    const tabs = [
      ["cards", "Cards"],
      ["display", "Display"],
      ["notify", "Notifications"],
      ["privacy", "Privacy"],
      ["device", "Device"],
    ];
    const t = this._current;
    const removable = t?.entry_id && t.serial && !t.receiver_only && !this._isBeaconManager(t);
    return `<div class="tabs-row"><nav class="tabs" role="tablist">${tabs
      .map(
        ([k, label]) =>
          `<button role="tab" class="tab ${k === this._tab ? "on" : ""}" aria-selected="${k === this._tab}" data-act="tab" data-tab="${k}">${esc(label)}</button>`,
      )
      .join("")}</nav>${removable ? `<button type="button" class="tab danger remove-thermostat" data-act="remove-thermostat" aria-haspopup="dialog" ${this._hass.user?.is_admin === false || this._removal?.busy ? "disabled" : ""} ${this._hass.user?.is_admin === false ? 'title="An administrator can remove this thermostat"' : ""}>Remove thermostat</button>` : ""}</div>`;
  }

  _banner() {
    const t = this._current;
    const out = [];
    if (this._error) out.push(`<div class="banner bad">${esc(this._error)}</div>`);
    if (this._notice) out.push(`<div class="banner ok">${esc(this._notice)}</div>`);
    if (this._isBeaconManager(t)) {
      if (t.loaded === false) out.push('<div class="banner warn">Bluetooth beacon management is unavailable. <a href="/config/integrations/integration/plumage" data-act="nav" data-href="/config/integrations/integration/plumage">Integration details</a></div>');
      return out.join("");
    }
    if (t.reloading)
      out.push(`<div class="banner note">Settings are saved. Plumage is reconnecting; this page updates automatically.</div>`);
    else if (t.loaded === false)
      out.push(`<div class="banner ${t.entry_disabled || t.setup_error ? "bad" : "warn"}">${t.entry_disabled ? "Plumage is disabled for this Nest. Enable its integration entry to deliver settings." : t.setup_error ? "Plumage could not start for this Nest. Open Integration details to review its setup status." : "Waiting for Plumage to connect to this Nest. Saved settings are kept."} <a href="/config/integrations/integration/plumage" data-act="nav" data-href="/config/integrations/integration/plumage">Integration details</a></div>`);
    else if (t.protocol != null && t.protocol < t.needs)
      out.push(
        `<div class="banner warn">The Nest runs an older firmware build than this integration needs: some cards may not work until it updates (Device tab).</div>`,
      );
    return out.join("");
  }

  _tabBody() {
    if (["display", "wake", "glance"].includes(this._tab)) return this._displayTab();
    if (this._tab === "notify") return this._notifyTab();
    if (this._tab === "privacy") return this._privacyTab();
    if (["device", "thermostat"].includes(this._tab)) return this._thermostatTab();
    return this._cardsTab();
  }

  _cardsTab() {
    this._normalizeCardSelection();
    const order = this._draft.order;
    const indices = this._cardIndices();
    const rows = indices.map((i) => this._row(i, order[i])).join("");
    return `<div class="deck cards-workspace">
      <section class="card list" aria-label="Screens order">
        <div class="head"><h2>Screens order</h2><span class="muted small">${indices.length} cards · drag to reorder</span></div>
        <div class="rows">${rows}</div>
        <button class="add" data-act="add"><ha-icon icon="mdi:plus"></ha-icon>Add a card</button>
        <p class="muted small foot"><ha-icon icon="mdi:cog"></ha-icon>Settings always comes last on the Nest.</p>
        <div class="group light-controls"><h2>Light controls</h2>
          <div class="kv flat"><span>Dim down to turn off<span class="sub">With a light open, dim to 1%, then keep turning left to switch it off.</span></span>${this._switch("dimoff", this._draft.dim_off, "Dim down to turn off")}</div>
          <p class="muted small">Applies to dimmable light cards on this Nest. Save to apply.</p>
        </div>
      </section>
      ${this._detail()}
      ${this._previewSection()}
    </div>`;
  }

  _row(i, id) {
    const t = this._current;
    const mine = id === THERMO;
    const face = isFace(id) || isFocus(id);
    const state = this._hass.states[mine ? t.climate : id];
    const active = state && ACTIVE.includes(state.state);
    const missing = !mine && !face && !state;
    const unavailable = state?.state === "unavailable";
    const badge = missing
      ? `<span class="chip bad">Not found</span>`
      : unavailable
        ? `<span class="chip">Unavailable</span>`
        : mine && !this._acting()
          ? `<span class="chip warm">Controls disabled</span>`
          : mine && !this._draft.show_thermostat
            ? `<span class="chip">Hidden</span>`
            : mine
              ? `<span class="chip">This Nest</span>`
              : this._draft.wake_device === id
                ? `<span class="chip warm">Wakes here</span>`
                : "";
    return `<div class="row ${i === this._sel ? "sel" : ""} ${mine && !this._thermoShown() ? "off" : ""}" data-row="${i}" draggable="true">
      <span class="grip" aria-hidden="true"><ha-icon icon="mdi:drag-vertical"></ha-icon></span>
      <button class="pickrow" data-act="select" data-i="${i}" aria-label="${esc(this._name(id))}" aria-current="${i === this._sel}">
        ${this._thumbnail(id, { active })}
        <span class="text"><span class="name">${esc(this._name(id))}</span><span class="sub">${esc(mine ? "Thermostat" : isFocus(id) ? "Pomodoro and busy · runs on the Nest" : face ? this._faceSaid(id) : id)}</span></span>
        ${badge}
      </button>
    </div>`;
  }

  _themeControls() {
    if (this._visualView().supported) return "";
    this._reconcileTheme();
    const device = this._deviceTheme();
    if (!device.supported) return "";
    const request = this._themeRequests.get(this._current?.serial);
    const waiting = request?.state === "waiting";
    const selected = device.supported ? device.look : this._look;
    const choices = Object.keys(DEVICE_THEMES).filter((key) => device.supported && device.options.some((option) => themeLook(option) === key));
    const look = (key, label) => {
      const offered = !device.supported || device.options.some((option) => themeLook(option) === key);
      const disabled = device.supported && (!device.available || waiting || !offered);
      const pending = waiting && request.look === key;
      return `<button class="seg ${selected === key ? "on" : ""} ${pending ? "theme-pending" : ""}" data-act="look" data-look="${key}" aria-pressed="${selected === key}" ${disabled ? "disabled" : ""} ${pending ? 'aria-busy="true"' : ""}>${key === "aurora" ? '<span class="aurora-swatch" aria-hidden="true"></span>' : ""}${label}${pending ? '<ha-icon class="theme-spinner" icon="mdi:loading"></ha-icon>' : ""}</button>`;
    };
    let note;
    if (waiting) note = `Applying ${esc(request.option)}… waiting for this Nest to confirm.`;
    else if (request?.state === "unconfirmed")
      note = `This Nest hasn’t confirmed ${esc(request.option)} yet. Choose it again to retry.`;
    else if (request?.state === "failed") note = "The appearance change could not be sent. Try again.";
    else if (!device.available)
      note =
        device.raw === "unavailable"
          ? "This Nest is offline. Appearance controls reconnect with it."
          : "Waiting for this Nest to report its appearance.";
    else if (device.look)
      note = `<strong>${DEVICE_THEMES[device.look]} is active on this Nest.</strong><br>Changes apply over Wi-Fi and survive restarts.`;
    else note = "Waiting for this Nest to confirm its appearance.";
    return `<div class="theme-controls ${device.supported ? "" : "is-preview"}">
      <div class="muted small">Screen appearance</div>
      ${choices.length ? `<div class="segs" role="group" aria-label="Screen appearance">${choices.map((key) => look(key, DEVICE_THEMES[key])).join("")}</div>` : ""}
      <p class="preview-theme-note" role="status" aria-live="polite">${note}</p>
    </div>`;
  }

  _previewSection() {
    this._normalizeCardSelection();
    const previewKey = `${this._draft.order[this._sel] || "empty"}:${this._previewLook()}`;
    const entering = this._previewKey != null && this._previewKey !== previewKey;
    this._previewKey = previewKey;
    const indices = this._cardIndices();
    const total = indices.length;
    const selected = indices.indexOf(this._sel);
    const dots =
      total <= 16
        ? indices.map((index) => `<span class="dot ${index === this._sel ? "on" : ""}"></span>`).join("")
        : `<span class="muted small">${selected + 1} of ${total}</span>`;
    return `<section class="stage" aria-label="As the Nest shows it">
      <span class="muted caps">Your Nest · Live preview</span>
      <div class="bezel"><div class="screen ${entering ? "enter" : ""}">${this._screen(this._sel)}</div></div>
      <div class="dots">${dots}</div>
      <div class="ring">
        <button class="ringbtn" data-act="turn" data-by="-1" aria-label="Turn the ring left"${!total ? " disabled" : ""}><ha-icon icon="mdi:chevron-left"></ha-icon></button>
        <span class="muted small center">Explore your card order</span>
        <button class="ringbtn" data-act="turn" data-by="1" aria-label="Turn the ring right"${!total ? " disabled" : ""}><ha-icon icon="mdi:chevron-right"></ha-icon></button>
      </div>
      ${this._visualPackControls()}
      ${this._themeControls()}
    </section>`;
  }

  _temperatureSettings() {
    const d = this._draft;
    const old = this._current.protocol != null && this._current.protocol < TEMPERATURE_DISPLAY_PROTOCOL;
    return `<div class="group thermostat-display-settings">
      <div class="field"><label for="temperature-display">Temperature emphasis</label>
        <select id="temperature-display" class="pick wide" data-input="temperaturedisplay">
          <option value="current" ${d.temperature_display !== "target" ? "selected" : ""}>Current temperature</option>
          <option value="target" ${d.temperature_display === "target" ? "selected" : ""}>Set temperature</option>
        </select></div>
      <p class="muted small">Both readings stay large and labeled. Choose which one is most prominent.</p>
      <div class="kv"><span class="text">Time to temperature<span class="sub wrap muted small">Show the Nest's estimate while heating or cooling, when available and space allows.</span></span>${this._switch("showtimetotemperature", d.show_time_to_temperature !== false, "Time to temperature")}</div>
      ${old ? '<p class="muted small">These display options need Thaw 1.13.5 or later on this Nest. The preview shows your choice; saved settings apply after its firmware update.</p>' : ""}
    </div>`;
  }

  _moves() {
    const indices = this._cardIndices();
    const i = indices.indexOf(this._sel);
    return `<button class="btn ghost" data-act="move" data-by="-1" ${i === 0 ? "disabled" : ""} aria-label="Move up"><ha-icon icon="mdi:arrow-up"></ha-icon></button>
      <button class="btn ghost" data-act="move" data-by="1" ${i === indices.length - 1 ? "disabled" : ""} aria-label="Move down"><ha-icon icon="mdi:arrow-down"></ha-icon></button>`;
  }

  _detail() {
    const t = this._current;
    const id = this._draft.order[this._sel];
    if (id == null) return `<section class="card detail" aria-label="Selected card"><h2>Home Assistant controls</h2><p class="muted small">Add the lights, media, shades or other controls you want on this Nest.</p><button class="btn ghost" data-act="add">Add a card</button></section>`;
    if (id === THERMO) {
      const old = t.protocol != null && t.protocol < ANYWHERE && this._place() > 0;
      return `<section class="card detail" aria-label="Selected card">
        <div class="who">${this._thumbnail(id, { big: true, active: true })}
          <span class="text"><span class="name big">${esc(this._thermostatName())}</span><span class="sub">This Nest's own card</span></span></div>
        ${
          this._acting()
            ? `<div class="kv"><span>Show on the Nest<span class="sub">${this._draft.show_thermostat ? "Turn it to set the temperature, as the Nest always did" : "Hidden: display visibility does not change heating control"}</span></span>${this._switch("showthermo", this._draft.show_thermostat, "Show on the Nest")}</div>`
            : `<div class="banner warn inline">Thermostat controls are disabled on this Nest. See Device for its reported heating status.</div>`
        }
        ${this._nameField("cardname")}
        ${this._acting() ? this._temperatureSettings() : ""}
        ${
          this._acting()
            ? `<div><div class="muted small">On the ring</div>
          ${THERMOSTAT_RING.map(([k, v]) => `<div class="kv"><span class="muted">${esc(k)}</span><span>${esc(v)}</span></div>`).join("")}</div>`
            : ""
        }
        ${this._acting() ? this._limitSettings(OWN_LIMITS, "climate", this._ownRange()) : ""}
        ${this._acting() ? this._roomSettings(OWN_LIMITS) : ""}
        ${old ? `<div class="banner warn inline">The thermostat firmware keeps it first until it updates (Device tab).</div>` : ""}
        <div class="actions">${this._moves()}
          ${t.climate ? `<button class="btn ghost" data-act="more" data-id="${esc(t.climate)}">Open</button>` : ""}</div>
      </section>`;
    }
    if (isFace(id)) return this._faceDetail(id);
    if (isFocus(id)) return this._focusDetail(id);
    const domain = domainOf(id);
    const friendly = this._hass.states[id]?.attributes.friendly_name || id;
    const wakes = this._draft.wake_device === id;
    return `<section class="card detail" aria-label="Selected card">
      <div class="who">${this._thumbnail(id, { big: true })}
        <span class="text"><span class="name big">${esc(this._name(id))}</span><span class="sub">${esc(KINDS[domain] || domain)} · ${esc(id)}</span></span></div>
      <div class="field"><label for="cardname">Name on the Nest</label>
        <input id="cardname" type="text" maxlength="40" placeholder="${esc(friendly)}" value="${esc(this._draft.names[id] || "")}" data-input="name"></div>
      <div><div class="muted small">On the ring</div>
        ${(RING[domain] || []).map(([k, v]) => `<div class="kv"><span class="muted">${esc(k)}</span><span>${esc(v)}</span></div>`).join("")}</div>
      ${this._cardCapabilities(id)}
      ${domain === "alarm_control_panel" ? this._alarmSettings(id) : ""}
      ${domain === "camera" ? this._cameraSettings(id) : ""}
      ${this._limitSettings(id, domain)}
      ${domain === "climate" ? this._roomSettings(id) : ""}
      <div class="kv"><span>Wake straight to this card</span>${this._switch("wakehere", wakes, "Wake straight to this card")}</div>
      <div class="actions">${this._moves()}
        ${domain === "light" ? "" : `<button class="btn ghost" data-act="more" data-id="${esc(id)}">Open</button>`}
        <span class="grow"></span>
        <button class="btn text bad" data-act="remove">Remove</button>
      </div>
    </section>`;
  }

  _cardCapabilities(id) {
    const domain = domainOf(id);
    const state = this._hass.states[id];
    const card = this._preview.cards[id];
    if (domain === "light") {
      const light = card?.lights?.[0] || {};
      const modes = state?.attributes.supported_color_modes || [];
      const color = !!light.hues || modes.some((mode) => ["hs", "rgb", "rgbw", "rgbww", "xy"].includes(mode));
      const warmth = !!light.kelvins || modes.includes("color_temp");
      const dim = !!light.dimmable || modes.some((mode) => !["onoff", "unknown"].includes(mode));
      const labels = [
        "Power",
        ...(dim ? ["Brightness"] : []),
        ...(color ? ["Full color"] : []),
        ...(warmth ? ["White temperature"] : []),
      ];
      return `<div class="group"><div class="muted small">Available light controls</div>
        <div class="capabilities">${labels.map((label) => `<span class="chip">${label}</span>`).join("")}</div>
        <p class="muted small">${dim ? "Press once to open brightness, then turn the ring to adjust. Press again to finish." : this._draft.dim_off ? "Press once to open power controls. Turn right for on or left for off, then press to finish." : "Press once to open this light's power controls."} Long press for additional controls.${color ? " Color control is available." : ""}${warmth ? " White-temperature control is available." : ""}${card?.members?.length ? " This group opens as one light; individual lights remain available in the additional controls." : ""}</p>
        <button class="btn ghost" data-act="more" data-id="${esc(id)}">${color || warmth ? "Open color & light controls" : "Open light controls"}</button></div>`;
    }
    if (domain === "cover")
      return `<div class="group"><div class="muted small">Shade controls</div>
        <p class="muted small">${card?.positionable ? "Press once to open position, then turn the ring to adjust. Press again to finish." : "Press once to open this shade's controls."} Long press for additional Open and Close controls.</p></div>`;
    if (READING_DOMAINS.has(domain))
      return `<div class="group"><span class="chip">Read-only live reading</span>
      <p class="muted small">${domain === "weather" ? "Shows this station’s current conditions and temperature. Add its individual sensor entities for humidity, wind, rainfall, pressure and other measurements." : "Shows the entity’s current state and unit. Its status follows changes in Home Assistant."}</p></div>`;
    if (domain === "lock")
      return `<div class="group"><span class="chip">Lock / Unlock</span><p class="muted small">Open this card on the Nest, then choose Lock or Unlock and press to confirm.</p></div>`;
    if (domain === "media_player") {
      const power = [card?.can_turn_on ? "Turn on" : "", card?.can_turn_off ? "Turn off" : ""].filter(Boolean);
      const old = this._current.protocol != null && this._current.protocol < 21;
      return `<div class="group"><div class="muted small">Available media controls</div>
        <div class="capabilities">${["Playback", ...(card?.volume != null ? ["Volume"] : []), ...power].map((label) => `<span class="chip">${label}</span>`).join("")}</div>
        <p class="muted small">${power.length ? "Press once to open volume or playback controls. Turn adjusts volume where supported; press again finishes. Long press for playback and power controls." : "Press once to open volume or playback controls. Long press for additional playback actions where supported; this entity does not advertise remote power controls."}</p>
        ${old && power.length ? '<div class="banner warn inline">Power controls need this Nest’s firmware update. They become available over Wi-Fi after it is installed.</div>' : ""}</div>`;
    }
    return "";
  }

  // The Focus card: its name, its lengths, what makes it busy, and what it
  // does to the screen while it runs.
  _focusDetail(id) {
    const d = this._draft;
    const fc = d.focus;
    const named = (e) => this._hass.states[e]?.attributes.friendly_name || e;
    const state = (e) => (this._hass.states[e]?.state === "on" ? "On" : "Off");
    const old = this._current.protocol != null && this._current.protocol < FOCUS_PROTOCOL;
    const now = this._current.focus_state;
    const doing = !now
      ? ""
      : now.state === "ready"
        ? "Ready"
        : now.state === "busy"
          ? "Busy"
          : now.state === "paused"
            ? "Paused"
            : now.state === "waiting"
              ? "Waiting for a hold"
              : `${now.state === "focus" ? `Focus ${now.block} of ${now.blocks}` : "Break"} · ${Math.ceil((now.left || 0) / 60)} min left`;
    const lengths = FOCUS_LENGTHS.map(
      ([key, label, unit, min, max]) => `<div class="field"><label for="focus-${key}">${esc(label)}</label>
        <span class="unitfield"><input id="focus-${key}" type="number" min="${min}" max="${max}" step="1" value="${fc[key]}" data-input="focusnum" data-key="${key}"><span class="muted">${esc(unit)}</span></span></div>`,
    ).join("");
    const busy = (fc.busy_when || [])
      .map(
        (e, i) => `<div class="actrow">
        <span class="text"><span class="name">${esc(named(e))}</span><span class="sub">${esc(e)} · ${state(e)}</span></span>
        <button class="icon" data-act="focusbusyremove" data-i="${i}" aria-label="Remove ${esc(named(e))}"><ha-icon icon="mdi:close"></ha-icon></button>
      </div>`,
      )
      .join("");
    const switches = FOCUS_SWITCHES.map(
      ([key, label, help]) => `<div class="kv"><span class="text"><span>${esc(label)}</span>
        <span class="sub wrap muted small">${esc(help)}</span></span>${this._switch(`focusswitch-${key}`, fc[key], label)}</div>`,
    ).join("");
    return `<section class="card detail" aria-label="Selected card">
      <div class="who"><span class="ico big"><ha-icon icon="mdi:timer-outline"></ha-icon></span>
        <span class="text"><span class="name big">${esc(this._name(id))}</span><span class="sub">Pomodoro and busy · runs on the Nest</span></span>
        ${doing ? `<span class="chip warm">${esc(doing)}</span>` : ""}</div>
      ${old ? `<div class="banner warn inline">The thermostat firmware is older than the Focus card: it leaves this card out until it updates (Device tab).</div>` : ""}
      <div class="field"><label for="cardname">Name on the Nest</label>
        <input id="cardname" type="text" maxlength="40" placeholder="Focus" value="${esc(d.names[id] || "")}" data-input="name"></div>
      <div class="group"><div class="muted small">Lengths</div><div class="lengths">${lengths}</div>
        <p class="muted small">On the open card the ring sets the length before a start, and adds or takes away a minute once it runs.</p></div>
      <div class="group">
        <div class="head2"><span class="muted small">Go busy by itself when any of these is on</span><span class="muted small">ends ${fc.busy_end_after} s after they all go off</span></div>
        ${busy || `<p class="muted small">None yet: a camera or microphone in use, a call, a calendar event.</p>`}
        ${this._entityField("focusbusy", "binary_sensor,input_boolean,switch,calendar", "Add an entity", "")}
        <div class="field"><label for="focus-status">What busy says</label>
          <input id="focus-status" type="text" maxlength="30" placeholder="Busy" value="${esc(fc.busy_status || "")}" data-input="focusstatus"></div>
        <p class="muted small">A running block pauses while you're busy and carries on after. Busy started by hand only ends by hand.</p>
      </div>
      <div class="group"><div class="muted small">While a block runs or you're busy</div>${switches}
        <div class="field"><label for="focus-sound">Sound when a block ends</label>
          <select id="focus-sound" class="pick wide" data-input="focussound">${FOCUS_SOUNDS.map(
            ([v, l]) => `<option value="${v}" ${v === fc.sound ? "selected" : ""}>${esc(l)}</option>`,
          ).join("")}</select></div>
        <p class="muted small">From the Nest's own speaker. Notifications still show whenever they're sent: choose when in their automations.</p></div>
      <div><div class="muted small">On the ring</div>
        <div class="kv"><span class="muted">Press</span><span>Opens it; press again for its options</span></div>
        <div class="kv"><span class="muted">Hold, open</span><span>Starts, pauses or carries on; ends busy</span></div>
        <div class="kv"><span class="muted">Turn, open</span><span>Sets the length while ready; a minute on or off while it runs</span></div></div>
      <div class="actions">${this._moves()}<span class="grow"></span>
        <button class="btn text bad" data-act="remove">Remove</button></div>
    </section>`;
  }

  // A face card's kind and layout, as its row says.
  _faceSaid(id) {
    const layout = this._draft.faces[id]?.layout || "clock";
    return `Glance face · ${GLANCE_LAYOUTS.find(([k]) => k === layout)?.[1] || "Clock"}`;
  }

  // A glance face's card: its name, its face (designed on the Glance tab),
  // its actions round the ring and what a hold does.
  _faceDetail(id) {
    const d = this._draft;
    d.faces[id] ||= { layout: "clock", lines: {}, colour: true, actions: [] };
    const face = d.faces[id];
    const actions = face.actions || [];
    const hold = actions.includes(face.hold) ? face.hold : "";
    const wakes = d.wake_device === id;
    const named = (e) => this._hass.states[e]?.attributes.friendly_name || e;
    // What doing it says: "Runs Movie Night", "Turns Hall Light on or off".
    const does = (e, what) =>
      ["scene", "script"].includes(domainOf(e))
        ? `Runs ${what}`
        : ["button", "input_button"].includes(domainOf(e))
          ? `Presses ${what}`
          : `Turns ${what} on or off`;
    const lines = glanceLines(face.lines || {}, face.layout || "clock", false)
      .map((l) => l.source)
      .filter((s) => s !== "none")
      .map((s) => GLANCE_SOURCES.flatMap(([, items]) => items).find(([k]) => k === s)?.[1] || s);
    const rows = actions
      .map(
        (e, i) => `<div class="actrow">
        <span class="text"><span class="name">${esc(named(e))}</span><span class="sub">${esc(does(e, e))}</span></span>
        ${e === hold ? `<span class="chip warm">Also on hold</span>` : ""}
        <button class="icon" data-act="faceactmove" data-i="${i}" data-by="-1" ${i === 0 ? "disabled" : ""} aria-label="Move ${esc(named(e))} earlier"><ha-icon icon="mdi:arrow-up"></ha-icon></button>
        <button class="icon" data-act="faceactmove" data-i="${i}" data-by="1" ${i === actions.length - 1 ? "disabled" : ""} aria-label="Move ${esc(named(e))} later"><ha-icon icon="mdi:arrow-down"></ha-icon></button>
        <button class="icon" data-act="faceactremove" data-i="${i}" aria-label="Remove ${esc(named(e))}"><ha-icon icon="mdi:close"></ha-icon></button>
      </div>`,
      )
      .join("");
    const holdOptions = [["", "Nothing"], ...actions.map((e) => [e, named(e)])];
    const old = this._current.protocol != null && this._current.protocol < FACES_PROTOCOL;
    return `<section class="card detail" aria-label="Selected card">
      <div class="who">${this._thumbnail(id, { big: true })}
        <span class="text"><span class="name big">${esc(this._name(id))}</span><span class="sub">Glance face · nothing to control</span></span></div>
      ${old ? `<div class="banner warn inline">The thermostat firmware is older than face cards: it leaves this card out until it updates (Device tab).</div>` : ""}
      <div class="field"><label for="cardname">Name on the Nest</label>
        <input id="cardname" type="text" maxlength="40" placeholder="${esc(FACE_NAMES[face.layout] || "Clock")}" value="${esc(d.names[id] || "")}" data-input="name"></div>
      <div class="group">
        <div class="muted small">Its face</div>
        <div class="facerow"><span class="thumb"><span class="screen">${this._glanceThumb(face.layout || "clock", false, face)}</span></span>
          <span class="text"><span class="name">${esc(GLANCE_LAYOUTS.find(([k]) => k === (face.layout || "clock"))?.[1] || "Clock")}</span>
            <span class="sub wrap">${esc(lines.join(", ") || "No lines")}</span>
            <span><button class="btn ghost" data-act="faceedit">Design its face</button></span></span></div>
      </div>
      <div><div class="muted small">On the ring</div>
        <div class="kv"><span class="muted">Press</span><span>${actions.length ? "Opens it full screen; press again for its actions" : "Opens it full screen; press again to go back"}</span></div>
        <div class="kv"><span class="muted">Hold, open</span><span>${hold ? esc(does(hold, named(hold))) : "Nothing"}</span></div>
        <div class="kv"><span class="muted">Turn</span><span>Nothing, once it's open</span></div></div>
      <div class="group">
        <div class="head2"><span class="muted small">Actions on the ring</span><span class="muted small">${actions.length} of ${FACE_MAX_ACTIONS} · after Back</span></div>
        ${rows || `<p class="muted small">None yet: a scene, script or button to run, or a light or switch to turn on and off.</p>`}
        ${actions.length < FACE_MAX_ACTIONS ? this._entityField("faceact", FACE_ACTIONS, "Add an action", "") : ""}
        <div class="field"><label for="facehold">A long press, with the card open</label>
          <select id="facehold" class="pick wide" data-input="facehold" ${actions.length ? "" : "disabled"}>${holdOptions
            .map(([v, l]) => `<option value="${esc(v)}" ${v === hold ? "selected" : ""}>${esc(l)}</option>`)
            .join("")}</select></div>
        <p class="muted small">Only an action that's on the ring, so a hold never does something the ring doesn't show.</p>
      </div>
      <div class="kv"><span>Wake straight to this card</span>${this._switch("wakehere", wakes, "Wake straight to this card")}</div>
      <div class="actions">${this._moves()}<span class="grow"></span>
        <button class="btn text bad" data-act="remove">Remove</button></div>
    </section>`;
  }

  // Where the ring stops: for each thing it sets, the lowest and highest
  // the Nest can turn it to. Home Assistant can still set it anywhere.
  _limitSettings(id, domain, a = this._hass.states[id]?.attributes || {}) {
    const kinds = (LIMITS[domain] || [])
      .filter(([, , , range]) => range(a).every((v) => typeof v === "number"))
      .filter(([what]) => domain !== "light" || what !== "brightness" || this._preview.cards[id]?.lights?.[0]?.dimmable)
      .filter(([_what]) => domain !== "cover" || this._preview.cards[id]?.positionable)
      .filter(([_what]) => domain !== "fan" || this._preview.cards[id]?.speedable);
    if (!kinds.length) return "";
    const limits = this._draft.limits[id] || {};
    const rows = kinds
      .map(([what, label, unit, range, step]) => {
        const [low, high] = range(a);
        const [lo, hi] = limits[what] || [null, null];
        const wrong = lo != null && hi != null && lo >= hi;
        const push = limits[`${what}_push`] || [];
        const old = this._current.protocol != null && this._current.protocol < 14;
        const field = (
          end,
          value,
          word,
          fallback,
        ) => `<div class="field"><label for="limit-${what}-${end}">${esc(word)}</label>
        <input id="limit-${what}-${end}" type="number" inputmode="decimal" min="${low}" max="${high}" step="${step}"
          placeholder="${esc(`${fallback}${unit}`)}" value="${value ?? ""}" data-input="limit" data-what="${what}" data-end="${end}"
          aria-label="${esc(`${label}: ${word.toLowerCase()}`)}">
        ${
          value != null
            ? `<div class="kv flat"><span class="small">Can be pushed past${old && push[end] ? `<span class="sub">Needs newer thermostat firmware</span>` : ""}</span>
          <button class="switch ${push[end] ? "on" : ""}" role="switch" aria-checked="${!!push[end]}" aria-label="${esc(`${label}: ${word.toLowerCase()} can be pushed past`)}"
            data-act="limitpush" data-what="${what}" data-end="${end}"><span class="knob"></span></button></div>`
            : ""
        }</div>`;
        return `<div class="muted small">${esc(label)}</div>
        <div class="split">${field(0, lo, "Lowest", low)}${field(1, hi, "Highest", high)}</div>
        ${wrong ? `<div class="banner warn inline">The lowest has to be under the highest, or this limit is ignored.</div>` : ""}`;
      })
      .join("");
    return `<div class="group">
        <div class="muted small">Ring limits</div>
        <p class="muted small">The ring's ends: a full ring is the highest, an empty one the lowest, and the Nest says when it's at one. Blank, as far as it goes. A limit that can be pushed past gives way if you keep turning; one that can't holds. Home Assistant can still set it anywhere.${id === OWN_LIMITS ? " The Nest's own dial (Settings on the Nest) and its schedule aren't held to them." : ""}</p>
        ${
          id === OWN_LIMITS &&
          limits.temperature &&
          this._current.protocol != null &&
          this._current.protocol < OWN_LIMITS_PROTOCOL
            ? `<div class="banner warn inline">The thermostat firmware is older than limits on its own card: it turns as far as it goes until it updates (Device tab).</div>`
            : ""
        }
        ${rows}
      </div>`;
  }

  // Other rooms' temperatures on a climate's dial (#26): up to three sensors,
  // each named and coloured.
  _roomSettings(key) {
    const rows = this._draft.rooms[key] || [];
    const old = rows.some((r) => r.entity) && this._current.protocol != null && this._current.protocol < ROOMS_PROTOCOL;
    const row = (r, i) => {
      const friendly = r.entity ? this._hass.states[r.entity]?.attributes.friendly_name || r.entity : "";
      const swatches = ROOM_COLOURS.map(
        ([hex, word], c) => `<button class="swatch ${r.colour === c ? "on" : ""}" style="background:${hex}"
        data-act="roomcolour" data-i="${i}" data-c="${c}" aria-pressed="${r.colour === c}" aria-label="${esc(`${word} for ${friendly || "this room"}`)}"></button>`,
      ).join("");
      return `<div class="room">
        ${this._entityField(`dialroom${i}`, "sensor", "Sensor", r.entity, false, "temperature")}
        <div class="split">
          <div class="field"><label for="roomname-${i}">Name on the Nest</label>
            <input id="roomname-${i}" type="text" maxlength="12" placeholder="${esc((friendly || "Kitchen").slice(0, 12))}" value="${esc(r.name || "")}" data-input="roomname" data-i="${i}"></div>
          <div class="field"><span class="muted small">Colour</span><span class="swatches">${swatches}</span></div>
        </div>
        <div class="actions"><span class="grow"></span><button class="btn text bad" data-act="roomdel" data-i="${i}">Remove room</button></div>
      </div>`;
    };
    return `<div class="group">
        <div class="muted small">Rooms on the dial</div>
        <p class="muted small">Read-only: each room is a coloured tick at its temperature, named under the number.</p>
        ${rows.map(row).join("")}
        ${rows.length < ROOMS_MAX ? `<button class="btn ghost" data-act="roomadd">Add a room</button>` : ""}
        ${old ? `<div class="banner warn inline">This feature needs newer thermostat firmware (Device tab).</div>` : ""}
      </div>`;
  }

  // A camera's: whether its name shows over its picture once opened (off
  // for a picture that is the content itself: a QR code, a floor plan).
  _cameraSettings(id) {
    const shown = this._draft.cameras[id]?.show_name !== false;
    const old = !shown && this._current.protocol != null && this._current.protocol < LOCK_PROTOCOL;
    return `<div class="kv"><span>Show its name when opened<span class="sub">${shown ? "Over the bottom of the picture" : "The picture alone, edge to edge"}</span></span>${this._switch("camname", shown, "Show its name when opened")}</div>
      ${old ? `<div class="banner warn inline">This feature needs newer thermostat firmware (Device tab).</div>` : ""}`;
  }

  // Why the PIN being typed can't be saved, or "".
  _pinWrong() {
    const d = this._draft;
    if (d.pin_remove || (!d.pin_new && !d.pin_again)) return "";
    if (!/^[0-9]{4,8}$/.test(d.pin_new)) return "A Settings PIN is 4 to 8 digits.";
    if (d.pin_new !== d.pin_again) return "The two Settings PINs don't match.";
    return "";
  }

  // Settings on the Nest: shown or not, and locked with a PIN.
  _settingsSection() {
    const d = this._draft;
    const t = this._current;
    const kept = d.pin_set && !d.pin_remove;
    const used = !d.show_settings || kept || d.pin_new;
    const old = used && t.protocol != null && t.protocol < LOCK_PROTOCOL;
    const wrong =
      (d.pin_new || d.pin_again) && d.pin_new.length >= 4 && d.pin_again.length >= d.pin_new.length
        ? this._pinWrong()
        : "";
    return `<div class="device-section device-settings">
      <h3>Settings on the Nest</h3>
      <p class="muted small">The Settings card always comes last. From it, and from the Nest's own dial, its own menus are a press away: its mode, its temperature, its network.</p>
      <div class="kv"><span>Show the Settings card<span class="sub">${d.show_settings ? "Last among the cards" : "Hidden: this Nest is set up from Home Assistant only"}</span></span>${this._switch("showsettings", d.show_settings, "Show the Settings card")}</div>
      <div class="kv"><span>PIN<span class="sub">${kept ? "Set: Settings and the Nest's own menus ask for it" : d.pin_remove ? "Removed when you save" : "None: anyone can open Settings"}</span></span>
        ${kept ? `<button class="btn ghost" data-act="pinremove">Remove</button>` : d.pin_remove ? `<button class="btn ghost" data-act="pinkeep">Keep it</button>` : ""}</div>
      ${
        d.pin_remove
          ? ""
          : `<div class="split">
        <div class="field"><label for="pinnew">${kept ? "New PIN" : "PIN"}</label><input id="pinnew" type="password" inputmode="numeric" autocomplete="new-password" maxlength="8" value="${esc(d.pin_new)}" data-input="pinnew"></div>
        <div class="field"><label for="pinagain">Again</label><input id="pinagain" type="password" inputmode="numeric" autocomplete="new-password" maxlength="8" value="${esc(d.pin_again)}" data-input="pinagain"></div>
      </div>`
      }
      ${wrong ? `<p class="badtext small">${esc(wrong)}</p>` : ""}
      <p class="muted small">4 to 8 digits, entered on the ring. Five wrong tries lock it for five minutes. It keeps guests out of the Nest's menus, nothing more: it reaches the Nest over your MQTT broker as a salted hash, and Home Assistant doesn't keep the PIN itself.</p>
      ${old ? `<div class="banner warn inline">These controls need newer thermostat firmware (Device tab).</div>` : ""}
    </div>`;
  }

  // An alarm's settings: its modes on the ring, each named as on the Nest,
  // and how long its code is. Which modes it has, and when it wants a code,
  // are the alarm's.
  _alarmSettings(id) {
    const state = this._hass.states[id];
    const a = state?.attributes || {};
    const settings = this._draft.alarms[id] || {};
    const hidden = settings.hidden || [];
    const has = ALARM_MODES.filter(([mode]) => this._preview.cards[id]?.modes?.some((m) => m.mode === mode));
    const missing = ALARM_MODES.filter(([mode]) => !has.some(([m]) => m === mode)).map(([, name]) => name);
    const alarmo = "arm_mode" in a && "open_sensors" in a;
    const rows = has
      .map(([mode, name]) => {
        const shown = !hidden.includes(mode);
        return `<div class="moderow ${shown ? "" : "off"}">
        ${this._switch("alarmshow", shown, `Show ${name}`).replace("data-act=", `data-mode="${mode}" data-act=`)}
        <span class="muted small tag">${esc(name)}</span>
        <input id="alarmname-${mode}" type="text" maxlength="24" placeholder="${esc(name)}" aria-label="Name for ${esc(name)} on the Nest"
          value="${esc(settings.names?.[mode] || "")}" data-input="alarmname" data-mode="${mode}"></div>`;
      })
      .join("");
    const lengths = [
      ["", "Any length: a ✓ after 0 sends it"],
      ...[4, 5, 6, 7, 8].map((n) => [String(n), `${n} digits: the last sends it`]),
    ];
    return `<div class="group">
        <div class="muted small">Modes on the ring</div>
        <p class="muted small">After Back, in this order. A name shows on the ring and as “Armed · name” on the card; blank keeps Home Assistant's.</p>
        ${rows || `<p class="muted small">This alarm has no modes to arm to.</p>`}
        ${missing.length ? `<p class="muted small">${esc(missing.join(", "))}: not offered by this alarm.</p>` : ""}
        ${alarmo ? `<div><button class="btn ghost" data-act="alarmcopy">Copy names from its Alarmo card</button></div>` : ""}
      </div>
      <div class="group">
        <div class="muted small">Code</div>
        <div class="field"><label for="alarmlength">How long is the code?</label>
          <select id="alarmlength" class="pick wide" data-input="alarmlength">${lengths
            .map(
              ([v, l]) =>
                `<option value="${v}" ${String(settings.code_length || "") === v ? "selected" : ""}>${esc(l)}</option>`,
            )
            .join("")}</select></div>
        <p class="muted small">The Nest asks for a code whenever the alarm wants one, and it checks it; Plumage never keeps it. Three wrong codes lock the code pad for 30 s, longer each time.</p>
        ${a.code_format === "text" ? `<div class="banner warn inline">This alarm's code has letters, which the ring can't enter: disarm it from Home Assistant.</div>` : ""}
      </div>
      <div class="kv"><span class="text"><span class="name">Take over the screen</span>
          <span class="sub">When someone comes in (the entry delay) or it goes off, the Nest lights up on it; the code pad first, if it needs a code</span></span>
        ${this._switch("alarmtakeover", settings.takeover !== false, "Take over the screen")}</div>
      <div class="banner ${alarmo ? "ok" : "warn"} inline">${
        alarmo
          ? "Alarmo: countdowns in seconds, the sensor that set it off, and “Arm anyway” with a door open."
          : "This alarm doesn't say how long its delays are, so the ring shows time running without the seconds."
      }</div>`;
  }

  // An Alarmo card for this alarm on a dashboard: its buttons' labels and
  // hidden modes (its `states` option) as the Nest's.
  async _copyAlarmo(id) {
    const found = [];
    const look = (node) => {
      if (Array.isArray(node)) node.forEach(look);
      else if (node && typeof node === "object") {
        if (node.type === "custom:alarmo-card" && node.entity === id) found.push(node);
        Object.values(node).forEach(look);
      }
    };
    try {
      const dashboards = await this._hass.callWS({ type: "lovelace/dashboards/list" });
      for (const url of [null, ...dashboards.filter((d) => d.mode === "storage").map((d) => d.url_path)]) {
        try {
          look(await this._hass.callWS({ type: "lovelace/config", url_path: url }));
        } catch (_) {
          /* not one with cards */
        }
        if (found.length) break;
      }
    } catch (err) {
      this._error = err?.message || String(err);
      this._render();
      return;
    }
    const states = found[0]?.states;
    if (!states) {
      this._flash("No Alarmo card for this alarm on a dashboard.");
      return;
    }
    this._draft.alarms[id] ||= {};
    const settings = this._draft.alarms[id];
    settings.names = { ...(settings.names || {}) };
    settings.hidden = [];
    for (const [mode] of ALARM_MODES) {
      const own = states[`armed_${mode}`];
      if (own?.button_label) settings.names[mode] = String(own.button_label).slice(0, 24);
      if (own?.hide) settings.hidden.push(mode);
    }
    this._flash("Copied its Alarmo card's names.");
    this._render();
  }

  // The thermostat's name in Home Assistant (its device's), blank for its own.
  _nameField(key) {
    const t = this._current;
    return `<div class="field"><label for="${key}">Nest name</label>
      <input id="${key}" type="text" maxlength="60" placeholder="${esc(t.default_name || "Nest Thermostat")}" value="${esc(this._draft.device_name)}" data-input="devicename"></div>`;
  }

  _switch(act, on, label) {
    return `<button class="switch ${on ? "on" : ""}" role="switch" aria-checked="${on}" aria-label="${esc(label)}" data-act="${act}"><span class="knob"></span></button>`;
  }

  _presence(group, k, label, sub) {
    const on = this._draft[group] === k;
    return `<label class="opt ${on ? "on" : ""}">
      <input type="radio" name="${group}" value="${k}" ${on ? "checked" : ""} data-input="${group}">
      <span class="text"><span class="name">${esc(label)}</span><span class="sub">${esc(sub)}</span></span></label>`;
  }

  _displayTab() {
    const sections = [
      ["wake", "Wake behavior", "Choose what appears when you use the Nest or approach it."],
      ["glance", "Glance", "Design the read-only clock, weather and information screen."],
      ["weather", "Weather", "Choose the forecast provider and optional live weather station readings."],
      ["power", "Screen power", "Set the inactivity timeout and always-on display behavior."],
    ];
    const active = sections.find(([key]) => key === this._displaySection) || sections[0];
    const body = active[0] === "glance" ? this._glanceTab()
      : active[0] === "weather" ? this._weatherSection()
        : active[0] === "power" ? `<div class="display-power">${this._screenPowerSection()}</div>`
          : this._wakeTab();
    return `<div class="display-workspace">
      <nav class="display-sections" aria-label="Display settings sections">${sections.map(([key, label]) => `<button class="display-section ${active[0] === key ? "on" : ""}" data-act="displaysection" data-section="${key}" aria-pressed="${active[0] === key}">${label}</button>`).join("")}</nav>
      <div class="display-pane-head"><h2>${active[1]}</h2><p class="muted small">${active[2]}</p></div>
      <div class="display-pane" data-display-section="${active[0]}">${body}</div>
    </div>`;
  }

  _wakeTab() {
    const d = this._draft;
    const entities = this._entities();
    const device = entities.includes(d.wake_device) ? d.wake_device : null;
    const chosen = device ? "card" : d.wake;
    const option = (k, label, sub, extra = "") => `<label class="opt ${chosen === k ? "on" : ""}">
      <input type="radio" name="wake" value="${k}" ${chosen === k ? "checked" : ""} ${k === "card" && !entities.length ? "disabled" : ""} data-input="wake">
      <span class="text"><span class="name">${esc(label)}</span><span class="sub">${esc(sub)}</span>${extra}</span></label>`;
    const chips = chosen === "card"
      ? `<span class="chips" role="radiogroup" aria-label="Which card">${entities.map((id) => `<button class="chipbtn ${id === device ? "on" : ""}" role="radio" aria-checked="${id === device}" data-act="wakecard" data-id="${esc(id)}">${esc(this._name(id))}</button>`).join("")}</span>`
      : "";
    return `<section class="card display-wake">
      <div class="display-setting-row">
        <div class="display-setting-context"><span class="display-step">1</span><h3>When you use the Nest</h3><p class="muted small">A press or ring turn opens these controls while the screen is dark.</p></div>
        <div class="display-options">${WAKES.map(([k, label, sub]) => option(k, label, sub)).join("")}${option("card", "One of your cards", entities.length ? "Open the selected card" : "Add a card first", chips)}</div>
      </div>
      <div class="display-setting-row">
        <div class="display-setting-context"><span class="display-step">2</span><h3>Someone across the room</h3><p class="muted small">Show the glance, open the controls selected above, or stay dark.</p></div>
        <div class="display-options">${FARS.map(([k, label, sub]) => this._presence("far", k, label, sub)).join("")}</div>
      </div>
      <div class="display-setting-row">
        <div class="display-setting-context"><span class="display-step">3</span><h3>Someone close up</h3><p class="muted small">Choose what appears when someone approaches without touching it.</p></div>
        <div class="display-options">${NEARS.map(([k, label, sub]) => this._presence("near", k, label, sub)).join("")}</div>
      </div>
      <p class="display-setting-note muted small">The glance is a read-only information screen. <button class="btn text" data-act="displaysection" data-section="glance">Design the glance</button></p>
    </section>`;
  }

  _screenPowerSection() {
    const keep = this._current.entities?.keep_screen_on;
    const keepOn = keep && this._hass.states[keep]?.state === "on";
    return `<section class="card pad">
      <h2>Timeout and always-on display</h2>
      <div class="field narrowfield"><label for="cardidle">Card inactivity timeout (seconds)</label><input id="cardidle" type="number" min="5" max="600" value="${esc(this._draft.card_idle)}" data-input="cardidle"></div>
      <p class="muted small">How long a card stays open without interaction. Save to apply.</p>
      ${keep ? `<div class="kv"><span>Keep screen on<span class="sub">${keepOn ? "On: the display stays awake" : "Off: normal screen sleep is allowed"} · applies immediately</span></span>${this._switch("keepon", keepOn, "Keep screen on")}</div><p class="muted small">An always-on display uses more power, especially away from its charger.</p>` : ""}
    </section>`;
  }

  // The glance: its layout and lines, day and night, previewed as the Nest
  // draws it from what Home Assistant would send it now.

  // What's being edited and previewed: the day's glance or the night's.
  _glanceEditing() {
    const g = this._draft.glance;
    const face = this._editedFace();
    if (face) {
      face.lines ||= {};
      return { night: false, layout: face.layout || "clock", chosen: face.lines, face, own: face };
    }
    const night = this._gview.night;
    return {
      night,
      layout: night ? g.night.layout : g.layout,
      chosen: night ? g.night.lines : g.lines,
      face: null,
      own: g,
    };
  }

  // The face card being designed, if it's still among the cards.
  _editedFace() {
    const id = this._gface;
    if (!id || !this._entities().includes(id)) return null;
    this._draft.faces[id] ||= { layout: "clock", lines: {}, colour: true, actions: [] };
    return this._draft.faces[id];
  }

  // The glance settings being previewed and tried: the glance's, or a face's.
  _glanceSent() {
    const face = this._editedFace();
    return face ? this._faceGlance(face) : this._draft.glance;
  }

  _runtimeReload(error) {
    if (error?.code !== "not_loaded" || !this._current) return false;
    this._current.loaded = false;
    this._current.reloading = true;
    this._refreshMetadata();
    this._render();
    return true;
  }

  _glanceSoon() {
    clearTimeout(this._gtimer);
    this._gtimer = setTimeout(() => this._glanceRefresh(), 250);
  }

  // The preview from Home Assistant; drawn again only if it changed (or the
  // minute did), so an open list or a field being typed in is left alone.
  async _glanceRefresh() {
    const t = this._current;
    if (!t?.loaded || !this._draft) return;
    const entryId = t.entry_id;
    const epoch = this._statusEpoch;
    const { night } = this._glanceEditing();
    const of = this._editedFace() ? this._gface : null;
    let key = this._gkey;
    try {
      const preview = await this._hass.callWS({
        type: "plumage/glance_preview",
        entry_id: t.entry_id,
        glance: this._glanceSent(),
        night,
        weather: this._draft.weather || null,
        weather_sensors: this._draft.weather_sensors,
        entities: this._entities().filter((id) => !isFace(id)),
      });
      if (this._current?.entry_id !== entryId || epoch !== this._statusEpoch) return;
      this._gpreview = { ...preview, of };
      key = `${JSON.stringify(this._gpreview)} ${Math.floor(Date.now() / 60000)}`;
    } catch (err) {
      if (this._current?.entry_id !== entryId || epoch !== this._statusEpoch) return;
      if (this._runtimeReload(err)) return;
      this._error = err?.message || String(err);
      key = `error ${this._error}`;
    }
    if (key === this._gkey) return;
    this._gkey = key;
    if (this._tab === "display") this._render();
  }

  _glanceNest() {
    const climate = this._current.climate && this._hass.states[this._current.climate];
    if (!climate) return null;
    const unit = this._hass.config?.unit_system?.temperature || "°C";
    return {
      current: climate.attributes.current_temperature,
      action: climate.attributes.hvac_action,
      fahrenheit: unit.includes("F"),
    };
  }

  // The preview for what's being edited, once it has come.
  _glanceShown() {
    const p = this._gpreview;
    const { night, layout } = this._glanceEditing();
    const of = this._editedFace() ? this._gface : null;
    return p && p.glance.layout === layout && !!p.glance.night === night && p.of === of ? p : null;
  }

  _nativeGlanceScreen(undim = false) {
    const f = this._makeFace();
    const p = this._glanceShown();
    if (!p) {
      FACES.missing(f, "Glance", this._current.loaded ? "Drawing…" : this._current.reloading ? "Reconnecting…" : "Waiting for Plumage");
      return f.html();
    }
    // A line with nothing to say takes no place: those after it close up.
    glanceFace(
      f,
      undim ? { ...p.glance, dim: false } : p.glance,
      p.lines.filter((l) => l.text),
      this._glanceNest(),
      Date.now() / 1000,
    );
    return f.html();
  }

  // A layout's thumbnail, from sample words for the lines chosen for it.
  _glanceThumb(layout, night, face = null) {
    const f = this._makeFace();
    const g = this._draft.glance;
    const twelve = this._gpreview?.twelve ?? g.hours === "12";
    const lines = glanceLines(face ? face.lines || {} : night ? g.night.lines : g.lines, layout, night)
      .map((l) => {
        const [text, icon] = GLANCE_SAMPLES[l.source] || [""];
        return { text: l.source === "time" ? glanceTime(845, twelve, g.ampm) : text, icon };
      })
      .filter((l) => l.text);
    const now = new Date();
    const at = Math.floor(Date.UTC(2026, 0, 1, now.getHours(), now.getMinutes()) / 1000);
    const sample = {
      layout,
      clock: { hours: twelve ? 12 : 24, ampm: g.ampm },
      offset: 0,
      colour: face ? face.colour !== false : g.colour,
      weather: { condition: "partlycloudy", temperature: 9 },
      big: { label: "Electricity", value: "24.3", unit: "p/kWh" },
      event: { title: "Dentist", start: at + 7200, all_day: false },
    };
    glanceFace(f, sample, lines, { current: 20.5, action: "heating" }, at);
    return f.html();
  }

  // When the night's glance shows, in a few words.
  _glanceNightWhen() {
    const n = this._draft.glance.night;
    const twelve = this._gpreview?.twelve ?? this._draft.glance.hours === "12";
    const clock = (hhmm) => glanceTime(Number(hhmm.slice(0, 2)) * 60 + Number(hhmm.slice(3)), twelve, true);
    if (n.mode === "sun") return "from sunset to sunrise";
    if (n.mode === "hours") return `from ${clock(n.from)} to ${clock(n.until)}`;
    if (n.mode === "sensor")
      return n.entity
        ? `while ${this._hass.states[n.entity]?.attributes.friendly_name || n.entity} is ${n.state}`
        : "while a sensor says so";
    return "";
  }

  // Under a line's choice: what it says now, or why it says nothing.
  _glanceHint(line, shown) {
    const d = this._draft;
    const g = d.glance;
    if (line.source === "none") return "";
    if (shown?.text && shown.instead)
      return `<p class="now"><span class="muted">Nothing to say now, so instead:</span> ${esc(shown.text)}</p>`;
    if (shown?.text) return `<p class="now"><span class="muted">Now:</span> ${esc(shown.text)}</p>`;
    const why = {
      playing: line.entity
        ? "It isn't playing now, so the line is empty."
        : this._entities().some((id) => id.startsWith("media_player."))
          ? "None of your cards' speakers is playing now, so the line is empty."
          : "Choose a speaker: none of your cards is one.",
      weather: d.weather ? "The weather entity isn't reporting." : "Choose a weather entity below.",
      forecast: d.weather ? "No forecast from this weather entity yet." : "Choose a weather entity below.",
      rain: d.weather ? "No hourly forecast from this weather entity." : "Choose a weather entity below.",
      calendar: g.calendars.length ? "Nothing coming up." : "Choose a calendar below.",
      entity: !line.entity
        ? "Choose what it shows."
        : (line.when || "always") !== "always"
          ? "Not showing now: its state isn't the one asked for."
          : "It isn't reporting now.",
      template: (line.template || "").trim() ? "The template gives nothing now." : "Write a template.",
      inside: "The thermostat isn't reporting its temperature.",
      heating: "The thermostat isn't reporting.",
      people: "Home Assistant has no people.",
      sun: "Home Assistant has no sun entity.",
    }[line.source];
    return shown && why ? `<p class="now muted">${esc(why)} The lines below move up.</p>` : "";
  }

  _glanceTab() {
    const d = this._draft;
    const g = d.glance;
    const n = g.night;
    const t = this._current;
    const { night, layout, chosen, face, own: target } = this._glanceEditing();
    const shown = this._glanceShown();
    const old = t.protocol != null && t.protocol < (face ? FACES_PROTOCOL : 11);
    const unshown = !face && d.far !== "glance" && d.near !== "glance";
    const faceIds = this._entities().filter(isFace);
    const seg = (act, on, label) =>
      `<button class="seg ${on ? "on" : ""}" data-act="${act}" aria-pressed="${on}">${label}</button>`;
    const sw = (act, on, label) => this._switch(act, on, label);
    const layoutName = (k) => GLANCE_LAYOUTS.find(([key]) => key === k)[1];
    const layouts = GLANCE_LAYOUTS.map(
      ([
        k,
        name,
        sub,
      ]) => `<button class="lay ${k === layout ? "on" : ""}" role="radio" aria-checked="${k === layout}" data-act="glayout" data-k="${k}">
        <span class="thumb"><span class="screen">${this._glanceThumb(k, night)}</span></span><span class="name">${esc(name)}</span><span class="sub">${esc(sub)}</span></button>`,
    ).join("");
    const names = ["First line", "Second line", "Third line"];
    const lines = glanceLines(chosen, layout, night);
    const slot = (l, i) => {
      const options =
        `<option value="none" ${l.source === "none" ? "selected" : ""}>Nothing</option>` +
        GLANCE_SOURCES.map(
          ([group, items]) =>
            `<optgroup label="${esc(group)}">${items.map(([k, label]) => `<option value="${k}" ${k === l.source ? "selected" : ""}>${esc(label)}</option>`).join("")}</optgroup>`,
        ).join("");
      let extra = "";
      if (l.source === "entity") {
        const when = l.when || "always";
        const valued = ["is", "is_not", "above", "below"].includes(when);
        extra = `<div class="split">${this._entityField(`gline${i}`, GLANCE_ENTITIES, "Shows", l.entity)}
          <div class="field narrowfield"><label for="glabel${i}">Called</label><input id="glabel${i}" type="text" maxlength="40" placeholder="Its name" value="${esc(l.label || "")}" data-input="glabel" data-i="${i}"></div></div>
          <div class="split"><div class="field"><label for="gwhen${i}">Show it</label><select id="gwhen${i}" class="pick wide" data-input="gwhen" data-i="${i}">${GLANCE_WHENS.map(([k, label]) => `<option value="${k}" ${k === when ? "selected" : ""}>${esc(label)}</option>`).join("")}</select></div>
          ${valued ? `<div class="field narrowfield"><label for="gvalue${i}">${when === "above" || when === "below" ? "Number" : "State"}</label><input id="gvalue${i}" type="text" maxlength="40" placeholder="${when === "above" || when === "below" ? "30" : "open"}" value="${esc(l.value || "")}" data-input="gvalue" data-i="${i}"></div>` : ""}</div>`;
      } else if (l.source === "playing") {
        extra = this._entityField(
          `gline${i}`,
          "media_player",
          "Speaker (none: whichever of your cards' speakers is playing)",
          l.entity,
        );
      } else if (l.source === "template") {
        extra = `<div class="field"><label for="gtpl${i}">Template</label><textarea id="gtpl${i}" rows="2" maxlength="255" data-input="gtemplate" data-i="${i}" placeholder="{{ states('sensor.bin_day') }}">${esc(l.template || "")}</textarea></div>`;
      }
      if (GLANCE_CAN_BE_EMPTY.includes(l.source)) {
        const other = l.else || "none";
        extra += `<div class="field"><label for="gelse${i}">With nothing to say, show</label><select id="gelse${i}" class="pick wide" data-input="gelse" data-i="${i}">${GLANCE_FALLBACKS.filter(
          ([k]) => k !== l.source,
        )
          .map(([k, label]) => `<option value="${k}" ${k === other ? "selected" : ""}>${esc(label)}</option>`)
          .join("")}</select></div>`;
      }
      return `<div class="gslot"><div class="field"><label for="gsrc${i}">${names[i]}</label><select id="gsrc${i}" class="pick wide" data-input="gsource" data-i="${i}">${options}</select></div>${extra}${this._glanceHint(l, shown?.lines[i])}</div>`;
    };
    // What the shared settings are for: the glance's lines and every face's.
    const faces = faceIds.map((id) => d.faces[id]).filter(Boolean);
    const every = [
      ...Object.values(g.lines),
      ...Object.values(n.lines),
      glanceLines(g.lines, g.layout, false),
      glanceLines(n.lines, n.layout, true),
      ...faces.flatMap((f) => [
        ...Object.values(f.lines || {}),
        glanceLines(f.lines || {}, f.layout || "clock", false),
      ]),
    ].flat();
    const from = (sources) => every.some((l) => sources.includes(l?.source) || sources.includes(l?.else));
    const layoutsUsed = [g.layout, n.layout, ...faces.map((f) => f.layout)];
    const usesCalendar = layoutsUsed.includes("agenda") || from(["calendar"]);
    const usesWeather = layoutsUsed.includes("weather") || from(["weather", "forecast", "rain"]);
    const usesDate = layoutsUsed.includes("agenda") || from(["date", "date_short", "calendar"]);
    const language = this._hass.language || "en";
    const foreign = !language.toLowerCase().startsWith("en");
    const words = foreign ? dateWords(language) : null;
    const calendarFields =
      usesCalendar || g.calendars.length
        ? `${[...g.calendars, ""]
            .slice(0, 6)
            .map((id, i) =>
              this._entityField(
                `gcal${i}`,
                "calendar",
                i === 0 ? "Calendar" : id ? "Calendar" : "Another calendar (optional)",
                id,
              ),
            )
            .join("")}
        <div class="kv flat"><span>Leave out all-day events<span class="sub">Birthdays, bin days and the like</span></span>${sw("gallday", g.skip_all_day, "Leave out all-day events")}</div>`
        : "";
    const dateFields = usesDate
      ? `<div class="split"><div class="field"><label for="gdate">Date</label><select id="gdate" class="pick wide" data-input="gdate">
          <option value="auto" ${g.date === "auto" ? "selected" : ""}>Automatic</option><option value="dmy" ${g.date === "dmy" ? "selected" : ""}>11 November</option>
          <option value="mdy" ${g.date === "mdy" ? "selected" : ""}>November 11</option></select></div>
        ${
          foreign
            ? `<div class="field"><label for="glang">Its words</label><select id="glang" class="pick wide" data-input="glang">
          <option value="en" ${g.words ? "" : "selected"}>English</option>
          <option value="${esc(language)}" ${g.words ? "selected" : ""} ${words ? "" : "disabled"}>${esc(languageName(language))}${words ? "" : " (not in the Nest's alphabet)"}</option></select></div>`
            : ""
        }</div>`
      : "";
    let extras = "";
    if (layout === "number") {
      extras = `${this._entityField("gbig", "sensor,input_number,number,counter", "The number", target.big)}
        ${target.big ? "" : `<p class="now muted">Choose a sensor with a number: a price, a power, a battery.</p>`}
        <div class="field"><label for="gbiglabel">Called</label><input id="gbiglabel" type="text" maxlength="40" placeholder="Its name" value="${esc(target.big_label || "")}" data-input="gbiglabel"></div>`;
    } else if (layout === "battery") {
      const b = target.battery || {};
      const line = b.charging_line || {};
      const text = (
        key,
        label,
        placeholder,
        value,
      ) => `<div class="field"><label for="gbat-${key}">${esc(label)}</label>
        <input id="gbat-${key}" type="text" maxlength="60" placeholder="${esc(placeholder)}" value="${esc(value || "")}" data-input="gbat" data-key="${key}"></div>`;
      const percent = (key, label, value) => `<div class="field"><label for="gbat-${key}">${esc(label)}</label>
        <input id="gbat-${key}" type="number" min="0" max="100" value="${esc(value)}" data-input="gbat" data-key="${key}"></div>`;
      extras = `${this._entityField("gbat_level", "sensor,input_number,number", "Level (a percentage)", b.level)}
        ${b.level ? "" : `<p class="now muted">Choose anything with a battery percentage: a car, a home battery, a mower.</p>`}
        <div class="split">${this._entityField("gbat_charging", "binary_sensor,switch,input_boolean,sensor", "Charging (optional)", b.charging)}
          ${this._entityField("gbat_plugged", "binary_sensor,switch,input_boolean,sensor", "Plugged in (optional)", b.plugged)}</div>
        <div class="split">${this._entityField("gbat_power", "sensor", "Power (optional)", b.power)}
          ${this._entityField("gbat_limit", "number,input_number,sensor", "Charge limit (optional)", b.limit)}</div>
        ${b.power ? `<div class="kv flat"><span>Negative while charging<span class="sub">For a power that reads below zero going in, as many home batteries do</span></span>${sw("gbatinvert", b.power_inverted, "Negative while charging")}</div>` : ""}
        <div class="split">${percent("low", "Low below (%)", b.low ?? 20)}${percent("critical", "Very low below (%)", b.critical ?? 10)}</div>
        <p class="muted small">The line under the number is worked out from these: Charging · 7.2 kW, Plugged in, or a discharge's power. Without a charging entity, power going in counts as charging (above zero, or below with Negative while charging on). The white notch on the ring is the charge limit.</p>
        ${text("label", "Called", "Its name", b.label)}
        <div class="split">${
          customElements.get("ha-icon-picker")
            ? `<ha-icon-picker data-pick="gbat_icon" data-label="Icon" data-value="${esc(b.icon || "")}"></ha-icon-picker>`
            : text("icon", "Icon", "mdi:car-electric", b.icon)
        }
          <div class="field"><label for="gbat-image">Or an image</label>
            <input id="gbat-image" type="text" maxlength="300" placeholder="/local/car.png" value="${esc(b.image || "")}" data-input="gbat" data-key="image"></div></div>
        <p class="muted small">An image takes the icon's place: a file in Home Assistant's www folder (/local/car.png), an image uploaded to Home Assistant (its /api/image/serve/… address), or a web address. Best wide, side on and see-through.</p>
        <div class="split">${this._entityField("gbat_chargingline", GLANCE_ENTITIES, "While charging, the line shows (optional)", line.entity)}
          ${text("charging_label", "Called", "Full by", line.label)}</div>
        <p class="muted small">Otherwise it shows the line chosen below.</p>`;
    } else if (layout === "temp") {
      extras = `<div class="kv flat"><span>Colour the screen while heating or cooling<span class="sub">Orange or blue, as the Nest's own Farsight</span></span>${sw("gcolour", target.colour !== false, "Colour the screen while heating or cooling")}</div>`;
    } else if (layout === "agenda" && !g.calendars.length) {
      extras = `<p class="now muted">Choose a calendar below.</p>`;
    } else if (layout === "weather" && !d.weather && !Object.keys(d.weather_sensors).length) {
      extras = `<p class="now muted">Choose a weather provider below, or live station readings on the Device tab.</p>`;
    }
    const nightNow = this._gpreview?.night_now;
    const when = face
      ? ""
      : night
        ? `<h2>When it's night</h2>
        <div class="field"><label for="gnmode">Night is</label><select id="gnmode" class="pick wide" data-input="gnmode">${GLANCE_NIGHT.map(([k, label]) => `<option value="${k}" ${k === n.mode ? "selected" : ""}>${esc(label)}</option>`).join("")}</select></div>
        ${n.mode === "off" ? `<p class="now muted">The Nest shows the day's glance all the time. Choose when night is to use this one.</p>` : ""}
        ${
          n.mode === "sun"
            ? `<div class="split"><div class="field"><label for="gafter">Minutes after sunset</label><input id="gafter" type="number" min="-180" max="180" value="${esc(n.after)}" data-input="gafter"></div>
          <div class="field"><label for="gbefore">Minutes before sunrise</label><input id="gbefore" type="number" min="-180" max="180" value="${esc(n.before)}" data-input="gbefore"></div></div>`
            : ""
        }
        ${
          n.mode === "hours"
            ? `<div class="split"><div class="field"><label for="gfrom">From</label><input id="gfrom" type="time" value="${esc(n.from)}" data-input="gfrom"></div>
          <div class="field"><label for="guntil">Until</label><input id="guntil" type="time" value="${esc(n.until)}" data-input="guntil"></div></div>`
            : ""
        }
        ${
          n.mode === "sensor"
            ? `${this._entityField("gnight", "binary_sensor,input_boolean,switch,schedule", "Sensor (a bedtime switch, say)", n.entity)}
          <div class="field"><label for="gstate">Night while it's</label><select id="gstate" class="pick wide" data-input="gstate"><option value="on" ${n.state === "on" ? "selected" : ""}>On</option><option value="off" ${n.state === "off" ? "selected" : ""}>Off</option></select></div>
          ${n.entity ? "" : `<p class="now muted">Choose the sensor: until then it's always day.</p>`}`
            : ""
        }
        ${
          n.mode !== "off"
            ? `<div class="kv flat"><span>Dim and warm<span class="sub">Drawn darker and warmer, on top of the Nest's own brightness</span></span>${sw("gdim", n.dim, "Dim and warm")}</div>
          ${n.dim ? `<div class="field"><label for="glevel">How bright it stays: <span id="glevelsaid">${esc(n.level)}</span>%</label><input id="glevel" type="range" min="20" max="100" step="5" value="${esc(n.level)}" data-input="glevel"></div>` : ""}
          <p class="now muted">${nightNow ? "By these settings it's night now." : "By these settings it's day now."}${n.mode === "sensor" ? " If the sensor is unavailable, it's day." : ""}</p>`
            : ""
        }`
        : `<p class="muted small nightline">${n.mode === "off" ? "At night: the same glance." : `At night: ${esc(layoutName(n.layout))}, ${esc(this._glanceNightWhen())}.`}
          <button class="btn text" data-act="gnight">${n.mode === "off" ? "Set up a night glance" : "Edit"}</button></p>`;
    const designing = faceIds.length
      ? `<div class="group"><span class="muted small">Designing</span>
        <div class="chips" role="radiogroup" aria-label="Which face">
          <button class="chipbtn ${face ? "" : "on"}" role="radio" aria-checked="${!face}" data-act="gface" data-id="">The glance</button>
          ${faceIds.map((id) => `<button class="chipbtn ${this._gface === id ? "on" : ""}" role="radio" aria-checked="${this._gface === id}" data-act="gface" data-id="${esc(id)}">${esc(this._name(id))} card</button>`).join("")}
          <button class="chipbtn plus" data-act="addface" data-stay="1">+ New face card</button>
        </div></div>`
      : `<p class="muted small nightline">Want this as a card you can turn to?
          <button class="btn text" data-act="addface" data-stay="1">New face card</button></p>`;
    const cardNote = face
      ? `<div class="banner note inline"><span>A card's face is the same day and night, and never dimmed: someone is standing at it.</span>
        <button class="btn text" data-act="facecard">Its card</button></div>`
      : "";
    return `<div class="cols glance">
      <section class="card pad glance-editor">
        ${designing}
        ${cardNote}
        ${unshown ? `<div class="banner warn inline">The glance is designed here but is not selected to appear yet. Choose it in Wake behavior. <button class="btn text" data-act="displaysection" data-section="wake">Wake behavior</button></div>` : ""}
        ${old ? `<div class="banner warn inline">${face ? "The thermostat firmware is older than face cards: it leaves them out until it updates." : "The thermostat firmware is older than these layouts: it shows the clock as before until it updates."} <button class="btn text" data-act="tab" data-tab="device">Device</button></div>` : ""}
        ${face ? "" : `<div class="segs wide" role="group" aria-label="Which glance">${seg("gday", !night, "Day glance")}${seg("gnight", night, "Night glance")}</div>`}
        ${when}
        <h2>Layout</h2>
        <div class="lays" role="radiogroup" aria-label="Layout">${layouts}</div>
        ${extras}
        <div class="head2"><h2>Lines</h2>${chosen[layout] ? `<button class="btn text" data-act="greset">Reset</button>` : ""}</div>
        <p class="muted small">${lines.length === 1 ? `${esc(layoutName(layout))} has room for one line.` : `${esc(layoutName(layout))} has room for ${lines.length} lines, top to bottom.`} A line with nothing to say takes no room: the ones below move up.</p>
        ${lines.map(slot).join("")}
        <h2>${faceIds.length ? "For the glance and every face" : "For day and night"}</h2>
        <div class="field"><label for="ghours">Time format</label><select id="ghours" class="pick wide" data-input="ghours">
          <option value="auto" ${g.hours === "auto" ? "selected" : ""}>Automatic${this._gpreview ? ` (${this._gpreview.twelve ? "12" : "24"}-hour here)` : ""}</option>
          <option value="12" ${g.hours === "12" ? "selected" : ""}>12-hour</option><option value="24" ${g.hours === "24" ? "selected" : ""}>24-hour</option></select></div>
        ${(this._gpreview?.twelve ?? g.hours === "12") ? `<div class="kv flat"><span>Show AM / PM<span class="sub">Small, beside the time</span></span>${sw("gampm", g.ampm, "Show AM / PM")}</div>` : ""}
        ${usesWeather || d.weather ? `<p class="muted small">Forecasts and live readings use the sources in Weather.</p>` : ""}
        ${calendarFields}
        ${dateFields}
        ${t.protocol === 11 ? `<p class="now muted">The thermostat firmware is a little older than this panel: the date's words and order and how dim the night is wait for its update.</p>` : ""}
        <p class="muted small">Automations can change the day's layout with the Glance layout entity. Night glance says which one is up.</p>
      </section>
      <section class="stage" aria-label="${face ? "The face as the Nest shows it" : "The glance as the Nest shows it"}">
        <span class="muted caps">On the Nest${face ? ` · ${esc(this._name(this._gface))} card, opened` : night ? " · at night" : ""}</span>
        <div class="bezel ${this._gview.far && !face ? "far" : ""}"><div class="screen ${night && n.dim ? "dim" : ""}" style="--lvl:${n.level / 100}">${this._glanceScreen()}</div></div>
        ${face ? "" : `<div class="segs" role="group" aria-label="How far away">${seg("gnear", !this._gview.far, "Close up")}${seg("gfar", this._gview.far, "Across the room")}</div>`}
        <button class="btn ghost" data-act="gtry" ${t.loaded ? "" : "disabled"}><ha-icon icon="mdi:eye-outline"></ha-icon>Try on the Nest</button>
        <span class="muted small center">Shows this ${face ? "face" : "glance"} on the Nest for 20 seconds, without saving it.</span>
      </section>
    </div>`;
  }

  // The lines being edited, made the layout's own on the first change.
  _glanceLine(i) {
    const { night, layout, chosen } = this._glanceEditing();
    if (!chosen[layout]) chosen[layout] = glanceLines(chosen, layout, night);
    return chosen[layout][i];
  }

  async _glanceTry() {
    const t = this._current;
    try {
      const result = await this._hass.callWS({
        type: "plumage/glance_try",
        entry_id: t.entry_id,
        glance: this._glanceSent(),
        night: this._glanceEditing().night,
      });
      this._flash(
        result.protocol != null && result.protocol < 11
          ? "Sent, but the Nest's firmware lacks the required card protocol. Update it on the Device tab."
          : "On the Nest for 20 seconds.",
      );
    } catch (err) {
      if (this._current?.entry_id !== t.entry_id || this._runtimeReload(err)) return;
      this._error = err?.message || String(err);
      this._render();
    }
  }

  _notifyTab() {
    const n = this._note;
    const yaml = [
      "action: plumage.notify",
      "data:",
      n.title ? `  title: ${n.title}` : null,
      `  message: ${n.message}`,
      n.camera ? `  camera: ${n.camera}` : null,
      n.sound ? `  sound: ${n.sound}` : null,
      `  timeout: ${n.timeout}`,
    ]
      .filter((l) => l != null)
      .join("\n");
    const d = this._draft;
    const old = d.alert_sound !== "chime" && this._current.protocol != null && this._current.protocol < LOCK_PROTOCOL;
    return `<div class="cols">
      <section class="card pad">
        <h2>Try a notification</h2>
        <p class="muted small">It shows on every Nest configured in Plumage. A press or a dismissal fires <code>plumage_notification</code>.</p>
        <div class="field"><label for="ntitle">Title</label><input id="ntitle" type="text" value="${esc(n.title)}" data-input="note" data-key="title"></div>
        <div class="field"><label for="nmsg">Message</label><input id="nmsg" type="text" value="${esc(n.message)}" data-input="note" data-key="message"></div>
        <div class="split">
          <div class="field">${this._entityField("camera", "camera", "Camera picture", n.camera)}</div>
          <div class="field narrowfield"><label for="nto">Shows for (s)</label><input id="nto" type="number" min="3" max="3600" value="${esc(n.timeout)}" data-input="note" data-key="timeout"></div>
        </div>
        <div class="field narrowfield"><label for="nsound">Sound</label>
          <select id="nsound" class="pick" data-input="note" data-key="sound"><option value="" ${n.sound ? "" : "selected"}>The Nest's own</option>${ALERT_SOUNDS.map(
            ([v, l]) => `<option value="${v}" ${v === n.sound ? "selected" : ""}>${esc(l)}</option>`,
          ).join("")}</select></div>
        <div class="actions"><button class="btn solid" data-act="send" ${n.message.trim() ? "" : "disabled"}>Send to the Nest</button>
          <button class="btn ghost" data-act="copy">Copy as automation action</button></div>
      </section>
      <section class="card pad">
        <h2>In an automation</h2>
        <pre><code>${esc(yaml)}</code></pre>
        <p class="muted small">Add <code>tag</code> to dismiss it later with <code>plumage.dismiss</code>. A camera that only streams (some Google Nest cameras) has no picture to send: use <code>image</code> with an image entity, such as a doorbell's last event.</p>
      </section>
      <section class="card pad">
        <h2>Sound on this Nest</h2>
        <p class="muted small">What a notification sounds like unless it says (<code>sound</code>).</p>
        ${ALERT_SOUNDS.map(
          ([k, label, sub]) => `<label class="opt ${d.alert_sound === k ? "on" : ""}">
          <input type="radio" name="alertsound" value="${k}" ${d.alert_sound === k ? "checked" : ""} data-input="alertsound">
          <span class="text"><span class="name">${esc(label)}</span><span class="sub">${esc(sub)}</span></span></label>`,
        ).join("")}
        ${old ? `<div class="banner warn inline">This feature needs newer thermostat firmware (Device tab).</div>` : ""}
      </section>
    </div>`;
  }

  _firmwareModel() {
    const t = this._current;
    const entity = t?.update && this._hass?.states[t.update];
    const attributes = entity?.attributes || {};
    const report = t?.firmware_update || null;
    const source = report || attributes;
    const held = this._firmwareSnapshots.get(t?.entry_id);
    if (!held || held.source !== source) this._firmwareSnapshots.set(t?.entry_id, { source, at: Date.now() });
    const elapsed = Math.max(0, (Date.now() - this._firmwareSnapshots.get(t?.entry_id).at) / 1000);
    const age = (field, timestamp) => {
      if (report) return Number.isFinite(report[field]) ? Math.max(0, report[field] + elapsed) : null;
      if (Number.isFinite(source[timestamp]) && source[timestamp] > 0 && source[timestamp] <= Date.now() / 1000 + 5) return Math.max(0, Date.now() / 1000 - source[timestamp]);
      return null;
    };
    const phases = ["idle", "downloading", "verifying", "installing", "restarting", "complete", "error", "interrupted"];
    const reportedPhase = phases.includes(source.phase) ? source.phase : null;
    const reportedActive = ["downloading", "verifying", "installing", "restarting"].includes(reportedPhase);
    const terminal = ["complete", "error", "interrupted"].includes(reportedPhase);
    const declaredBusy = source.in_progress === true || attributes.in_progress === true || Number.isFinite(attributes.in_progress);
    const progressAge = age("progress_age", "updated_at");
    const reportAge = age("report_age", "received_at");
    const publicationAge = age("publication_age", "reported_at");
    const contactAge = age("contact_age", "last_contact_at");
    const standardAge = age("standard_age", "standard_received_at");
    const standardBusy = declaredBusy && (!terminal || !report || report.standard_retained === false && standardAge != null && (reportAge == null || standardAge <= reportAge));
    const haConnected = this._hass?.connection?.connected !== false;
    const brokerConnected = report?.broker_connected !== false;
    // A retained progress record describes an earlier transfer. A newer live
    // updater state can end it, or report a new update before its first phase.
    const recentUpdater = report?.progress_supported === true && report.progress_retained === false && brokerConnected && publicationAge != null && publicationAge <= 45 && reportAge != null && reportAge <= 35;
    const historical = report?.historical === true && !recentUpdater;
    const newerIdleState = historical && report?.standard_retained === false && source.in_progress === false && standardAge != null && reportAge != null && standardAge <= reportAge;
    const history = terminal || reportedActive && newerIdleState;
    const phase = terminal && standardBusy || reportedActive && newerIdleState ? null : reportedPhase;
    const active = ["downloading", "verifying", "installing", "restarting"].includes(phase);
    const busy = standardBusy || active;
    const number = (value) => Number.isFinite(value) && value >= 0 ? value : null;
    const historyBytes = number(source.bytes_received);
    const historyTotal = number(source.total_bytes);
    const bytes = history && !active ? null : historyBytes;
    const total = history && !active ? null : historyTotal;
    const reportedPercent = number(source.download_percent);
    const percent = total > 0 && bytes != null ? bytes <= total ? bytes / total * 100 : null : !history && reportedPercent != null && reportedPercent < 100 ? reportedPercent : null;
    const richOnline = typeof report?.online === "boolean" ? report.online : null;
    const offline = recentUpdater ? false : richOnline != null ? !richOnline : entity?.state === "unavailable";
    const request = this._firmwareRequests.get(t?.entry_id);
    if (request) {
      const changedAfterRequest = Number.isFinite(source.updated_at) && source.updated_at >= request.at / 1000 - 1 && source.updated_at !== request.baseline;
      const liveStandardBusy = standardBusy && report?.standard_retained === false && standardAge != null && standardAge <= 35;
      if (liveStandardBusy || !historical && (active || busy && !phase || terminal && changedAfterRequest)) {
        this._firmwareRequests.delete(t.entry_id);
      } else if (request.state === "waiting" && Date.now() - request.at >= 30000) request.state = "unconfirmed";
    }
    const pending = this._firmwareRequests.get(t?.entry_id);
    const labels = { downloading: "Downloading firmware", verifying: "Checking the package", installing: "Installing firmware", restarting: "Waiting for restart", error: "Last update failed", interrupted: "Last update interrupted" };
    const installed = source.installed_version || attributes.installed_version;
    const latest = source.latest_version || attributes.latest_version;
    const sameVersion = (a, b) => typeof a === "string" && typeof b === "string" && a.length > 0 && b.length > 0 && a.replace(/^v/, "") === b.replace(/^v/, "");
    const versionsMatch = sameVersion(installed, latest);
    const canInstall = entity?.state === "on" && !versionsMatch;
    const installedSummary = installed ? `${installed} installed${versionsMatch ? " · up to date" : ""}` : "Installed version not reported";
    const idleSummary = canInstall ? `${latest || "New firmware"} available` : installedSummary;
    let summary = busy ? labels[phase] || "Update in progress · waiting for its first phase" : labels[phase] || idleSummary;
    if (!busy && reportedPhase === "complete" && !installed) summary = "Previous update reported complete";
    if (offline || !haConnected || !brokerConnected || historical && (!history || contactAge == null || contactAge > 60)) summary = `Last reported: ${summary}`;
    if (pending?.state === "waiting") summary = "Update requested · awaiting device confirmation";
    if (pending?.state === "unconfirmed") summary = "Update request not yet confirmed";
    if (pending?.state === "failed") summary = "Update request could not be sent";
    let contact = "";
    if (!haConnected) contact = "Home Assistant connection lost. Showing the last received status.";
    else if (!brokerConnected) contact = "MQTT connection lost. Showing the last received status.";
    else if (offline) contact = phase === "restarting" ? "Waiting for the Nest to reconnect after the reported restart." : "The Nest is offline. Its installed version is the last reported value.";
    else if (this._firmwarePollErrors.has(t?.entry_id)) contact = "Live status refresh is temporarily unavailable.";
    else if (historical && active) contact = "This update phase is from a saved report; current progress has not been confirmed.";
    else if (phase === "downloading" && progressAge != null && progressAge >= 30) contact = contactAge != null && contactAge <= 15 ? `No new download progress for ${firmwareAge(progressAge)}. The Nest is still reporting.` : `No new download progress for ${firmwareAge(progressAge)}. Waiting for another device report.`;
    return { t, entity, attributes, report, source, phase, reportedPhase, busy, history, historyBytes, historyTotal, installed, latest, bytes, total, percent, historical, progressAge, reportAge, publicationAge, contactAge, summary, contact, pending, canInstall, disconnected: !haConnected || !brokerConnected || offline };
  }

  _firmwareProgress(model = this._firmwareModel()) {
    const { phase, bytes, total, percent, pending } = model;
    const descriptions = {
      downloading: "Download progress comes from the bytes received by this Nest.",
      verifying: "The downloaded package is being checked.",
      installing: "Waiting for the installer to report completion.",
      restarting: "Restart requested. Waiting for the Nest to report again.",
      complete: "The earlier update reported completion.",
      interrupted: "The previous update was interrupted.",
      error: "The previous update reported an error.",
    };
    const ages = [];
    if (model.progressAge != null && model.reportedPhase !== "idle") ages.push(`${model.history ? "Update recorded" : "Last progress"} ${firmwareAge(model.progressAge)} ago`);
    if (model.publicationAge != null) ages.push(`Update report ${firmwareAge(model.publicationAge)} ago`);
    if (model.reportAge != null) ages.push(`Received by Home Assistant ${firmwareAge(model.reportAge)} ago`);
    const historyCounts = model.historyBytes != null ? `${firmwareBytes(model.historyBytes)}${model.historyTotal > 0 ? ` of ${firmwareBytes(model.historyTotal)}` : " received"}` : "";
    const completionMismatch = model.reportedPhase === "complete" && model.source.target_version && model.installed && model.source.target_version.replace(/^v/, "") !== model.installed.replace(/^v/, "");
    const historyDetail = completionMismatch ? `The saved completion report names ${model.source.target_version}. The reported installed version is ${model.installed}; installation of that target is not confirmed.` : model.source.detail || descriptions[model.reportedPhase] || "The last update phase is no longer active.";
    // Read the existing disclosure before either a partial or full redraw.
    const shownHistory = this.shadowRoot?.querySelector("[data-firmware-history]");
    const historyOpen = shownHistory?.dataset.entry === model.t.entry_id ? shownHistory.open : ["error", "interrupted"].includes(model.reportedPhase) && !model.busy && !pending;
    const history = model.history ? `<details class="firmware-history" data-firmware-history data-entry="${esc(model.t.entry_id)}" ${historyOpen ? "open" : ""}><summary>Previous update details${model.source.target_version ? ` · ${esc(model.source.target_version)}` : ""}</summary><div class="firmware-progress ${model.reportedPhase === "error" ? "is-error" : ""}"><p class="firmware-detail">${esc(String(historyDetail).slice(0, 1024))}</p>${historyCounts ? `<p class="firmware-age muted">Download: ${esc(historyCounts)}</p>` : ""}${ages.length ? `<p class="firmware-age muted">${ages.map(esc).join(" · ")}</p>` : ""}</div></details>` : "";
    if (!model.busy && !pending) return `${model.contact ? `<p class="firmware-age muted">${esc(model.contact)}</p>` : ""}${history}`;
    const showDownload = phase === "downloading";
    const displayPercent = percent != null ? percent < 100 ? Math.floor(percent * 10) / 10 : percent : null;
    const downloadLabel = displayPercent != null ? `${displayPercent.toFixed(1).replace(/\.0$/, "")}% downloaded` : bytes != null ? "Total size unreported" : "Waiting for download size";
    const phaseMeter = ["verifying", "installing", "restarting"].includes(phase) || model.busy && !phase;
    const meterLabel = phaseMeter ? { verifying: "Package verification", installing: "Firmware installation", restarting: "Restart and reconnect" }[phase] || "Firmware update" : "Firmware download";
    const counts = bytes != null ? `${firmwareBytes(bytes)}${total > 0 ? ` of ${firmwareBytes(total)}` : " received"}` : "";
    const detail = pending?.state === "waiting" ? "Waiting for the Nest to acknowledge the update request." : pending?.state === "unconfirmed" ? "The Nest has not confirmed the request. No installation is assumed." : pending?.state === "failed" ? pending.detail : !model.history && model.source.detail || descriptions[phase] || (model.busy ? "The updater is running; its current phase has not been reported yet." : "");
    const currentAges = model.history ? [] : [...ages];
    if (model.contactAge != null) currentAges.push(`Device contact ${firmwareAge(model.contactAge)} ago`);
    const tone = pending?.state === "failed" ? "is-error" : model.contact ? "is-waiting" : "";
    return `<div class="firmware-progress ${tone}">
      ${showDownload || phaseMeter ? `<div class="firmware-download-head"><span>${meterLabel}${model.historical && !model.history ? " · last reported" : ""}</span><strong class="mono">${phaseMeter ? "In progress" : esc(downloadLabel)}</strong></div><progress class="firmware-download" max="100" ${!phaseMeter && percent != null ? `value="${percent}"` : ""} aria-label="${meterLabel}" aria-valuetext="${phaseMeter ? "Completion percentage is not reported" : esc(downloadLabel)}"></progress>${counts ? `<p class="firmware-bytes mono">${esc(counts)}${phaseMeter ? " downloaded" : ""}</p>` : ""}` : ""}
      ${detail ? `<p class="firmware-detail">${esc(String(detail).slice(0, 1024))}</p>` : ""}
      ${phaseMeter ? '<span class="firmware-phase-note"><span class="firmware-phase-pulse" aria-hidden="true"></span>Waiting for the next update report</span>' : ""}
      ${model.contact ? `<p class="firmware-contact">${esc(model.contact)}</p>` : ""}
      ${currentAges.length ? `<p class="firmware-age muted">${currentAges.map(esc).join(" · ")}</p>` : ""}
    </div>${history}`;
  }

  _refreshFirmwareProgress() {
    if (!this.isConnected || document.hidden || this._tab !== "device" || !this._current) return;
    const container = this.shadowRoot.querySelector("[data-firmware-progress]");
    if (!container) return;
    const model = this._firmwareModel();
    const markup = this._firmwareProgress(model);
    if (container._firmwareMarkup !== markup) {
      const historyOpen = container.querySelector("[data-firmware-history]")?.open;
      container.innerHTML = markup;
      if (typeof historyOpen === "boolean") {
        const history = container.querySelector("[data-firmware-history]");
        if (history) history.open = historyOpen;
      }
      container._firmwareMarkup = markup;
    }
    const summary = this.shadowRoot.querySelector("[data-firmware-summary]");
    if (summary && summary.textContent !== model.summary) summary.textContent = model.summary;
    const busy = model.busy || model.pending?.state === "waiting" || model.pending?.in_flight;
    for (const button of this.shadowRoot.querySelectorAll("[data-firmware-check]")) button.disabled = !!(busy || model.disconnected);
    for (const button of this.shadowRoot.querySelectorAll("[data-firmware-install]")) button.disabled = !!(busy || model.disconnected || !model.canInstall);
  }

  _firmwareUpdateRow() {
    const model = this._firmwareModel();
    if (!model.entity && !model.report) return "";
    const check = own(model.t, "button", "check_update");
    const available = model.canInstall;
    const busy = model.busy || model.pending?.state === "waiting" || model.pending?.in_flight;
    return `<div class="firmware-update"><div class="actions" role="group" aria-label="Thaw firmware actions">${check ? `<button class="btn ghost" data-act="check" data-firmware-check ${busy || model.disconnected ? "disabled" : ""}>Check for updates</button>` : ""}${available || busy ? `<button class="btn solid" data-act="install" data-firmware-install ${busy || model.disconnected || !model.canInstall ? "disabled" : ""}>Install</button>` : model.t.update ? `<button class="btn ghost" data-act="more" data-id="${esc(model.t.update)}">Details</button>` : ""}</div><p class="small muted" data-firmware-summary role="status" aria-live="polite">${esc(model.summary)}</p><div data-firmware-progress>${this._firmwareProgress(model)}</div></div>`;
  }

  async _installFirmware() {
    const model = this._firmwareModel();
    const t = this._current;
    if (!t?.update || !model.canInstall || model.busy || model.disconnected || model.pending?.state === "waiting" || model.pending?.in_flight) return;
    const request = { at: Date.now(), baseline: model.source.updated_at, state: "waiting", in_flight: true };
    this._firmwareRequests.set(t.entry_id, request);
    this._refreshFirmwareProgress();
    try {
      await this._hass.callService("update", "install", { entity_id: t.update });
      request.in_flight = false;
      this._refreshFirmwareProgress();
      this._statusAt = 0;
      this._pollStatus();
    } catch (error) {
      this._firmwareRequests.set(t.entry_id, { at: Date.now(), baseline: model.source.updated_at, state: "failed", detail: error?.message || String(error) });
      this._refreshFirmwareProgress();
    }
  }

  _wiringModel() {
    const t = this._current;
    const hardware = t.hardware || {};
    const hidden = t.thermostat_role === "controller_only"
      || this._hass?.states?.[t.role_switch]?.state === "off"
      || hardware.backplate_attached === false || hardware.hvac_wiring_detected === false;
    const layout = [
      ["Y1", 0, 0], ["Y2", 0, 1], ["G", 0, 2], ["O/B", 0, 3], ["Rc", 0, 4],
      ["W1", 1, 0], ["W2/Aux", 1, 1], ["C", 1, 2], ["*", 1, 3], ["Rh", 1, 4],
    ];
    const aliases = { Y1: "Y1", Y2: "Y2", G: "G", OB: "O/B", "O/B": "O/B", RC: "Rc",
      W1: "W1", W2: "W2/Aux", AUX: "W2/Aux", "W2/AUX": "W2/Aux", C: "C", "*": "*", RH: "Rh" };
    const pins = hardware.hardware_evidence?.native_hvac_pins;
    const qualified = !hidden && hardware.backplate_attached === true && hardware.hvac_wiring_detected === true;
    const tokens = qualified && typeof pins === "string" && pins.length <= 192
      ? pins.split(",").map((pin) => pin.trim()).filter(Boolean) : [];
    const valid = tokens.length > 0 && tokens.length <= 16 && tokens.every((pin) => /^[a-z0-9/*-]{1,12}$/i.test(pin));
    const reported = valid ? [...new Set(tokens.map((pin) => aliases[pin.toUpperCase()] || pin))] : [];
    const known = new Set(layout.map(([label]) => label));
    // Native pin names are reported labels. Raw diagnostic masks use a separate,
    // undocumented encoding and must never be decoded into guessed terminals.
    return { hidden, qualified, layout, reported,
      diagram: valid && reported.every((label) => known.has(label)) };
  }

  _wiringSection(model = this._wiringModel()) {
    if (model.hidden || !model.qualified) return "";
    if (!model.diagram) return `<p class="muted small wiring-unavailable">${model.reported.length
      ? `Last reported connections: ${model.reported.map(esc).join(", ")}` : "Terminal names have not been reported."}</p>`;
    const detected = new Set(model.reported);
    const labels = model.layout.map(([label]) => label).filter((label) => detected.has(label));
    const colors = {
      Y1: ["yellow", "#e9c524", "#fff4a3"], Y2: ["dark-yellow", "#cba820", "#fce281"],
      G: ["green", "#32984b", "#9fe3ac"], "O/B": ["orange", "#e27a26", "#ffc786"],
      Rc: ["red", "#cc3e3e", "#f49d96"], Rh: ["red", "#cc3e3e", "#f49d96"],
      W1: ["white", "#f4f3e9", "#ffffff"], "W2/Aux": ["brown", "#8b5738", "#d6a17e"],
      C: ["blue", "#268fbf", "#8cdef7"], "*": ["purple", "#8c69bb", "#cbb1f1"],
    };
    const sockets = [
      [[348, 443], [315, 527], [305, 618], [317, 709], [352, 791]],
      [[893, 444], [924, 528], [934, 618], [920, 709], [886, 791]],
    ];
    const text = [
      [[256, 378, 37], [207, 486, 18], [198, 618, 0], [213, 750, -18], [266, 854, -37]],
      [[989, 378, -37], [1034, 486, -18], [1043, 618, 0], [1030, 750, 18], [975, 854, 37]],
    ];
    const description = `Last reported connections on ${this._thermostatName()}: ${labels.join(", ")}. Conventional colors.`;
    return `<figure class="wiring-diagram"><div class="wiring-illustration"><img class="wiring-base-image" src="/plumage_static/images/nest-wiring-base.png" width="1254" height="1254" alt=""><svg viewBox="0 0 1254 1254" role="img" aria-label="${esc(description)}">
      ${model.layout.map(([label, side, index]) => {
        const [x, y] = sockets[side][index], [tx, ty, rotation] = text[side][index];
        const on = detected.has(label), [category, color, highlight] = colors[label];
        const path = `M ${side ? 645 : 595} ${550 + index * 33} C ${side ? 730 : 510} ${550 + index * 33} ${side ? 820 : 420} ${y} ${x} ${y}`;
        return `<g class="wiring-terminal" data-terminal="${esc(label)}" data-detected="${on}"${on ? ` data-wire-color="${category}"` : ""}>
          ${on ? `<g class="wiring-wire">
            <path class="wiring-wire-shadow" d="${path}"/>
            <path class="wiring-lead" d="${path}" style="stroke:${color}"/>
            <path class="wiring-wire-highlight" d="${path}" style="stroke:${highlight}" transform="translate(0 -3)"/>
          </g>` : ""}
          <text class="wiring-terminal-label" transform="rotate(${rotation} ${tx} ${ty})" x="${tx}" y="${ty + (label === "W2/Aux" ? -9 : 18)}" text-anchor="middle">${label === "W2/Aux" ? `<tspan x="${tx}">W2</tspan><tspan x="${tx}" dy="43">AUX</tspan>` : esc(label)}</text>
        </g>`;
      }).join("")}
    </svg></div><figcaption>Last reported connections<span class="wiring-labels">${labels.map((label) => `<span style="--wire-color:${colors[label][1]}"><i aria-hidden="true"></i>${esc(label)}</span>`).join("")}</span><span class="wiring-color-note">Conventional colors</span></figcaption></figure>`;
  }

  _hardwareSection() {
    const hardware = this._current.hardware || {};
    const evidence = hardware.hardware_evidence || {};
    const facts = [
      ["backplate_attached", "Physical backplate", (value) => value === true ? "Attached" : value === false ? "Detached" : "Unknown"],
      ["hvac_wiring_detected", "HVAC wiring detected", (value) => value === true ? "Wires detected" : "Not reported"],
      ["equipment_type", "Reported equipment type", (value) => typeof value === "string" && value ? value.replaceAll("_", " ") : "Unknown"],
      ["backplate_input_voltage", "Backplate input voltage", (value) => typeof value === "number" && Number.isFinite(value) ? `${value.toFixed(2)} V` : "Unknown"],
      ["usb_power", "USB input power", (value) => value === true ? "VBUS detected" : value === false ? "VBUS not detected" : "Unknown"],
    ];
    const wiring = this._wiringModel();
    return `<section class="card pad device-hardware"><h2>Reported hardware</h2>
      ${facts.filter(([key]) => key !== "hvac_wiring_detected" || !wiring.hidden).map(([key, label, format]) => {
        const detail = evidence[key] || {};
        const source = [detail.source, detail.reason].filter((value) => typeof value === "string" && value).join(" · ");
        return `<div class="kv"><span>${label}${source ? `<span class="sub">${esc(source)}</span>` : ""}</span><span>${esc(format(hardware[key]))}</span></div>${key === "hvac_wiring_detected" ? this._wiringSection(wiring) : ""}`;
      }).join("")}
      <p class="muted small">Home Assistant cards and thermostat controls remain available together, including when this Nest controls another room.</p>
    </section>`;
  }

  _thermostatTab() {
    const t = this._current;
    const protocol =
      t.protocol == null
        ? "Not reported yet"
        : t.protocol >= t.needs
          ? `${t.protocol} · matches`
          : `${t.protocol} · needs ${t.needs}`;
    const updateRow = this._firmwareUpdateRow();
    const device = t.device_id ? `/config/devices/device/${t.device_id}` : null;
    return `<div class="cols device-workspace">
      <section class="card pad device-identity">
        <h2>${device ? `<a href="${esc(device)}" data-act="nav" data-href="${esc(device)}">${esc(this._thermostatName())}</a>` : esc(this._thermostatName())}</h2>
        ${this._nameField("devname")}
        <div class="kv"><span class="muted">Serial</span><span>${esc(t.serial)}</span></div>
        <div class="kv"><span class="muted">IP address</span><span class="mono">${esc(t.ip_address || "Not reported")}</span></div>
        <div class="kv"><span class="muted">MAC address</span><span class="mono">${esc(t.mac_address || "Not reported")}</span></div>
        <div class="kv"><span class="muted">Thaw firmware<span class="sub">Installed on this Nest</span></span><span class="mono">${esc(this._build() || "Not reported")}</span></div>
        ${updateRow}
        <div class="kv"><span class="muted">Nest software<span class="sub">nlclient</span></span><span>${esc(t.sw_version || "–")}</span></div>
        <div class="kv"><span class="muted">Card protocol</span><span class="${t.protocol != null && t.protocol < t.needs ? "badtext" : ""}">${esc(protocol)}</span></div>
        <div class="kv"><span class="muted"><a href="/config/integrations/integration/plumage" data-act="nav" data-href="/config/integrations/integration/plumage">Plumage</a><span class="sub">Integration and bundled editor</span></span><span>${esc(t.version || "–")}</span></div>
        <p class="muted small">Use Plumage for cards, display and notifications. The Home Assistant device page exposes this Nest’s reported sensors and entities for automations and diagnostics.</p>
        ${this._pairedSensors()}
        ${this._settingsSection()}
      </section>
      ${this._hardwareSection()}
      ${this._role()}
    </div>`;
  }

  _renderRemoval() {
    // Background polls leave an open review alone; its own async response can
    // update it without discarding the editor's draft or scroll position.
    this._userEventDepth += 1;
    try { this._render(); }
    finally { this._userEventDepth -= 1; }
  }

  async _openRemoveThermostat() {
    const entry = this._current;
    if (!entry || entry.receiver_only || this._isBeaconManager(entry) || this._removal?.busy || this._hass.user?.is_admin === false) return;
    const removal = this._removal = { entry_id: entry.entry_id, serial: entry.serial,
      name: entry.name || entry.title || "Nest Thermostat", dirty: this._dirty,
      busy: true, removing: false, preview: null, error: "" };
    this._renderRemoval();
    try {
      const preview = await this._hass.callWS({ type: "plumage/remove_thermostat", action: "preview", entry_id: removal.entry_id });
      if (this._removal !== removal) return;
      if (preview?.entry_id !== removal.entry_id || preview?.serial !== removal.serial
          || !Array.isArray(preview.devices) || !Array.isArray(preview.entities)
          || typeof preview.confirmationToken !== "string" || !preview.confirmationToken)
        throw new Error("The removal details did not match the selected Nest. Nothing was removed.");
      removal.preview = preview;
      removal.name = preview.name || removal.name;
    } catch (error) {
      if (this._removal === removal) removal.error = error?.message || String(error);
    } finally {
      if (this._removal === removal) {
        removal.busy = false;
        this._renderRemoval();
      }
    }
  }

  _closeRemoveThermostat() {
    if (this._removal?.removing) return;
    this._removal = null;
    this._renderRemoval();
  }

  async _removeThermostat() {
    const removal = this._removal;
    if (!removal || removal.busy || !removal.preview || removal.removing || removal.error) return;
    if (this._current?.entry_id !== removal.entry_id || this._current?.serial !== removal.serial) {
      removal.error = "The selected Nest changed. Close this review and choose the thermostat again.";
      this._renderRemoval();
      return;
    }
    removal.busy = removal.removing = true;
    removal.error = "";
    this._renderRemoval();
    try {
      const result = await this._hass.callWS({ type: "plumage/remove_thermostat", action: "remove",
        entry_id: removal.entry_id, serial: removal.serial, confirmationToken: removal.preview.confirmationToken });
      if (result?.removed !== true || result.serial !== removal.serial)
        throw new Error("Home Assistant did not confirm removal. Refresh the removal details before trying again.");
      this._settingsRevision = (this._settingsRevision || 0) + 1;
      this._statusEpoch += 1;
      this._liveStatus.clear();
      this._thermostats = this._thermostats.filter((entry) => entry.entry_id !== removal.entry_id);
      this._index = 0;
      this._removal = null;
      this._error = "";
      this._notice = `${removal.name} was removed from Home Assistant.`;
      this._gpreview = null;
      this._gkey = "";
      this._reset();
      this._renderRemoval();
      await this._load(true);
      const address = new URL(window.location.href);
      address.searchParams.delete("entry");
      address.searchParams.delete("section");
      if (this._current?.entry_id) address.searchParams.set("entry", this._current.entry_id);
      history.replaceState(null, "", address);
    } catch (error) {
      if (this._removal === removal) removal.error = error?.message || String(error);
      else this._error = error?.message || String(error);
    } finally {
      if (this._removal === removal) removal.busy = removal.removing = false;
      this._renderRemoval();
    }
  }

  _removalDialog() {
    const removal = this._removal;
    if (!removal) return "";
    const preview = removal.preview;
    const counts = preview ? { devices: preview.devices.length, entities: preview.entities.length } : null;
    const busy = removal.busy ? "disabled" : "";
    return `<div class="scrim" data-act="cancel-remove-thermostat"></div>
      <div class="dialog removal-dialog" role="alertdialog" aria-modal="true" aria-labelledby="removal-title" aria-busy="${removal.busy}">
        <div class="head"><h2 id="removal-title">Remove ${esc(removal.name)}?</h2>
          <button class="icon" data-act="cancel-remove-thermostat" aria-label="Close removal review" ${removal.removing ? "disabled" : ""}><ha-icon icon="mdi:close"></ha-icon></button></div>
        <p class="small">Nest serial: <span class="mono">${esc(removal.serial)}</span></p>
        ${counts ? `<p>This removes <strong>${counts.devices} device${counts.devices === 1 ? "" : "s"}</strong> and <strong>${counts.entities} entit${counts.entities === 1 ? "y" : "ies"}</strong> associated with this Nest, including its Plumage configuration and MQTT records.</p>` : ""}
        <p class="muted small">Thaw and the Nest’s saved Wi-Fi settings remain installed. Other Nests, shared Bluetooth devices and people are kept.</p>
        ${removal.dirty ? '<p class="muted small">Unsaved changes for this Nest will be discarded if you remove it.</p>' : ""}
        ${removal.busy ? `<p class="removal-activity" role="status"><ha-icon class="theme-spinner" icon="mdi:loading" aria-hidden="true"></ha-icon>${removal.removing ? "Removing this Nest from Home Assistant…" : "Checking this Nest’s Home Assistant records…"}</p>` : ""}
        ${removal.error ? `<p class="badtext" role="alert">${esc(removal.error)}</p>` : ""}
        <div class="actions"><span class="grow"></span>
          <button class="btn text" data-act="cancel-remove-thermostat" ${removal.removing ? "disabled" : ""}>Cancel</button>
          ${preview && !removal.error ? `<button class="btn solid danger" data-act="confirm-remove-thermostat" ${busy}>Remove thermostat</button>` : !removal.busy ? '<button class="btn ghost" data-act="remove-thermostat">Refresh removal details</button>' : ""}
        </div>
      </div>`;
  }

  _receiverTab() {
    const t = this._current;
    const href = t.device_id ? `/config/devices/device/${t.device_id}` : null;
    return `<div class="deck device-workspace"><section class="card pad"><h2>${esc(t.name || t.title)}</h2>
      <div class="kv"><span>Receiver</span><span>${esc(t.model)}</span></div>
      <div class="kv"><span>Bluetooth address</span><span class="mono">${esc(t.mac_address)}</span></div>
      <p class="muted small">Assign this receiver to its physical area on its Home Assistant device page. Approved beacon identities are shared with all Plumage receivers.</p>
      ${href ? `<a class="btn ghost" href="${esc(href)}" data-act="nav" data-href="${esc(href)}">Home Assistant receiver device</a>` : ""}</section>${this._beaconShortcut()}</div>`;
  }

  _beaconManagerTab() {
    return `<div class="deck beacon-manager-workspace">${this._beaconsSection()}</div>`;
  }

  _phoneSetupView(view) {
    const stages = ["starting", "advertising", "pairing", "waiting_for_match", "matched", "added", "error", "expired", "cancelled"];
    const session = view?.session;
    return {
      available: view?.available === true,
      enrollers: (Array.isArray(view?.enrollers) ? view.enrollers : []).filter((item) => typeof item.source_id === "string").map((item) => ({
        source_id: item.source_id, title: typeof item.title === "string" ? item.title : "Pairing receiver",
        available: item.available === true, status: typeof item.status === "string" ? item.status : "unavailable",
      })),
      session: session && typeof session.token === "string" ? {
        token: session.token, name: typeof session.name === "string" ? session.name : "iPhone",
        status: stages.includes(session.status) ? session.status : "error",
        expires_at: Number.isFinite(session.expires_at) ? session.expires_at : null,
        last_seen: Number.isFinite(session.last_seen) ? session.last_seen : null,
        error: typeof session.error === "string" ? session.error : null,
        receiver: session.receiver && typeof session.receiver.source_id === "string"
          ? { source_id: session.receiver.source_id, title: typeof session.receiver.title === "string" ? session.receiver.title : "Pairing receiver" } : null,
        ha_devices: (Array.isArray(session.ha_devices) ? session.ha_devices : []).filter((device) => typeof device.id === "string" && device.id)
          .map((device) => ({ id: device.id, name: typeof device.name === "string" ? device.name : "iPhone" })),
      } : null,
    };
  }

  _phoneSessionActive(session = this._phoneSetup?.session) {
    return ["starting", "advertising", "pairing", "waiting_for_match", "matched"].includes(session?.status);
  }

  _openPhoneSetup() {
    if (!this._isBeaconManager()) return;
    if (this._phoneOpen) return;
    this._phoneEpoch += 1;
    this._phoneOpen = true;
    this._phoneEntryId = this._current.entry_id;
    this._phoneSetup = null;
    this._phoneNotice = "";
    this._phoneSource = null;
    this._render();
    this._phoneAction("status");
  }

  _cancelPhoneSession(entryId, token) {
    if (entryId && token) this._hass?.callWS({ type: "plumage/phones", entry_id: entryId, action: "cancel", token }).catch(() => {});
  }

  _closePhoneSetup(render = true) {
    const session = this._phoneSetup?.session;
    if (session?.status !== "added") this._cancelPhoneSession(this._phoneEntryId, session?.token);
    this._phoneEpoch += 1;
    this._phoneOpen = false;
    this._phoneSetup = null;
    this._phoneBusy = false;
    this._phonePolling = false;
    this._phoneEntryId = null;
    this._phoneName = "iPhone";
    this._phoneSource = null;
    this._phoneNotice = "";
    if (render) this._render();
  }

  _pollPhoneSetup() {
    if (!this._phoneOpen || (this._phoneSetup?.session && !this._phoneSessionActive()) || this._phoneBusy || this._phonePolling || document.hidden
      || this._hass?.connection?.connected === false || this._current?.entry_id !== this._phoneEntryId
      || Date.now() - this._phoneStatusAt < 1800) return;
    this._phoneAction("status");
  }

  async _phoneAction(action) {
    if (!this._phoneOpen || this._current?.entry_id !== this._phoneEntryId
      || this._phoneBusy || action === "status" && this._phonePolling) return;
    const entryId = this._phoneEntryId, epoch = this._phoneEpoch;
    const token = this._phoneSetup?.session?.token;
    const enrollers = (this._phoneSetup?.enrollers || []).filter((item) => item.available);
    const enroller = enrollers.find((item) => item.source_id === this._phoneSource) || enrollers[0];
    const name = this._phoneName.trim();
    if (action === "start" && (!name || !this._phoneSetup?.available || !enroller)) return;
    if (["enroll", "cancel"].includes(action) && !token) return;
    if (action === "enroll" && this._phoneSetup.session.status !== "matched") return;
    const request = ++this._phoneRequest;
    if (action === "status") this._phonePolling = true;
    else this._phoneBusy = true;
    this._phoneNotice = "";
    this._phoneStatusAt = Date.now();
    if (action !== "status") this._refreshBeacons();
    try {
      const result = await this._hass.callWS({ type: "plumage/phones", entry_id: entryId, action,
        ...(action === "start" ? { name, source_id: enroller.source_id } : token ? { token } : {}) });
      const view = this._phoneSetupView(result.phone_setup);
      if (epoch !== this._phoneEpoch || !this._phoneOpen) {
        if (action === "start") this._cancelPhoneSession(entryId, view.session?.token);
        return;
      }
      if (request !== this._phoneRequest) return;
      this._phoneSetup = view;
      if (action === "cancel") this._phoneSetup.session = null;
      if (result.beacons && this._current?.entry_id === entryId) {
        this._current.beacons = result.beacons;
        this._beaconStatusAt.set(entryId, Date.now());
      }
    } catch (_) {
      if (epoch === this._phoneEpoch && request === this._phoneRequest) this._phoneNotice = "The iPhone setup request could not be completed. Check the receiver and try again.";
    } finally {
      if (epoch === this._phoneEpoch) {
        if (action === "status") this._phonePolling = false;
        else this._phoneBusy = false;
        if (request === this._phoneRequest) this._refreshBeacons();
      }
    }
  }

  _phoneSetupForm() {
    const setup = this._phoneSetup, session = setup?.session;
    const enrollers = (setup?.enrollers || []).filter((item) => item.available);
    const selected = enrollers.find((item) => item.source_id === this._phoneSource) || enrollers[0];
    const remaining = Number.isFinite(session?.expires_at) ? Math.max(0, Math.ceil(session.expires_at - Date.now() / 1000)) : null;
    const active = this._phoneSessionActive(session);
    const pairing = ["starting", "advertising", "pairing"].includes(session?.status);
    const ended = active && remaining === 0;
    const disconnected = this._hass?.connection?.connected === false;
    const status = {
      starting: "Starting the pairing receiver…", advertising: "Waiting for your iPhone to pair.",
      pairing: "Pairing is in progress. Accept the pairing request on your iPhone.",
      waiting_for_match: "Pairing accepted. Waiting for a private Bluetooth broadcast to match this phone.",
      matched: "A fresh Bluetooth broadcast matched this phone’s private identity.", added: "iPhone added to Home Assistant.",
      expired: "The pairing window expired. Start again when your iPhone is ready.",
      cancelled: "Pairing cancelled.", error: "The receiver could not complete iPhone pairing.",
    };
    const button = (action, label, disabled = false) => `<button class="btn ghost" data-act="phone-action" data-phone-action="${action}"${disabled || this._phoneBusy ? " disabled" : ""}>${label}</button>`;
    return `<div class="phone-setup"><div class="beacon-heading"><h3>Add iPhone</h3><button class="btn text" data-act="phone-close">${session?.status === "added" ? "Done" : "Close"}</button></div>
      <p class="muted small">Pair your own iPhone once to recognize its private Bluetooth identity across address changes. No Apple account, key entry or additional integration is needed.</p>
      ${this._phoneNotice ? `<p class="badtext small" role="status">${esc(this._phoneNotice)}</p>` : ""}
      ${!session ? `${!setup ? '<p class="muted small">Checking pairing receivers…</p>' : ""}
        <div class="phone-setup-fields"><label class="field"><span>Phone name</span><input type="text" maxlength="64" value="${esc(this._phoneName)}" data-input="phone-name" autocomplete="off"></label>
        ${enrollers.length > 1 ? `<label class="field"><span>Pairing receiver</span><select class="pick wide" data-input="phone-source">${enrollers.map((item) => `<option value="${esc(item.source_id)}"${item === selected ? " selected" : ""}>${esc(item.title)}</option>`).join("")}</select></label>` : ""}</div>
        ${selected ? `<p class="muted small">Pairing receiver: ${esc(selected.title)}. The pairing window lasts 120 seconds.</p>` : setup ? '<p class="muted small">A pairing-capable receiver is required. Passive Bluetooth listeners can receive this phone after enrollment, but cannot pair it.</p>' : ""}
        <div class="actions">${button("start", "Start pairing", !setup?.available || !selected || !this._phoneName.trim() || disconnected)}${setup && !selected ? button("status", "Check receiver availability", disconnected) : ""}</div>`
        : `<p class="small" role="status">${esc(ended ? "The setup window ended. Waiting for the receiver’s final status." : status[session.status] || status.error)}</p>
          ${session.error ? `<p class="badtext small">${esc(session.error)}</p>` : ""}
          ${active ? `${pairing ? '<p class="small">On your iPhone, open <strong>Settings → Bluetooth</strong>, tap <strong>Plumage iPhone</strong>, and accept the system pairing request.</p>' : '<p class="small">Pairing completed. Keep the phone near a listening receiver while Plumage waits for a fresh matching broadcast.</p>'}
            ${session.receiver?.title ? `<p class="muted small">Pairing receiver: ${esc(session.receiver.title)}.</p>` : ""}
            ${remaining !== null ? `<p class="muted small">${pairing ? "Pairing" : "Recognition"} window: ${remaining}s remaining.</p>` : ""}
            ${disconnected ? '<p class="muted small">Home Assistant is disconnected. The receiver’s pairing window closes automatically.</p>' : ""}` : ""}
          ${session.status === "matched" ? `<div class="actions">${button("enroll", "Add to Home Assistant", ended || disconnected)}${button("cancel", "Cancel")}</div>`
            : active ? `<div class="actions">${button("cancel", "Cancel pairing")}</div>`
            : session.status !== "added" ? `<div class="actions">${button("cancel", "Start again")}</div>` : ""}
          ${session.status === "added" ? session.ha_devices?.length ? `<div class="actions">${session.ha_devices.map((device) => `<a class="btn ghost" href="/config/devices/device/${esc(device.id)}" data-act="nav" data-href="/config/devices/device/${esc(device.id)}">Open Home Assistant device</a>`).join("")}</div>` : '<p class="muted small">Waiting for Home Assistant device details.</p>' : ""}`}
      <p class="muted small">Matching observations from any Plumage receiver update the same Home Assistant device. Locked phones may broadcast irregularly, so reception is not guaranteed to be continuous. No recent observation does not prove the phone has left.</p></div>`;
  }

  _phoneIdentityDetails(candidate) {
    const identity = candidate.private_identity || {};
    const status = identity.status === "matched" ? "A recent broadcast matched this phone’s stable private identity."
      : identity.status === "key_unavailable" ? "The private recognition key is unavailable." : "Waiting for a fresh Bluetooth observation.";
    return `<p class="small">${esc(status)}</p>${Number.isInteger(identity.rotation_count) && identity.rotation_count >= 0 ? `<p class="muted small">Recognized address changes: ${identity.rotation_count}.</p>` : ""}<p class="muted small">Locked phones may broadcast irregularly. These observations do not guarantee continuous presence or prove that an unobserved phone has left.</p>`;
  }

  _selectedBeaconReceiver(receivers) {
    const selected = receivers.find((receiver) => receiver.source_id === this._beaconReceiver)
      || receivers.find((receiver) => receiver.coverage) || receivers.find((receiver) => receiver.can_command) || receivers[0];
    if (selected?.source_id) this._beaconReceiver = selected.source_id;
    return selected;
  }

  _beaconShortcut() {
    const manager = this._thermostats?.find((entry) => this._isBeaconManager(entry));
    const b = this._current?.beacons || {};
    const states = { scanning: "Listening", starting: "Starting", disabled: "Reception disabled", paused: "Paused", unavailable: "Unavailable" };
    const state = b.state_stale ? "Last receiver report is stale" : b.online === false || b.broker_connected === false ? "Receiver offline" : states[b.status];
    const href = manager ? `/plumage?entry=${encodeURIComponent(manager.entry_id)}&tab=device&section=beacons` : null;
    return `<section class="card pad" data-beacons-section data-entry="${esc(this._current?.entry_id || "")}"><h2>Bluetooth beacons</h2>
      <p class="muted small">Approved tags, nearby discoveries and distance calibration are managed in one shared Bluetooth beacons entry.</p>
      ${state ? `<p class="muted small">This receiver: ${esc(state)}${b.state_retained ? " · last reported" : ""}.</p>` : ""}
      ${href ? `<a class="btn ghost" href="${esc(href)}" data-act="nav" data-href="${esc(href)}">Open Bluetooth beacons</a>` : '<p class="muted small">Waiting for the shared Bluetooth beacons entry.</p>'}</section>`;
  }

  _beaconsSection() {
    const entry = this._current;
    const b = entry?.beacons || {};
    const manager = this._isBeaconManager(entry) || b.manager_only === true;
    const receivers = manager && Array.isArray(b.receivers) ? b.receivers : [];
    const selectedReceiver = this._selectedBeaconReceiver(receivers);
    const radio = manager ? selectedReceiver || {} : b;
    const known = b.supported === true;
    const snapshotAge = Math.max(0, (Date.now() - (this._beaconStatusAt.get(entry?.entry_id) || 0)) / 1000);
    const snapshotStale = snapshotAge > 30 || this._hass?.connection?.connected === false;
    const remaining = Math.max(0, Math.ceil((radio.discovery_remaining_s || 0) - snapshotAge));
    const busy = this._beaconBusy;
    const reasons = {
      physical_sensors: "Native Bluetooth temperature sensors currently own the radio.",
      enrollment: "This receiver is temporarily paused for iPhone pairing.",
      matter_commissioning: "The radio is temporarily paused for Matter commissioning.",
      boot_opt_in_required: "This Nest needs the beacon receiver enabled in its firmware startup configuration.",
      unsupported_hardware: "This hardware does not support the beacon receiver.",
      ownership_failed: "The radio could not be safely assigned to the beacon receiver.",
      unsupported_firmware: "This firmware does not support beacon reception.",
      radio_error: "The receiver reported a radio error.",
    };
    let status = !known ? b.supported === false ? "Firmware support unavailable" : "Waiting for firmware capability report"
      : snapshotStale || b.state_stale ? "Receiver status is stale" : b.online === false || b.broker_connected === false ? "Receiver offline"
      : b.invalid_report ? "Waiting for a fresh valid receiver report"
      : b.status ? ({ disabled: "Reception disabled", starting: "Receiver starting", scanning: "Receiver listening", paused: "Reception paused", unavailable: "Receiver unavailable" })[b.status] || "Status not reported" : "Waiting for receiver status";
    if (b.state_retained && b.last_batch_age == null && b.status) status = `Last reported: ${status}`;
    if (manager) status = entry.loaded === false ? "Beacon management is unavailable" : snapshotStale ? "Receiver summary is stale"
      : receivers.length ? `${receivers.filter((receiver) => receiver.coverage).length} of ${receivers.length} receivers receiving` : "No receivers connected";
    const addResult = this._beaconAddResults.get(entry?.entry_id);
    const addedKey = addResult?.key;
    const added = addedKey ? [...(b.approved || []), ...(b.candidates || []), ...(b.advanced_candidates || [])].find((candidate) => candidate.key === addedKey) : null;
    const addedDevices = (added?.ha_devices?.length ? added.ha_devices : addResult?.devices || []).filter((device) => typeof device.id === "string" && device.id);
    const notice = addedKey ? addedDevices.length ? "Home Assistant device created." : "Added to Home Assistant. Waiting for the next observation to create its device."
      : this._beaconNotices.get(entry?.entry_id);
    const canControl = radio.supported === true && radio.prepared === true && radio.can_command === true && !snapshotStale && !busy
      && (!manager || !!selectedReceiver?.source_id);
    const canAdd = !busy && !snapshotStale;
    const action = (command, text, key = null, enabled = true, sourceId = null) => `<button class="btn ghost" data-act="beacon" data-beacon-action="${command}"${key ? ` data-key="${esc(key)}"` : ""}${sourceId ? ` data-source-id="${esc(sourceId)}"` : ""}${!enabled || busy ? " disabled" : ""}>${text}</button>`;
    const isTag = (candidate) => Object.hasOwn(candidate, "picker_visible") ? candidate.picker_visible === true
      : ["ibeacon", "airtag_candidate"].includes(candidate.kind);
    const candidates = Array.isArray(b.candidates) ? b.candidates : [];
    const advanced = Array.isArray(b.advanced_candidates) ? b.advanced_candidates : [];
    const approved = Array.isArray(b.approved) ? b.approved : [];
    const candidatesByKey = new Map(candidates.map((candidate) => [candidate.key, candidate]));
    const approvedKeys = new Set(approved.map((candidate) => candidate.key));
    const approvedRows = approved.map((candidate) => {
      const saved = { sources: [], ...candidate, ...(candidatesByKey.get(candidate.key) || {}), approved: true };
      if (candidate.person_assignment) saved.person_assignment = candidate.person_assignment;
      saved.kind ||= saved.identity ? "ibeacon" : "broadcast";
      saved.type_label ||= saved.kind === "ibeacon" ? "iBeacon" : "Observed Bluetooth broadcast";
      return saved;
    });
    const nearby = candidates.filter((candidate) => !approvedKeys.has(candidate.key) && !candidate.approved);
    const row = (candidate) => {
      const identity = candidate.identity;
      const phone = candidate.kind === "private_ble";
      const devices = candidate.ha_devices || [];
      const summary = this._beaconPickerSummary(candidate, snapshotAge, snapshotStale);
      const title = summary.name;
      const details = phone ? "Stable private identity: matching is performed without displaying the phone’s secret key."
        : identity ? `${identity.uuid} · ${identity.major} / ${identity.minor}`
        : `${candidate.address || candidate.key?.replace(/^observed:/, "") || "Address not reported"} · advertised address only; identity may change`;
      const companies = (candidate.companies || []).map((company) => `${company.name} (0x${Number(company.id).toString(16).padStart(4, "0")})`).join(", ");
      const telemetry = this._beaconTelemetry(candidate, b, snapshotAge, snapshotStale);
      const homeAssistant = devices.length ? devices.map((device) => `<a class="btn ghost" href="/config/devices/device/${esc(device.id)}" data-act="nav" data-href="/config/devices/device/${esc(device.id)}">Open Home Assistant device</a>`).join("")
        : candidate.approved ? `<span class="muted small">${identity ? "Approved · waiting for Home Assistant iBeacon Tracker to create its device from accepted broadcasts." : "Monitoring approved · waiting for Home Assistant device details."}</span>` : "";
      const approve = action("add", "Add to Home Assistant", candidate.key, canAdd && (candidate.kind === "ibeacon" || summary.live));
      const selected = this._beaconSelected === candidate.key;
      const cell = (label, value, extra = "", note = "") => `<span class="beacon-pick-cell ${extra}"><small>${esc(label)}</small><span>${esc(value)}</span>${note ? `<small>${esc(note)}</small>` : ""}</span>`;
      const ringReasons = {
        no_known_address: "No current Bluetooth address is available for a tag-ring action.",
        no_ha_ring_action: "No Home Assistant ring control is exposed. If this is an AirTag, use Apple’s Find My app.",
        ambiguous_address: "More than one Home Assistant tag matches this address, so no ring action can be chosen safely.",
        ring_entity_unavailable: "The Home Assistant tag-ring action is currently unavailable.",
        no_connectable_receiver: "A connectable Home Assistant Bluetooth adapter or proxy must be in range. Nest and Google Wifi receivers listen only.",
      };
      const ringReason = phone && candidate.ring?.reason === "no_ha_ring_action" ? "No Home Assistant ring control is configured for this phone."
        : ringReasons[candidate.ring?.reason] || "Tag sound requires an available, supported Home Assistant tag-ring action.";
      const ring = `${candidate.ring?.supported === true ? action("ring", "Make tag ring", candidate.key, candidate.ring.available === true) : ""}${candidate.ring?.available !== true ? `<span class="muted small">${esc(ringReason)}</span>` : ""}`;
      const assignment = candidate.person_assignment;
      const person = assignment?.person_entity_id ? `<small class="beacon-person-summary">${esc(assignment.person_name || assignment.person_entity_id)} · Greetings ${assignment.greeting_enabled ? "enabled" : "off"}</small>` : "";
      return `<div class="beacon-pick-item"><div class="beacon-pick-main"><button class="beacon-pick-row${selected ? " selected" : ""}" data-act="beacon-select" data-key="${esc(candidate.key)}" aria-expanded="${selected}"><span class="beacon-pick-name"><strong>${esc(title)}</strong><small>${esc(summary.kind)} · ${esc(summary.shortId)}</small>${person}</span>${cell("Last seen", summary.seen)}${cell("Strongest receiver", summary.receiver)}${cell("RSSI", summary.rssi)}${cell("Distance estimate", summary.distance, "", summary.distanceReceiver)}<ha-icon icon="mdi:chevron-${selected ? "up" : "down"}"></ha-icon></button>${!candidate.approved ? `<div class="beacon-pick-actions">${approve}</div>` : ""}</div>
        ${selected ? `<div class="beacon-pick-detail"><div class="beacon-heading"><strong>${esc(title)}</strong><span class="chip">${esc(candidate.approved ? "Approved" : "Not approved")}</span></div><p class="small">${esc(telemetry.status)}</p>${telemetry.html}<div class="kv"><span>Distance estimate</span><span>${esc(summary.distance)}</span></div>${summary.distanceReason ? `<p class="muted small">${esc(summary.distanceReason)}</p>` : ""}<p class="sub mono">${esc(details)}</p>${companies ? `<p class="muted small">Advertised format owner: ${esc(companies)}. This is not proof of the hardware vendor.</p>` : ""}${!identity && !phone ? '<p class="muted small">This follows one advertised address. Rotating addresses may stop matching; it does not identify or follow a physical AirTag.</p>' : ""}${phone ? this._phoneIdentityDetails(candidate) : ""}${candidate.approved ? this._beaconPersonSettings(candidate, snapshotAge, snapshotStale) + this._beaconCalibration(candidate, snapshotAge, snapshotStale) : ""}<div class="actions">${homeAssistant}${candidate.approved ? action("forget", identity ? "Stop forwarding" : "Stop monitoring", candidate.key) : action("ignore", "Ignore for now", candidate.key)}</div><div class="beacon-ring">${ring}</div></div>` : ""}</div>`;
    };
    const recognized = nearby.filter(isTag);
    const other = [...nearby.filter((candidate) => !isTag(candidate)), ...advanced.filter((candidate) => !approvedKeys.has(candidate.key))];
    const oldDisclosure = this.shadowRoot?.querySelector("[data-beacon-other]");
    const otherOpen = oldDisclosure?.closest("[data-beacons-section]")?.dataset.entry === entry?.entry_id
      ? oldDisclosure.open : false;
    const oldSettings = this.shadowRoot?.querySelector("[data-beacon-reception]");
    const settingsOpen = oldSettings?.closest("[data-beacons-section]")?.dataset.entry === entry?.entry_id && oldSettings.open;
    return `<section class="card pad beacon-workspace" data-beacons-section data-entry="${esc(entry?.entry_id || "")}">
      <div class="beacon-heading"><h2>Bluetooth beacons</h2>${manager ? '<button class="btn ghost" data-act="phone-open">Add iPhone</button>' : ""}</div>
      <p class="muted small" role="status"><strong>${esc(status)}</strong>${!manager && remaining && !snapshotStale ? ` · Discovery: ${remaining}s remaining` : ""}</p>
      ${!manager && b.reason ? `<p class="muted small">${esc(reasons[b.reason] || "Receiver prerequisite not met.")}</p>` : ""}
      ${b.backend_error ? `<p class="badtext small">${esc(b.backend_error)}</p>` : ""}
      ${b.report_error ? `<p class="muted small">${esc(b.report_error)}</p>` : ""}
      ${snapshotStale ? '<p class="muted small">Live updates are unavailable. Times and readings below are historical until a fresh report arrives.</p>' : ""}
      ${!manager && b.ha_receiver_enabled === false ? '<p class="muted small">This receiver is disabled in Home Assistant’s Bluetooth integration. Enable it there to forward approved beacons.</p>' : ""}
      ${manager ? '<p class="muted small">Manage all added tags here. Nest and other Bluetooth receivers supply observations.</p>' : ""}
      <p class="muted small">Nearby tags appear automatically while receivers listen. Add a tag using its row button, or select the row to inspect its details.</p>
      ${manager && this._phoneOpen && this._phoneEntryId === entry.entry_id ? this._phoneSetupForm() : ""}
      ${!manager && (!b.enabled || remaining) ? `<div class="actions">${action(remaining ? "stop" : "discover", remaining ? "Stop temporary scan" : "Scan for 60 seconds", null, canControl)}</div>` : ""}
      ${notice ? `<p class="small" role="status">${esc(notice)}</p>` : ""}
      ${addedDevices.length ? `<div class="actions">${addedDevices.map((device) => `<a class="btn ghost" href="/config/devices/device/${esc(device.id)}" data-act="nav" data-href="/config/devices/device/${esc(device.id)}">Open Home Assistant device</a>`).join("")}</div>` : ""}
      <h3>Approved beacons (${approvedRows.length})</h3>
      ${approvedRows.length ? approvedRows.map(row).join("") : '<p class="muted small">No tags added yet. Choose Add to Home Assistant beside a nearby tag below.</p>'}
      <h3>Nearby tags (${recognized.length})</h3>
      ${recognized.length ? recognized.map(row).join("") : '<p class="muted small">No likely tags heard recently. Keep a receiver listening and bring the tag closer. A temporary scan is optional when reception is disabled.</p>'}
      <button class="btn text" data-act="beacon-identify-open">Help identify my tag</button>
      ${this._beaconIdentify ? this._beaconIdentifyGuide([...recognized, ...approvedRows], snapshotAge, snapshotStale) : ""}
      ${other.length || b.hidden_candidate_count ? `<details data-beacon-other${otherOpen ? " open" : ""}><summary>Advanced: other Bluetooth broadcasts (${Math.max(other.length, b.hidden_candidate_count || 0)})</summary><p class="muted small">Phones, computers and other BLE traffic are hidden from the tag picker. Format or company identifiers do not identify a particular tag.</p>${other.map(row).join("")}</details>` : ""}
      <details class="beacon-receiver-settings" data-beacon-reception${settingsOpen ? " open" : ""}><summary>Receivers and detection limits${manager ? ` (${receivers.length})` : ""}</summary>
      ${manager ? this._beaconReceiverList(receivers, snapshotAge, snapshotStale) : ""}
      ${manager && selectedReceiver ? `<label class="field"><span>Receiver controls</span><select class="pick wide" data-input="beacon-receiver">${receivers.map((receiver) => `<option value="${esc(receiver.source_id)}"${receiver === selectedReceiver ? " selected" : ""}>${esc(receiver.title || receiver.name || "Receiver")}</option>`).join("")}</select></label><p class="muted small">These controls affect only the selected physical receiver.</p>` : ""}
      ${!manager || selectedReceiver ? `<div class="actions">${action(radio.enabled ? "disable" : "enable", radio.enabled ? "Disable ongoing reception" : "Enable ongoing reception", null, canControl, manager ? selectedReceiver.source_id : null)}${manager ? action(remaining ? "stop" : "discover", remaining ? "Stop temporary scan" : "Scan for 60 seconds", null, canControl, selectedReceiver.source_id) : ""}</div>` : ""}
      ${manager && remaining && !snapshotStale ? `<p class="muted small">Selected receiver’s temporary scan: ${remaining}s remaining.</p>` : ""}
      ${manager && radio.reason ? `<p class="muted small">${esc(reasons[radio.reason] || "Receiver prerequisite not met.")}</p>` : ""}
      ${manager && radio.ha_receiver_enabled === false ? '<p class="muted small">This receiver is disabled in Home Assistant’s Bluetooth integration.</p>' : ""}
      <p class="muted small">Adding a beacon does not mean it is currently detected. iBeacon Tracker updates its own presence on a separate schedule. RSSI and any supplied distance are estimates; signal changes can reflect movement, orientation or obstruction. Find My addresses may rotate. Tag sound requires an existing supported Home Assistant action.</p></details>
    </section>`;
  }

  _beaconReceiverList(receivers, snapshotAge, snapshotStale) {
    if (!receivers.length) return '<p class="muted small">No physical receivers are connected. Added tags and saved calibrations are kept while reception is unavailable.</p>';
    const states = { scanning: "Listening · no fresh observations", disabled: "Reception disabled", starting: "Starting", paused: "Paused", unavailable: "Unavailable" };
    return `<div class="beacon-receiver-list">${receivers.map((receiver) => {
      const status = snapshotStale || receiver.state_stale ? "Receiver report stale"
        : receiver.online === false || receiver.broker_connected === false ? "Offline"
        : receiver.coverage ? "Receiving" : states[receiver.status] || "Status not reported";
      const age = typeof receiver.state_age === "number" && Number.isFinite(receiver.state_age)
        ? `${firmwareAge(receiver.state_age + snapshotAge)} ago` : "Not reported";
      return `<div class="beacon-receiver-row"><span><strong>${esc(receiver.title || receiver.name || "Receiver")}</strong><small>${esc(receiver.model || (receiver.generic ? "Bluetooth receiver" : "Nest receiver"))}</small></span><span>${esc(status)}</span><span class="muted small">Report: ${esc(age)}</span>${receiver.device_id ? `<a href="/config/devices/device/${esc(receiver.device_id)}" data-act="nav" data-href="/config/devices/device/${esc(receiver.device_id)}">Open receiver device</a>` : ""}</div>`;
    }).join("")}</div>`;
  }

  _beaconPickerSummary(candidate, snapshotAge, snapshotStale) {
    const number = (value) => typeof value === "number" && Number.isFinite(value);
    const phone = candidate.kind === "private_ble";
    const telemetry = candidate.telemetry || {};
    const sources = Array.isArray(candidate.sources) && candidate.sources.length ? candidate.sources : telemetry.sources || [];
    const age = number(candidate.age) ? candidate.age + snapshotAge
      : number(telemetry.age) ? telemetry.age + snapshotAge : null;
    const current = sources.filter((source) => !snapshotStale && number(source.age) && source.age + snapshotAge <= 5
      && (source.current === true || source.observation_current === true) && source.receiver_coverage !== false);
    const strongest = [...current].filter((source) => number(source.rssi)).sort((a, b) => b.rssi - a.rssi)[0];
    const live = !snapshotStale && age !== null && age <= 15
      && (telemetry.measurement_live === true || !Object.hasOwn(telemetry, "measurement_live") && current.length > 0);
    const isFindMy = ["findmy_candidate", "airtag_candidate"].includes(candidate.kind)
      || ["findmy_candidate", "airtag_candidate"].includes(candidate.candidate_kind);
    const isFindMyTag = candidate.kind === "airtag_candidate" || candidate.candidate_kind === "airtag_candidate";
    const name = candidate.ha_devices?.[0]?.name || candidate.name
      || (phone ? "iPhone" : candidate.kind === "ibeacon" || candidate.identity ? "Unnamed iBeacon" : isFindMyTag ? "Possible Find My tag" : isFindMy ? "Unnamed Find My device" : "Unnamed Bluetooth device");
    const address = candidate.address || candidate.key?.split(":").slice(-6).join(":") || "";
    const shortId = phone ? "Stable private identity" : candidate.identity ? `${candidate.identity.uuid?.slice(0, 8)}… · ${candidate.identity.major}/${candidate.identity.minor}`
      : address ? `…${address.slice(-11)}` : "Identifier unavailable";
    const rssi = strongest?.rssi;
    const lastRssi = number(telemetry.last_rssi) ? telemetry.last_rssi : candidate.last_rssi;
    const calibrated = candidate.calibration?.estimate;
    const distanceM = number(calibrated?.distance_m) ? calibrated.distance_m : candidate.distance_m;
    const method = calibrated?.method || candidate.distance_method;
    const distance = live && number(distanceM) && distanceM >= 0 && typeof method === "string" && method;
    return {
      name, shortId, live, sources,
      kind: phone ? "iPhone" : candidate.identity || candidate.kind === "ibeacon" ? "iBeacon" : isFindMyTag ? "Find My tag candidate" : isFindMy ? "Find My device" : "Bluetooth broadcast",
      seen: age !== null ? `${firmwareAge(age)} ago${live ? "" : " · old"}` : "Not detected",
      receiver: strongest?.title || "Not receiving",
      rssi: number(rssi) ? `${Math.round(rssi)} dBm` : number(lastRssi) ? `${Math.round(lastRssi)} dBm · old` : "Not available",
      distance: distance ? distanceM === 0 || !calibrated && candidate.distance_below_one_m ? "<1 m · estimate" : `~${distanceM.toFixed(distanceM < 10 ? 1 : 0)} m · estimate` : "Not available",
      distanceReceiver: distance && method === "known_distance_log_model" ? calibrated?.title || candidate.distance_receiver?.title : null,
      distanceReason: distance ? method === "known_distance_log_model" ? `Receiver-specific estimate from known-distance calibration${calibrated?.title ? ` at ${calibrated.title}` : ""}. RSSI estimates are approximate, not measured positions.` : "Rough RSSI-based library estimate, not a measured position."
        : candidate.calibration?.records?.length ? "Waiting for a fresh matching observation from a calibrated receiver before estimating distance."
        : candidate.approved ? "Record calibration below to enable a rough distance estimate."
        : "Add this tag to Home Assistant, then record a known-distance calibration.",
    };
  }

  _beaconPersonChoice(candidate) {
    const metadata = this._current?.beacons?.greetings;
    const available = !!candidate.person_assignment && Array.isArray(metadata?.persons);
    const persons = available ? metadata.persons.filter((person) => typeof person.entity_id === "string"
      && /^person\.[a-z0-9_]+$/.test(person.entity_id)).sort((a, b) => (a.name || a.entity_id).localeCompare(b.name || b.entity_id)) : [];
    const assignment = candidate.person_assignment || {};
    const saved = { person_entity_id: assignment.person_entity_id || null,
      greeting_name: assignment.greeting_name || "", greeting_enabled: assignment.greeting_enabled === true,
      proximity_m: Number.isFinite(assignment.proximity_m) ? assignment.proximity_m : 1 };
    const inputKey = `${this._current?.entry_id}|${candidate.key}`;
    const values = { ...saved, ...(this._beaconPersonInputs.get(inputKey) || {}) };
    const person = persons.find((item) => item.entity_id === values.person_entity_id);
    const minimum = Number.isFinite(metadata?.threshold_min_m) ? metadata.threshold_min_m : 0.25;
    const maximum = Number.isFinite(metadata?.threshold_max_m) ? metadata.threshold_max_m : 3;
    const proximity = Number(values.proximity_m);
    const valid = !values.person_entity_id || !!person && values.greeting_name.trim().length <= 40
      && Number.isFinite(proximity) && proximity >= minimum && proximity <= maximum;
    const payload = values.person_entity_id ? { person_entity_id: values.person_entity_id,
      greeting_name: values.greeting_name.trim(), greeting_enabled: values.greeting_enabled === true, proximity_m: proximity }
      : { person_entity_id: null, greeting_name: "", greeting_enabled: false, proximity_m: 1 };
    const dirty = Object.keys(payload).some((key) => payload[key] !== saved[key]);
    return { available, metadata, persons, assignment, values, person, minimum, maximum, valid, dirty, payload, inputKey };
  }

  _beaconPersonSettings(candidate, snapshotAge, snapshotStale) {
    const choice = this._beaconPersonChoice(candidate);
    if (!choice.available) return '<div class="beacon-person-settings"><h4>Person and greetings</h4><p class="muted small">Person and greeting settings are not reported by this integration.</p></div>';
    const { metadata, persons, assignment, values, person, minimum, maximum, dirty } = choice;
    const disabled = this._beaconBusy;
    const statuses = {
      unassigned: "Choose a Home Assistant person for this beacon.",
      missing_person: "The assigned person is no longer available. Choose a person or clear the assignment.",
      disabled: "Person assigned. Proximity greetings are off.",
      awaiting_distance: "Greetings are enabled and waiting for a usable distance estimate at a Nest.",
      ready: "Greetings are enabled. Each Nest waits for a fresh nearby approach.",
    };
    const status = snapshotStale ? "The saved greeting status is stale. Reconnect or refresh before saving."
      : statuses[assignment.status] || "Waiting for the integration’s greeting status.";
    const receiverStatuses = { unsupported: "Greeting display unavailable in this firmware", offline: "Receiver offline",
      needs_calibration: "Needs calibration at this Nest", awaiting_distance: "Waiting for a fresh distance estimate",
      ready: "Waiting for a fresh nearby approach", near: "Confirming nearby signal",
      inside: "Move away to rearm greetings", cooldown: "Greeting request cooldown", away: "Outside the greeting distance" };
    const receiverRows = (Array.isArray(assignment.receivers) ? assignment.receivers : []).map((receiver) => {
      const { sources } = this._beaconCalibrationChoice(candidate);
      const source = sources.find((item) => item.source_id === receiver.source_id);
      const records = candidate.calibration?.records;
      const calibrated = Array.isArray(records) && records.some((item) => item.source_id === receiver.source_id);
      const needsCalibration = candidate.kind === "private_ble" && Array.isArray(records) && !calibrated
        && receiver.supported !== false && receiver.status !== "unsupported";
      const distance = !snapshotStale && snapshotAge <= 5 && Number.isFinite(receiver.distance_m) && receiver.distance_m > 0
        ? ` · about ${receiver.distance_m < 1 ? receiver.distance_m.toFixed(2) : receiver.distance_m.toFixed(1)} m` : "";
      const receiverStatus = snapshotStale || snapshotAge > 5 ? "Waiting for current receiver status"
        : receiverStatuses[receiver.status] || "Waiting for receiver status";
      return `<div class="beacon-greeting-receiver"><div><strong>${esc(receiver.title || "Nest")}</strong><span class="muted small">${esc(receiverStatus + distance)}${needsCalibration && receiver.status !== "needs_calibration" ? " · Needs calibration at this Nest" : ""}</span>${needsCalibration && !source ? '<span class="muted small">Bring the beacon near this Nest to receive a fresh signal for calibration.</span>' : ""}</div>${receiver.supported !== false ? `<button class="btn text" data-act="beacon-person-calibration" data-key="${esc(candidate.key)}" data-source-id="${esc(receiver.source_id)}"${!source || disabled ? " disabled" : ""}>Distance calibration</button>` : ""}</div>`;
    }).join("");
    return `<div class="beacon-person-settings" data-person-key="${esc(candidate.key)}"><h4>Person and greetings</h4>
      <p class="muted small">Assign once for all receivers. Each Nest uses its own distance estimate and calibration.</p>
      <div class="beacon-person-fields"><label class="field"><span>Home Assistant person</span><select class="pick wide" data-input="beacon-person" data-key="${esc(candidate.key)}"${disabled ? " disabled" : ""}><option value=""${!values.person_entity_id ? " selected" : ""}>Not assigned</option>${values.person_entity_id && !person ? `<option value="${esc(values.person_entity_id)}" selected>${esc(assignment.person_name || values.person_entity_id)} · unavailable</option>` : ""}${persons.map((item) => `<option value="${esc(item.entity_id)}"${item === person ? " selected" : ""}>${esc(item.name || item.entity_id)}</option>`).join("")}</select></label>
      <label class="field"><span>Name in greeting <span class="muted">(optional)</span></span><input type="text" maxlength="40" autocomplete="off" data-input="beacon-greeting-name" data-key="${esc(candidate.key)}" value="${esc(values.greeting_name)}" placeholder="${esc(person?.name || "Person’s name")}"${!person || disabled ? " disabled" : ""}></label></div>
      ${!persons.length ? '<p class="muted small">Create a person in Home Assistant to assign this beacon.</p>' : ""}
      <div class="beacon-greeting-enable"><span>Greet on nearby Nests</span><button class="switch ${values.greeting_enabled && person ? "on" : ""}" role="switch" aria-checked="${!!values.greeting_enabled && !!person}" aria-label="Greet on nearby Nests" data-act="beacon-person-toggle" data-key="${esc(candidate.key)}"${!person || disabled ? " disabled" : ""}><span class="knob"></span></button></div>
      <label class="field beacon-greeting-distance"><span>Greeting distance (metres, estimated)</span><input type="number" inputmode="decimal" min="${minimum}" max="${maximum}" step="0.25" data-input="beacon-greeting-distance" data-key="${esc(candidate.key)}" value="${esc(values.proximity_m)}"${!person || disabled ? " disabled" : ""}></label>
      <p class="small" role="status">${esc(status)}</p><p class="muted small">A greeting needs fresh, usable distance data from that Nest for about ${metadata.dwell_s ?? 3} seconds. RSSI distance is approximate. A quiet phone or an unknown distance does not trigger a greeting. Greetings rearm after moving away and have a ${Math.round((metadata.cooldown_s ?? 300) / 60)} minute cooldown.</p>
      ${receiverRows ? `<div class="beacon-greeting-receivers">${receiverRows}</div>` : '<p class="muted small">Waiting for Nest greeting capability and distance reports.</p>'}
      <p class="muted small" data-person-draft>${dirty ? "Unsaved changes. Save this assignment to apply them." : "These settings save separately from card settings."}</p>
      <div class="actions"><button class="btn ghost" data-act="beacon-person-save" data-key="${esc(candidate.key)}"${disabled || snapshotStale || !choice.valid || !dirty ? " disabled" : ""}>Save assignment</button><button class="btn text" data-act="beacon-person-discard" data-key="${esc(candidate.key)}"${disabled || !dirty ? " disabled" : ""}>Discard changes</button></div></div>`;
  }

  _updateBeaconPersonControls(section, candidate) {
    if (!section || !candidate) return;
    const choice = this._beaconPersonChoice(candidate);
    const busy = this._beaconBusy;
    const stale = Date.now() - (this._beaconStatusAt.get(this._current?.entry_id) || 0) > 30000
      || this._hass?.connection?.connected === false;
    for (const input of section.querySelectorAll('[data-input="beacon-greeting-name"],[data-input="beacon-greeting-distance"]')) input.disabled = busy || !choice.person;
    const name = section.querySelector('[data-input="beacon-greeting-name"]');
    if (name) name.placeholder = choice.person?.name || "Person’s name";
    const selector = section.querySelector('[data-input="beacon-person"]');
    if (selector) selector.disabled = busy;
    const toggle = section.querySelector('[data-act="beacon-person-toggle"]');
    if (toggle) {
      toggle.disabled = busy || !choice.person;
      toggle.classList.toggle("on", choice.values.greeting_enabled && !!choice.person);
      toggle.setAttribute("aria-checked", String(choice.values.greeting_enabled && !!choice.person));
    }
    const save = section.querySelector('[data-act="beacon-person-save"]');
    if (save) save.disabled = busy || stale || !choice.valid || !choice.dirty;
    const discard = section.querySelector('[data-act="beacon-person-discard"]');
    if (discard) discard.disabled = busy || !choice.dirty;
    const note = section.querySelector("[data-person-draft]");
    if (note) note.textContent = choice.dirty ? "Unsaved changes. Save this assignment to apply them." : "These settings save separately from card settings.";
  }

  async _saveBeaconPersonSettings(key) {
    const entry = this._current;
    const candidate = entry?.beacons?.approved?.find((item) => item.key === key);
    if (!entry || !candidate || this._beaconBusy) return;
    const choice = this._beaconPersonChoice(candidate);
    const stale = Date.now() - (this._beaconStatusAt.get(entry.entry_id) || 0) > 30000 || this._hass?.connection?.connected === false;
    if (!choice.available || !choice.valid || !choice.dirty || stale) return;
    this._beaconBusy = true;
    this._beaconAddResults.delete(entry.entry_id);
    this._beaconNotices.set(entry.entry_id, "Saving person and greeting settings…");
    const section = [...(this.shadowRoot?.querySelectorAll("[data-person-key]") || [])].find((item) => item.dataset.personKey === key);
    this._updateBeaconPersonControls(section, candidate);
    this._refreshBeacons();
    try {
      const result = await this._hass.callWS({ type: "plumage/beacons", entry_id: entry.entry_id,
        action: "assign_person", key, ...choice.payload });
      const applied = result.beacons?.approved?.find((item) => item.key === key)?.person_assignment;
      if (result.beacons) entry.beacons = result.beacons;
      if (!applied || Object.keys(choice.payload).some((field) => applied[field] !== choice.payload[field])) {
        this._beaconNotices.set(entry.entry_id, "The saved assignment could not be confirmed. Refresh its reported settings before trying again.");
      } else {
        this._beaconPersonInputs.delete(choice.inputKey);
        this._beaconNotices.set(entry.entry_id, "Person and greeting settings saved.");
      }
      this._beaconStatusAt.set(entry.entry_id, Date.now());
    } catch (error) {
      this._beaconNotices.set(entry.entry_id, error?.message || "The assignment could not be saved.");
    } finally {
      this._beaconBusy = false;
      this._statusAt = 0;
      this._pollStatus();
      this._render();
    }
  }

  _beaconCalibrationChoice(candidate) {
    const calibration = candidate.calibration || {};
    const privatePhone = candidate.kind === "private_ble";
    const reported = Array.isArray(calibration.sources) ? calibration.sources : [];
    const token = (source) => JSON.stringify(privatePhone ? [source.source_id, source.rssi_source]
      : [source.source_id, source.address, source.address_type, source.rssi_source]);
    const sources = privatePhone ? [...reported].sort((a, b) => Number(b.can_start) - Number(a.can_start))
      .filter((source, index, list) => list.findIndex((other) => token(other) === token(source)) === index) : reported;
    const saved = this._beaconCalibrationInputs.get(`${this._current?.entry_id}|${candidate.key}`) || {};
    const selected = sources.find((source) => token(source) === saved.source) || sources.find((source) => source.can_start) || sources[0];
    return { calibration, sources, token, selected, reference: saved.reference ?? "1" };
  }

  _beaconCalibration(candidate, snapshotAge, snapshotStale) {
    const { calibration, sources, token, selected, reference } = this._beaconCalibrationChoice(candidate);
    if (!candidate.calibration) return '<p class="muted small">Distance calibration is not reported by this integration.</p>';
    const phone = candidate.kind === "private_ble";
    const same = (item) => selected && item.source_id === selected.source_id && item.rssi_source === selected.rssi_source
      && (phone || item.address === selected.address && item.address_type === selected.address_type);
    const captures = Array.isArray(calibration.captures) ? calibration.captures : [];
    const capture = [...captures].reverse().find(same);
    const record = [...(calibration.records || [])].reverse().find(same);
    const collecting = capture?.status === "collecting";
    const min = calibration.reference_min_m ?? 0.1, max = calibration.reference_max_m ?? 30;
    const distance = Number(reference);
    const canStart = !this._beaconBusy && !snapshotStale && selected?.can_start === true && !collecting
      && Number.isFinite(distance) && distance >= min && distance <= max;
    const remaining = collecting && typeof capture.ends_at === "number" ? Math.max(0, Math.ceil(capture.ends_at - Date.now() / 1000)) : null;
    const profiles = { da14580_sdk5_estimate: "Nest estimated RSSI", native_hci_dbm: "Bluetooth RSSI" };
    const profile = selected ? profiles[selected.rssi_source] || selected.rssi_source || "Not reported" : "Not reported";
    const errors = {
      receiver_not_receiving: "The receiver stopped listening. Wait for reception, then try again.",
      rssi_profile_changed: "The signal profile changed. Record again using the current profile.",
      receiver_session_changed: "The receiver restarted. Record a new calibration.",
      insufficient_fresh_samples: "Too few fresh samples. Keep the tag still near the receiver and try again.",
      signal_too_variable: "The signal varied too much. Keep the tag still and try again.",
    };
    const status = collecting ? `${snapshotStale ? "Last report: recording" : "Recording"} · ${capture.sample_count || 0} samples${remaining !== null ? ` · ${remaining}s remaining` : ""}`
      : capture?.status === "failed" ? `Calibration failed. ${errors[capture.error] || "Check reception and record again."}`
      : capture?.status === "cancelled" ? "Calibration cancelled."
      : record ? `${record.sample_count} samples captured over ${Number(record.sample_span_s || 0).toFixed(1)}s at ${record.reference_m} m${record.restored ? " · saved calibration" : ""}`
      : "Not calibrated for this receiver and signal profile.";
    const button = (action, label, disabled = false) => `<button class="btn ghost" data-act="beacon-calibration" data-calibration-action="${action}" data-key="${esc(candidate.key)}"${disabled || this._beaconBusy ? " disabled" : ""}>${label}</button>`;
    return `<div class="beacon-calibration"><h4>Distance calibration <span class="muted small">Optional</span></h4>
      <p class="muted small">Place the tag at a measured distance from the chosen receiver, keep it still, then record. This produces a rough, receiver-specific estimate; it is not required to add a tag.</p>
      <div class="beacon-calibration-fields"><label class="field"><span>Receiver</span><select class="pick wide" data-input="beacon-calibration-receiver" data-key="${esc(candidate.key)}"${!sources.length || collecting ? " disabled" : ""}>${sources.length ? sources.map((source) => `<option value="${esc(token(source))}"${source === selected ? " selected" : ""}>${esc(source.title || "Receiver")}${phone ? "" : ` · …${esc((source.address || "").slice(-8))}`}${source.can_start ? "" : " · no fresh signal"}</option>`).join("") : '<option value="">Waiting for observations</option>'}</select></label>
      <label class="field"><span>Known distance (metres)</span><input type="number" inputmode="decimal" min="${min}" max="${max}" step="0.1" value="${esc(reference)}" data-input="beacon-calibration-distance" data-key="${esc(candidate.key)}"${collecting ? " disabled" : ""}></label></div>
      <p class="muted small">Signal profile: ${esc(profile)}. Record at least ${calibration.min_samples ?? 5} samples over ${calibration.min_span_s ?? 4}s during the ${calibration.window_s ?? 12}s capture.</p>
      <p class="small" role="status">${esc(status)}</p>
      ${record?.applicable === false ? '<p class="muted small">Saved calibration is waiting for a fresh matching observation. It does not supply a current distance yet.</p>' : ""}
      ${phone ? '<p class="muted small">This calibration follows verified private identity matches at this receiver and signal profile.</p>' : ""}
      ${!selected?.can_start && !collecting ? `<p class="muted small">Wait for a fresh signal from this receiver before recording.${phone ? "" : " Address changes need their own calibration."}</p>` : ""}
      <div class="actions">${collecting ? button("calibration_cancel", "Cancel calibration") : button("calibration_start", "Record calibration", !canStart)}${record ? button("calibration_clear", "Clear this calibration", collecting) : ""}</div>
    </div>`;
  }

  _beaconIdentifyGuide(candidates, snapshotAge, snapshotStale) {
    const identify = this._beaconIdentify;
    const baseline = identify?.baseline;
    const evidence = [];
    const newSignals = [];
    if (baseline) for (const candidate of candidates) {
      const summary = this._beaconPickerSummary(candidate, snapshotAge, snapshotStale);
      if (!summary.live) continue;
      for (const source of summary.sources) {
        const sourceId = source.source_id || source.entry_id || source.title;
        const old = baseline.get(`${candidate.key}|${candidate.address_type}|${sourceId}`);
        const latest = source.last_rssi ?? source.rssi;
        const seen = source.last_seen;
        const fresh = typeof latest === "number" && Number.isFinite(latest) && typeof seen === "number"
          && typeof source.age === "number" && source.age + snapshotAge <= 5
          && (source.current === true || source.observation_current === true) && source.receiver_coverage !== false;
        if (fresh && typeof candidate.first_seen === "number" && candidate.first_seen >= identify.recordedAt) {
          newSignals.push({ key: candidate.key, name: summary.name, shortId: summary.shortId,
            receiver: source.title, rssi: latest });
        }
        if (!old || !source.window_id || source.window_id !== old.window || source.rssi_source !== old.profile
          || !fresh || seen <= old.seen) continue;
        evidence.push({ key: candidate.key, name: summary.name, shortId: summary.shortId,
          receiver: source.title, delta: latest - old.rssi, samples: Math.max(0, (source.sample_count || 0) - old.samples) });
      }
    }
    evidence.sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta));
    const unique = evidence.filter((item, index) => evidence.findIndex((other) => other.key === item.key) === index).slice(0, 6);
    newSignals.sort((a, b) => b.rssi - a.rssi);
    const newUnique = newSignals.filter((item, index) => newSignals.findIndex((other) => other.key === item.key) === index).slice(0, 6);
    return `<div class="beacon-guide"><div class="beacon-heading"><h3>Help identify my tag</h3><button class="btn text" data-act="beacon-identify-close">Close</button></div>
      <p class="small">1. Leave your tag where it is and record a baseline. 2. Move it near then farther from a receiver, or remove and reinsert its battery yourself. Wait for fresh broadcasts, then compare.</p>
      <div class="actions"><button class="btn ghost" data-act="beacon-identify-baseline">${baseline ? "Record a new baseline" : "Record baseline"}</button><button class="btn ghost" data-act="beacon-identify-compare"${!baseline ? " disabled" : ""}>Compare recent signals</button></div>
      ${identify?.error ? `<p class="muted small">${esc(identify.error)}</p>` : ""}
      ${identify?.compare ? `${unique.length ? `<h4>Changes on the same signal</h4><div class="beacon-identify-results">${unique.map((item) => `<button class="beacon-identify-result" data-act="beacon-select" data-key="${esc(item.key)}"><strong>${esc(item.name)}</strong><span>${esc(item.shortId)} · ${esc(item.receiver || "Receiver")} · ${item.delta > 0 ? "+" : ""}${item.delta.toFixed(1)} dB · ${item.samples} new samples</span></button>`).join("")}</div>` : '<p class="muted small">No comparable fresh samples on the same signal yet.</p>'}${newUnique.length ? `<h4>New signals since baseline</h4><p class="muted small">Newly observed addresses, ranked by signal strength. These are not linked to an earlier address or to your tag.</p><div class="beacon-identify-results">${newUnique.map((item) => `<button class="beacon-identify-result" data-act="beacon-select" data-key="${esc(item.key)}"><strong>${esc(item.name)}</strong><span>New observed address · ${esc(item.shortId)} · ${esc(item.receiver || "Receiver")} · ${Math.round(item.rssi)} dBm</span></button>`).join("")}</div>` : '<p class="muted small">No fresh new signals since baseline. Keep the receiver listening, wait for broadcasts, then compare again.</p>'}` : baseline ? `<p class="muted small">Baseline recorded${baseline.size ? "" : " with no initial signals"}. Make the change yourself, then choose Compare recent signals.</p>` : ""}
      <p class="muted small">Ranked signal changes are clues, not proof of ownership or identity. Only the same advertiser, receiver and observation window are compared. New or rotated addresses stay separate. Select a result to inspect it; approval remains a separate action.</p></div>`;
  }

  _recordBeaconBaseline() {
    const b = this._current?.beacons || {};
    const baseline = new Map();
    const snapshotAge = Math.max(0, (Date.now() - (this._beaconStatusAt.get(this._current?.entry_id) || 0)) / 1000);
    const snapshotStale = snapshotAge > 30 || this._hass?.connection?.connected === false;
    for (const candidate of [...(b.candidates || []), ...(b.approved || [])]) {
      if (!this._beaconPickerSummary(candidate, snapshotAge, snapshotStale).live) continue;
      const sources = candidate.sources?.length ? candidate.sources : candidate.telemetry?.sources || [];
      for (const source of sources) {
        const rssi = source.last_rssi ?? source.rssi;
        const sourceId = source.source_id || source.entry_id || source.title;
        if (!(source.current === true || source.observation_current === true) || !source.window_id
          || typeof rssi !== "number" || typeof source.last_seen !== "number"
          || typeof source.age !== "number" || source.age + snapshotAge > 5) continue;
        baseline.set(`${candidate.key}|${candidate.address_type}|${sourceId}`, {
          rssi, seen: source.last_seen, samples: source.sample_count || 0, window: source.window_id, profile: source.rssi_source,
        });
      }
    }
    this._beaconIdentify = { baseline, recordedAt: Date.now() / 1000, compare: false };
  }

  _rememberBeaconReports() {
    const at = Date.now();
    for (const entry of this._thermostats || [])
      if (entry.beacons) this._beaconStatusAt.set(entry.entry_id, at);
  }

  _beaconTelemetry(candidate, receiver, snapshotAge, snapshotStale) {
    const telemetry = candidate.telemetry || {};
    const finite = (value) => typeof value === "number" && Number.isFinite(value);
    const stamp = (value) => finite(value) && value >= 1577836800 && value <= Date.now() / 1000 + 5
      ? new Date(value * 1000).toLocaleString() : null;
    const ttl = finite(telemetry.max_sample_age_s) ? telemetry.max_sample_age_s
      : finite(receiver.max_sample_age_s) ? receiver.max_sample_age_s : 15;
    const sources = Array.isArray(telemetry.sources) ? telemetry.sources : candidate.sources || [];
    const latest = [...sources].filter((source) => finite(source.age)).sort((a, b) => a.age - b.age)[0];
    const lastSeen = Object.hasOwn(telemetry, "last_seen") ? telemetry.last_seen : candidate.last_seen;
    const age = finite(telemetry.age) ? telemetry.age + snapshotAge
      : finite(candidate.age) ? candidate.age + snapshotAge : finite(latest?.age) ? latest.age + snapshotAge : null;
    const rssi = Object.hasOwn(telemetry, "last_rssi") ? telemetry.last_rssi : latest?.rssi;
    const smoothed = telemetry.last_smoothed_rssi;
    const reportedLive = Object.hasOwn(telemetry, "measurement_live") ? telemetry.measurement_live === true : null;
    const liveSources = sources.filter((source) => reportedLive !== false && !snapshotStale && finite(source.age) && source.age + snapshotAge <= ttl
      && (source.current === true || source.observation_current === true) && source.receiver_coverage !== false);
    const live = !snapshotStale && age !== null && age <= ttl
      && (reportedLive === true || reportedLive === null && liveSources.length > 0);
    const detected = stamp(lastSeen);
    const status = live ? "Detected recently" : snapshotStale ? "Historical readings · live updates unavailable"
      : detected ? telemetry.coverage === false ? "Last detection · receiver coverage unavailable" : "No recent detection"
      : "No detection recorded";
    const lastReceiver = telemetry.last_receiver?.title || latest?.title;
    const signal = finite(rssi) ? `${Math.round(rssi)} dBm${finite(smoothed) ? ` · smoothed ${Math.round(smoothed)} dBm` : ""}` : "Not reported";
    const lastDetected = detected ? `${detected}${age !== null ? ` · ${firmwareAge(age)} ago` : ""}` : "No saved detection";
    const receivedBy = liveSources.map((source) => source.title).filter(Boolean);
    if (live && !receivedBy.length && lastReceiver) receivedBy.push(lastReceiver);
    const change = telemetry.signal_change || {};
    const changeFresh = finite(change.expires_at) ? change.expires_at > Date.now() / 1000 : snapshotAge <= 5;
    const changed = live && changeFresh && change.state === "detected" && change.active === true;
    const changeText = changed ? `Radio signal changed${finite(change.delta_db) ? ` · ${Math.abs(change.delta_db).toFixed(1)} dB` : ""} · possible movement`
      : live && change.state === "steady" ? "No recent signal change" : "Signal change unknown";
    const details = sources.map((source) => {
      const sourceAge = finite(source.age) ? source.age + snapshotAge : null;
      const current = liveSources.includes(source);
      return `${source.title || "Receiver"}: ${finite(source.rssi) ? `${Math.round(source.rssi)} dBm` : "signal not reported"}${sourceAge !== null ? ` · ${firmwareAge(sourceAge)} ago` : ""} · ${current ? "recent detection" : "historical"}`;
    }).join("; ");
    const field = (label, value) => `<div><span>${esc(label)}</span><strong>${esc(value)}</strong></div>`;
    return { status, html: `<div class="beacon-facts">${field("Last detected", lastDetected)}${field("Latest signal", signal)}${field("Last receiver", lastReceiver || "Not reported")}${field("Recent receivers", receivedBy.join(", ") || "No fresh detection")}</div><span class="sub">${esc(changeText)}</span>${details ? `<span class="sub">${esc(details)}</span>` : ""}` };
  }

  _refreshBeacons() {
    if (!this.isConnected || document.hidden || (this._tab !== "device" && !this._current?.receiver_only)) return;
    const section = this.shadowRoot?.querySelector("[data-beacons-section]");
    if (!section || section.dataset.entry !== this._current?.entry_id) return;
    if ((section.contains(this._pointerOrigin) && Date.now() < this._pointerUntil)
      || section.querySelector(":active") || this._userEventDepth
      || (section.contains(this._interactionControl) && this._picking())) return;
    const active = section.contains(this.shadowRoot.activeElement) ? this.shadowRoot.activeElement : null;
    if (["beacon-calibration-distance", "phone-name", "beacon-person", "beacon-greeting-name", "beacon-greeting-distance"].includes(active?.dataset.input)) return;
    const focus = active ? { action: active.dataset.beaconAction, key: active.dataset.key, href: active.dataset.href,
      input: active.dataset.input, act: active.dataset.act, summary: active.tagName === "SUMMARY"
        ? active.parentElement?.hasAttribute("data-beacon-reception") ? "[data-beacon-reception]>summary" : "[data-beacon-other]>summary" : null } : null;
    const next = document.createElement("template");
    next.innerHTML = this._isBeaconManager() ? this._beaconsSection() : this._beaconShortcut();
    const replacement = next.content.firstElementChild;
    section.replaceWith(replacement);
    const target = focus?.action ? [...replacement.querySelectorAll('[data-act="beacon"]')].find((button) => button.dataset.beaconAction === focus.action && button.dataset.key === focus.key)
      : focus?.href ? [...replacement.querySelectorAll("[data-href]")].find((link) => link.dataset.href === focus.href)
      : focus?.input ? [...replacement.querySelectorAll("[data-input]")].find((control) => control.dataset.input === focus.input && (!focus.key || control.dataset.key === focus.key))
      : focus?.act ? [...replacement.querySelectorAll("[data-act]")].find((button) => button.dataset.act === focus.act)
      : focus?.summary ? replacement.querySelector(focus.summary) : null;
    target?.focus({ preventScroll: true });
  }

  _beaconCalibrationAction(action, key) {
    const candidate = this._current?.beacons?.approved?.find((item) => item.key === key);
    if (!candidate) return;
    const { calibration, selected, reference, token } = this._beaconCalibrationChoice(candidate);
    if (!selected) return;
    const referenceM = Number(reference);
    if (action === "calibration_start" && (!selected.can_start || !Number.isFinite(referenceM)
      || referenceM < (calibration.reference_min_m ?? 0.1) || referenceM > (calibration.reference_max_m ?? 30))) return;
    this._beaconCalibrationInputs.set(`${this._current?.entry_id}|${key}`, { source: token(selected), reference });
    let scope = selected;
    if (candidate.kind === "private_ble" && ["calibration_clear", "calibration_cancel"].includes(action)) {
      const records = action === "calibration_clear" ? calibration.records : calibration.captures;
      scope = [...(records || [])].reverse().find((item) => item.source_id === selected.source_id && item.rssi_source === selected.rssi_source) || selected;
    }
    this._beaconAction(action, key, { source_id: selected.source_id, address: scope.address, address_type: scope.address_type,
      ...(action === "calibration_start" ? { reference_m: referenceM } : {}) });
  }

  async _beaconAction(action, key, parameters = {}) {
    const entry = this._current;
    if (!entry || this._beaconBusy) return;
    if (action === "monitor" && !confirm("Add to Home Assistant?\n\nThis observes its current advertised Bluetooth address. A changing address or rotating Find My identity may stop matching. It does not identify or follow a physical AirTag and creates no home/away tracker.")) return;
    this._beaconBusy = true;
    this._beaconAddResults.delete(entry.entry_id);
    this._beaconNotices.set(entry.entry_id, "Sending request…");
    this._refreshBeacons();
    try {
      const result = await this._hass.callWS({ type: "plumage/beacons", entry_id: entry.entry_id, action,
        ...(key ? { key } : {}), ...parameters, ...(["add", "monitor"].includes(action) ? { acknowledge_identity_changes: true } : {}) });
      if (result.beacons) entry.beacons = result.beacons;
      this._beaconStatusAt.set(entry.entry_id, Date.now());
      if (["add", "enroll", "monitor"].includes(action)) this._beaconAddResults.set(entry.entry_id, {
        key: result.added_key || key, devices: Array.isArray(result.ha_devices) ? result.ha_devices : [],
      });
      this._beaconNotices.set(entry.entry_id, action === "ring" ? "Ring request sent to the tag’s Home Assistant integration."
        : ["add", "enroll", "monitor"].includes(action) ? "Added to Home Assistant. Waiting for the next observation to create its device."
        : action === "calibration_start" ? "Calibration capture started. Keep the tag at the measured distance until capture finishes."
        : action === "calibration_cancel" ? "Calibration cancelled."
        : action === "calibration_clear" ? "Calibration cleared for this receiver and advertised address."
        : action === "forget" ? "Approval removed."
        : action === "ignore" ? "Hidden for this discovery session." : "Request sent. The receiver’s reported status confirms when it is applied.");
    } catch (error) {
      this._beaconNotices.set(entry.entry_id, error?.message || String(error));
    } finally {
      this._beaconBusy = false;
      this._statusAt = 0;
      this._pollStatus();
      this._render();
    }
  }

  _privacyStamp(value) {
    if (!Number.isFinite(value) || value < 1577836800 || value > Date.now() / 1000 + 5) return "Time not verified";
    return new Date(value * 1000).toLocaleString();
  }

  _privacyDestination(destination) {
    if (!destination || typeof destination.host !== "string") return "Not reported";
    const host = destination.host.includes(":") ? `[${destination.host}]` : destination.host;
    return `${destination.scheme || "network"}://${host}${Number.isInteger(destination.port) ? `:${destination.port}` : ""}`;
  }

  _privacyStatus(value) {
    const labels = {
      checked: "Checked", missing: "Source or required entry not found", unreadable: "Source could not be read · cause not reported",
      malformed: "Source format could not be interpreted", too_large: "Source exceeds the report limit",
      disabled: "Disabled in configuration", not_configured: "Not configured", not_reported: "Not reported",
      not_measured: "Not measured", unsupported: "Not supported", no_permission: "Permission denied",
      not_found: "Not found", unavailable: "Unavailable", unknown: "Not reported",
    };
    return labels[value] || "Not reported";
  }

  _privacyTab() {
    return `<div class="privacy-workspace">${this._privacySection()}</div>`;
  }

  _privacySection() {
    const entry = this._current;
    const report = entry?.privacy;
    const freshness = report?.freshness || {};
    const configuration = report?.configuration || {};
    const credentials = configuration.credentials?.native_device_auth || {};
    const routing = configuration.native_routing || {};
    const blocking = configuration.blocking || {};
    const hosts = blocking.hosts || {};
    const firewall = blocking.firewall || {};
    const kernel = firewall.kernel || {};
    const destinations = configuration.destinations || {};
    const observation = report?.observation || {};
    const reported = report?.reported === true;
    const disconnected = this._hass?.connection?.connected === false;
    const headings = {
      fresh: "Recent device report", retained: "Saved report · awaiting a live report",
      stale: "Report is stale", offline: "Connection offline · last received report",
      clock_unknown: "Report received · device clock unverified",
      order_unknown: "Report received · sample order unverified", awaiting_sample: "Reconnected · waiting for a new privacy sample",
      not_reported: "Privacy has not been reported", invalid_report: "Latest report unreadable · last readable data shown",
    };
    const heading = disconnected ? "Home Assistant disconnected · last received report"
      : headings[freshness.status] || "Privacy has not been reported";
    const id = credentials.assigned_cred_id;
    const secret = credentials.assigned_cred_secret;
    const credentialSummary = id === "present" && secret === "present" ? "Device ID and secret present"
      : id === "present" || secret === "present" ? "Some device credentials present"
        : credentials.status === "checked" && id === "absent" && secret === "absent" ? "Not found in checked settings" : "Not reported";
    const registration = routing.registration || {};
    const routeSummary = registration.status !== "checked" ? this._privacyStatus(registration.status)
      : registration.route === "loopback" ? "Configured to this Nest (loopback)"
        : registration.route === "non_loopback" ? "Non-loopback address configured" : "Destination reported · route unknown";
    const hostSummary = hosts.status !== "checked" ? this._privacyStatus(hosts.status)
      : hosts.ipv4_complete === true && hosts.ipv6_complete === true ? "Seven names · IPv4 and IPv6 sink entries"
        : hosts.ipv4_complete === true || hosts.ipv6_complete === true ? "Partial sink-entry coverage"
          : hosts.ipv4_complete === false && hosts.ipv6_complete === false ? "Complete sink-entry coverage not found" : "Coverage not reported";
    const hasSnapshot = ["sampled", "observed_snapshot", "partial"].includes(observation.status) && Array.isArray(observation.connections);
    const connections = hasSnapshot ? observation.connections.slice(0, 32) : [];
    const hasListeners = hasSnapshot && Array.isArray(observation.listeners);
    const listeners = hasListeners ? observation.listeners.slice(0, 32) : [];
    const snapshotSummary = hasSnapshot ? `${connections.length} socket${connections.length === 1 ? "" : "s"} in ${observation.status === "partial" ? "partial " : ""}snapshot` : "Not measured";
    const row = (label, value) => `<div class="kv"><span>${esc(label)}</span><span class="privacy-value">${esc(value)}</span></div>`;
    const previous = this.shadowRoot?.querySelector("[data-privacy-section]");
    const disclosureState = new Map(previous?.dataset.entry === entry?.entry_id
      ? [...previous.querySelectorAll("details[data-privacy-disclosure]")].map((element) => [element.dataset.privacyDisclosure, element.open]) : []);
    const open = (key) => disclosureState.get(key) !== false ? " open" : "";
    const found = (value) => value === true ? "Found" : value === false ? "Not found" : "Unknown";
    const complete = (value) => value === true ? "All seven · no conflicting mapping found" : value === false ? "Incomplete or conflicting" : "Unknown";
    const endpoint = (value) => value?.status === "checked" ? this._privacyDestination(value.destination) : this._privacyStatus(value?.status);
    const socketEndpoint = (address, port) => typeof address === "string" && Number.isInteger(port)
      ? `${address.includes(":") ? `[${address}]` : address}:${port}` : "Not reported";
    const kernelFlag = (value) => kernel.status !== "checked" ? "Unknown"
      : ({ enabled: "Enabled in kernel", module: "Module support configured", disabled: "Disabled in kernel" })[value] || "Unknown";
    const kernelSummary = kernel.status === "checked" ? kernelFlag(kernel.netfilter) : this._privacyStatus(kernel.status);
    const ruleReason = ({ kernel_netfilter_disabled: "Netfilter device rules unsupported · disabled in this kernel",
      rules_not_inspected: "Rules not inspected", kernel_support_unknown: "Kernel support unknown · rules not inspected" })[firewall.device_rules_reason] || "Not checked";
    const names = { native: "Native thermostat", nlclient: "Native thermostat", thaw: "Thaw", nestlocal: "Thaw", connmand: "Network manager", ntpd: "Time client", other: "Other process", unknown: "Not attributed", unattributed: "Not attributed" };
    const scopes = { loopback: "This Nest", private: "Private network", link_local: "Local link", public: "Public address", multicast: "Multicast", unspecified: "Unspecified", unknown: "Scope unknown" };
    const words = (value) => String(value || "Unknown").slice(0, 80).replaceAll("_", " ");
    const requested = blocking.requested?.block_cloud;
    const hostEntries = Array.isArray(hosts.entries) ? hosts.entries.slice(0, 7) : [];
    const hostTable = hostEntries.length ? `<div class="privacy-table-wrap" data-privacy-scroll="hosts"><table class="privacy-table privacy-host-table"><thead><tr><th>Exact reported name</th><th>IPv4 sink<br>0.0.0.0</th><th>IPv6 sink<br>::</th><th>Conflicting mapping</th></tr></thead><tbody>${hostEntries.map((item) => {
      const checked = hosts.status === "checked";
      return `<tr><td class="mono">${esc(item.host)}</td><td>${esc(found(checked ? item.ipv4_sink : null))}</td><td>${esc(found(checked ? item.ipv6_sink : null))}</td><td>${esc(checked && item.conflict === true ? "Found" : checked && item.conflict === false ? "None found" : "Unknown")}</td></tr>`;
    }).join("")}</tbody></table></div>` : `<p class="muted small">No per-name evidence was reported. The seven-name list has not been inferred.</p>`;
    const table = connections.length ? `<div class="privacy-table-wrap" data-privacy-scroll="connections"><table class="privacy-table"><thead><tr><th>Local endpoint on Nest</th><th>Socket peer</th><th>State</th><th>Process</th></tr></thead><tbody>${connections.map((connection) => {
      const peer = socketEndpoint(connection.destination_ip, connection.destination_port);
      const local = socketEndpoint(connection.local_address, connection.local_port);
      const processes = (connection.process_labels || []).slice(0, 8).map((label) => names[label] || "Not attributed").join(", ") || "Not attributed";
      return `<tr><td class="mono">${esc(local)}</td><td><span class="mono">${esc(peer)}</span><span class="sub">${esc(String(connection.protocol || "").toUpperCase())} · ${esc(scopes[connection.destination_scope] || "Scope unknown")}</span></td><td>${esc(words(connection.state))}</td><td>${esc(processes)}</td></tr>`;
    }).join("")}</tbody></table></div>` : `<p class="muted small">${hasSnapshot ? "No sockets are listed in this snapshot. Completed or brief connections may be missed." : "No readable connection snapshot is available."}</p>`;
    const listenerTable = listeners.length ? `<div class="privacy-table-wrap" data-privacy-scroll="listeners"><table class="privacy-table"><thead><tr><th>Listening endpoint on Nest</th><th>State</th><th>Process</th></tr></thead><tbody>${listeners.map((listener) => {
      const processes = (listener.process_labels || []).slice(0, 8).map((label) => names[label] || "Not attributed").join(", ") || "Not attributed";
      return `<tr><td class="mono">${esc(socketEndpoint(listener.local_address, listener.local_port))}<span class="sub">TCP · ${esc(String(listener.family || "").toUpperCase())}</span></td><td>Listen</td><td>${esc(processes)}</td></tr>`;
    }).join("")}</tbody></table></div>` : `<p class="muted small">${hasListeners ? "No TCP listeners are listed in this snapshot. Missing or partial coverage can hide listeners." : "TCP listener details were not reported. Older firmware does not provide them."}</p>`;
    const coverage = typeof observation.coverage === "object" && observation.coverage ? observation.coverage : {};
    const coverageRows = coverage.tables ? Object.entries(coverage.tables).slice(0, 4).map(([name, value]) => row(`${name.toUpperCase()} table`, `${words(value?.status)}${value?.unavailable_reason && value.unavailable_reason !== "unknown" ? ` · ${words(value.unavailable_reason)}` : ""}`)).join("") : "";
    const omitted = Number.isInteger(coverage.consumer_omitted_connections) ? coverage.consumer_omitted_connections : 0;
    const truncated = coverage.truncated === true || omitted > 0;
    const omittedListeners = Number.isInteger(coverage.consumer_omitted_listeners) ? coverage.consumer_omitted_listeners : null;
    const listenersTruncated = omittedListeners > 0 || Object.values(coverage.tables || {}).some((table) => table?.listeners_truncated === true);
    const listenerCoverage = ["tcp", "tcp6"].map((name) => {
      const value = coverage.tables?.[name] || {};
      const counts = Number.isInteger(value.listener_rows_retained) && Number.isInteger(value.listener_rows_scanned)
        ? `${value.listener_rows_retained} retained of ${value.listener_rows_scanned} seen${Number.isInteger(value.omitted_listener_rows) ? ` · ${value.omitted_listener_rows} omitted by device limit` : ""}` : "Listener counts not reported";
      return row(`${name.toUpperCase()} listener coverage`, counts);
    }).join("");
    const reportTime = reported ? this._privacyStamp(report.reported_at) : "Not reported";
    const sampledTime = hasSnapshot ? this._privacyStamp(observation.sampled_at) : "Not measured";
    const received = reported ? this._privacyStamp(freshness.received_at) : "Not received";
    const age = Number.isFinite(freshness.receipt_age) ? ` · received ${firmwareAge(freshness.receipt_age)} ago` : "";
    const routesDetail = [["Native registration destination", routing.registration], ["Thaw service origin", routing.daemon_origin], ["Thaw configured listener", routing.daemon_listen]]
      .map(([label, value]) => row(label, endpoint(value))).join("");
    const checks = [["Native thermostat (nlclient)", "nlclient"], ["Network manager (connmand)", "connmand"]].map(([label, name]) => {
      const check = blocking.connectivity_checks?.[name] || {};
      return `<h4>${esc(label)}</h4>${row("Binary source", check.source && check.source !== "unknown" ? check.source : "Not reported")}${row("Scan status", this._privacyStatus(check.status))}
        ${row("Google check URL", found(check.status === "checked" ? check.google_url_present : null))}${row("Cloudflare check URL", found(check.status === "checked" ? check.cloudflare_url_present : null))}${row("Binary scan recorded", this._privacyStamp(check.checked_at))}`;
    }).join("");
    const services = [["MQTT broker", destinations.mqtt], ["Thaw SNTP server", destinations.ntp], ["Thaw release metadata server", destinations.releases]]
      .map(([label, service]) => row(label, endpoint(service))).join("");
    const stockTime = [["System time client (ntpd)", "ntpd", "/etc/ntp.conf"], ["Network manager (connmand) fallback time", "connman", "/etc/connman/main.conf"]]
      .map(([label, name, path]) => {
        const value = destinations.stock_ntp?.[name] || {};
        const servers = (value.destinations || []).map((destination) => this._privacyDestination(destination)).join(", ");
        return `<h4>${esc(label)}</h4>${row("Configuration source", path)}${row("Read status", value.status === "missing" ? "Configuration file not found" : this._privacyStatus(value.status))}${row("Configured servers", value.status === "checked" ? servers || "No matching entries in checked file" : "Unknown")}`;
      }).join("");
    return `<section class="card pad privacy-connections" data-privacy-section data-entry="${esc(entry?.entry_id || "")}">
      <h2>Privacy and connections</h2>
      <p class="muted small" role="status"><strong>${esc(heading)}</strong>${esc(age)}</p>
      ${row("Native registration", routeSummary)}${row("Stored device credentials", credentialSummary)}${row("Google account association", "Not checked · no account ID reported")}
      <details class="privacy-hosts" data-privacy-disclosure="hosts"${open("hosts")}>
        <summary><span>Vendor-name blocking</span><span class="privacy-value">${esc(hostSummary)}</span></summary>
        ${row("Host-file check", this._privacyStatus(hosts.status))}${row("IPv4 sink coverage", complete(hosts.ipv4_complete))}${row("IPv6 sink coverage", complete(hosts.ipv6_complete))}
        ${hostTable}
        <p class="muted small">This reports entries read from /etc/hosts. A sink entry maps that exact name to 0.0.0.0 or ::. A conflict means another non-sink address was also found; its address and family are not reported. These are resolver entries, not a list of blocked destination IPs or proof that a connection was prevented.</p>
      </details>
      ${row("Whole-device firewall", "Not measured")}${row("Netfilter kernel support", kernelSummary)}${row("Connection snapshot", snapshotSummary)}
      <p class="muted small">Stored device credentials do not establish an authenticated Google account. Name blocking covers a limited list; device firewall rules and router enforcement have not been checked.</p>
      ${!reported ? `<p class="muted small">${report?.supported === false ? "This firmware does not publish privacy reports." : "Waiting for a supported privacy report from this Nest."}</p>` : ""}
      <details data-privacy-details data-privacy-disclosure="details"${open("details")}>
        <summary>Configuration and connection details</summary>
        <h3>Report timing</h3>${row("Device report", reportTime)}${row("Received by Home Assistant", received)}${row("Socket snapshot", sampledTime)}
        <h3>Native service configuration</h3>${routesDetail}
        <p class="muted small">Registration is where the native thermostat is configured to discover services. Service origin is the address Thaw advertises. Listener is Thaw’s configured server address, not a measured listening socket. Loopback (127.0.0.1 or ::1) refers to this Nest. An HTTPS port of 443 does not identify Google or show who opened a connection.</p>
        <h3>Saved credentials and account</h3>${row("Settings presence check", this._privacyStatus(credentials.status))}
        <p class="muted small">Only presence of a device ID and device secret is reported. Their values and any Google account ID are not provided. No Google authentication or account-association lookup is performed.</p>
        <h3>Firewall evidence</h3>${row("Effective device firewall rules", ruleReason)}${row("Router policy", "Not checked · not visible from this device")}
        ${row("Running-kernel configuration", this._privacyStatus(kernel.status))}${row("Netfilter support", kernelFlag(kernel.netfilter))}${row("IPv6 support", kernelFlag(kernel.ipv6))}
        <p class="muted small">Kernel support is separate from effective firewall enforcement. A reported disabled Netfilter option means Netfilter rules cannot be enforced by this kernel. Enabled or module support does not establish installed or working rules. The kernel scan is cached for the monitoring session; missing evidence stays unknown. Router enforcement is not measured.</p>
        <h3>Requested setup option</h3>${row("Vendor-name blocking requested", blocking.requested?.status === "checked" ? requested === true ? "Enabled in setup record" : requested === false ? "Disabled in setup record" : "Unknown" : this._privacyStatus(blocking.requested?.status))}
        <p class="muted small">This is the saved setup choice, not the present host-file contents or an effective firewall policy. Inspect Vendor-name blocking above for the separately reported host-file evidence.</p>
        <h3>Configured Thaw destinations</h3>${services}
        <p class="muted small">Only scheme, host and port are reported; URL paths are omitted. The release metadata server is separate from the package server used for an installation. A GitHub API destination does not establish that a package was downloaded from GitHub. A package may be served by local Home Assistant; package URLs and download history are not included here.</p>
        <details data-privacy-disclosure="time-sources"${open("time-sources")}><summary>System and network-manager time sources</summary>${stockTime}
          <p class="muted small">These are separate from Thaw’s own SNTP setting above. ntpd reports server/pool entries; connmand reports FallbackTimeservers in its configuration file. A missing or unreadable file does not mean time synchronization is disabled. Active clients, DHCP-supplied servers and successful time requests are not measured.</p>
        </details>
        <details data-privacy-disclosure="binary-scans"${open("binary-scans")}><summary>Connectivity-check URL scans</summary>${checks}
          <p class="muted small">The recognized Google and Cloudflare connectivity-check URL strings are scanned in each binary once per monitoring session. The scan keeps its own timestamp. Finding the Cloudflare URL is configuration evidence, not evidence that a Cloudflare request ran or sent data; absence of a recognized string does not prove no other checks exist.</p>
        </details>
        <h3>Momentary connection snapshot</h3>
        <p class="muted small">These are socket peers seen at the sample time. A snapshot cannot establish which side opened a connection, completed traffic, byte totals, encrypted contents, Google ownership, or firewall enforcement. A peer ending in :443 is not a measured local listener and does not identify its operator.</p>
        <p class="muted small">The current network namespace is sampled sequentially. Unconnected UDP sockets are excluded. Process labels are best-effort name matches, not verified identities. The local endpoint is this Nest’s side of a peer socket; it is not a listening socket.</p>
        ${coverageRows}${truncated ? `<p class="muted small">Snapshot coverage is truncated or bounded. This peer list shows at most 32 entries${omitted ? `; ${omitted} additional peer entries were omitted by Plumage` : ""}.</p>` : ""}${table}
        <details data-privacy-disclosure="listeners"${open("listeners")}><summary>TCP listening sockets on this Nest</summary>
          <p class="muted small">Listeners are reported separately from peer sockets. A Thaw listener at loopback port 443 serves local HTTPS; a native client can have its own local port and that listener as its peer. Port 443 alone identifies neither the process nor Google. A wildcard or interface listener does not establish LAN or internet reachability; firewall and router policy are not measured. UDP listeners are not included.</p>
          ${listenerCoverage}${listenersTruncated ? `<p class="muted small">Listener coverage was truncated; at most 32 are shown${omittedListeners ? ` and ${omittedListeners} additional listeners were omitted by Plumage` : ""}.</p>` : ""}${listenerTable}
        </details>
      </details>
      <a class="btn ghost" data-privacy-focus="documentation" href="https://github.com/booyasatoshi/plumage/blob/main/docs/DEVICE_PRIVACY.md" target="_blank" rel="noopener">Privacy details</a>
    </section>`;
  }

  _refreshPrivacy() {
    if (!this.isConnected || document.hidden || this._tab !== "privacy") return;
    const section = this.shadowRoot?.querySelector("[data-privacy-section]");
    if (!section || section.dataset.entry !== this._current?.entry_id) return;
    // Share the existing pointer gesture window, scoped to this card. A poll
    // must not replace a disclosure between pointerdown and its resulting click.
    if ((section.contains(this._pointerOrigin) && Date.now() < this._pointerUntil)
      || section.querySelector(":active") || this._userEventDepth) return;
    const markup = this._privacySection();
    if (section._privacyMarkup === markup) return;
    const active = this.shadowRoot.activeElement;
    const focusedDisclosure = section.contains(active) && active?.tagName === "SUMMARY" ? active.parentElement.dataset.privacyDisclosure : null;
    const focusedLink = section.contains(active) ? active?.dataset.privacyFocus : null;
    const scroll = new Map([...section.querySelectorAll("[data-privacy-scroll]")].map((element) => [element.dataset.privacyScroll, [element.scrollTop, element.scrollLeft]]));
    const next = document.createElement("template");
    next.innerHTML = markup;
    const replacement = next.content.firstElementChild;
    replacement._privacyMarkup = markup;
    section.replaceWith(replacement);
    for (const element of replacement.querySelectorAll("[data-privacy-scroll]")) {
      const position = scroll.get(element.dataset.privacyScroll);
      if (position) { element.scrollTop = position[0]; element.scrollLeft = position[1]; }
    }
    const focus = focusedDisclosure
      ? [...replacement.querySelectorAll("details[data-privacy-disclosure]")].find((element) => element.dataset.privacyDisclosure === focusedDisclosure)?.querySelector("summary")
      : focusedLink ? [...replacement.querySelectorAll("[data-privacy-focus]")].find((element) => element.dataset.privacyFocus === focusedLink) : null;
    focus?.focus({ preventScroll: true });
  }

  _pairedSensors() {
    const t = this._current;
    const sensors = t.paired_sensors || [];
    if (!sensors.length) return "";
    const body = sensors.map((sensor) => `<div class="kv"><span>${esc(sensor.name)}<span class="sub mono">${esc(sensor.id)}</span></span><span>${sensor.active ? "In use" : "Paired"}</span></div>`).join("");
    return `<h3>Bluetooth temperature sensors</h3>${body}`;
  }

  // Report the heating role and current activity separately from card visibility.
  _role() {
    const t = this._current;
    const id = t.role_switch;
    const roleState = id && this._hass.states[id]?.state;
    const climate = t.climate && this._hass.states[t.climate];
    const native = t.thermostat_status || {};
    const mode = climate && !["unknown", "unavailable"].includes(climate.state) ? climate.state : native.mode;
    const action = climate?.attributes.hvac_action || native.action;
    const disabled = t.thermostat_role === "controller_only" || roleState === "off";
    const reported = t.role_reported || roleState === "on" || !!mode;
    const heading = disabled ? "Thermostat controls disabled" : reported ? "Thermostat controls available" : "Thermostat status not reported";
    const words = (value) => String(value || "").replaceAll("_", " ").replaceAll("-", " ");
    const status = disabled
      ? "This Nest reports that its thermostat role is off. Cards and sensor readings remain available."
      : reported
        ? "The Nest provides its native heating controls. Whether its thermostat card is visible does not change this role."
        : "Plumage has no current report confirming the thermostat role. A missing role switch does not mean heating is disabled.";
    return `<section class="card pad device-heating">
        <h2>Heating and cooling</h2>
        <div class="heating-status" role="status"><strong>${heading}</strong><p class="muted small">${status}</p></div>
        <div class="kv"><span class="muted">Mode</span><span>${esc(mode ? words(mode) : "Not reported")}</span></div>
        <div class="kv"><span class="muted">Current activity</span><span>${esc(action ? words(action) : "Not reported")}</span></div>
        ${id && ["on", "off"].includes(roleState) ? `<div class="kv"><span>Enable thermostat controls<span class="sub">Changes the heating role · applies immediately after confirmation</span></span>${this._switch("role", roleState === "on", "Enable thermostat controls")}</div>` : `<p class="muted small">This firmware manages the heating role through the Nest's existing settings.</p>`}
        ${!disabled ? this._heatControl() : ""}
        ${this._wwn()}
        ${t.climate ? `<button class="btn ghost" data-act="more" data-id="${esc(t.climate)}">Open thermostat controls</button>` : ""}
        ${this._roomTemperatureSection()}
      </section>`;
  }

  // Heating control by Home Assistant (nestlocal demand.rs): something in
  // Home Assistant decides when to heat, through the Call for heat switch.
  _heatControl() {
    const t = this._current;
    if (t.capabilities?.heat_control === false) return "";
    const id = own(t, "switch", "_heat_control");
    if (!id) return "";
    const on = this._hass.states[id]?.state === "on";
    const phase = this._hass.states[own(t, "sensor", "_heat_control_phase")];
    const call = t.entities?.call_for_heat;
    const asking = call && this._hass.states[call];
    const rooms = asking?.attributes.rooms || [];
    const status = phase && HEAT_PHASES[phase.state];
    return `<div class="kv"><span>Heating control by Home Assistant<span class="sub">${on ? esc(status || "On") : "Off: the Nest decides when to heat"}</span></span>${this._switch("heatctl", on, "Heating control by Home Assistant")}</div>
      ${on && call ? `<div class="kv"><span class="muted">Call for heat<span class="sub">${asking?.state === "on" ? esc(rooms.length ? `Asking for ${rooms.join(", ")}` : "Asking for heat") : "Not asking"}</span></span><span class="mono small">${esc(call)}</span></div>` : ""}
      <p class="muted small">${
        on
          ? "Your automations, valves or zoning decide when to heat by turning the Call for heat switch on and off. The Call for heat switch is the only say: a temperature set on the Nest's dial or its climate entity is put back. If Home Assistant stops asking for 10 minutes, the Nest goes back to its own schedule."
          : "For radiator valves or zoning in Home Assistant: the Nest only fires the boiler when Home Assistant's Call for heat switch asks it to. Its schedule waits aside and comes back if Home Assistant stops asking."
      }</p>`;
  }

  // A Heat Link model heating without its Heat Link (nestlocal's
  // using_wwn_boiler), switched with a reboot.
  _wwn() {
    const id = this._current.wwn_switch;
    if (!id) return "";
    const on = this._hass.states[id]?.state === "on";
    return `<div class="kv"><span>Works With Nest boiler<span class="sub">${on ? "On: heats through its own W1 wire, no Heat Link" : "Off: heats through its Heat Link"}</span></span>${this._switch("wwn", on, "Works With Nest boiler")}</div>
      <p class="muted small">For a Nest with no Heat Link, or a boiler wired straight to the Nest's own base. Without it, a Nest that can't find its Heat Link can stop with error H71 or H74. Changing it reboots the Nest.</p>`;
  }

  _hotWater() {
    return (this._current.own || []).some((e) => e.endsWith("_hot_water_schedule") || e.endsWith("_hot_water"));
  }

  // What turning the switch does, said before it does it.
  _roleDialog() {
    const off = this._acting();
    const water = this._hotWater();
    const name = esc(this._thermostatName());
    const items = off
      ? [
          `Its heating${water ? " and hot water turn" : " turns"} <b>off</b> now, and nothing can turn ${water ? "them" : "it"} back on while it's off. Its safety temperatures still protect against frost.`,
          "Home Assistant loses its thermostat: the climate entity, schedules, Eco, Auto-Schedule, Home/Away and the other heating controls. Automations and dashboards that use them stop working.",
          "Its card and heating settings go from the Nest's screen. Your other cards stay.",
          "Its temperature and humidity sensors stay, with its motion, light and power sensors.",
        ]
      : [
          "Its heating goes back to the mode it was in (its hot water schedule too, if it had one), and it heats again if that calls for it.",
          "Home Assistant gets its thermostat and heating controls back, with the same entity IDs.",
          "Its card and heating settings come back on the Nest's screen.",
        ];
    return `<div class="scrim" data-act="closerole"></div>
      <div class="dialog" role="alertdialog" aria-modal="true" aria-labelledby="roletitle">
        <div class="head"><h2 id="roletitle">${off ? `Stop ${name} acting as a thermostat?` : `Make ${name} a thermostat again?`}</h2>
          <button class="icon" data-act="closerole" aria-label="Close"><ha-icon icon="mdi:close"></ha-icon></button></div>
        <ul class="role">${items.map((i) => `<li>${i}</li>`).join("")}</ul>
        <div class="actions"><span class="grow"></span>
          <button class="btn text" data-act="closerole">Cancel</button>
          <button class="btn solid ${off ? "danger" : ""}" data-act="roleconfirm">${off ? "Turn heating off" : "Turn heating back on"}</button></div>
      </div>`;
  }

  // Weather sources are display inputs; the optional room sensor is a heating input.
  _weatherSection() {
    const d = this._draft;
    const fields = (keys) => `<div class="weather-fields">${keys.map((key) => {
      const label = WEATHER_SENSOR_FIELDS.find(([field]) => field === key)[1];
      return this._entityField(`weather_sensor_${key}`, "sensor", label, d.weather_sensors[key] || (key === "temperature" ? d.outdoor_temperature : null));
    }).join("")}</div>`;
    return `<section class="card pad weather-sources">
      <div class="weather-provider"><h3>Conditions and forecast provider</h3>
        <p class="muted small">Choose the weather entity that supplies sunny, cloudy, rain or snow conditions and future forecasts. Outside temperature below can replace its current temperature; sensor readings do not replace its forecast.</p>
        ${this._entityField("weather", "weather", "Weather provider (optional)", d.weather)}
      </div>
      <div class="weather-help"><h3>Where this appears</h3>
        <ul class="muted small">
          <li><b>Current weather:</b> add this provider as a screen in Cards, choose the Weather layout in Glance, or add a Weather now Glance line. These show the condition and outside temperature.</li>
          <li><b>Forecasts:</b> Glance forecast and rain-arrival lines use the provider's forecasts.</li>
          <li><b>Individual measurements:</b> add the humidity, wind, dew point, UV, rainfall or other sensor in Cards, or choose that sensor for a Glance line. Filling in its source below does not add a screen or a row to the Weather layout.</li>
        </ul>
        <div class="actions"><button class="btn text" data-act="tab" data-tab="cards">Add sensor screens in Cards</button><button class="btn text" data-act="displaysection" data-section="glance">Edit Glance</button></div>
      </div>
      <fieldset class="weather-group"><legend>Temperature and humidity</legend>${fields(["temperature", "humidity", "apparent_temperature", "dew_point"])}</fieldset>
      <fieldset class="weather-group"><legend>Wind and pressure</legend>${fields(["wind_speed", "wind_gust_speed", "wind_bearing", "pressure"])}</fieldset>
      <fieldset class="weather-group"><legend>Rain and sky</legend>${fields(["rain_rate", "rain_total", "uv_index", "solar_irradiance", "cloud_coverage"])}</fieldset>
      <p class="muted small weather-help">These are saved source choices, not a list of measurements already on the Nest. A selected reading overrides matching current data where supported; additional measurements need a sensor screen or Glance sensor line. Weather sources are separate from the room temperature used for heating.</p>
    </section>`;
  }

  _roomTemperatureSection() {
    const d = this._draft;
    const can = this._current.room_sensor;
    const option = this._current.room_sensor_switch;
    const optionOn = option && this._hass.states[option]?.state === "on";
    return `<div class="device-section heating-temperature-source">
        <h3>Heating temperature source</h3>
        <p class="muted small">An optional Home Assistant room thermometer can supply the temperature the Nest regulates from. It falls back to its own sensor if readings stop.
        ${can ? "" : this._current.capabilities?.paired_sensors === true ? " This requires the external temperature option; existing paired Nest sensors remain available." : " This requires the Nest's external temperature option, which turns off its Bluetooth: real Nest Temperature Sensors stop working."}</p>
        ${option ? `<div class="kv"><span>External temperature option<span class="sub">${optionOn === can ? "Reboots the Nest when changed · applies immediately" : "Rebooting the Nest into it…"}</span></span>${this._switch("extoption", optionOn, "External temperature option")}</div>` : ""}
        ${this._entityField("room_sensor", "sensor", "Room thermometer (optional)", d.room_sensor, false, "temperature")}
        ${d.room_sensor && !can ? `<p class="badtext small">The external temperature option is off, so this Nest ignores the selected room thermometer.${option ? "" : " This firmware does not expose that option here."}</p>` : ""}
      </div>`;
  }

  _saveBar() {
    if (!this._dirty && !this._busy) return "";
    return `<div class="savebar" role="region" aria-label="Unsaved changes"><span>Unsaved changes</span><span class="grow"></span>
      <button class="btn text" data-act="revert" ${this._busy ? "disabled" : ""}>Revert</button>
      <button class="btn solid" data-act="save" ${this._busy ? "disabled" : ""}>${this._busy ? "Saving…" : "Save"}</button></div>`;
  }

  _candidates() {
    const mine = new Set(this._current.own || []);
    const taken = new Set(this._entities());
    const q = this._query.trim().toLowerCase();
    return Object.values(this._hass.states)
      .filter(
        (s) =>
          this._domains.includes(domainOf(s.entity_id)) &&
          (!mine.has(s.entity_id) || READING_DOMAINS.has(domainOf(s.entity_id))) &&
          !taken.has(s.entity_id),
      )
      .filter(
        (s) =>
          this._cardFilter === "all" ||
          (this._cardFilter === "readings") === READING_DOMAINS.has(domainOf(s.entity_id)),
      )
      .map((s) => ({
        id: s.entity_id,
        name: s.attributes.friendly_name || s.entity_id,
        icon: entityIcon(s.entity_id, s),
        reading: READING_DOMAINS.has(domainOf(s.entity_id)),
        value: `${s.state}${s.attributes.unit_of_measurement ? ` ${s.attributes.unit_of_measurement}` : ""}`,
      }))
      .filter((c) => !q || c.name.toLowerCase().includes(q) || c.id.includes(q))
      .sort((a, b) => a.name.localeCompare(b.name));
  }

  // The Add dialog's first choice: a glance face, unless the search is for
  // something else.
  _faceOffer() {
    const q = this._query.trim().toLowerCase();
    if (
      q &&
      !["glance", "face", "clock", "time", "weather", "calendar", "look"].some(
        (w) => w.startsWith(q) || q.startsWith(w),
      )
    )
      return "";
    const g = this._draft.glance;
    return `<div class="muted caps grouphead">Something to look at</div>
      <button class="pickrow faceoffer" data-act="addface">
        <span class="thumb"><span class="screen">${this._glanceThumb(g.layout, false)}</span></span>
        <span class="text"><span class="name">A glance face</span>
          <span class="sub wrap">The time, the weather, what's next or any sensor, as a card you can turn to. Starts as a copy of your glance.</span></span>
        <ha-icon icon="mdi:plus"></ha-icon></button>`;
  }

  // The Focus card, offered until it's among the cards.
  _focusOffer() {
    if (this._draft.order.includes(FOCUS)) return "";
    const q = this._query.trim().toLowerCase();
    if (q && !["focus", "pomodoro", "timer", "busy", "work"].some((w) => w.startsWith(q) || q.startsWith(w))) return "";
    return `<button class="pickrow faceoffer" data-act="addfocus">
        <span class="ico"><ha-icon icon="mdi:timer-outline"></ha-icon></span>
        <span class="text"><span class="name">Focus</span>
          <span class="sub wrap">A Pomodoro timer and a busy sign: focus blocks and breaks, and busy by itself while you're on a call. Runs on the Nest.</span></span>
        <ha-icon icon="mdi:plus"></ha-icon></button>`;
  }

  // A new face card, a copy of the day's glance, after the others.
  _addFace() {
    const d = this._draft;
    const g = d.glance;
    const id = newFaceId();
    d.faces[id] = {
      layout: g.layout,
      lines: JSON.parse(JSON.stringify(g.lines || {})),
      big: g.big || null,
      big_label: g.big_label || null,
      colour: g.colour !== false,
      actions: [],
      hold: null,
    };
    d.order.push(id);
    this._sel = d.order.length - 1;
    return id;
  }

  _addDialog() {
    const candidates = this._candidates();
    const list = candidates.slice(0, this._candidateLimit);
    return `<div class="scrim" data-act="closeadd"></div>
      <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="addtitle">
        <div class="head"><h2 id="addtitle">Add a card</h2><button class="icon" data-act="closeadd" aria-label="Close"><ha-icon icon="mdi:close"></ha-icon></button></div>
        <label class="hidden" for="search">Search</label>
        <input id="search" type="search" placeholder="Search lights, Apple TV, locks, Ambient Weather, sensors…" value="${esc(this._query)}" data-input="search" autocomplete="off">
        <label class="hidden" for="cardfilter">Entity type</label><select id="cardfilter" class="pick" data-input="cardfilter">
          ${[
            ["all", "All controls and readings"],
            ["controls", "Controls"],
            ["readings", "Weather and sensors"],
          ]
            .map(
              ([key, label]) =>
                `<option value="${key}" ${this._cardFilter === key ? "selected" : ""}>${label}</option>`,
            )
            .join("")}</select>
        <div class="results">${this._faceOffer()}${this._cardFilter === "readings" ? "" : this._focusOffer()}${list.length ? `<div class="muted caps grouphead">Entities · ${list.length} of ${candidates.length}</div>` : ""}${
          list.length
            ? list
                .map(
                  (c) => `<button class="pickrow" data-act="addone" data-id="${esc(c.id)}">
            ${this._thumbnail(c.id)}
            <span class="text"><span class="name">${esc(c.name)}</span><span class="sub">${esc(c.id)}${c.reading ? ` · ${esc(c.value)}` : ""}</span></span>
            <span class="muted small">${esc(KINDS[domainOf(c.id)] || "")}${c.reading ? " · read-only" : ""}</span></button>`,
                )
                .join("")
            : `<p class="muted center">No matching entities. Try another name or entity type.</p>`
        }
          ${candidates.length > list.length ? `<button class="btn ghost" data-act="morecandidates">Show more (${candidates.length - list.length} remaining)</button>` : ""}</div>
      </div>`;
  }

  // Events

  _click(e) {
    const el = e.target.closest("[data-act]");
    if (!el || el.disabled) return;
    const act = el.dataset.act;
    const d = this._draft;
    if (act.startsWith("focusswitch-")) {
      const key = act.slice("focusswitch-".length);
      d.focus[key] = !d.focus[key];
      this._render();
      return;
    }
    switch (act) {
      case "remove-thermostat":
        this._openRemoveThermostat();
        return;
      case "cancel-remove-thermostat":
        this._closeRemoveThermostat();
        return;
      case "confirm-remove-thermostat":
        this._removeThermostat();
        return;
      case "usb-install":
        this._openUsbInstaller();
        return;
      case "beacon-select":
        this._beaconSelected = this._beaconSelected === el.dataset.key ? null : el.dataset.key;
        this._render();
        return;
      case "phone-open":
        this._openPhoneSetup();
        return;
      case "phone-close":
        this._closePhoneSetup();
        return;
      case "phone-action":
        this._phoneAction(el.dataset.phoneAction);
        return;
      case "beacon-identify-open":
        this._beaconIdentify ||= {};
        this._render();
        return;
      case "beacon-identify-close":
        this._beaconIdentify = null;
        this._render();
        return;
      case "beacon-identify-baseline":
        this._recordBeaconBaseline();
        this._render();
        return;
      case "beacon-identify-compare":
        if (this._beaconIdentify?.baseline) this._beaconIdentify.compare = true;
        this._render();
        return;
      case "beacon": {
        if (this._isBeaconManager() && ["enable", "disable", "discover", "stop"].includes(el.dataset.beaconAction)) {
          const selected = this._selectedBeaconReceiver(this._current?.beacons?.receivers || []);
          if (!selected?.source_id || el.dataset.sourceId !== selected.source_id) {
            this._render();
            return;
          }
        }
        this._beaconAction(el.dataset.beaconAction, el.dataset.key, el.dataset.sourceId ? { source_id: el.dataset.sourceId } : {});
        return;
      }
      case "beacon-calibration":
        this._beaconCalibrationAction(el.dataset.calibrationAction, el.dataset.key);
        return;
      case "beacon-person-save":
        this._saveBeaconPersonSettings(el.dataset.key);
        return;
      case "beacon-person-discard":
        this._beaconPersonInputs.delete(`${this._current?.entry_id}|${el.dataset.key}`);
        this._render();
        return;
      case "beacon-person-toggle": {
        if (this._beaconBusy) return;
        const candidate = this._current?.beacons?.approved?.find((item) => item.key === el.dataset.key);
        if (!candidate) return;
        const choice = this._beaconPersonChoice(candidate);
        if (!choice.person) return;
        this._beaconPersonInputs.set(choice.inputKey, { ...choice.values, greeting_enabled: !choice.values.greeting_enabled });
        this._updateBeaconPersonControls(el.closest(".beacon-person-settings"), candidate);
        return;
      }
      case "beacon-person-calibration": {
        const entryId = this._current?.entry_id;
        const candidate = this._current?.beacons?.approved?.find((item) => item.key === el.dataset.key);
        if (!candidate || this._beaconBusy) return;
        const choice = this._beaconCalibrationChoice(candidate);
        const source = choice.sources.find((item) => item.source_id === el.dataset.sourceId);
        if (!source) return;
        this._beaconCalibrationInputs.set(`${entryId}|${candidate.key}`, { source: choice.token(source), reference: choice.reference });
        this._render();
        requestAnimationFrame(() => {
          if (this._current?.entry_id === entryId && this._beaconSelected === candidate.key) this.shadowRoot.querySelector(".beacon-calibration")?.scrollIntoView({ block: "nearest", behavior: "smooth" });
        });
        return;
      }
      case "displaysection":
        this._displaySection = ({ "wake-behavior": "wake", "glance-design": "glance", "weather-sources": "weather", "screen-power": "power" })[el.dataset.section] || el.dataset.section;
        this._render();
        this.shadowRoot.querySelector(".content")?.scrollTo({ top: 0 });
        if (this._displaySection === "glance") this._glanceRefresh();
        return;
      case "tab":
        if (["wake", "glance"].includes(el.dataset.tab)) this._displaySection = el.dataset.tab;
        this._tab = ({ wake: "display", glance: "display", thermostat: "device" })[el.dataset.tab] || el.dataset.tab;
        if (this._tab === "privacy") {
          this._render();
          this.shadowRoot.querySelector(".content")?.scrollTo({ top: 0 });
          return;
        }
        if (this._tab === "display") this._glanceRefresh();
        // A face designed meanwhile: its card drawn again.
        if (this._tab === "cards" && this._entities().some(isFace)) this._refresh();
        break;
      case "glayout": {
        const face = this._editedFace();
        if (face) face.layout = el.dataset.k;
        else if (this._gview.night) d.glance.night.layout = el.dataset.k;
        else d.glance.layout = el.dataset.k;
        this._glanceSoon();
        if (face) this._refreshSoon();
        break;
      }
      case "gface":
        this._gface = el.dataset.id || null;
        this._gpreview = null;
        this._glanceRefresh();
        break;
      case "addfocus": {
        if (!d.order.includes(FOCUS)) d.order.push(FOCUS);
        this._sel = d.order.indexOf(FOCUS);
        this._adding = false;
        this._refresh();
        return;
      }
      case "focusbusyremove": {
        d.focus.busy_when.splice(Number(el.dataset.i), 1);
        break;
      }
      case "addface": {
        const id = this._addFace();
        this._adding = false;
        if (el.dataset.stay) {
          this._gface = id;
          this._gpreview = null;
          this._glanceRefresh();
        }
        this._refresh();
        return;
      }
      case "faceedit":
        this._gface = d.order[this._sel];
        this._tab = "display";
        this._displaySection = "glance";
        this._gpreview = null;
        this._glanceRefresh();
        break;
      case "facecard": {
        const at = d.order.indexOf(this._gface);
        if (at >= 0) this._sel = at;
        this._tab = "cards";
        this._refresh();
        return;
      }
      case "faceactmove": {
        const face = d.faces[d.order[this._sel]];
        const i = Number(el.dataset.i);
        const to = i + Number(el.dataset.by);
        if (!face || to < 0 || to >= face.actions.length) return;
        const [moved] = face.actions.splice(i, 1);
        face.actions.splice(to, 0, moved);
        break;
      }
      case "faceactremove": {
        const face = d.faces[d.order[this._sel]];
        if (!face) return;
        const [gone] = face.actions.splice(Number(el.dataset.i), 1);
        if (face.hold === gone) face.hold = null;
        this._refresh();
        return;
      }
      case "greset": {
        const { layout, chosen } = this._glanceEditing();
        delete chosen[layout];
        this._glanceSoon();
        break;
      }
      case "gday":
        this._gview.night = false;
        this._glanceSoon();
        break;
      case "gnight":
        this._gview.night = true;
        this._glanceSoon();
        break;
      case "gnear":
        this._gview.far = false;
        break;
      case "gfar":
        this._gview.far = true;
        break;
      case "gtry":
        this._glanceTry();
        return;
      case "gampm":
        d.glance.ampm = !d.glance.ampm;
        this._glanceSoon();
        break;
      case "gcolour": {
        const own = this._glanceEditing().own;
        own.colour = own.colour === false;
        this._glanceSoon();
        break;
      }
      case "gdim":
        d.glance.night.dim = !d.glance.night.dim;
        this._glanceSoon();
        break;
      case "gbatinvert": {
        this._glanceEditing().own.battery ||= {};
        const b = this._glanceEditing().own.battery;
        b.power_inverted = !b.power_inverted;
        this._glanceSoon();
        break;
      }
      case "gallday":
        d.glance.skip_all_day = !d.glance.skip_all_day;
        this._glanceSoon();
        break;
      case "select":
        this._sel = Number(el.dataset.i);
        break;
      case "turn": {
        const indices = this._cardIndices();
        if (indices.length) this._sel = indices[(indices.indexOf(this._sel) + Number(el.dataset.by) + indices.length) % indices.length];
        break;
      }
      case "move": {
        const indices = this._cardIndices();
        this._move(this._sel, indices[indices.indexOf(this._sel) + Number(el.dataset.by)]);
        break;
      }
      case "remove": {
        const id = d.order[this._sel];
        if (id === THERMO) return;
        d.order.splice(this._sel, 1);
        if (d.wake_device === id) d.wake_device = null;
        if (isFace(id)) {
          delete d.faces[id];
          delete d.names[id];
          if (this._gface === id) this._gface = null;
        }
        if (isFocus(id)) delete d.names[id];
        this._sel = Math.min(this._sel, d.order.length - 1);
        break;
      }
      case "limitpush": {
        d.limits[this._limitId()] ||= {};
        const one = d.limits[this._limitId()];
        one[`${el.dataset.what}_push`] ||= [false, false];
        const push = one[`${el.dataset.what}_push`];
        push[Number(el.dataset.end)] = !push[Number(el.dataset.end)];
        this._refreshSoon();
        break;
      }
      case "wakehere": {
        const id = d.order[this._sel];
        d.wake_device = d.wake_device === id ? null : id;
        break;
      }
      case "wakecard":
        d.wake_device = el.dataset.id;
        break;
      case "previewpackretry":
        this._visualDefinitions.delete(this._visualView().active?.sha256);
        break;
      case "packretry":
        this._setVisualPack(this._visualView().desired || null);
        return;
      case "look":
        if (this._deviceTheme().supported) {
          this._setDeviceTheme(el.dataset.look);
          return;
        }
        this._look = el.dataset.look;
        try {
          localStorage.setItem(LOOK_KEY, this._look);
        } catch (_) {
          /* only for now */
        }
        break;
      case "add":
        this._adding = true;
        this._query = "";
        this._cardFilter = "all";
        this._candidateLimit = 80;
        this._render();
        this.shadowRoot.getElementById("search")?.focus();
        return;
      case "morecandidates": {
        const scroll = this.shadowRoot.querySelector(".results")?.scrollTop || 0;
        this._candidateLimit += 80;
        this._render();
        const results = this.shadowRoot.querySelector(".results");
        if (results) results.scrollTop = scroll;
        return;
      }
      case "closeadd":
        this._adding = false;
        break;
      case "addone": {
        d.order.push(el.dataset.id);
        this._adding = false;
        this._sel = d.order.length - 1;
        this._refresh();
        return;
      }
      case "save":
        this._save();
        return;
      case "revert":
        this._reset(true);
        this._refresh();
        this._glanceSoon();
        return;
      case "more":
        this.dispatchEvent(
          new CustomEvent("hass-more-info", { detail: { entityId: el.dataset.id }, bubbles: true, composed: true }),
        );
        return;
      case "nav":
        e.preventDefault();
        history.pushState(null, "", el.dataset.href);
        window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
        return;
      case "menu":
        this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }));
        return;
      case "wakenow":
        this._hass.callService("button", "press", { entity_id: this._current.entities.wake_screen });
        return;
      case "dimoff":
        this._draft.dim_off = !this._draft.dim_off;
        this._render();
        return;
      case "showthermo":
        this._draft.show_thermostat = !this._draft.show_thermostat;
        this._render();
        return;
      case "showtimetotemperature":
        this._draft.show_time_to_temperature = this._draft.show_time_to_temperature === false;
        this._render();
        return;
      case "showsettings":
        this._draft.show_settings = !this._draft.show_settings;
        this._render();
        return;
      case "roomadd": {
        this._draft.rooms[this._limitId()] ||= [];
        const rows = this._draft.rooms[this._limitId()];
        const used = rows.map((r) => r.colour);
        if (rows.length < ROOMS_MAX)
          rows.push({ entity: "", name: "", colour: [0, 1, 2].find((c) => !used.includes(c)) ?? 0 });
        this._render();
        return;
      }
      case "roomdel": {
        const key = this._limitId();
        const rows = this._draft.rooms[key] || [];
        rows.splice(Number(el.dataset.i), 1);
        if (!rows.length) delete this._draft.rooms[key];
        this._render();
        this._refreshSoon();
        return;
      }
      case "roomcolour": {
        const rows = this._draft.rooms[this._limitId()] || [];
        const i = Number(el.dataset.i);
        const c = Number(el.dataset.c);
        // A colour once each: the room that had it takes this one's.
        const other = rows.find((r, k) => k !== i && r.colour === c);
        if (other && rows[i]) other.colour = rows[i].colour;
        if (rows[i]) rows[i].colour = c;
        this._render();
        this._refreshSoon();
        return;
      }
      case "camname": {
        const id = this._draft.order[this._sel];
        const shown = this._draft.cameras[id]?.show_name !== false;
        if (shown) this._draft.cameras[id] = { show_name: false };
        else delete this._draft.cameras[id];
        this._render();
        this._refreshSoon();
        return;
      }
      case "pinremove":
        Object.assign(this._draft, { pin_remove: true, pin_new: "", pin_again: "" });
        this._render();
        return;
      case "pinkeep":
        this._draft.pin_remove = false;
        this._render();
        return;
      case "role":
        this._roleAsk = true;
        this._render();
        this.shadowRoot.querySelector('[data-act="roleconfirm"]')?.focus();
        return;
      case "closerole":
        this._roleAsk = false;
        break;
      case "roleconfirm": {
        const off = this._acting();
        this._roleAsk = false;
        this._hass.callService("switch", off ? "turn_off" : "turn_on", { entity_id: this._current.role_switch }).then(
          () => this._flash(off ? "The Nest's heating is off: it's a panel now." : "The Nest is a thermostat again."),
          (err) => {
            this._error = err?.message || String(err);
            this._render();
          },
        );
        break;
      }
      case "alarmshow": {
        const id = d.order[this._sel];
        d.alarms[id] ||= {};
        const settings = d.alarms[id];
        const hidden = new Set(settings.hidden || []);
        if (hidden.has(el.dataset.mode)) hidden.delete(el.dataset.mode);
        else hidden.add(el.dataset.mode);
        settings.hidden = ALARM_MODES.map(([m]) => m).filter((m) => hidden.has(m));
        break;
      }
      case "alarmcopy":
        this._copyAlarmo(d.order[this._sel]);
        return;
      case "alarmtakeover": {
        d.alarms[d.order[this._sel]] ||= {};
        const settings = d.alarms[d.order[this._sel]];
        settings.takeover = settings.takeover === false;
        break;
      }
      case "keepon":
        this._hass.callService("switch", "toggle", { entity_id: this._current.entities.keep_screen_on });
        return;
      case "heatctl": {
        const id = own(this._current, "switch", "_heat_control");
        const on = this._hass.states[id]?.state === "on";
        const ask = on
          ? "Give heating control back to the Nest?\n\nIts own schedule and learning come back now, and it heats as it did before. Home Assistant's Call for heat switch stops doing anything."
          : "Let Home Assistant decide when to heat?\n\nThe Nest's schedule is put aside and the boiler only fires while the Call for heat switch is on. Until an automation turns it on, the heating stays OFF (the Nest's safety temperature still protects against frost).\n\nIf Home Assistant stops asking for 10 minutes, the Nest goes back to its own schedule.";
        if (!confirm(ask)) return;
        this._hass.callService("switch", on ? "turn_off" : "turn_on", { entity_id: id }).then(
          () => this._flash(on ? "The Nest decides when to heat again." : "Home Assistant decides when to heat now."),
          (err) => {
            this._error = err?.message || String(err);
            this._render();
          },
        );
        return;
      }
      case "wwn": {
        const id = this._current.wwn_switch;
        const on = this._hass.states[id]?.state === "on";
        const ask = on
          ? "Turn Works With Nest boiler off?\n\nThe Nest goes back to heating through its Heat Link. If it has no Heat Link it may stop with error H71 or H74.\n\nThe Nest reboots now, and its heating pauses for about a minute."
          : "Turn Works With Nest boiler on?\n\nThe Nest stops using its Heat Link and switches the boiler itself, through the W1 wire on its own base. Only do this if the Nest has no Heat Link, or the boiler is wired to the Nest's base: a boiler wired to a Heat Link won't come on.\n\nThe Nest reboots now, and its heating pauses for about a minute.";
        if (!confirm(ask)) return;
        this._hass.callService("switch", on ? "turn_off" : "turn_on", { entity_id: id }).then(
          () => this._flash("The Nest is rebooting into it."),
          (err) => {
            this._error = err?.message || String(err);
            this._render();
          },
        );
        return;
      }
      case "extoption": {
        const id = this._current.room_sensor_switch;
        const on = this._hass.states[id]?.state === "on";
        const ask = on
          ? "Turn the external temperature option off? The Nest reboots (its heating pauses for about a minute) and goes back to its own sensor and Bluetooth."
          : "Turn the external temperature option on? The Nest reboots (its heating pauses for about a minute) and its Bluetooth turns off, so real Nest Temperature Sensors stop working.";
        if (!confirm(ask)) return;
        this._hass.callService("switch", on ? "turn_off" : "turn_on", { entity_id: id }).then(
          () => this._flash("The Nest is rebooting into it."),
          (err) => {
            this._error = err?.message || String(err);
            this._render();
          },
        );
        return;
      }
      case "install":
        this._installFirmware();
        return;
      case "check":
        this._hass.callService("button", "press", { entity_id: own(this._current, "button", "check_update") }).then(
          () => this._flash("Asked the Nest to look for an update."),
          (err) => {
            this._error = err?.message || String(err);
            this._render();
          },
        );
        return;
      case "send":
        this._send();
        return;
      case "copy":
        navigator.clipboard?.writeText(this.shadowRoot.querySelector("pre code")?.textContent || "");
        this._flash("Copied.");
        return;
      default:
        return;
    }
    this._render();
  }

  _input(e) {
    const el = e.target;
    const what = el.dataset?.input;
    if (!what) return;

    if (what === "phone-name") {
      this._phoneName = el.value;
      const button = el.closest(".phone-setup")?.querySelector('[data-phone-action="start"]');
      if (button) button.disabled = this._phoneBusy || !this._phoneName.trim() || !this._phoneSetup?.available
        || !(this._phoneSetup.enrollers || []).some((item) => item.available) || this._hass?.connection?.connected === false;
      return;
    }
    if (what === "phone-source") {
      this._phoneSource = el.value;
      return;
    }
    if (what === "beacon-receiver") {
      this._beaconReceiver = el.value;
      this._render();
      return;
    }
    if (what === "beacon-calibration-receiver" || what === "beacon-calibration-distance") {
      const key = `${this._current?.entry_id}|${el.dataset.key}`;
      const values = this._beaconCalibrationInputs.get(key) || {};
      values[what === "beacon-calibration-receiver" ? "source" : "reference"] = el.value;
      this._beaconCalibrationInputs.set(key, values);
      if (what === "beacon-calibration-receiver" && e.type === "change") this._refreshBeacons();
      else {
        const candidate = this._current?.beacons?.approved?.find((item) => item.key === el.dataset.key);
        const recordButton = el.closest(".beacon-calibration")?.querySelector('[data-calibration-action="calibration_start"]');
        if (candidate && recordButton) {
          const { calibration, selected } = this._beaconCalibrationChoice(candidate);
          const value = Number(el.value);
          const stale = Date.now() - (this._beaconStatusAt.get(this._current?.entry_id) || 0) > 30000
            || this._hass?.connection?.connected === false;
          recordButton.disabled = this._beaconBusy || stale || !selected?.can_start || !Number.isFinite(value)
            || value < (calibration.reference_min_m ?? 0.1) || value > (calibration.reference_max_m ?? 30);
        }
      }
      return;
    }
    if (["beacon-person", "beacon-greeting-name", "beacon-greeting-distance"].includes(what)) {
      if (this._beaconBusy) return;
      const candidate = this._current?.beacons?.approved?.find((item) => item.key === el.dataset.key);
      if (!candidate) return;
      const choice = this._beaconPersonChoice(candidate);
      const values = { ...choice.values };
      if (what === "beacon-person") {
        values.person_entity_id = el.value || null;
        if (!values.person_entity_id) values.greeting_enabled = false;
      } else values[what === "beacon-greeting-name" ? "greeting_name" : "proximity_m"] = el.value;
      this._beaconPersonInputs.set(choice.inputKey, values);
      this._updateBeaconPersonControls(el.closest(".beacon-person-settings"), candidate);
      return;
    }
    const d = this._draft;
    if (what === "visualpack") {
      if (e.type === "change") this._setVisualPack(el.value || null);
      return;
    }
    if (what === "temperaturedisplay" && e.type === "change") {
      d.temperature_display = el.value === "target" ? "target" : "current";
      this._render();
    } else if (what === "name") {
      d.names[d.order[this._sel]] = el.value;
      this._render();
    } else if (what === "limit" && e.type === "change") {
      const id = this._limitId();
      d.limits[id] ||= {};
      d.limits[id][el.dataset.what] ||= [null, null];
      const pair = d.limits[id][el.dataset.what];
      const n = el.value.trim() === "" ? null : Number(el.value);
      pair[Number(el.dataset.end)] = Number.isFinite(n) ? n : null;
      if (pair[0] == null && pair[1] == null) {
        delete d.limits[id][el.dataset.what];
        delete d.limits[id][`${el.dataset.what}_push`];
      }
      this._render();
      this._refreshSoon();
    } else if (what === "alarmname") {
      d.alarms[d.order[this._sel]] ||= {};
      const settings = d.alarms[d.order[this._sel]];
      settings.names = { ...(settings.names || {}), [el.dataset.mode]: el.value };
      this._render();
    } else if (what === "alarmlength" && e.type === "change") {
      d.alarms[d.order[this._sel]] ||= {};
      const settings = d.alarms[d.order[this._sel]];
      settings.code_length = Number(el.value) || null;
      this._render();
    } else if (what === "focusnum" && e.type === "change") {
      const [, , , min, max] = FOCUS_LENGTHS.find(([k]) => k === el.dataset.key);
      const n = Math.round(Number(el.value));
      d.focus[el.dataset.key] = Number.isFinite(n) ? Math.max(min, Math.min(max, n)) : FOCUS_DEFAULTS[el.dataset.key];
      this._render();
    } else if (what === "focussound" && e.type === "change") {
      d.focus.sound = el.value;
      this._render();
    } else if (what === "focusstatus") {
      d.focus.busy_status = el.value;
      this._render();
    } else if (what === "facehold" && e.type === "change") {
      const face = d.faces[d.order[this._sel]];
      if (face) face.hold = el.value || null;
      this._render();
    } else if (what === "roomname") {
      const row = (d.rooms[this._limitId()] || [])[Number(el.dataset.i)];
      if (row) row.name = el.value.slice(0, 12);
      this._render();
      this._refreshSoon();
    } else if (what === "pinnew" || what === "pinagain") {
      d[what === "pinnew" ? "pin_new" : "pin_again"] = el.value.replace(/[^0-9]/g, "").slice(0, 8);
      this._render();
    } else if (what === "alertsound" && e.type === "change") {
      d.alert_sound = el.value;
      this._render();
    } else if (what === "devicename") {
      d.device_name = el.value;
      this._render();
    } else if (what === "search") {
      this._query = el.value;
      this._candidateLimit = 80;
      const results = this.shadowRoot.querySelector(".results");
      if (results) {
        // Just the results: the field keeps its caret.
        const tmp = document.createElement("div");
        tmp.innerHTML = this._addDialog();
        results.replaceWith(tmp.querySelector(".results"));
      }
      this._refreshCandidateArtwork();
    } else if (what === "cardfilter" && e.type === "change") {
      this._cardFilter = el.value;
      this._candidateLimit = 80;
      this._render();
    } else if (what === "wake" && e.type === "change") {
      if (el.value === "card")
        d.wake_device = this._entities().includes(d.wake_device) ? d.wake_device : this._entities()[0] || null;
      else {
        d.wake = el.value;
        d.wake_device = null;
      }
      this._render();
    } else if ((what === "far" || what === "near") && e.type === "change") {
      d[what] = el.value;
      this._render();
    } else if (what === "cardidle" && e.type === "change") {
      d.card_idle = Math.max(5, Math.min(600, Math.round(Number(el.value)) || 20));
      this._render();
    } else if (what.startsWith("g") && this._glanceInput(what, el, e)) {
      return;
    } else if (what === "pick" && e.type === "change") {
      this._choose(el.dataset.key, el.value);
    } else if (what === "which" && e.type === "change") {
      if (this._dirty && !confirm("Leave this thermostat's unsaved changes?")) {
        el.value = String(this._index);
        return;
      }
      this._index = Number(el.value);
      const address = new URL(window.location.href);
      address.searchParams.set("entry", this._current.entry_id);
      history.replaceState(null, "", address);
      this._gpreview = null;
      this._gkey = "";
      this._reset();
      this._refresh();
      if (this._tab === "display") this._glanceRefresh();
    } else if (what === "note") {
      const key = el.dataset.key;
      this._note[key] = key === "timeout" ? Number(el.value) || 30 : el.value;
      if (e.type === "change" || key !== "timeout") this._noteChanged();
    }
  }

  // A Glance tab field: true if it was one.
  _glanceInput(what, el, e) {
    const g = this._draft.glance;
    const n = g.night;
    const change = e.type === "change";
    if (what === "glevel") {
      // As it slides: the preview and the number, the rest left alone.
      n.level = Math.max(20, Math.min(100, Number(el.value) || 60));
      this.shadowRoot.querySelector(".glance .bezel .screen")?.style.setProperty("--lvl", n.level / 100);
      const said = this.shadowRoot.getElementById("glevelsaid");
      if (said) said.textContent = n.level;
      this._saveBarOnly();
      if (change) this._glanceSoon();
      return true;
    }
    const typed = { glabel: "label", gtemplate: "template", gvalue: "value" };
    if (typed[what]) {
      this._glanceLine(Number(el.dataset.i))[typed[what]] = el.value;
      if (change) this._glanceSoon();
      else this._saveBarOnly();
      return true;
    }
    if (what === "gbat") {
      this._glanceEditing().own.battery ||= {};
      const b = this._glanceEditing().own.battery;
      const key = el.dataset.key;
      if (key === "low" || key === "critical") b[key] = Math.max(0, Math.min(100, Math.round(Number(el.value) || 0)));
      else if (key === "charging_label") {
        if (b.charging_line) b.charging_line.label = el.value.trim() || null;
      } else b[key] = el.value.trim() || null;
      if (change) this._glanceSoon();
      else this._saveBarOnly();
      return true;
    }
    if (what === "gbiglabel") {
      this._glanceEditing().own.big_label = el.value;
      if (change) this._glanceSoon();
      else this._saveBarOnly();
      return true;
    }
    if (!change)
      return [
        "ghours",
        "gsource",
        "gnmode",
        "gafter",
        "gbefore",
        "gfrom",
        "guntil",
        "gstate",
        "gwhen",
        "gelse",
        "gdate",
        "glang",
      ].includes(what);
    const minutes = (v) => Math.max(-180, Math.min(180, Math.round(Number(v)) || 0));
    switch (what) {
      case "ghours":
        g.hours = el.value;
        break;
      case "gsource": {
        const line = this._glanceLine(Number(el.dataset.i));
        line.source = el.value;
        // Another kind of line: what the last one followed doesn't carry over.
        delete line.entity;
        delete line.label;
        delete line.template;
        delete line.when;
        delete line.value;
        if (line.else === el.value || !GLANCE_CAN_BE_EMPTY.includes(el.value)) delete line.else;
        break;
      }
      case "gnmode":
        n.mode = el.value;
        break;
      case "gwhen": {
        const line = this._glanceLine(Number(el.dataset.i));
        if (el.value === "always") delete line.when;
        else line.when = el.value;
        if (!["is", "is_not", "above", "below"].includes(el.value)) delete line.value;
        break;
      }
      case "gelse": {
        const line = this._glanceLine(Number(el.dataset.i));
        if (el.value === "none") delete line.else;
        else line.else = el.value;
        break;
      }
      case "gdate":
        g.date = el.value;
        break;
      case "glang": {
        const words = el.value === "en" ? null : dateWords(el.value);
        if (words) {
          g.words = words;
          g.language = el.value;
        } else {
          delete g.words;
          delete g.language;
        }
        break;
      }
      case "gafter":
        n.after = minutes(el.value);
        break;
      case "gbefore":
        n.before = minutes(el.value);
        break;
      case "gfrom":
        if (/^\d\d:\d\d$/.test(el.value)) n.from = el.value;
        break;
      case "guntil":
        if (/^\d\d:\d\d$/.test(el.value)) n.until = el.value;
        break;
      case "gstate":
        n.state = el.value;
        break;
      default:
        return false;
    }
    this._render();
    this._glanceSoon();
    return true;
  }

  // Typing: only the save bar follows, so the field keeps its caret.
  _saveBarOnly() {
    const bar = this.shadowRoot.querySelector(".savebar");
    const html = this._saveBar();
    if (bar && !html) bar.remove();
    else if (!bar && html) {
      const template = document.createElement("template");
      template.innerHTML = html;
      this.shadowRoot.querySelector(".savebar-slot")?.append(template.content);
    } else if (bar && html) {
      const save = bar.querySelector('[data-act="save"]');
      const revert = bar.querySelector('[data-act="revert"]');
      if (save) { save.disabled = !!this._busy; save.textContent = this._busy ? "Saving…" : "Save"; }
      if (revert) revert.disabled = !!this._busy;
    }
  }

  _picked(e) {
    const key = e.target?.dataset?.pick;
    if (!key || this._wiringPickers || !e.detail || !Object.hasOwn(e.detail, "value")) return;
    const value = e.detail.value;
    if (value != null && typeof value !== "string") return;
    if (value == null) {
      const gesture = this._pickerGesture;
      const intentionalClear = gesture?.picker === e.target && Date.now() - gesture.at < 30000 && !e.target.value;
      if (!intentionalClear) return;
    }
    e.stopPropagation();
    this._letGo();
    this._choose(key, value || "");
  }

  _choose(key, value) {
    const g = this._draft.glance;
    if (key.startsWith("dialroom")) {
      const row = (this._draft.rooms[this._limitId()] || [])[Number(key.slice(8))];
      if (row) row.entity = value || "";
      this._render();
      this._refreshSoon();
      return;
    }
    if (key === "focusbusy") {
      const busy = this._draft.focus.busy_when;
      if (value && !busy.includes(value)) busy.push(value);
      this._render();
      return;
    }
    if (key === "faceact") {
      const face = this._draft.faces[this._draft.order[this._sel]];
      if (face && value && !face.actions.includes(value) && face.actions.length < FACE_MAX_ACTIONS)
        face.actions.push(value);
      this._render();
      this._refresh();
      return;
    }
    if (key.startsWith("gline")) {
      this._glanceLine(Number(key.slice(5))).entity = value || null;
    } else if (key === "gbig") this._glanceEditing().own.big = value || null;
    else if (key === "gbat_chargingline") {
      this._glanceEditing().own.battery ||= {};
      const b = this._glanceEditing().own.battery;
      b.charging_line = value ? { source: "entity", entity: value, label: b.charging_line?.label || null } : null;
    } else if (key.startsWith("gbat_")) {
      const editing = this._glanceEditing().own;
      editing.battery ||= {};
      editing.battery[key.slice(5)] = value || null;
    } else if (key.startsWith("gcal")) {
      const chosen = [...g.calendars];
      chosen[Number(key.slice(4))] = value || "";
      g.calendars = [...new Set(chosen.filter(Boolean))];
    } else if (key === "gnight") g.night.entity = value || null;
    if (key.startsWith("g")) {
      this._render();
      this._glanceSoon();
      return;
    }
    if (key.startsWith("weather_sensor_")) {
      const field = key.slice("weather_sensor_".length);
      if (value) this._draft.weather_sensors[field] = value;
      else delete this._draft.weather_sensors[field];
      if (field === "temperature") this._draft.outdoor_temperature = null;
      this._render();
      this._glanceSoon();
      this._refreshSoon();
      return;
    }
    if (["weather", "outdoor_temperature", "room_sensor"].includes(key)) {
      this._draft[key] = value || null;
      this._render();
      if (key === "weather") this._glanceSoon();
    } else if (key === "camera") {
      this._note.camera = value || "";
      this._noteChanged();
    }
  }

  _noteChanged() {
    const pre = this.shadowRoot.querySelector("pre");
    const send = this.shadowRoot.querySelector('[data-act="send"]');
    if (pre) {
      const tmp = document.createElement("div");
      tmp.innerHTML = this._notifyTab();
      pre.replaceWith(tmp.querySelector("pre"));
    }
    if (send) send.disabled = !this._note.message.trim();
  }

  _key(e) {
    if (e.key === "Escape" && this._activeElements().some((element) => this._selectionControl(element) && this._controlOpen(element))) return;
    if (e.key === "Escape" && this._removal) {
      this._closeRemoveThermostat();
      return;
    }
    if (e.key === "Escape" && (this._adding || this._roleAsk)) {
      this._adding = false;
      this._roleAsk = false;
      this._render();
      return;
    }
    const row = e.target.closest?.('[data-act="select"]');
    if (row && e.altKey && (e.key === "ArrowUp" || e.key === "ArrowDown")) {
      const i = Number(row.dataset.i);
      e.preventDefault();
      const indices = this._cardIndices();
      const to = indices[indices.indexOf(i) + (e.key === "ArrowUp" ? -1 : 1)];
      if (this._move(i, to)) {
        this._render();
        this.shadowRoot.querySelector(`[data-act="select"][data-i="${to}"]`)?.focus();
      }
    }
  }

  _move(from, to) {
    const list = this._draft.order;
    if (!Number.isInteger(from) || !Number.isInteger(to) || from < 0 || to < 0 || from >= list.length || to >= list.length || from === to) return false;
    const [id] = list.splice(from, 1);
    list.splice(to, 0, id);
    if (this._sel === from) this._sel = to;
    return true;
  }

  _dragStart(e) {
    const row = e.target.closest?.("[data-row]");
    if (!row) return;
    this._drag = Number(row.dataset.row);
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", row.dataset.row);
    row.classList.add("dragging");
  }

  _dragOver(e) {
    if (this._drag == null) return;
    const row = e.target.closest?.("[data-row]");
    if (!row) return;
    e.preventDefault();
    this.shadowRoot.querySelectorAll(".row.over").forEach((r) => {
      r.classList.remove("over");
    });
    row.classList.add("over");
  }

  _dropped(e) {
    if (this._drag == null) return;
    const row = e.target.closest?.("[data-row]");
    e.preventDefault();
    if (row) this._move(this._drag, Number(row.dataset.row));
    this._dragEnd();
  }

  _dragEnd() {
    if (this._drag == null) return;
    this._drag = null;
    this._render();
  }

  async _send() {
    const n = this._note;
    const data = { message: n.message, title: n.title, timeout: Math.max(3, Math.min(3600, n.timeout || 30)) };
    if (n.camera) data.camera = n.camera;
    if (n.sound) data.sound = n.sound;
    try {
      await this._hass.callService("plumage", "notify", data);
      this._flash("Sent.");
    } catch (err) {
      this._error = err?.message || String(err);
      this._render();
    }
  }

  _flash(text, ms = 2500) {
    this._notice = text;
    this._render();
    clearTimeout(this._flashTimer);
    this._flashTimer = setTimeout(() => {
      this._notice = "";
      this._render();
    }, ms);
  }
}

const STYLE = `
.firmware-history{margin-top:10px}.firmware-history>summary{cursor:pointer;font-size:12px;color:var(--fl-muted)}.firmware-history .firmware-detail{font-size:12px}
.device-identity .firmware-update{margin:0 0 14px}.device-identity .firmware-update>.actions{display:flex;flex-wrap:wrap;gap:8px;justify-content:flex-start}.device-identity .firmware-update .btn{flex:1 1 auto;white-space:nowrap}.device-identity .firmware-update>[data-firmware-summary]{margin:8px 0;line-height:1.45;overflow-wrap:anywhere}.firmware-progress{padding:12px 14px;border:1px solid var(--fl-line,#d7e0e0);border-radius:14px;background:var(--fl-bg,#f5f6f0);font-size:13px;line-height:1.5}.firmware-download-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap}.firmware-download{display:block;width:100%;height:10px;margin:9px 0;border:0;border-radius:8px;overflow:hidden;accent-color:#14898e;background:#dce7e5}.firmware-download::-webkit-progress-bar{background:#dce7e5;border-radius:8px}.firmware-download::-webkit-progress-value{background:#14898e;border-radius:8px;transition:width .2s linear}.firmware-download::-moz-progress-bar{background:#14898e;border-radius:8px}.firmware-bytes,.firmware-detail,.firmware-contact,.firmware-age{margin:6px 0 0}.firmware-age{font-size:12px}.firmware-contact{font-weight:500;color:#87556c}.firmware-progress.is-error{border-color:#e0b1bd}.firmware-progress.is-error .firmware-detail{color:#a44659}.firmware-phase-note{display:flex;align-items:center;gap:7px;margin-top:8px;color:var(--fl-muted,#697787);font-size:12px}.firmware-phase-pulse{width:6px;height:6px;background:#14898e;border-radius:50%;animation:firmware-pulse 1.6s ease-in-out infinite}@keyframes firmware-pulse{50%{opacity:.35}}@media(prefers-reduced-motion:reduce){.firmware-phase-pulse{animation:none}.firmware-download::-webkit-progress-value{transition:none}}

:host{display:flex;flex-direction:column;height:100%;background:var(--primary-background-color);color:var(--primary-text-color);font-family:var(--paper-font-body1_-_font-family, Roboto, system-ui, sans-serif);
  --fl-card:var(--card-background-color,#1c1c1c);--fl-line:var(--divider-color,rgba(127,127,127,.25));--fl-muted:var(--secondary-text-color,#9e9e9e);
  --fl-primary:var(--primary-color,#03a9f4);--fl-field:var(--input-fill-color, rgba(127,127,127,.12));--mdc-icon-size:22px;position:relative}
*{box-sizing:border-box}
h1{margin:0;font-size:20px;font-weight:400}
h2{margin:0;font-size:16px;font-weight:500}
p{margin:0}
code{font-family:var(--code-font-family,ui-monospace,monospace);font-size:.9em}
.hidden{position:absolute;left:-9999px}
.toolbar{flex:none;display:flex;align-items:center;gap:12px;min-height:var(--header-height,56px);padding:4px 16px;background:var(--app-header-background-color,var(--fl-card));color:var(--app-header-text-color,var(--primary-text-color));border-bottom:var(--app-header-border-bottom,1px solid var(--fl-line));flex-wrap:wrap;z-index:2}
.grow{flex:1 1 auto}
.muted{color:var(--fl-muted)}
.small{font-size:13px}
.caps{font-size:12px;letter-spacing:.08em;text-transform:uppercase}
.center{text-align:center}
.content{flex:1 1 auto;min-height:0;overflow:auto;padding-bottom:24px}
.savebar-slot{flex:none;min-height:0;z-index:3}
.tabs{flex:none;display:flex;gap:4px;padding:0 12px;border-bottom:1px solid var(--fl-line);overflow-x:auto;scrollbar-width:none;background:var(--fl-card)}
.tab{flex:none;white-space:nowrap;background:none;border:0;border-bottom:2px solid transparent;color:var(--fl-muted);font:inherit;font-size:14px;font-weight:500;height:48px;padding:0 16px;cursor:pointer}
.tab.on{color:var(--fl-primary);border-bottom-color:var(--fl-primary)}
.tab:focus-visible,.btn:focus-visible,.pickrow:focus-visible,.ringbtn:focus-visible,.switch:focus-visible,.icon:focus-visible{outline:2px solid var(--fl-primary);outline-offset:2px}
.card{background:var(--fl-card);border:1px solid var(--fl-line);border-radius:var(--ha-card-border-radius,12px);box-shadow:var(--ha-card-box-shadow,none)}
.pad{padding:20px;display:flex;flex-direction:column;gap:14px}
.deck{display:flex;flex-wrap:wrap;gap:24px;padding:24px;align-items:flex-start}
.list{flex:1 1 300px;max-width:420px;padding:16px;display:flex;flex-direction:column;gap:4px}
.head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;padding:0 4px 8px}
.rows{display:flex;flex-direction:column;gap:2px}
.row{display:flex;align-items:center;gap:2px;border-radius:10px}
.row.sel{background:rgba(var(--rgb-primary-color,3,169,244),.14);outline:1px solid rgba(var(--rgb-primary-color,3,169,244),.5)}
.row.over{box-shadow:0 -2px 0 var(--fl-primary)}
.row.dragging{opacity:.4}
.grip{width:22px;display:flex;justify-content:center;color:var(--fl-muted);cursor:grab;--mdc-icon-size:18px;flex:none}
.pickrow{display:flex;align-items:center;gap:12px;flex:1 1 auto;min-width:0;min-height:56px;padding:8px 10px;background:transparent;border:0;border-radius:10px;color:inherit;font:inherit;text-align:left;cursor:pointer}
.pickrow:hover{background:rgba(127,127,127,.1)}
.ico{width:38px;height:38px;border-radius:50%;background:rgba(127,127,127,.15);display:flex;align-items:center;justify-content:center;flex:none;color:var(--state-icon-color,#44739e);--mdc-icon-size:20px}
.ico.active{color:var(--state-active-color,#fdd835)}
.ico.big{width:46px;height:46px;--mdc-icon-size:24px}
.text{display:flex;flex-direction:column;gap:2px;min-width:0;flex:1 1 auto}
.name{font-size:15px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.name.big{font-size:17px;font-weight:500}
.sub{display:block;font-size:12px;color:var(--fl-muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.chip{font-size:11px;font-weight:500;letter-spacing:.04em;text-transform:uppercase;border-radius:10px;padding:3px 8px;flex:none;color:var(--fl-muted);background:rgba(127,127,127,.15)}
.chip.warm{color:#e65100;background:rgba(255,152,0,.18)}
.chip.bad{color:var(--error-color,#db4437);background:rgba(219,68,55,.14)}
.add{margin-top:8px;width:100%;height:48px;border:1px dashed var(--fl-line);background:transparent;color:var(--fl-primary);border-radius:10px;font:inherit;font-weight:500;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:8px}
.stage{flex:1 1 360px;display:flex;flex-direction:column;align-items:center;gap:18px;padding-top:4px}
.bezel{width:340px;height:340px;max-width:86vw;max-height:86vw;border-radius:50%;padding:14px;background:radial-gradient(circle at 30% 25%,#f1f2f4,#b9bcc1 55%,#9a9da2);box-shadow:0 18px 50px rgba(0,0,0,.45)}
.screen{width:100%;height:100%;border-radius:50%;background:#000;position:relative;overflow:hidden;container-type:inline-size}
.nface{position:absolute;inset:0;width:100%;height:100%;display:block}
.nicon{position:absolute;width:calc(var(--s) * 1cqw);height:calc(var(--s) * 1cqw);--mdc-icon-size:calc(var(--s) * 1cqw);transform:translate(-50%,-50%);display:flex}
.segs{display:inline-flex;border:1px solid var(--fl-line);border-radius:18px;padding:2px}
.seg{height:30px;padding:0 14px;border:0;border-radius:16px;background:transparent;color:var(--fl-muted);font:inherit;font-size:13px;font-weight:500;cursor:pointer}
.seg.on{background:rgba(var(--rgb-primary-color,3,169,244),.16);color:var(--fl-primary)}
.foot{display:flex;align-items:center;gap:8px;padding:12px 6px 0;--mdc-icon-size:18px}
.mono{font-family:var(--code-font-family,ui-monospace,monospace);font-size:13px;text-align:right;overflow-wrap:anywhere}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.chipbtn{height:32px;padding:0 12px;border-radius:16px;border:1px solid var(--fl-line);background:transparent;color:inherit;font:inherit;font-size:13px;cursor:pointer;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.chipbtn.on{border-color:var(--fl-primary);background:rgba(var(--rgb-primary-color,3,169,244),.16);color:var(--fl-primary)}
.chipbtn:focus-visible,.seg:focus-visible{outline:2px solid var(--fl-primary);outline-offset:2px}
.chipbtn.plus{border-style:dashed;color:var(--fl-primary)}
.banner.note{background:rgba(127,127,127,.12)}
.banner .btn{white-space:nowrap;flex:none}
.sub.wrap{white-space:normal;line-height:1.35}
.grouphead{padding:8px 4px 4px}
.faceoffer{min-height:84px}
.faceoffer .thumb,.facerow .thumb{width:64px;height:64px;display:block;flex:none}
.faceoffer .thumb .screen,.facerow .thumb .screen{display:block}
.faceoffer ha-icon{color:var(--fl-primary)}
.facerow{display:flex;gap:14px;align-items:center;border:1px solid var(--fl-line);border-radius:10px;padding:12px 14px}
.facerow .text{gap:6px}
.actrow{display:flex;align-items:center;gap:4px;min-height:52px;padding:4px 4px 4px 12px;border:1px solid var(--fl-line);border-radius:10px}
.lengths{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:10px}
.unitfield{display:flex;align-items:baseline;gap:6px}
.unitfield input{width:72px}
.actrow .icon{width:36px;height:36px;--mdc-icon-size:18px;color:var(--fl-muted)}
.actrow .icon[disabled]{opacity:.3;cursor:default}
.opt input[disabled]+.text{opacity:.5}
ha-entity-picker,ha-icon-picker{display:block}
.dots{display:flex;gap:6px;flex-wrap:wrap;justify-content:center}
.dot{width:8px;height:8px;border-radius:50%;background:rgba(127,127,127,.35)}
.dot.on{background:var(--fl-primary)}
.ring{display:flex;align-items:center;gap:16px}
.ring .small{width:150px}
.ringbtn{width:52px;height:52px;border-radius:50%;background:var(--fl-card);border:1px solid var(--fl-line);color:inherit;display:inline-flex;align-items:center;justify-content:center;cursor:pointer}
.ringbtn:hover{border-color:var(--fl-primary)}
.detail{flex:1 1 300px;max-width:400px;padding:20px;display:flex;flex-direction:column;gap:16px}
.who{display:flex;align-items:center;gap:12px}
.field{display:flex;flex-direction:column;gap:6px;min-width:0}
.field label{font-size:12px;color:var(--fl-muted)}
.room{display:flex;flex-direction:column;gap:8px;padding:12px 0;border-top:1px solid var(--fl-line, rgba(127,127,127,.2))}
.swatches{display:flex;gap:8px;align-items:center;min-height:44px}
.swatch{width:30px;height:30px;border-radius:50%;border:2px solid rgba(0,0,0,.6);padding:0;cursor:pointer;box-shadow:0 0 0 2px transparent}
.swatch.on{box-shadow:0 0 0 3px var(--primary-text-color,#fff)}
input[type=text],input[type=number],input[type=search],input[type=password],.pick{background:var(--fl-field);border:0;border-bottom:1px solid var(--fl-muted);border-radius:6px 6px 0 0;color:inherit;font:inherit;font-size:15px;padding:11px 12px;min-height:44px}
.pick{font-size:14px;padding:8px 10px}
.pick.wide{width:100%}
input:focus,.pick:focus{outline:none;border-bottom:2px solid var(--fl-primary)}
.kv{display:flex;justify-content:space-between;align-items:center;gap:12px;font-size:14px;padding:10px 0;border-top:1px solid var(--fl-line)}
.kv.flat{border-top:0;padding:0}
.kv .sub{margin-top:2px}
.kv .actions{justify-content:flex-end}
.badtext{color:var(--error-color,#db4437)}
.switch{width:40px;height:22px;border-radius:11px;background:rgba(127,127,127,.5);border:0;position:relative;cursor:pointer;flex:none;padding:0}
.switch.on{background:var(--switch-checked-color,var(--fl-primary))}
.knob{position:absolute;top:3px;left:3px;width:16px;height:16px;border-radius:50%;background:#fff;transition:left .15s}
.switch.on .knob{left:21px}
.actions{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;height:36px;padding:0 14px;border-radius:18px;font:inherit;font-size:14px;font-weight:500;cursor:pointer;text-decoration:none;color:inherit;--mdc-icon-size:18px}
.btn[disabled]{opacity:.4;cursor:default}
.btn.ghost{background:transparent;border:1px solid var(--fl-line)}
.btn.ghost:hover{border-color:var(--fl-primary)}
.btn.solid{background:var(--fl-primary);border:0;color:var(--text-primary-color,#fff)}
.btn.text{background:transparent;border:0;color:var(--fl-primary);padding:0 8px}
.btn.bad{color:var(--error-color,#db4437)}
.icon{width:40px;height:40px;border-radius:50%;background:transparent;border:0;color:inherit;display:inline-flex;align-items:center;justify-content:center;cursor:pointer}
.pill{display:inline-flex;align-items:center;gap:6px;font-size:13px;border-radius:12px;padding:4px 10px}
.pill.ok{color:var(--success-color,#43a047);background:rgba(67,160,71,.14)}
.pill.bad{color:var(--error-color,#db4437);background:rgba(219,68,55,.14)}
.dotlet{width:8px;height:8px;border-radius:50%;background:currentColor}
.banner{margin:16px 24px 0;padding:12px 16px;border-radius:10px;font-size:14px}
.banner.inline{margin:0;display:flex;align-items:center;gap:8px;justify-content:space-between}
.banner.ok{background:rgba(67,160,71,.14);color:var(--success-color,#43a047)}
.banner.warn{background:rgba(255,152,0,.14);color:var(--warning-color,#ffa600)}
.banner.bad{background:rgba(219,68,55,.14);color:var(--error-color,#db4437)}
.cols{display:flex;flex-wrap:wrap;gap:20px;padding:24px;align-items:flex-start}
.privacy-workspace{width:100%;max-width:1040px;box-sizing:border-box;margin:0 auto;padding:24px 28px 64px;min-width:0}.privacy-workspace>.card{width:100%;box-sizing:border-box;padding:28px;min-width:0}.privacy-workspace .privacy-table-wrap{max-height:none}.privacy-workspace .kv{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);align-items:start;line-height:1.5}.privacy-workspace .kv>span{min-width:0;overflow-wrap:anywhere}.privacy-workspace .privacy-value{max-width:none}.privacy-workspace .privacy-hosts>summary>.privacy-value{max-width:52%}.privacy-workspace .sub{white-space:normal;overflow-wrap:anywhere}.privacy-workspace h3{padding-top:18px;border-top:1px solid var(--fl-line)}@media(max-width:600px){.privacy-workspace{padding:10px 12px 40px}.privacy-workspace>.card{padding:20px}.privacy-workspace .privacy-hosts>summary>.privacy-value{float:none;display:block;max-width:none;text-align:left;padding:4px 0 0}.privacy-workspace .privacy-table{min-width:480px}.privacy-workspace .privacy-table-wrap{max-width:100%}}
.privacy-connections details{margin:14px 0}.privacy-connections summary{cursor:pointer;font-weight:500;line-height:1.5}.privacy-connections h3{margin:18px 0 5px}.privacy-table-wrap{overflow:auto;max-height:320px;margin:10px 0}.privacy-table{width:100%;border-collapse:collapse;font-size:12px;line-height:1.5}.privacy-table th,.privacy-table td{text-align:left;vertical-align:top;padding:7px;border-bottom:1px solid var(--fl-line,#d7e0e0)}.privacy-table th{position:sticky;top:0;background:var(--fl-card,#fff)}.privacy-table .mono{overflow-wrap:anywhere}.privacy-value{overflow-wrap:anywhere}.privacy-connections>.btn{margin-top:10px}
.privacy-connections .kv{align-items:flex-start}.privacy-value{max-width:52%;text-align:right;color:var(--fl-muted);line-height:1.45}.privacy-connections p{line-height:1.55}.privacy-connections h4{font-size:13px;font-weight:500;margin:14px 0 4px}.privacy-connections details details{padding-left:12px;border-left:2px solid var(--fl-line,#d7e0e0)}.privacy-hosts{border-bottom:1px solid var(--fl-line,#d7e0e0);padding-bottom:10px}.privacy-hosts>summary{display:list-item}.privacy-hosts>summary>.privacy-value{float:right;font-weight:400;padding-left:12px}.privacy-hosts>summary:after{content:"";display:block;clear:both}.privacy-host-table{min-width:440px}.privacy-connections summary:focus-visible{outline:2px solid var(--primary-color,#118c90);outline-offset:4px;border-radius:3px}
.heating-status{background:var(--fl-field);padding:14px;border-radius:14px}.heating-status p{margin-bottom:0}
.glance>.stage{flex:0 1 380px;position:sticky;top:12px}
.bezel{transition:transform .45s cubic-bezier(.2,.8,.2,1),filter .45s}
.bezel.far{transform:scale(.36);filter:blur(.5px)}
.screen.dim{filter:brightness(var(--lvl,.6)) sepia(.45) saturate(1.3) hue-rotate(-10deg)}
input[type=range]{width:100%;accent-color:var(--fl-primary);min-height:32px}
.lays{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:4px 0 8px}
.lay{display:flex;flex-direction:column;align-items:center;gap:4px;border:1px solid var(--fl-line);border-radius:12px;padding:10px 6px;background:transparent;color:inherit;font:inherit;cursor:pointer;text-align:center;min-width:0}
.lay.on{border-color:var(--fl-primary);background:rgba(var(--rgb-primary-color,3,169,244),.08)}
.lay:focus-visible{outline:2px solid var(--fl-primary);outline-offset:2px}
.lay .thumb{width:78px;height:78px;display:block}
.lay .thumb .screen{display:block}
.lay .name{font-size:13px;font-weight:500}
.lay .sub{font-size:11.5px;color:var(--fl-muted);line-height:1.3}
.gslot{display:flex;flex-direction:column;gap:8px;margin-bottom:14px}
.now{font-size:13px;margin:-2px 0 0}
.segs.wide{display:flex;margin-bottom:6px}
.segs.wide .seg{flex:1;height:36px}
.head2{display:flex;align-items:center;justify-content:space-between;gap:12px}
.nightline{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
.banner.inline .btn.text{padding:0 6px;height:auto;vertical-align:baseline}
textarea{background:var(--fl-field);border:0;border-bottom:1px solid var(--fl-muted);border-radius:6px 6px 0 0;color:inherit;font-family:var(--code-font-family,ui-monospace,monospace);font-size:13px;padding:10px 12px;resize:vertical}
input[type=time]{background:var(--fl-field);border:0;border-bottom:1px solid var(--fl-muted);border-radius:6px 6px 0 0;color:inherit;font:inherit;font-size:15px;padding:10px 12px;min-height:44px}
.glance h2{margin-top:18px;margin-bottom:8px}
.glance h2:first-of-type{margin-top:4px}
@media (max-width:600px){.lays{grid-template-columns:repeat(2,minmax(0,1fr))}.glance>.stage{position:static}}
.cols>.card{flex:1 1 380px;min-width:0;max-width:640px}
.opt{display:flex;gap:12px;align-items:flex-start;border:1px solid var(--fl-line);border-radius:10px;padding:12px 14px;cursor:pointer}
.opt.on{border-color:var(--fl-primary);background:rgba(var(--rgb-primary-color,3,169,244),.08)}
.opt input{margin:3px 0 0;accent-color:var(--fl-primary);width:16px;height:16px;flex:none}
.opt .name{white-space:normal}
.opt .sub{white-space:normal;font-size:13px}
.split{display:flex;gap:12px;flex-wrap:wrap}
.group{display:flex;flex-direction:column;gap:8px;border-top:1px solid var(--fl-line);padding-top:12px}
.moderow{display:grid;grid-template-columns:auto 76px minmax(0,1fr);gap:12px;align-items:center}
.moderow.off input{opacity:.45}
.moderow input{min-width:0}
.split>.field{flex:1 1 200px}
.split>.narrowfield{flex:0 0 120px}
pre{margin:0;background:var(--code-editor-background-color,rgba(127,127,127,.1));border:1px solid var(--fl-line);border-radius:8px;padding:12px;overflow-x:auto}
.empty{max-width:480px;margin:80px auto;text-align:center;display:flex;flex-direction:column;gap:12px;align-items:center;padding:0 16px}
.savebar{display:flex;align-items:center;gap:12px;background:var(--fl-card);border-bottom:1px solid var(--fl-line);padding:8px 24px;box-shadow:0 4px 12px rgba(0,0,0,.12);z-index:3}
.scrim{position:absolute;inset:0;background:rgba(0,0,0,.5);z-index:4}
.dialog{position:absolute;left:50%;top:72px;transform:translateX(-50%);width:min(520px,calc(100% - 32px));max-height:calc(100% - 120px);display:flex;flex-direction:column;gap:12px;background:var(--fl-card);border-radius:16px;padding:16px;z-index:5;box-shadow:0 12px 40px rgba(0,0,0,.5)}
.dialog .head{padding:0}
.dialog ul.role{margin:0;padding-left:20px;display:flex;flex-direction:column;gap:8px;font-size:14px;line-height:1.45}
.btn.solid.danger{background:var(--error-color,#db4437)}
.removal-dialog p{margin:0;line-height:1.5}.removal-activity{display:flex;gap:8px;align-items:center}.removal-activity .theme-spinner{margin-left:0}@media(prefers-reduced-motion:reduce){.removal-activity .theme-spinner{animation:none}}
.row.off .ico,.row.off .name{opacity:.5}
.results{overflow:auto;display:flex;flex-direction:column;gap:2px;min-height:120px}
@font-face{font-family:'Plumage DM Sans';src:url('/plumage_static/fonts/DMSans-Regular.ttf') format('truetype');font-style:normal;font-weight:400;font-display:swap}
@font-face{font-family:'Plumage DM Sans';src:url('/plumage_static/fonts/DMSans-Medium.ttf') format('truetype');font-style:normal;font-weight:500 700;font-display:swap}
@font-face{font-family:'Plumage Outfit';src:url('/plumage_static/fonts/Outfit-Light.ttf') format('truetype');font-style:normal;font-weight:200 500;font-display:swap}
:host{background:#f6f4ee;color:#1e2c41;font-family:'Plumage DM Sans',system-ui,sans-serif;
  --primary-text-color:#1e2c41;--secondary-text-color:#697787;--primary-background-color:#f6f4ee;--card-background-color:#fffffc;
  --primary-color:#14898e;--rgb-primary-color:20,137,142;--fl-card:#fffffc;--fl-line:#d7e0e0;--fl-muted:#697787;--fl-primary:#14898e;--fl-field:#eef1ed;
  --error-color:#b24151;--success-color:#14898e;--warning-color:#8e6176;--input-fill-color:#eef1ed;--input-ink-color:#1e2c41;--input-label-ink-color:#697787;color-scheme:light}
h1{font-family:'Plumage Outfit','Plumage DM Sans',system-ui,sans-serif;font-size:30px;font-weight:300;letter-spacing:-1px}
h2{font-size:16px;letter-spacing:-.2px}
.toolbar{min-height:76px;padding:12px 24px;background:rgba(255,255,252,.9);color:#1e2c41;border-bottom:1px solid #d7e0e0;gap:16px}
.toolbar>.muted{font-size:13px;max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tabs{padding:10px 24px;gap:5px;background:transparent;border-bottom:0}
.tab{border:0;border-radius:14px;height:40px;padding:0 16px;font-size:13px;transition:background .18s ease,color .18s ease}
.tabs-row{display:flex;align-items:center;gap:12px;padding:10px 24px}.tabs-row>.tabs{flex:1;min-width:0;padding:0}.tabs-row>.remove-thermostat{margin-left:auto;background:var(--error-color,#b24151);color:#fff}.tabs-row>.remove-thermostat:hover:not(:disabled){background:#963746;color:#fff}.tabs-row>.remove-thermostat:disabled{opacity:.5;cursor:default}.tabs-row>.remove-thermostat:focus-visible{outline:2px solid var(--error-color,#b24151);outline-offset:3px}
.tab.on{background:#e3efeb;color:#126e73;border-bottom:0}
.tab:hover:not(.on){background:#eceee8;color:#1e2c41}
.deck{gap:24px;padding:14px 24px 32px;align-items:stretch}
.card{border-radius:24px;border-color:#d7e0e0;box-shadow:0 4px 18px rgba(30,44,65,.025)}
.list{padding:20px;max-width:390px;flex-basis:300px}
.head{padding-bottom:16px}
.rows{gap:5px}
.row{border-radius:16px;transition:background .18s ease,box-shadow .18s ease}
.row.sel{background:#e9f2ee;outline:1px solid #bedbd3;box-shadow:none}
.row:hover:not(.sel){background:#f2f4ef}
.pickrow{min-height:66px;padding:10px 12px;gap:12px;border-radius:16px}
.ico{width:40px;height:40px;border-radius:14px;background:#edf1ed;color:#697787}
.ico.active{background:#daede6;color:#14898e}
.ico.big{border-radius:18px}
.ico.has-artwork{background:transparent;border-radius:0}
.ico.has-artwork>ha-icon{display:none}
.ico.has-artwork>img{display:block;width:100%;height:100%;object-fit:contain;pointer-events:none;user-select:none}
.ico.artwork-missing>ha-icon{display:block}
.ico.artwork-missing>img{display:none}
.name{font-weight:500}
.chip{background:#edf1ed;color:#697787;border-radius:8px;padding:4px 8px;font-size:10px;letter-spacing:.05em}
.chip.warm{background:#f1e7ed;color:#8f5b77}
.add{height:48px;border-style:solid;border-color:#d0dfd7;background:#f3f7f0;color:#14898e;border-radius:14px;margin-top:14px}
.add:hover{background:#e7f0e9}
.stage{padding:20px 16px 12px;gap:18px}
.stage>.caps{font-size:11px;letter-spacing:.15em}
.bezel{padding:9px;background:linear-gradient(140deg,#fffffc,#dce3df 55%,#c6cfca);box-shadow:0 18px 40px rgba(30,44,65,.12),inset 0 1px 2px rgba(255,255,255,.9);border:1px solid #d0d9d4}
.screen{background:#f6f4ee;isolation:isolate}
.porcelain text,.aurora text{font-variant-numeric:tabular-nums}
.nart{position:absolute;object-fit:contain;pointer-events:none;user-select:none;--art-animation:none;animation:var(--art-animation);filter:brightness(var(--art-brightness,1)) saturate(var(--art-saturation,1)) drop-shadow(0 6px 8px rgba(0,0,0,.18)) drop-shadow(0 0 var(--art-glow,0px) var(--art-glow-colour,transparent));transition:filter .45s ease,opacity .45s ease;transform-origin:50% 75%}
.nart.is-off{opacity:.78}
.climate-room-photo{pointer-events:none}
.climate-fan-spin{transform-box:fill-box;transform-origin:center;animation:climate-fan-spin 1.25s linear infinite}
@keyframes climate-fan-spin{to{transform:rotate(360deg)}}
.theme-controls .segs{display:flex;flex-wrap:wrap;justify-content:center;gap:2px}
.nart.kind-light.is-active{--art-animation:light-alive 4s ease-in-out infinite alternate}
.nart.asset-fan.is-active{--art-animation:fan-running 2.2s ease-in-out infinite alternate}
.nart.asset-speaker.is-active{--art-animation:speaker-playing 1.6s ease-in-out infinite alternate;transform-origin:50% 55%}
.nart.asset-tv.is-active{--art-animation:light-alive 3.6s ease-in-out infinite alternate}
.nart.kind-weather{--art-animation:weather-drift 8s ease-in-out infinite alternate;transform-origin:50% 50%}
.nart.kind-alarm.is-active{--art-animation:light-alive 2.8s ease-in-out infinite alternate}
.nart.kind-cover.is-active{--art-animation:shade-moving 2s ease-in-out infinite alternate}
.screen.enter .nart{animation:porcelain-in .24s cubic-bezier(.2,.7,.2,1) both,var(--art-animation,none)}
@keyframes light-alive{from{opacity:.94}to{opacity:1}}
@keyframes fan-running{from{transform:translateX(-.7px) rotate(-1.1deg)}to{transform:translateX(.7px) rotate(1.1deg)}}
@keyframes speaker-playing{from{transform:scale(1)}to{transform:scale(1.015)}}
@keyframes weather-drift{from{transform:translate(-3px,1px)}to{transform:translate(3px,-2px)}}
@keyframes shade-moving{from{transform:translateY(-1px)}to{transform:translateY(1px)}}
.screen.enter .nface,.screen.enter .nicon,.screen.enter .nart{animation:porcelain-in .24s cubic-bezier(.2,.7,.2,1) both}
@keyframes porcelain-in{from{opacity:.35;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}
.progress-fill{transition:width .2s cubic-bezier(.2,.7,.2,1)}
.dots{gap:7px}
.dot{background:#cbd7d1;width:5px;height:5px;transition:background .18s ease,transform .18s ease}
.dot.on{background:#14898e;transform:scale(1.25)}
.ringbtn{background:#fffffc;border-color:#d7e0e0;border-radius:15px;color:#516b73;box-shadow:0 2px 7px rgba(30,44,65,.035)}
.ringbtn:hover{background:#e9f2ee;color:#14898e}
.segs{padding:4px;border:1px solid #d7e0e0;border-radius:16px;background:#edf0ea}
.seg{border-radius:12px;font-size:12px;height:32px;transition:background .18s ease,color .18s ease,box-shadow .18s ease}
.seg.on{background:#fffffc;color:#14898e;box-shadow:0 2px 6px rgba(30,44,65,.07)}
.seg[data-look="aurora"]{display:inline-flex;align-items:center;gap:6px}
.capabilities{display:flex;flex-wrap:wrap;gap:6px}.capabilities .chip{text-transform:none;font-size:12px;letter-spacing:0}
.visual-pack-face,.visual-pack-native{position:absolute;inset:0}.visual-pack-layer{position:absolute;inset:0;width:100%;height:100%}.visual-pack-native>.nface{position:absolute;inset:0}.visual-pack-icon{position:absolute}.visual-pack-controls select{max-width:300px}.visual-pack-controls .pack-inventory{font-size:12px;max-width:310px;text-align:center;line-height:1.5}.theme-controls{display:flex;flex-direction:column;align-items:center;gap:10px;max-width:330px}.theme-controls .preview-theme-note{margin-top:0}.theme-controls .seg:disabled{cursor:default;opacity:.55}.theme-controls .seg.on:disabled{opacity:1}.theme-controls .theme-pending{outline:1px solid #14898e;opacity:.85}.theme-spinner{--mdc-icon-size:14px;animation:theme-await 1s linear infinite;margin-left:5px}@keyframes theme-await{to{transform:rotate(360deg)}}
.appearance-diagnostics{width:100%;font-size:12px;color:var(--fl-muted);text-align:center}.appearance-diagnostics summary{cursor:pointer}.appearance-diagnostics .pack-inventory{margin-top:10px;line-height:1.6}
.preview-theme-note{max-width:300px;text-align:center;font-size:13px;line-height:1.6;color:var(--fl-muted);margin-top:-8px}.preview-theme-note strong{font-weight:500;color:#516b73}
.aurora-swatch{display:inline-block;width:12px;height:12px;border-radius:4px;background:linear-gradient(135deg,#2ce7cd,#ad8bff 52%,#ffa878);box-shadow:inset 0 0 0 1px rgba(30,44,65,.1)}
.detail{padding:22px;flex-basis:310px}
.btn,.icon,.add,.pickrow,.ringbtn{transition:background .18s ease,color .18s ease,border-color .18s ease,box-shadow .18s ease}
.btn{border-radius:13px;height:38px;padding:0 14px}
.btn.solid{background:#14898e;color:#fffffc}
.btn.solid:hover{background:#10767b}
.btn.ghost{border-color:#d7e0e0;background:#fffffc}
.btn.ghost:hover,.icon:hover{background:#e9f2ee}
.pill{border-radius:10px;font-size:11px;padding:6px 10px}
.pill.ok{color:#147d79;background:#e3efea}
.pill.bad{color:#a04659;background:#f3e6e9}
.dotlet{width:6px;height:6px}
.banner{border-radius:16px;border:1px solid transparent}
.banner.warn{background:#f4ecef;color:#87556c;border-color:#e9d9e0}
.banner.bad{background:#f7eaed;color:#a44659}
.banner.ok{background:#e7f1eb;color:#147d79}
input[type=text],input[type=number],input[type=search],input[type=password],input[type=time],textarea,.pick{border:1px solid #d7e0e0;border-radius:12px;background:#f5f6f0;color:#1e2c41}
.savebar{background:#fff3cd;border-color:#e2ce86;box-shadow:0 4px 12px rgba(30,44,65,.08)}
.scrim{background:rgba(30,44,65,.3);backdrop-filter:blur(5px)}
.dialog{border-radius:24px;border:1px solid #d7e0e0;box-shadow:0 20px 70px rgba(30,44,65,.18);padding:22px}
/* Display uses one aligned form workspace, with only the selected section mounted. */
.display-workspace{width:100%;max-width:1240px;margin:0 auto;padding:8px 28px 80px;box-sizing:border-box;min-width:0}
.display-sections{display:flex;gap:6px;flex-wrap:wrap;padding:8px;margin-bottom:24px;background:#edf0ea;border:1px solid var(--fl-line);border-radius:18px;position:sticky;top:0;z-index:2}
.display-section{flex:1 1 140px;padding:12px 18px;border:0;border-radius:12px;background:transparent;color:var(--fl-muted);font:inherit;font-size:14px;cursor:pointer;min-height:44px}
.display-section.on{background:var(--fl-card);color:var(--fl-primary);box-shadow:0 2px 8px rgba(30,44,65,.06);font-weight:500}
.display-section:hover:not(.on){background:rgba(255,255,252,.55)}
.display-section:focus-visible{outline:2px solid var(--fl-primary);outline-offset:2px}
.display-pane-head{margin-bottom:20px}.display-pane-head h2{font-size:24px;margin:0 0 8px}.display-pane-head p{margin:0;line-height:1.5}
.display-pane{min-width:0}.display-pane>.card,.display-power>.card{width:100%;max-width:none;box-sizing:border-box}
.display-wake{overflow:hidden}.display-setting-row{display:grid;grid-template-columns:minmax(180px,250px) minmax(0,1fr);gap:30px;padding:28px;border-bottom:1px solid var(--fl-line)}
.display-setting-context{min-width:0}.display-setting-context h3{font-size:16px;margin:10px 0 8px}.display-setting-context p{margin:0;line-height:1.55}
.display-step{display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:9px;background:#e3efeb;color:var(--fl-primary);font-size:13px;font-weight:500}
.display-options{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;align-content:start}.display-options>.opt{min-width:0;margin:0}
.display-setting-note{margin:0;padding:14px 28px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}.display-setting-note .btn{height:auto}
.display-workspace .glance{display:grid;grid-template-columns:minmax(0,1fr) 340px;padding:0;gap:28px;align-items:start}
.display-workspace .glance>.stage{position:sticky;top:88px;min-width:0;width:auto;max-width:none;box-sizing:border-box;padding:22px 12px;gap:18px;order:0}
.display-workspace .glance>.glance-editor{width:auto;min-width:0;max-width:none;box-sizing:border-box;padding:26px}
.display-workspace .glance .bezel{width:100%;max-width:300px;height:auto;max-height:none;aspect-ratio:1;box-sizing:border-box}
.display-workspace .glance .bezel>.screen{height:auto;aspect-ratio:1}
.display-workspace .glance .lays{grid-template-columns:repeat(3,minmax(0,1fr))}
.display-workspace .weather-sources{padding:28px;gap:26px}.weather-provider{max-width:620px}.weather-provider h3{margin:0}.weather-provider p{line-height:1.5;margin:8px 0 16px}
.weather-group{min-width:0;border:0;border-top:1px solid var(--fl-line);padding:18px 0 0;margin:0}.weather-group legend{padding:0 14px 0 0;font-size:15px;font-weight:500}
.weather-fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 28px;min-width:0}.weather-fields>*,.weather-fields .pick{min-width:0;width:100%;box-sizing:border-box}
.weather-help{margin:0;max-width:900px;line-height:1.6}.display-power{max-width:780px}.display-power .narrowfield{max-width:260px}
@media(max-width:1050px){.display-workspace{padding-left:20px;padding-right:20px}.display-setting-row{grid-template-columns:200px minmax(0,1fr);gap:22px;padding:24px}.display-options{grid-template-columns:minmax(0,1fr)}.display-workspace .glance{grid-template-columns:minmax(0,1fr) 280px;gap:20px}.display-workspace .glance>.glance-editor{padding:22px}.display-workspace .glance .lays{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:760px){.display-workspace{padding:6px 16px 80px}.display-sections{margin-bottom:20px;gap:4px;padding:5px}.display-section{flex-basis:calc(50% - 4px);padding:10px 8px;font-size:13px;min-height:40px}.display-pane-head h2{font-size:21px}.display-setting-row{grid-template-columns:minmax(0,1fr);gap:16px;padding:22px}.display-setting-context h3{display:inline;margin-left:8px}.display-setting-context p{margin-top:10px}.display-options{grid-template-columns:repeat(2,minmax(0,1fr))}.display-setting-note{padding:16px 22px}.display-workspace .glance{grid-template-columns:minmax(0,1fr);gap:18px}.display-workspace .glance>.stage{position:static;padding:12px 12px 20px}.display-workspace .glance>.glance-editor{padding:22px}.display-workspace .weather-sources{padding:22px}.weather-fields{gap:18px}}
@media(max-width:500px){.display-workspace{padding-left:12px;padding-right:12px}.display-options,.weather-fields{grid-template-columns:minmax(0,1fr)}.display-workspace .glance>.glance-editor,.display-workspace .weather-sources{padding:18px}.display-setting-row{padding:20px}.display-workspace .glance .bezel{max-width:280px}.display-workspace .glance .lays{grid-template-columns:repeat(2,minmax(0,1fr))}}
/* Keep screen order, its editor and the physical preview in a stable desktop order. */
.deck.cards-workspace{display:grid;grid-template-columns:minmax(230px,.95fr) minmax(280px,1fr) minmax(320px,1fr);align-items:start}
.cards-workspace>.list,.cards-workspace>.detail{width:100%;min-width:0;max-width:none;box-sizing:border-box}
.cards-workspace .light-controls .kv{display:grid;grid-template-columns:minmax(0,1fr) 40px;align-items:center}.cards-workspace .light-controls .kv>span{min-width:0;overflow-wrap:anywhere}.cards-workspace .light-controls .sub{white-space:normal;overflow:visible;text-overflow:clip;overflow-wrap:anywhere}
.cards-workspace>.stage{min-width:0;max-width:none;width:auto;box-sizing:border-box;position:sticky;top:12px;order:0}
.cards-workspace>.stage .bezel{width:min(100%,340px);height:auto;max-width:100%;max-height:none;aspect-ratio:1;box-sizing:border-box}
.cards-workspace>.stage .bezel>.screen{height:auto;aspect-ratio:1}
.cols.device-workspace{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));align-items:start}
.device-workspace>.card{min-width:0;max-width:none;width:100%;box-sizing:border-box}
.device-hardware .kv{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);align-items:start}.device-hardware .kv>span{min-width:0;overflow-wrap:anywhere;line-height:1.45}.device-hardware .kv>span:last-child{text-align:right}.device-hardware .sub{white-space:normal;overflow:visible;text-overflow:clip;overflow-wrap:anywhere}.wiring-diagram{margin:12px 0 20px;text-align:center}.wiring-illustration{position:relative;width:100%;max-width:380px;margin:0 auto}.wiring-base-image{display:block;width:100%;height:auto}.wiring-illustration>svg{position:absolute;inset:0;width:100%;height:100%;display:block}.wiring-terminal-label{font-family:'Plumage DM Sans',sans-serif;font-size:53px;font-weight:500;fill:#fbfcfc;stroke:#48515a;stroke-width:1.5px;paint-order:stroke;stroke-linejoin:round}.wiring-terminal[data-terminal="W2/Aux"] .wiring-terminal-label{font-size:42px}.wiring-wire path{fill:none;stroke-linecap:round;stroke-linejoin:round}.wiring-wire-shadow{stroke:#17212a;stroke-opacity:.3;stroke-width:24px;transform:translate(0 4px)}.wiring-lead{stroke-width:18px}.wiring-wire-highlight{stroke-width:4px;stroke-opacity:.6}.wiring-diagram figcaption{font-size:12px;color:var(--fl-muted);line-height:1.5}.wiring-labels{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin-top:8px}.wiring-labels>span{display:inline-flex;align-items:center;gap:5px;padding:3px 8px;border-radius:8px;background:#eef1ed;color:#344453;font-size:13px}.wiring-labels i{width:8px;height:8px;border-radius:50%;background:var(--wire-color);box-shadow:0 0 0 1px #52616b66}.wiring-color-note{display:block;margin-top:6px;font-size:11px}.wiring-unavailable{line-height:1.5;overflow-wrap:anywhere}
.device-identity h2 a{color:inherit;text-underline-offset:3px}.device-identity .kv a{color:var(--fl-primary);text-underline-offset:3px}
.beacon-manager-workspace>.card{width:100%;min-width:0;box-sizing:border-box}
.beacon-receiver-list{margin:12px 0 18px}
.beacon-receiver-row{display:grid;grid-template-columns:minmax(180px,1.3fr) minmax(140px,1fr) minmax(100px,.7fr) auto;gap:14px;align-items:center;padding:12px 0;border-top:1px solid var(--fl-line);font-size:12px}
.beacon-receiver-row>span:first-child{display:flex;flex-direction:column;gap:4px}
.beacon-receiver-row small{color:var(--fl-muted)}
.beacon-receiver-row>a{color:var(--fl-primary)}
@media(max-width:760px){.beacon-receiver-row{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:8px}.beacon-receiver-row>span:first-child{grid-column:1/-1}}
.beacon-row{display:flex;justify-content:space-between;gap:18px;align-items:start;padding:16px 0;border-top:1px solid var(--line);overflow-wrap:anywhere}
.beacon-row>.actions{justify-content:flex-end;flex-wrap:wrap}
.beacon-reading{flex:1;min-width:0}
.beacon-detection{font-weight:600}
.beacon-heading{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.beacon-heading>h2,.beacon-heading>h3{margin:0}
.beacon-guide{margin:18px 0;padding:18px;border:1px solid var(--fl-line);border-radius:14px;background:var(--fl-field)}
.beacon-guide h4{margin:18px 0 8px}
.beacon-guide .pick{max-width:100%;width:360px}
.beacon-format-note{padding:14px;margin-top:18px;border-left:3px solid var(--fl-primary)}
.beacon-format-note p{margin-bottom:0}
.beacon-facts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 20px;margin:12px 0}
.beacon-facts>div{display:flex;flex-direction:column;gap:3px;font-size:12px}
.beacon-facts>div>span{color:var(--fl-muted)}
.beacon-facts>div>strong{font-weight:500}
.beacon-pick-item{border-top:1px solid var(--fl-line)}
.beacon-pick-main{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.beacon-pick-actions{display:flex;align-items:center;padding:8px 10px;margin-left:auto}
.beacon-pick-actions>.btn{white-space:normal;text-align:center}
.beacon-pick-row{display:grid;grid-template-columns:minmax(170px,1.5fr) minmax(80px,.65fr) minmax(130px,1fr) minmax(85px,.6fr) minmax(105px,.75fr) 20px;align-items:center;gap:14px;flex:1 1 660px;min-width:0;width:auto;padding:13px 10px;border:0;border-radius:8px;background:transparent;color:inherit;font:inherit;text-align:left;cursor:pointer}
.beacon-pick-row:hover,.beacon-pick-row.selected{background:var(--fl-field)}
.beacon-pick-row:focus-visible{outline:2px solid var(--fl-primary);outline-offset:-2px}
.beacon-pick-name,.beacon-pick-cell{display:flex;flex-direction:column;gap:4px;min-width:0}
.beacon-pick-name strong{font-size:14px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.beacon-pick-name small,.beacon-pick-cell small{font-size:10px;line-height:1.3;color:var(--fl-muted)}
.beacon-pick-cell>span{font-size:12px;overflow-wrap:anywhere}
.beacon-pick-row ha-icon{--mdc-icon-size:18px;color:var(--fl-muted)}
.beacon-pick-detail{padding:18px 22px 20px;border-left:3px solid var(--fl-primary);margin:0 0 12px;background:var(--fl-field);border-radius:0 12px 12px 0}
.beacon-pick-detail>.actions{flex-wrap:wrap;margin:16px 0 10px}
.beacon-calibration{border-top:1px solid var(--fl-line);margin-top:18px;padding-top:6px}
.beacon-calibration h4{margin:12px 0 8px}
.beacon-calibration h4>span{font-weight:400;margin-left:6px}
.beacon-calibration-fields{display:grid;grid-template-columns:minmax(0,2fr) minmax(130px,1fr);gap:14px}
.beacon-calibration-fields .field{min-width:0}
.beacon-calibration-fields select,.beacon-calibration-fields input{max-width:100%;box-sizing:border-box}
.beacon-calibration>.actions{flex-wrap:wrap}
.beacon-person-settings{border-top:1px solid var(--fl-line);margin-top:18px;padding-top:6px}
.beacon-person-settings h4{margin:12px 0 8px}
.beacon-person-fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.beacon-person-fields .field{min-width:0}
.beacon-person-fields input,.beacon-person-fields select{width:100%;max-width:100%;box-sizing:border-box}
.beacon-greeting-enable{display:flex;align-items:center;justify-content:space-between;gap:14px;margin:16px 0}
.beacon-greeting-distance{max-width:300px}
.beacon-greeting-receiver{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:10px 0;border-top:1px solid var(--fl-line)}
.beacon-greeting-receiver>div{min-width:0}
.beacon-greeting-receiver strong,.beacon-greeting-receiver span{display:block}
.beacon-greeting-receiver strong{font-size:13px;margin-bottom:4px}
.beacon-greeting-receiver>.btn{flex-shrink:0}
.beacon-person-settings>.actions{flex-wrap:wrap}
.phone-setup{border:1px solid var(--fl-line);border-radius:14px;padding:16px;margin:16px 0;background:var(--fl-field)}
.phone-setup-fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.phone-setup .actions{flex-wrap:wrap}
.beacon-ring{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-top:14px}
.beacon-receiver-settings{margin-top:18px}
.beacon-receiver-settings>.actions{margin-top:14px}
.beacon-identify-results{display:flex;flex-direction:column;margin:14px 0;border-top:1px solid var(--fl-line)}
.beacon-identify-result{display:flex;flex-direction:column;align-items:flex-start;gap:5px;padding:12px 8px;border:0;border-bottom:1px solid var(--fl-line);background:transparent;color:inherit;font:inherit;text-align:left;cursor:pointer}
.beacon-identify-result>span{font-size:12px;color:var(--fl-muted)}
@media(max-width:760px){.beacon-pick-row{position:relative;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;padding:12px 10px}.beacon-pick-name{grid-column:1/-1;padding-right:25px}.beacon-pick-row>ha-icon{position:absolute;right:10px;top:12px}.beacon-pick-detail{padding:16px}.beacon-calibration-fields,.phone-setup-fields,.beacon-person-fields{grid-template-columns:minmax(0,1fr)}.beacon-greeting-receiver{align-items:flex-start;flex-direction:column;gap:4px}}
@media(max-width:600px){.beacon-row{flex-direction:column}.beacon-row>.actions{justify-content:flex-start}.beacon-facts{grid-template-columns:minmax(0,1fr)}}
.device-section{display:flex;flex-direction:column;gap:14px;margin-top:8px;padding-top:18px;border-top:1px solid var(--fl-line)}
.device-section h3{font-size:16px;margin:0}.device-section p{margin:0;line-height:1.55}
@media(max-width:1250px){.deck.cards-workspace{grid-template-columns:minmax(250px,.9fr) minmax(320px,1.1fr)}.cards-workspace>.list{grid-column:1;grid-row:1}.cards-workspace>.detail{grid-column:1;grid-row:2}.cards-workspace>.stage{grid-column:2;grid-row:1 / span 2}}
@media(max-width:900px){.deck.cards-workspace{grid-template-columns:minmax(0,1fr)}.cards-workspace>.list,.cards-workspace>.detail,.cards-workspace>.stage{grid-column:auto;grid-row:auto}.cards-workspace>.stage{position:static;order:0;width:100%}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important;scroll-behavior:auto!important}.screen.enter .nface,.screen.enter .nicon,.screen.enter .nart{opacity:1;transform:none}}
@media (max-width:600px){.toolbar{padding:12px 16px;gap:10px;min-height:68px}.toolbar>.muted{display:none}.toolbar .pill{font-size:10px}.tabs{padding:8px 12px}.tabs-row{padding:8px 12px;gap:8px}.tabs-row>.remove-thermostat{padding:0 12px}.deck,.cols{padding:10px 12px 24px;gap:18px}.list,.detail{max-width:none;border-radius:20px;padding:16px}.stage{order:-1;width:100%;padding-top:8px}.ring .small{width:140px}.bezel{max-width:78vw;max-height:78vw}.savebar{padding:8px 12px;gap:8px}}
`;

customElements.define("plumage-panel", PlumagePanel);
