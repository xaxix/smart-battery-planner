/*
 * Smart Battery Planner "cheap times" card: the price right now, whether waiting
 * pays off and the cheapest windows for an appliance with a chosen run time.
 * Data: attribute "forecast" of the integration's "Action" sensor. PV surplus the
 * battery cannot take (it would go to the grid) counts at the feed-in price.
 */
{ // block scope: nothing leaks into the page (the other card uses its own names)
const CARD_TYPE = "smart-battery-planner-price-card";
const HOUR_MS = 3600000;
const WAIT_MIN = 0.02; // waiting must save at least this much per kWh (2 ct)
const WAIT_COST = 0.001; // per hour of waiting, for the ranking only (0.1 ct/h)
const DEFAULTS = {
  durations: "1, 2, 3", power: 1, count: 3, monochrome: false,
  font_size: 100, price_size: 100, hide_durations: false, hide_timeline: false, hide_legend: false,
};
// Grid charging marker: an emoji in color, a plain text glyph in black and white
// (color emoji turn into washed-out gray on e-ink displays).
const CHARGE_MARK = { color: "🔋", mono: "↯" };

const TEXT = {
  de: {
    name: "Günstige Zeiten",
    description: "Strompreis jetzt und die günstigsten Zeitfenster, z. B. zum Waschen.",
    priceNow: "Strompreis jetzt",
    levels: { low: "günstig", mid: "mittel", high: "teuer" },
    good: "Jetzt ist ein guter Zeitpunkt",
    goodDetail: "Günstiger wird es bis {until} nicht nennenswert.",
    wait: "Besser warten",
    waitDetail: "Ab {start} rund {price} – spart etwa {money} bei {hours} h.",
    windows: "Günstigste Zeiten für {hours} h",
    today: "heute",
    tomorrow: "morgen",
    sun: "mit Sonnenstrom",
    charging: "Batterie lädt dann auch aus dem Netz",
    saves: "spart {money}",
    legend: "☀ Sonnenstrom, den die Batterie nicht mehr aufnimmt · {charge} Batterie lädt aus dem Netz",
    waitFor: "{name} ab {start}: rund {price}, spart etwa {money}.",
    windowsFor: "Günstigste Zeiten: {name}, {duration}\u00a0h, {energy}\u00a0kWh",
    noWindowFor: "Die bekannten Preise reichen nicht für {name} ({duration} h).",
    noPlan: "Noch kein Plan vorhanden (keine Preise?).",
    noWindow: "Die bekannten Preise reichen nicht für {hours} h.",
    noEntity: "Entität nicht gefunden",
    wrongEntity: "liefert keine Plandaten. Bitte in den Karteneinstellungen den Sensor „Aktion“ der Integration wählen.",
    entity: "Aktions-Sensor",
    title: "Titel",
    appliances: "Geräte zur Auswahl (mit gelernter Laufzeit und gelerntem Verbrauch)",
    durations: "Laufzeiten zur Auswahl (Stunden, z. B. 1, 2, 3)",
    default_hours: "Vorausgewählte Laufzeit (Stunden, leer = zuletzt gewählte)",
    power: "Leistung des Geräts (kW)",
    count: "Anzahl Zeitfenster",
    monochrome: "Schwarz-Weiß (für E-Ink-Displays)",
    font_size: "Schriftgröße (%)",
    price_size: "Größe des aktuellen Preises (%)",
    hide_durations: "Laufzeit-Auswahl ausblenden (z. B. ohne Touch)",
    hide_timeline: "Zeitstrahl ausblenden",
    hide_legend: "Erklärung der Symbole ausblenden",
  },
  en: {
    name: "Cheapest times",
    description: "Electricity price now and the cheapest time windows, e.g. for the laundry.",
    priceNow: "Price now",
    levels: { low: "cheap", mid: "medium", high: "expensive" },
    good: "Now is a good time",
    goodDetail: "It will not get noticeably cheaper until {until}.",
    wait: "Better wait",
    waitDetail: "From {start} about {price} – saves around {money} for {hours} h.",
    windows: "Cheapest times for {hours} h",
    today: "today",
    tomorrow: "tomorrow",
    sun: "with solar power",
    charging: "the battery also charges from the grid then",
    saves: "saves {money}",
    legend: "☀ solar power the battery cannot take · {charge} battery charges from the grid",
    waitFor: "{name} from {start}: about {price}, saves around {money}.",
    windowsFor: "Cheapest times: {name}, {duration}\u00a0h, {energy}\u00a0kWh",
    noWindowFor: "The known prices do not cover {name} ({duration} h).",
    noPlan: "No plan yet (no prices?).",
    noWindow: "The known prices do not cover {hours} h.",
    noEntity: "Entity not found",
    wrongEntity: "provides no plan data. Please select the integration's \"Action\" sensor in the card settings.",
    entity: "Action sensor",
    title: "Title",
    appliances: "Appliances to choose from (with learned run time and consumption)",
    durations: "Run times to choose from (hours, e.g. 1, 2, 3)",
    default_hours: "Preselected run time (hours, empty = last chosen)",
    power: "Appliance power (kW)",
    count: "Number of time windows",
    monochrome: "Black and white (for e-ink displays)",
    font_size: "Font size (%)",
    price_size: "Size of the current price (%)",
    hide_durations: "Hide run time buttons (e.g. without touch)",
    hide_timeline: "Hide timeline",
    hide_legend: "Hide symbol explanation",
  },
};

const lang = function lang(hass) {
  const l = (hass && ((hass.locale && hass.locale.language) || hass.language)) || "en";
  return l.toLowerCase().startsWith("de") ? "de" : "en";
};

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const fill = (text, values) => String(text).replace(/\{(\w+)\}/g, (m, key) => (key in values ? values[key] : m));

const findPlannerEntity = function findPlannerEntity(hass) {
  return Object.keys(hass.states).find(
    (id) => id.startsWith("sensor.") && hass.states[id].attributes.forecast !== undefined,
  );
};

// The plan lives on the "Action" sensor; another sensor of the same device works too.
const resolvePlanState = function resolvePlanState(hass, entityId) {
  const state = hass.states[entityId];
  if (!state || state.attributes.forecast !== undefined) return state;
  const device = hass.entities && hass.entities[entityId] && hass.entities[entityId].device_id;
  if (!device) return state;
  const sibling = Object.keys(hass.entities).find(
    (id) => hass.entities[id].device_id === device && hass.states[id] && hass.states[id].attributes.forecast !== undefined,
  );
  return sibling ? hass.states[sibling] : state;
};

// Optional preselected run time ("2" or 2; empty -> none).
const presetHours = function presetHours(value) {
  const hours = Number(String(value ?? "").replace(",", "."));
  return hours >= 0.25 && hours <= 12 ? hours : null;
};

// "1, 2, 3" or [1, 2, 3] -> run times in hours (0.25 .. 12).
const parseDurations = function parseDurations(value) {
  const list = Array.isArray(value) ? value : String(value ?? DEFAULTS.durations).split(/[,;\s]+/);
  const hours = list.map((v) => Number(String(v).replace(",", "."))).filter((h) => h >= 0.25 && h <= 12);
  return hours.length ? [...new Set(hours)] : [1, 2, 3];
};

// Configured appliances (id or name) that the integration knows, in the configured order.
const chosenAppliances = function chosenAppliances(wanted, known) {
  const list = Array.isArray(wanted) ? wanted : [wanted].filter(Boolean);
  const found = list.map((w) => (known || []).find((a) => a.id === w || a.name === w)).filter(Boolean);
  return [...new Set(found)].filter((a) => Number(a.minutes) > 0);
};

// Plan slots -> segments with the effective price for an appliance of powerKw.
const segments = function segments(fc, powerKw) {
  const feedIn = Number(fc.fi) || 0;
  return fc.t.map((t, i) => {
    const sun = Math.min(1, Math.max(0, Number((fc.ex || [])[i]) || 0) / powerKw);
    return {
      s: t * 1000,
      e: (i + 1 < fc.t.length ? fc.t[i + 1] : fc.end) * 1000,
      price: fc.p[i],
      eff: sun * feedIn + (1 - sun) * fc.p[i],
      sun,
      charge: (fc.a || "")[i] === "c",
    };
  });
};

// Time-weighted average over [start, end]; null if the plan does not cover it.
const average = function average(segs, start, end) {
  let sum = 0;
  let sun = 0;
  let covered = 0;
  let charge = false;
  for (const g of segs) {
    const part = Math.min(end, g.e) - Math.max(start, g.s);
    if (part <= 0) continue;
    sum += g.eff * part;
    sun += g.sun * part;
    covered += part;
    charge = charge || g.charge;
  }
  if (covered < end - start - 1000) return null;
  return { start, end, avg: sum / covered, sun: sun / covered, charge };
};

// Cheapest non-overlapping windows of the given length, starting now or at a slot start.
// A small charge per hour of waiting ranks today's window before an equal one tomorrow.
const cheapest = function cheapest(segs, now, hours, count) {
  const length = hours * HOUR_MS;
  const starts = [now, ...segs.map((g) => g.s).filter((s) => s > now)];
  const rank = (w) => w.avg + ((w.start - now) / HOUR_MS) * WAIT_COST;
  const options = starts
    .map((s) => average(segs, s, s + length))
    .filter(Boolean)
    .sort((a, b) => rank(a) - rank(b));
  const chosen = [];
  for (const w of options) {
    if (chosen.length >= count) break;
    if (chosen.every((c) => w.end <= c.start || w.start >= c.end)) chosen.push(w);
  }
  return chosen;
};

// Cheap / medium / expensive compared with the next 24 hours.
const level = function level(segs, now, value) {
  const prices = segs.filter((g) => g.e > now && g.s < now + 24 * HOUR_MS).map((g) => g.eff).sort((a, b) => a - b);
  if (prices.length < 3) return "mid";
  const third = (q) => prices[Math.min(prices.length - 1, Math.floor(prices.length * q))];
  if (value <= third(1 / 3)) return "low";
  return value >= third(2 / 3) ? "high" : "mid";
};

// Fill of an effective price on the band: green (cheapest) .. red (dearest); in
// black and white: white (cheap third), hatched (middle) and black (dear third).
const HATCH = "repeating-linear-gradient(45deg, #000 0 2px, #fff 2px 6px)";
const bandFill = function bandFill(value, min, max, mono) {
  const t = max > min ? (value - min) / (max - min) : 0.5;
  if (!mono) return `hsl(${Math.round(120 * (1 - t))}, 62%, 48%)`;
  if (t < 1 / 3) return "#fff";
  return t < 2 / 3 ? HATCH : "#000";
};

const STYLE = `
  ha-card { display: block; padding: 16px; }
  .title { font-size: 1.2em; font-weight: 500; margin-bottom: 8px; }
  .now { display: flex; align-items: baseline; flex-wrap: wrap; gap: 4px 10px; }
  .now .label { color: var(--secondary-text-color); width: 100%; font-size: .9em; }
  .now .value { font-size: calc(2em * var(--p, 1)); font-weight: 500; line-height: 1.1; }
  .badge { font-size: .85em; padding: 2px 10px; border-radius: 12px; color: #fff; }
  .badge.low { background: var(--success-color, #43a047); }
  .badge.mid { background: var(--warning-color, #ffa000); }
  .badge.high { background: var(--error-color, #e53935); }
  .verdict { margin: 12px 0; padding: 10px 12px; border-radius: 10px; border-left: 4px solid; }
  .verdict.good { border-color: var(--success-color, #43a047); background: rgba(67, 160, 71, .12); }
  .verdict.wait { border-color: var(--warning-color, #ffa000); background: rgba(255, 160, 0, .14); }
  .verdict strong { display: block; }
  .verdict span { font-size: .92em; }
  .band { position: relative; height: calc(22px * var(--s, 1)); border-radius: 6px; overflow: hidden; display: flex; }
  .band i { display: block; height: 100%; }
  .band .win { position: absolute; top: 0; bottom: 0; border: 2px solid var(--primary-text-color); border-radius: 5px; box-sizing: border-box; }
  .band .win b { position: absolute; top: 1px; left: 3px; font-size: calc(11px * var(--s, 1)); line-height: calc(16px * var(--s, 1)); color: #fff; text-shadow: 0 0 2px #000; }
  .ticks { position: relative; height: calc(16px * var(--s, 1)); font-size: .75em; color: var(--secondary-text-color); }
  .ticks span { position: absolute; transform: translateX(-50%); white-space: nowrap; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 12px 0 4px; }
  .chip { font: inherit; font-size: .9em; padding: 5px 12px; border-radius: 16px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); cursor: pointer; }
  .chip.on { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
  .head { font-size: .9em; color: var(--secondary-text-color); margin: 10px 0 2px; }
  ol { list-style: none; margin: 0; padding: 0; }
  li { display: flex; align-items: center; gap: 10px; padding: 7px 0; border-bottom: 1px solid var(--divider-color); }
  li:last-child { border-bottom: none; }
  .rank { width: calc(22px * var(--s, 1)); height: calc(22px * var(--s, 1)); border-radius: 50%; background: var(--primary-color); color: var(--text-primary-color, #fff); font-size: .8em; display: flex; align-items: center; justify-content: center; flex: none; }
  .when { flex: 1; }
  .when small { display: block; color: var(--secondary-text-color); }
  .price { text-align: right; font-weight: 500; white-space: nowrap; }
  .price small { display: block; font-weight: 400; color: var(--secondary-text-color); }
  .legend, .empty { font-size: .8em; color: var(--secondary-text-color); margin-top: 8px; }
  /* Black and white for e-ink: no color, no gray, patterns instead of hues. */
  ha-card.mono { --primary-text-color: #000; --secondary-text-color: #000; --divider-color: #000; --primary-color: #000;
    --text-primary-color: #fff; --card-background-color: #fff; --ha-card-background: #fff; --ha-card-box-shadow: none;
    background: #fff; color: #000; box-shadow: none; border: 1px solid #000; }
  .mono .badge { color: #000; background: #fff; border: 2px solid #000; }
  .mono .badge.mid { border-style: dashed; }
  .mono .badge.high { color: #fff; background: #000; }
  .mono .verdict { background: #fff; border: 2px solid #000; border-left-width: 6px; }
  .mono .verdict.good { border-left-width: 2px; }
  .mono .band { border: 2px solid #000; height: calc(24px * var(--s, 1)); }
  .mono .band .win { border-width: 3px; box-shadow: inset 0 0 0 2px #fff; }
  .mono .band .win b { color: #000; background: #fff; text-shadow: none; padding: 0 2px; border-radius: 2px; }
  .mono .ticks { height: calc(18px * var(--s, 1)); }
`;

class SmartBatteryPlannerPriceCard extends HTMLElement {
  static getStubConfig(hass) {
    return { entity: findPlannerEntity(hass) || "" };
  }

  static getConfigElement() {
    return document.createElement(`${CARD_TYPE}-editor`);
  }

  setConfig(config) {
    if (!config || !config.entity) throw new Error("entity is required");
    this._config = { ...DEFAULTS, ...config };
    this._durations = parseDurations(this._config.durations);
    const preset = presetHours(this._config.default_hours);
    if (preset && !this._durations.includes(preset)) this._durations = [...this._durations, preset].sort((a, b) => a - b);
    // A configured preset wins on every load (wall tablets, e-ink); otherwise the last choice.
    if (preset && preset !== this._preset) this._hours = preset;
    else if (!this._durations.includes(this._hours)) this._hours = preset || this._storedHours();
    this._preset = preset;
    this._picked = undefined; // appliance: undefined = not chosen yet, "" = a run time instead
    this._key = null;
    this._appliances = [];
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 5;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  _storedHours() {
    let stored = null;
    try {
      stored = Number(window.localStorage.getItem(`${CARD_TYPE}:hours`));
    } catch (err) {
      // no storage (private mode): use the default
    }
    if (this._durations.includes(stored)) return stored;
    return this._durations.includes(2) ? 2 : this._durations[0];
  }

  _choose(hours) {
    this._hours = hours;
    this._picked = "";
    this._remember("hours", hours);
    if (this._appliances.length) this._remember("appliance", "");
    this._key = null;
    this._render();
  }

  _pick(id) {
    this._picked = id;
    this._remember("appliance", id);
    this._key = null;
    this._render();
  }

  _remember(key, value) {
    try {
      window.localStorage.setItem(`${CARD_TYPE}:${key}`, String(value));
    } catch (err) {
      // remembering the choice is a convenience only
    }
  }

  // Appliance the times are for: the choice, else a configured run time, else the
  // last choice, else the first one. Without buttons nothing can be chosen.
  _appliance() {
    const list = this._appliances;
    if (!list.length) return null;
    let id = this._picked;
    if (id === undefined && this._preset) id = "";
    if (id === undefined && this._config.hide_durations !== true) {
      try {
        id = window.localStorage.getItem(`${CARD_TYPE}:appliance`) ?? undefined;
      } catch (err) {
        // no storage (private mode): use the default
      }
    }
    if (id === "") return null;
    return list.find((a) => a.id === id) || list[0];
  }

  _render() {
    if (!this._hass || !this._config || !this.shadowRoot) return;
    const state = resolvePlanState(this._hass, this._config.entity);
    // Re-render when the plan changes, every minute and on a new choice only.
    const key = `${state ? state.last_updated : ""}|${Math.floor(Date.now() / 60000)}|${this._hours}|${lang(this._hass)}`;
    if (key === this._key) return;
    this._key = key;
    const t = TEXT[lang(this._hass)];
    const title = this._config.title ? `<div class="title">${esc(this._config.title)}</div>` : "";
    const mono = this._mono() ? ' class="mono"' : "";
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card${mono}${this._sizeStyle()}>${title}${this._body(state, t)}</ha-card>`;
    this.shadowRoot.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
      if (b.dataset.appliance) this._pick(b.dataset.appliance);
      else this._choose(Number(b.dataset.hours));
    }));
  }

  _body(state, t) {
    if (!state) return `<div class="empty">${esc(t.noEntity)}: ${esc(this._config.entity)}</div>`;
    const fc = state.attributes.forecast;
    if (fc === undefined) return `<div class="empty">${esc(state.attributes.friendly_name || this._config.entity)} ${esc(t.wrongEntity)}</div>`;
    if (!fc || !fc.t || !fc.t.length) return `<div class="empty">${esc(t.noPlan)}</div>`;
    const now = Math.max(Date.now(), fc.t[0] * 1000);
    this._appliances = chosenAppliances(this._config.appliances, fc.appliances);
    const appliance = this._appliance();
    const hours = appliance ? Number(appliance.minutes) / 60 : this._hours;
    const energy = appliance ? Number(appliance.kwh) || 0 : this._power() * hours;
    const segs = segments(fc, Math.max(0.1, energy / hours));
    const ctx = { t, fc, now, segs, hours, energy, appliance, cur: fc.cur || "EUR" };
    ctx.windows = cheapest(segs, now, hours, Math.min(5, Math.max(1, Number(this._config.count) || DEFAULTS.count)));
    ctx.current = average(segs, now, now + hours * HOUR_MS);
    const c = this._config;
    const legend = c.hide_legend === true ? "" : `<div class="legend">${esc(fill(t.legend, { charge: this._chargeMark() }))}</div>`;
    return this._nowBlock(ctx) + this._verdict(ctx) + (c.hide_timeline === true ? "" : this._band(ctx))
      + (c.hide_durations === true ? "" : this._chips(ctx)) + this._list(ctx) + legend;
  }

  _nowBlock(ctx) {
    const seg = ctx.segs.find((g) => g.s <= ctx.now && g.e > ctx.now) || ctx.segs[0];
    const lvl = level(ctx.segs, ctx.now, seg.eff);
    const sun = seg.sun >= 0.3 ? " ☀" : "";
    return `<div class="now"><span class="label">${esc(ctx.t.priceNow)}</span>
      <span class="value">${this._ct(seg.eff)}${sun}</span><span class="badge ${lvl}">${esc(ctx.t.levels[lvl])}</span></div>`;
  }

  _verdict(ctx) {
    const best = ctx.windows[0];
    if (!best || !ctx.current) return "";
    const t = ctx.t;
    const gain = ctx.current.avg - best.avg;
    if (best.start <= ctx.now || gain < WAIT_MIN) {
      const until = this._when(ctx.segs[ctx.segs.length - 1].e, ctx.now);
      return `<div class="verdict good"><strong>${esc(t.good)}</strong><span>${esc(fill(t.goodDetail, { until }))}</span></div>`;
    }
    const money = this._money(gain * ctx.energy, ctx.cur);
    const detail = fill(ctx.appliance ? t.waitFor : t.waitDetail, { ...this._names(ctx), start: this._when(best.start, ctx.now), price: this._ct(best.avg) + (best.sun >= 0.3 ? " ☀" : ""), money });
    return `<div class="verdict wait"><strong>${esc(t.wait)}</strong><span>${esc(detail)}</span></div>`;
  }

  // Price band from now to the end of the known prices, best windows outlined.
  _band(ctx) {
    const start = ctx.now;
    const end = ctx.segs[ctx.segs.length - 1].e;
    const span = Math.max(1, end - start);
    const visible = ctx.segs.filter((g) => g.e > start);
    const effs = visible.map((g) => g.eff);
    const [min, max] = [Math.min(...effs), Math.max(...effs)];
    const pct = (ms) => ((Math.min(end, Math.max(start, ms)) - start) / span) * 100;
    const cells = visible.map((g) => `<i style="width:${pct(g.e) - pct(g.s)}%;background:${bandFill(g.eff, min, max, this._mono())}"></i>`).join("");
    const wins = ctx.windows.map((w, i) => `<div class="win" style="left:${pct(w.start)}%;width:${pct(w.end) - pct(w.start)}%"><b>${i + 1}</b></div>`).join("");
    return `<div class="band">${cells}${wins}</div><div class="ticks">${this._ticks(start, end, pct)}</div>`;
  }

  _ticks(start, end, pct) {
    const step = end - start > 30 * HOUR_MS ? 6 * HOUR_MS : 3 * HOUR_MS;
    const ticks = [];
    for (let ms = Math.ceil(start / step) * step; ms < end; ms += step) {
      const p = pct(ms);
      if (p > 6 && p < 94) ticks.push(`<span style="left:${p}%">${esc(this._time(ms))}</span>`);
    }
    return ticks.join("");
  }

  // What the times are for, for the texts: the appliance or the run time.
  _names(ctx) {
    const minutes = Math.round(ctx.hours * 60);
    return {
      hours: this._num(ctx.hours),
      name: ctx.appliance ? ctx.appliance.name : "",
      duration: `${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, "0")}`,
      energy: this._num(ctx.energy),
    };
  }

  _chips(ctx) {
    const devices = this._appliances.map((a) => `<button class="chip ${a === ctx.appliance ? "on" : ""}" data-appliance="${esc(a.id)}">${esc(a.name)}</button>`).join("");
    return `<div class="chips">${devices}${this._durations.map((h) => `<button class="chip ${!ctx.appliance && h === ctx.hours ? "on" : ""}" data-hours="${h}">${esc(this._num(h))} h</button>`).join("")}</div>`;
  }

  _list(ctx) {
    const t = ctx.t;
    if (!ctx.windows.length) return `<div class="empty">${esc(fill(ctx.appliance ? t.noWindowFor : t.noWindow, this._names(ctx)))}</div>`;
    const rows = ctx.windows.map((w, i) => {
      const notes = [w.sun >= 0.3 ? `☀ ${t.sun}` : "", w.charge ? `${this._chargeMark()} ${t.charging}` : ""].filter(Boolean).join(" · ");
      const gain = ctx.current ? (ctx.current.avg - w.avg) * ctx.energy : 0;
      const saves = gain >= 0.01 ? `<small>${esc(fill(t.saves, { money: this._money(gain, ctx.cur) }))}</small>` : "";
      return `<li><span class="rank">${i + 1}</span><span class="when">${esc(this._range(w, ctx.now))}${notes ? `<small>${esc(notes)}</small>` : ""}</span>
        <span class="price">${this._ct(w.avg)}${saves}</span></li>`;
    }).join("");
    return `<div class="head">${esc(fill(ctx.appliance ? t.windowsFor : t.windows, this._names(ctx)))}</div><ol>${rows}</ol>`;
  }

  // Font size and price size in percent; nothing is added at 100 % (unchanged look).
  _sizeStyle() {
    const pct = (key) => Math.min(400, Math.max(50, Number(this._config[key]) || 100)) / 100;
    const s = pct("font_size");
    const p = pct("price_size");
    const parts = [];
    if (s !== 1) parts.push(`font-size:${s * 100}%`, `--s:${s}`);
    if (p !== 1) parts.push(`--p:${p}`);
    return parts.length ? ` style="${parts.join(";")}"` : "";
  }

  _mono() {
    return this._config.monochrome === true;
  }

  _chargeMark() {
    return this._mono() ? CHARGE_MARK.mono : CHARGE_MARK.color;
  }

  _power() {
    return Math.max(0.1, Number(this._config.power) || DEFAULTS.power);
  }

  _locale() {
    return (this._hass.locale && this._hass.locale.language) || this._hass.language || undefined;
  }

  _timeZone() {
    return (this._hass.config && this._hass.config.time_zone) || undefined;
  }

  _time(ms) {
    return new Date(ms).toLocaleTimeString(this._locale(), { hour: "2-digit", minute: "2-digit", timeZone: this._timeZone() });
  }

  _day(ms) {
    return new Date(ms).toLocaleDateString("en-CA", { timeZone: this._timeZone() });
  }

  // Whole days between the local dates of now and ms.
  _days(ms, now) {
    return Math.round((Date.parse(this._day(ms)) - Date.parse(this._day(now))) / 86400000);
  }

  // "13:15" today, "morgen 03:00" on the next day, weekday and time after that.
  _when(ms, now) {
    const days = this._days(ms, now);
    if (days <= 0) return this._time(ms);
    if (days === 1) return `${TEXT[lang(this._hass)].tomorrow} ${this._time(ms)}`;
    return new Date(ms).toLocaleString(this._locale(), { weekday: "short", hour: "2-digit", minute: "2-digit", timeZone: this._timeZone() });
  }

  _range(w, now) {
    const today = this._days(w.start, now) <= 0 ? `${TEXT[lang(this._hass)].today} ` : "";
    return `${today}${this._when(w.start, now)}–${this._time(w.end)}`;
  }

  _num(v) {
    return Number(v).toLocaleString(this._locale(), { maximumFractionDigits: 2 });
  }

  _ct(price) {
    return `${Number(price * 100).toLocaleString(this._locale(), { minimumFractionDigits: 1, maximumFractionDigits: 1 })} ct`;
  }

  _money(value, currency) {
    try {
      return value.toLocaleString(this._locale(), { style: "currency", currency });
    } catch (err) {
      return `${value.toFixed(2)} ${currency}`;
    }
  }
}

// Keep the YAML short: options that equal the default are not stored.
const compactConfig = function compactConfig(value) {
  const config = { ...value };
  for (const [key, def] of Object.entries(DEFAULTS)) {
    if (config[key] === def || config[key] === "" || config[key] === undefined) delete config[key];
  }
  if (Array.isArray(config.appliances) && !config.appliances.length) delete config.appliances;
  return config;
};

class SmartBatteryPlannerPriceCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = config;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _render() {
    if (!this._hass || !this._config) return;
    const t = TEXT[lang(this._hass)];
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => t[s.name] || s.name;
      this._form.addEventListener("value-changed", (ev) => {
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: compactConfig(ev.detail.value) }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    const state = resolvePlanState(this._hass, this._config.entity);
    const known = ((state && state.attributes.forecast) || {}).appliances || [];
    this._form.data = { ...DEFAULTS, ...this._config };
    if (known.length) this._form.data.appliances = chosenAppliances(this._config.appliances, known).map((a) => a.id);
    const options = known.map((a) => ({ value: a.id, label: a.name }));
    this._form.schema = [
      { name: "entity", required: true, selector: { entity: { filter: { domain: "sensor", integration: "smart_battery_planner", device_class: "enum" } } } },
      { name: "title", selector: { text: {} } },
      ...(options.length ? [{ name: "appliances", selector: { select: { multiple: true, mode: "list", options } } }] : []),
      { name: "durations", selector: { text: {} } },
      { name: "default_hours", selector: { number: { min: 0.25, max: 12, step: 0.25, mode: "box", unit_of_measurement: "h" } } },
      { name: "power", selector: { number: { min: 0.1, max: 11, step: 0.1, mode: "box", unit_of_measurement: "kW" } } },
      { name: "count", selector: { number: { min: 1, max: 5, step: 1, mode: "box" } } },
      { name: "monochrome", selector: { boolean: {} } },
      { name: "font_size", selector: { number: { min: 50, max: 400, step: 10, mode: "box", unit_of_measurement: "%" } } },
      { name: "price_size", selector: { number: { min: 50, max: 400, step: 10, mode: "box", unit_of_measurement: "%" } } },
      { name: "hide_durations", selector: { boolean: {} } },
      { name: "hide_timeline", selector: { boolean: {} } },
      { name: "hide_legend", selector: { boolean: {} } },
    ];
  }
}

// Card picker names follow the browser's Home Assistant language (no hass yet at load).
const pickerLang = function pickerLang() {
  let l = "";
  try {
    l = document.querySelector("home-assistant")?.hass?.language || JSON.parse(window.localStorage.getItem("selectedLanguage") || "null") || "";
  } catch (err) {
    l = "";
  }
  return String(l || navigator.language || "en").toLowerCase().startsWith("de") ? "de" : "en";
};

if (!customElements.get(CARD_TYPE)) {
  customElements.define(CARD_TYPE, SmartBatteryPlannerPriceCard);
  customElements.define(`${CARD_TYPE}-editor`, SmartBatteryPlannerPriceCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: CARD_TYPE,
    name: `${TEXT[pickerLang()].name} (Smart Battery Planner)`,
    description: TEXT[pickerLang()].description,
    preview: true,
    documentationURL: "https://github.com/xaxix/smart-battery-planner",
  });
}
}
