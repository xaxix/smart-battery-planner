/*
 * Designs of the Smart Battery Planner "energy flow" card besides "Standard" and
 * "Dark": "Simple", the house view and everything described in a file of the folder
 * designs (e.g. "Tablet"). The card loads this file only when one of them is chosen and hands over
 * finished values ("v"); nothing is calculated here, so every design shows the same.
 *
 * House view: own 3D renders (folder house-view). One picture per building, season
 * and light, plus a cut-out per device that is laid over it if the device is set up.
 * Sky, weather and labels are drawn.
 */
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const short = (s, n) => (String(s).length > n ? `${String(s).slice(0, n - 1).trim()}…` : String(s));
const IDLE_KW = 0.02;
const DEVICE_COLOR = "#e0709a";

const VERSION = new URL(import.meta.url).search; // browsers load new pictures after an update
const picture = (name) => new URL(`./house-view/${name}.webp${VERSION}`, import.meta.url).href;

const text = (x, y, s, size, weight = 400, extra = "") =>
  `<text x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" text-anchor="middle"${extra}>${esc(s)}</text>`;

export const STYLE = `
  .stage { display: grid; margin: 8px 0 4px; }
  .stage > * { grid-area: 1 / 1; display: block; }
  .stage svg { display: block; width: 100%; height: auto; }
  svg.design { display: block; width: 100%; height: auto; margin: 8px 0 4px; color: var(--primary-text-color); }
  .stage svg.design { margin: 0; }
  .design text { fill: currentColor; font-family: inherit; }
  .design .icon, .design .icon * { stroke: currentColor; stroke-width: 1.8; }
  .design .icon .solid { fill: currentColor; stroke: none; }
  .design .line { fill: none; stroke-width: 7; stroke-opacity: .25; stroke-linecap: round; }
  .design .line.still { stroke-opacity: .7; }
  .design .tile { fill: currentColor; fill-opacity: .06; }
  .design .mark text { paint-order: stroke; stroke-width: 3px; stroke-linejoin: round; stroke-opacity: .45; }
  .design .pulse { transform-box: fill-box; transform-origin: center; animation: sbp-pulse 2.2s ease-out infinite; }
  .rain, .snow { animation: sbp-fall 1.1s linear infinite; }
  .rain.fast { animation-duration: .55s; }
  .snow { animation-duration: 14s; }
  .fog { animation: sbp-drift 14s ease-in-out infinite alternate; }
  .fog.back { animation-direction: alternate-reverse; }
  .flash { opacity: 0; animation: sbp-flash 7s linear infinite; }
  .bolt { opacity: 0; animation: sbp-bolt 7s linear infinite; }
  @keyframes sbp-pulse { 0% { transform: scale(1); opacity: .7; } 100% { transform: scale(3.6); opacity: 0; } }
  @keyframes sbp-fall { to { transform: translateY(460px); } }
  @keyframes sbp-drift { to { transform: translateX(46px); } }
  @keyframes sbp-flash { 0%, 91%, 94%, 100% { opacity: 0; } 92% { opacity: .5; } 95.5% { opacity: .35; } }
  @keyframes sbp-bolt { 0%, 91%, 97%, 100% { opacity: 0; } 92%, 96% { opacity: 1; } }
  @media (prefers-reduced-motion: reduce) {
    .rain, .snow, .fog, .flash, .design .pulse { animation: none; }
    .bolt { animation: none; opacity: 1; }
  }
`;

// ---- Designs from a file (folder designs): the server has checked them, see designs.py

const number = (value, fallback) => (Number.isFinite(Number(value ?? NaN)) ? Number(value) : fallback);

// A wide line with travelling dots; backwards when the power flows the other way.
const line = function line(d, length, color, width, kw, still) {
  const path = `<path class="line${still ? " still" : ""}" d="${d}" stroke="${color}" style="stroke-width:${width}"/>`;
  if (still) return path;
  const dots = length > 40 ? [0, 1, 2] : [0, 1.5]; // fewer on the short lines
  const dur = Math.max(0.9, Math.min(5, 2.6 / Math.sqrt(Math.abs(kw) + 0.05)));
  const back = kw < 0 ? ' keyPoints="1;0" keyTimes="0;1" calcMode="linear"' : "";
  return path + dots.map((k) => `<circle r="${(2.5 + (width * 2.5) / 7).toFixed(1)}" fill="${color}"><animateMotion dur="${dur.toFixed(2)}s" begin="-${((k * dur) / 3).toFixed(2)}s"
    repeatCount="indefinite"${back} path="${d}"/></circle>`).join("");
};

const FLOW_COLORS = { pvHouse: "pv", pvBattery: "pv", pvGrid: "pv", gridHouse: "grid", batteryHouse: "battery" };
const WEIGHTS = { normal: 400, bold: 700 };
const ANCHORS = { left: "start", center: "middle", right: "end" };

// The finished values under the names used in the files.
const fileValues = (v) => ({
  "pv.power": v.pv.text, "pv.name": v.pv.name,
  "grid.power": v.grid.text, "grid.name": v.grid.name, "grid.state": v.grid.state,
  "battery.power": v.battery.text, "battery.soc": v.battery.soc || v.battery.text, "battery.name": v.battery.name,
  "battery.state": v.battery.state, "battery.short": v.battery.short,
  "house.power": v.house.text, "house.name": v.house.name,
  ...Object.fromEntries(Object.entries(v.flows).map(([key, words]) => [`flow.${key}`, words])),
});

const look = (element) => (element.opacity === undefined ? "" : ` opacity="${number(element.opacity, 1)}"`);

const letters = (element, words, paint) => (words
  ? `<text x="${number(element.x, 0)}" y="${number(element.y, 0)}" font-size="${number(element.size, 12)}" font-weight="${WEIGHTS[element.weight] || 400}"
    text-anchor="${ANCHORS[element.align] || "middle"}" style="fill:${paint(element.color, "text")}${paint.halo || ""}"${look(element)}>${esc(words)}</text>` : "");

const border = (element, paint) => (element.border ? ` stroke="${paint(element.border, "text")}" stroke-width="${number(element.border_width, 1)}"` : "");

const flowLine = function flowLine(element, v, paint) {
  const signs = element.curved && element.points.length === 3 ? ["M", "Q", " "] : ["M"];
  const d = element.points.map(([x, y], i) => `${signs[i] || "L"}${number(x, 0)} ${number(y, 0)}`).join("");
  const length = element.points.reduce((sum, [x, y], i, all) => (i ? sum + Math.hypot(x - all[i - 1][0], y - all[i - 1][1]) : 0), 0);
  const width = number(element.width, element.flow ? 7 : 2);
  if (!element.flow) return `<path d="${d}" fill="none" stroke="${paint(element.color, "text")}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"${look(element)}/>`;
  const kw = number(v.edges[element.flow], 0);
  if (Math.abs(kw) < IDLE_KW) return "";
  const source = FLOW_COLORS[element.flow] || (kw > 0 ? "grid" : "battery");
  return `<g${look(element)}>${line(d, length, paint(element.color, source), width, kw, v.still)}</g>`;
};

// A ring whose colors show where the house gets its power from.
const supplyRing = function supplyRing(element, v, paint) {
  const [x, y, r] = [number(element.x, 0), number(element.y, 0), number(element.radius, 0)];
  const around = 2 * Math.PI * r;
  const circle = (more) => `<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke-width="${number(element.width, 6)}"${more}/>`;
  let offset = 0;
  const parts = ["pv", "battery", "grid"].filter((key) => v.shares && v.shares[key] > 0.005).map((key) => {
    const length = v.shares[key] * around;
    offset += length;
    return circle(` stroke="${paint(key)}" stroke-dasharray="${length.toFixed(1)} ${around.toFixed(1)}" stroke-dashoffset="${(length - offset).toFixed(1)}" transform="rotate(-90 ${x} ${y})"`);
  });
  return circle(` stroke="${paint("text")}" stroke-opacity=".15"`) + parts.join("");
};

const DRAW = {
  value: (element, v, paint) => letters(element, fileValues(v)[element.value], paint),
  text: (element, v, paint) => letters(element, v.translate(element.text), paint),
  icon: (element, v, paint) => `<g transform="translate(${number(element.x, 0)} ${number(element.y, 0)}) scale(${number(element.scale, 1)})"
    style="color:${paint(element.color, "text")}"${look(element)}>${v.icon(element.icon, 0, 0)}</g>`,
  rect: (element, v, paint) => `<rect x="${number(element.x, 0)}" y="${number(element.y, 0)}" width="${number(element.width, 0)}" height="${number(element.height, 0)}"
    rx="${number(element.radius, 0)}" fill="${paint(element.color, "card")}"${border(element, paint)}${look(element)}/>`,
  circle: (element, v, paint) => `<circle cx="${number(element.x, 0)}" cy="${number(element.y, 0)}" r="${number(element.radius, 0)}"
    fill="${paint(element.color, "card")}"${border(element, paint)}${look(element)}/>`,
  line: flowLine,
  ring: supplyRing,
};

// Large consumers and appliances side by side.
const DEVICE_HEIGHT = 58;
const fileDevices = function fileDevices(v, place, paint) {
  const n = v.devices.length;
  const gap = number(place.gap, 8);
  const y = number(place.y, 0);
  const width = (number(place.width, 336) - (n - 1) * gap) / Math.max(1, n);
  const color = paint("device");
  return v.devices.map((d, i) => {
    const x = number(place.x, 0) + i * (width + gap);
    const mid = x + width / 2;
    const box = `<rect x="${x.toFixed(1)}" y="${y}" width="${width.toFixed(1)}" height="${DEVICE_HEIGHT}" rx="${number(place.radius, 16)}" fill="${color}" fill-opacity=".16"/>`;
    const fit = Math.min(14, (width - 6) / (0.6 * Math.max(1, d.text.length))).toFixed(1); // e.g. "until 01:30 PM"
    const [ix, iy, tx, ty, size] = n > 2 ? [mid, y + 19, mid, y + 48, Number(fit)] : [x + 30, y + 29, mid + 20, y + 36, 18];
    return `${box}<g transform="translate(${ix.toFixed(1)} ${iy}) scale(1.3)" style="color:${color}">${v.icon(d.kind, 0, 0)}</g>
      ${text(tx.toFixed(1), ty, d.text, size, 700)}`;
  }).join("");
};

// What belongs to a part that is not set up is left out.
const belongsTo = (element) => element.show || String(element.value || element.icon || "").split(".")[0];

export const drawFile = function drawFile(design, v) {
  const own = { device: DEVICE_COLOR, text: "currentColor", card: "var(--card-background-color, #fff)", ...v.colors, ...design.colors };
  const hex = (color) => (/^#[0-9a-f]{6}$/i.test(color) ? color : null);
  const paint = (color, fallback) => hex(color) || own[color] || own[fallback];
  const width = number(design.width, 360);
  const height = Math.max(number(design.height, 234), v.devices.length ? number(design.devices.y, 0) + DEVICE_HEIGHT + 5 : 0);
  const visible = design.elements.filter((element) => !v[belongsTo(element)] || v[belongsTo(element)].show !== false);
  const scene = VIEWS[design.background] ? { ...v.scene, building: design.background } : null; // our house view
  const [ink, halo] = scene ? inkOf(scene) : [hex(own.text), null];
  if (scene && !hex(own.text)) own.text = ink;
  paint.halo = scene ? `;paint-order:stroke;stroke:${halo};stroke-width:${(width / 120).toFixed(1)}px;stroke-linejoin:round;stroke-opacity:.45` : "";
  const back = hex(design.background) ? `<rect width="${width}" height="${height}" rx="14" fill="${hex(design.background)}"/>` : "";
  const color = hex(own.text) ? ` style="color:${hex(own.text)}"` : "";
  return [...(scene ? [houseScene({ ...v, scene }, (height * 360) / width)] : []), `<svg class="design"${color} viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(v.label)}">${back}
    ${visible.map((element) => (DRAW[element.type] ? DRAW[element.type](element, v, paint) : "")).join("")}${fileDevices(v, design.devices, paint)}</svg>`];
};

// ---- Simple: plain tiles

const tile = function tile(x, y, width, icon, name, value, state, color) {
  return `<rect class="tile" x="${x}" y="${y}" width="${width}" height="66" rx="12"/><rect x="${x}" y="${y + 14}" width="3" height="38" rx="1.5" fill="${color}"/>
    <g transform="translate(${x + 24} ${y + 33})" style="color:${color}">${icon}</g><text x="${x + 46}" y="${y + 20}" font-size="10" opacity=".75">${esc(name)}</text>
    <text x="${x + 46}" y="${y + (state ? 38 : 42)}" font-size="16" font-weight="600">${esc(value)}</text>
    ${state ? `<text x="${x + 46}" y="${y + 54}" font-size="9.5" opacity=".75">${esc(state)}</text>` : ""}`;
};

const simple = function simple(v) {
  const cells = [];
  if (v.pv.show) cells.push(["pv", v.pv.name, v.pv.text, "", v.colors.pv]);
  cells.push(["grid", v.grid.name, v.grid.text, v.grid.state, v.colors.grid]);
  if (v.battery.show) cells.push(["battery", v.battery.name, v.battery.text, v.battery.state, v.colors.battery]);
  cells.push(["house", v.house.name, v.house.text, "", "#7c8ba1"]);
  for (const d of v.devices) cells.push([d.kind, short(d.name, 20), d.text, "", DEVICE_COLOR]);
  const html = cells.map(([icon, ...rest], i) => {
    const alone = i === cells.length - 1 && i % 2 === 0;
    return tile(4 + (i % 2) * 180, 4 + Math.floor(i / 2) * 74, alone ? 352 : 172, v.icon(icon, 0, 0), ...rest);
  }).join("");
  return `<svg class="design" viewBox="0 0 360 ${Math.ceil(cells.length / 2) * 74}" role="img" aria-label="${esc(v.label)}">${html}</svg>`;
};

// ---- House view

// Where the picture sits (x, y, width) and, as a share of its width and height, where
// the labels point to and where the device cut-outs lie.
const VIEWS = {
  house: {
    at: [-30, 48, 410], shadow: [284, 158, 46],
    grid: [0.1837, 0.5681], pv: [0.4573, 0.1663], home: [0.7285, 0.4017], battery: [0.6611, 0.6765],
    devices: { car: [0.1, 0.2517, 0.18, 0.1825], wallbox: [0.2942, 0.3008, 0.0358, 0.0542], heatpump: [0.7083, 0.25, 0.1758, 0.2017], battery: [0.5833, 0.3667, 0.3008, 0.2008] },
  },
  flat: {
    at: [-39, 42, 438], shadow: [296, 118, 40],
    grid: [0.2639, 0.6574], pv: [0.45, 0.5092], home: [0.6681, 0.4289], battery: [0.5086, 0.5283],
    devices: { battery: [0.4667, 0.305, 0.0975, 0.1292] },
  },
};
const RATIO = 0.68; // height / width of the pictures
const HOUSE_COLORS = { pv: "#ffb300", battery: "#1fd17c", grid: "#4f8cff", home: "#ff9f43", device: "#ff5c9e" };
const CLEAR_SKY = { spring: ["#a9d8fa", "#f3faff"], summer: ["#8cc8f5", "#f2f9ff"], autumn: ["#b5d3ea", "#fff4e6"], winter: ["#bcd8ee", "#f8fbfe"] };
// Sky by weather: night, twilight, day.
const SKIES = {
  storm: [["#0c111c", "#252e3f"], ["#3f4a59", "#8c98a5"], ["#3f4a59", "#8c98a5"]],
  fog: [["#1d2533", "#4a5568"], ["#c9b8b4", "#f0e2d8"], ["#bcc6cf", "#edf0f2"]],
  other: [["#161d2e", "#39445c"], ["#8f8fa3", "#e9c9b4"], ["#a9b7c4", "#e6ebf0"]],
};
const TWILIGHT = { dawn: ["#7f9fd0", "#ffd2a1"], dusk: ["#5a5a96", "#ff9a5c"] };
const BOLT = "M206 22l-5 13 7 8-9 15 5 6-8 15 4 7-10 20M199 58l-12 8-3 9-9 6M204 43l11 7 3 10 8 5";
const STARS = [[30, 24], [88, 40], [140, 14], [222, 26], [262, 10], [340, 46], [14, 90], [346, 120], [70, 12], [196, 44]];

const isLow = (s) => s.phase === "dawn" || s.phase === "dusk";
const isDark = (s) => s.phase === "night" || s.weather === "storm";

const skyColors = function skyColors(s) {
  const index = { night: 0, dawn: 1, dusk: 1, day: 2 }[s.phase];
  if (s.weather !== "sun") return (SKIES[s.weather] || SKIES.other)[index];
  return [["#0a1430", "#26386a"], TWILIGHT[s.phase], CLEAR_SKY[s.season]][index];
};

// Sun, moon and stars of a clear sky.
const heavens = function heavens(s) {
  if (s.weather !== "sun") return "";
  if (s.phase === "night") {
    return STARS.map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="${i % 3 ? 0.8 : 1.2}" fill="#fff" opacity=".85"/>`).join("")
      + `<circle cx="330" cy="76" r="22" fill="#dfe8ff" opacity=".18" filter="url(#sbp-soft)"/>
        <path d="M330 66a11 11 0 1 0 8 18a9 9 0 1 1-8-18z" fill="#f6f2df"/>`;
  }
  if (!isLow(s)) return `<circle cx="330" cy="76" r="50" fill="url(#sbp-sun)"/>`;
  const [x, glow, color] = s.phase === "dawn" ? [22, 40, "#ffb25e"] : [338, 322, "#ff6a3c"];
  return `<ellipse cx="${glow}" cy="196" rx="190" ry="96" fill="${color}" opacity=".55" filter="url(#sbp-wide)"/>
    <circle cx="${x}" cy="176" r="52" fill="url(#sbp-sun)"/><circle cx="${x}" cy="176" r="12" fill="#fff3cf"/>`;
};

const clouds = function clouds(s) {
  if (s.weather === "fog" || (s.weather === "sun" && s.phase === "night")) return "";
  let fill = isLow(s) ? "#ffe3d3" : "#fff";
  if (s.phase === "night") fill = "#5a667e";
  if (s.weather === "storm") fill = s.phase === "night" ? "#2c3546" : "#5b6674";
  const cloud = ([x, y, size, opacity]) => `<g transform="translate(${x} ${y}) scale(${size})" fill="${fill}" opacity="${opacity}" filter="url(#sbp-soft)">
    <ellipse rx="46" ry="13"/><circle cx="-16" cy="-9" r="17"/><circle cx="10" cy="-14" r="21"/><circle cx="30" cy="-5" r="13"/></g>`;
  if (s.weather === "sun") return cloud([262, 26, 0.7, 0.8]);
  const heavy = s.weather === "storm" ? [[130, 14, 1.7, 0.95], [270, 10, 1.8, 0.95]] : [];
  return [...heavy, [70, 34, 1.3, 0.85], [200, 24, 1.5, 0.9], [320, 40, 1.2, 0.8]].map(cloud).join("");
};

const FOG = [[90, 130, 170, 34, 0.75, ""], [290, 196, 190, 36, 0.8, " back"], [150, 268, 210, 40, 0.85, ""]];
const fogBanks = function fogBanks(s) {
  let fill = isLow(s) ? "#f6e6db" : "#f4f6f8";
  if (s.phase === "night") fill = "#8792a6";
  return `<g fill="${fill}" filter="url(#sbp-wide)">${FOG.map(([x, y, rx, ry, o, c]) => `<ellipse class="fog${c}" cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" opacity="${o}"/>`).join("")}</g>`;
};

const rain = function rain(s) {
  const storm = s.weather === "storm";
  const [count, dx, dy, width] = storm ? [180, 0, 19, 1.1] : [100, -3.5, 13, 0.9];
  const color = isDark(s) ? "#c9d8f0" : "#5f7c9c";
  const drops = Array.from({ length: count }, (_, i) => {
    const x = ((i * 53) % (storm ? 520 : 380)) - (storm ? 60 : 0);
    const y = (i * 37) % 460;
    return `M${x} ${y}l${dx} ${dy}M${x} ${y - 460}l${dx} ${dy}`;
  }).join("");
  return `<g${storm ? ' transform="skewX(-26) translate(84 0)"' : ""}><path class="rain${storm ? " fast" : ""}" d="${drops}" stroke="${color}" stroke-width="${width}" stroke-linecap="round" opacity=".5"/></g>`;
};

const snow = function snow() {
  const random = (i, k) => {
    const value = Math.sin(i * k + 1) * 43758.5;
    return value - Math.floor(value);
  };
  return `<g class="snow" fill="#fff">${Array.from({ length: 110 }, (_, i) => {
    const x = (random(i, 12.99) * 360).toFixed(1);
    const y = Math.round(random(i, 78.23) * 460);
    const r = (0.9 + (i % 4) * 0.45).toFixed(1);
    return `<circle cx="${x}" cy="${y}" r="${r}"/><circle cx="${x}" cy="${y - 460}" r="${r}"/>`;
  }).join("")}</g>`;
};

const WEATHER = { rain, snow, fog: fogBanks, storm: (s) => `<rect class="flash" width="360" height="460" fill="#eaf1ff"/>${rain(s)}` };

const pictureFilter = function pictureFilter(s) {
  if (s.weather === "storm") return s.phase === "night" ? "brightness(1.25)" : "brightness(.72) contrast(1.08)";
  if (s.weather === "fog") return "saturate(.55) contrast(.82) brightness(1.08)";
  if (isLow(s) && s.weather !== "sun") return "sepia(.22) saturate(1.15)";
  return s.phase === "dusk" ? "saturate(1.12) hue-rotate(-8deg) brightness(.93)" : "none";
};

const pictures = function pictures(s, view) {
  let light = s.weather === "sun" ? "sun" : "overcast";
  if (s.weather === "sun" && isLow(s)) light = "dawn";
  if (s.phase === "night") light = "night";
  const name = `${s.building}-${s.weather === "snow" ? "winter" : s.season}-${light}`;
  const [x, y, width] = view.at;
  const layer = ([key, [dx, dy, w, h]]) => `<image href="${esc(picture(`${name}-${key}`))}" x="${(x + dx * width).toFixed(2)}" y="${(y + dy * width).toFixed(2)}"
    width="${(w * width).toFixed(2)}" height="${(h * width).toFixed(2)}" preserveAspectRatio="none"/>`;
  return `<g style="filter:${pictureFilter(s)}"><image href="${esc(picture(name))}" x="${x}" y="${y}" width="${width}" height="${(width * RATIO).toFixed(2)}"/>
    ${Object.entries(view.devices).filter(([key]) => s.present.includes(key)).map(layer).join("")}</g>`;
};

// Height of the picture part and of the whole drawing with its tiles.
const heights = function heights(v) {
  const top = v.battery.show ? 366 : 338;
  const rows = Math.ceil(v.devices.length / 2);
  return [top, top + rows * 52 + (rows ? 3 : -4)];
};

// Everything that only changes with time, weather and the devices (not with the values).
const houseScene = function houseScene(v, fixed) {
  const s = v.scene;
  const view = VIEWS[s.building];
  const height = fixed || heights(v)[1];
  const [from, to] = skyColors(s);
  const [shadowY, rx, ry] = view.shadow;
  const night = s.phase === "night";
  const blur = (id, margin, size) => `<filter id="${id}" x="-${margin}%" y="-${margin}%" width="${100 + 2 * margin}%" height="${100 + 2 * margin}%"><feGaussianBlur stdDeviation="${size}"/></filter>`;
  return `<svg viewBox="0 0 360 ${height}" aria-hidden="true"><defs>
      <linearGradient id="sbp-sky" x2="0" y2="1"><stop offset="0" stop-color="${from}"/><stop offset="1" stop-color="${to}"/></linearGradient>
      <radialGradient id="sbp-sun"><stop offset="0" stop-color="#fff8dc"/><stop offset=".25" stop-color="#ffe9a3" stop-opacity=".9"/><stop offset="1" stop-color="#ffe9a3" stop-opacity="0"/></radialGradient>
      <clipPath id="sbp-frame"><rect width="360" height="${height}" rx="14"/></clipPath>${blur("sbp-blur", 30, 2.6)}${blur("sbp-soft", 50, 6)}${blur("sbp-wide", 60, 26)}</defs>
    <g clip-path="url(#sbp-frame)"><rect width="360" height="${height}" fill="url(#sbp-sky)"/>${heavens(s)}${clouds(s)}
    ${s.weather === "storm" ? `<g class="bolt" transform="translate(122 30)" fill="none" stroke-linejoin="round" stroke-linecap="round"><path d="${BOLT}" stroke="#a9c4ff" stroke-width="6" opacity=".6" filter="url(#sbp-blur)"/><path d="${BOLT}" stroke="#fff" stroke-width="1.5"/></g>` : ""}
    <ellipse cx="180" cy="${shadowY}" rx="${rx}" ry="${ry}" fill="${night ? "#000" : "#3b4a5c"}" opacity="${night ? 0.5 : 0.28}" filter="url(#sbp-soft)"/>
    ${pictures(s, view)}${WEATHER[s.weather] ? WEATHER[s.weather](s) : ""}</g></svg>`;
};

// Colors of the letters and their outline in front of this sky.
const inkOf = (s) => (isDark(s) || (s.weather === "sun" && s.phase === "dusk") ? ["#ffffff", "#0b1220"] : ["#1e293b", "#ffffff"]);

// A value with a thin line to its place in the picture.
const mark = function mark(v, view, spot) {
  const [px, py] = view[spot.key];
  const [vx, vy, width] = view.at;
  const x = (vx + px * width).toFixed(1);
  const y = (vy + py * width * RATIO).toFixed(1);
  const [ink, halo] = inkOf(v.scene);
  const left = spot.below && x > 210; // no room to the right of the line
  const tx = Number(x) + (left ? -7 : 7);
  const anchor = left ? ' text-anchor="end"' : "";
  const [end, y1, y2] = spot.below ? [356, 342, 355] : [14, 26, 39];
  return `<path d="M${x} ${y}V${end}" stroke="${halo}" stroke-width="2.4" stroke-opacity=".35"/><path d="M${x} ${y}V${end}" stroke="${ink}" stroke-width=".9" stroke-opacity=".75"/>
    ${spot.on ? `<circle class="pulse" cx="${x}" cy="${y}" r="3" fill="${spot.color}"/>` : ""}<circle cx="${x}" cy="${y}" r="3" fill="${spot.on ? spot.color : "#94a3b8"}" stroke="#fff"/>
    <g class="mark" style="color:${ink};stroke:${halo}"><text x="${tx}" y="${y1}"${anchor} font-size="16" font-weight="700">${esc(spot.value)}</text>
    <text x="${tx}" y="${y2}"${anchor} font-size="9.6">${esc(spot.label)}</text></g>`;
};

const houseTiles = function houseTiles(v, top) {
  const dark = isDark(v.scene);
  return v.devices.map((d, i) => {
    const alone = i === v.devices.length - 1 && i % 2 === 0;
    const [x, y] = [10 + (i % 2) * 173, top + Math.floor(i / 2) * 52];
    return `<rect x="${x}" y="${y}" width="${alone ? 340 : 167}" height="45" rx="12" fill="${dark ? "#323a4f" : "#fff"}" fill-opacity="${dark ? 0.88 : 0.9}"/>
      <g transform="translate(${x + 24} ${y + 22.5}) scale(1.15)" style="color:${HOUSE_COLORS.device}">${v.icon(d.kind, 0, 0)}</g>
      <g style="color:${dark ? "#f1f5f9" : "#1f2937"}"><text x="${x + 46}" y="${y + 19}" font-size="11" font-weight="600">${esc(short(d.name, alone ? 42 : 18))}</text>
      <text x="${x + 46}" y="${y + 34}" font-size="11" opacity=".8">${esc(d.text)}</text></g>`;
  }).join("");
};

const houseValues = function houseValues(v) {
  const view = VIEWS[v.scene.building];
  const [top, height] = heights(v);
  const spots = [{ key: "grid", value: v.grid.text, label: v.grid.long, color: HOUSE_COLORS.grid, on: v.grid.on }];
  if (v.pv.show) spots.push({ key: "pv", value: v.pv.text, label: v.pv.long, color: HOUSE_COLORS.pv, on: v.pv.on });
  spots.push({ key: "home", value: v.house.text, label: v.house.name, color: HOUSE_COLORS.home, on: true });
  if (v.battery.show) {
    spots.push({ key: "battery", value: v.battery.soc || v.battery.text, label: `${v.battery.name} ${v.battery.short}`, color: HOUSE_COLORS.battery, on: v.battery.on, below: true });
  }
  return `<svg class="design" viewBox="0 0 360 ${height}" role="img" aria-label="${esc(v.label)}">${spots.map((spot) => mark(v, view, spot)).join("")}${houseTiles(v, top)}</svg>`;
};

// Every design returns its layers, the lowest first; a layer is only redrawn when it changed.
export const DESIGNS = {
  simple: (v) => [simple(v)],
  house: (v) => [houseScene(v), houseValues(v)],
};
