/*
 * Smart Battery Planner card - prices, plan, PV and state of charge in one chart.
 * Shipped with the integration (no extra installation, no external libraries).
 * Data: attribute "forecast" of the integration's "Action" sensor plus the
 * recorder history of the state-of-charge and PV sensors (actual values).
 */
const CARD_TYPE = "smart-battery-planner-card";

const TEXT = {
  de: {
    name: "Smart Battery Planner",
    description: "Strompreise, geplante Aktionen, PV und Ladestand in einem Diagramm.",
    price: "Preis",
    soc: "Ladestand",
    socPlan: "Ladestand (Plan)",
    pvForecast: "PV-Prognose",
    pvActual: "PV (Ist)",
    load: "Verbrauch",
    now: "Jetzt",
    noPlan: "Noch kein Plan vorhanden (keine Preise oder kein Ladestand?).",
    noEntity: "Entität nicht gefunden",
    wrongEntity: "liefert keine Plandaten. Bitte in den Karteneinstellungen den Sensor „Aktion“ der Integration wählen.",
    current: "Aktuell",
    nextCharge: "Nächstes Netzladen",
    chargingUntil: "Lädt aus dem Netz bis",
    avgChargePrice: "Ø Ladepreis",
    currentPrice: "Preis jetzt",
    none: "–",
    actions: { c: "Aus Netz laden", h: "Halten", d: "Entladen", f: "PV einspeisen" },
    entity: "Aktions-Sensor",
    title: "Titel",
    hours: "Stunden ab jetzt (leer = alle)",
    show_history: "Heutigen Verlauf zeigen",
    show_load: "Verbrauch zeigen",
  },
  en: {
    name: "Smart Battery Planner",
    description: "Electricity prices, planned actions, PV and state of charge in one chart.",
    price: "Price",
    soc: "State of charge",
    socPlan: "State of charge (plan)",
    pvForecast: "PV forecast",
    pvActual: "PV (actual)",
    load: "Consumption",
    now: "Now",
    noPlan: "No plan yet (no prices or no state of charge?).",
    noEntity: "Entity not found",
    wrongEntity: "provides no plan data. Please select the integration's \"Action\" sensor in the card settings.",
    current: "Now",
    nextCharge: "Next grid charging",
    chargingUntil: "Charging from grid until",
    avgChargePrice: "Avg. charge price",
    currentPrice: "Price now",
    none: "–",
    actions: { c: "Charge from grid", h: "Hold", d: "Discharge", f: "Feed in PV" },
    entity: "Action sensor",
    title: "Title",
    hours: "Hours from now (empty = all)",
    show_history: "Show today's history",
    show_load: "Show consumption",
  },
};

// Price area colors: neutral price = light blue; planned actions stand out.
const PRICE_FILL = { h: "#90caf9", c: "#1e88e5", d: "#fb8c00", f: "#26a69a", past: "#b0bec5" };
const PRICE_OPACITY = { h: 0.55, c: 0.9, d: 0.75, f: 0.75, past: 0.45 };
const PV_FORECAST_COLOR = "#f57c00";
const PV_ACTUAL_COLOR = "#43a047";
const SOC_COLOR = "#7e57c2";
const LOAD_COLOR = "#78909c";
const HISTORY_REFRESH_MS = 5 * 60 * 1000;

function lang(hass) {
  const l = (hass && ((hass.locale && hass.locale.language) || hass.language)) || "en";
  return l.toLowerCase().startsWith("de") ? "de" : "en";
}

function findPlannerEntity(hass) {
  return Object.keys(hass.states).find(
    (id) => id.startsWith("sensor.") && hass.states[id].attributes.forecast !== undefined,
  );
}

function fmtNum(v, digits) {
  return Number(v).toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

function niceTicks(min, max, count) {
  const span = max - min;
  if (span <= 0) return [min];
  const raw = span / count;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((f) => f * mag).find((s) => span / s <= count) || 10 * mag;
  const ticks = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) {
    ticks.push(Math.round(v * 1000) / 1000);
  }
  return ticks;
}

// Smooth path through points (Catmull-Rom -> cubic Bezier), y clamped to [yMin, yMax].
function smoothPath(points, yMin, yMax) {
  if (points.length < 2) return "";
  const clamp = (y) => Math.min(yMax, Math.max(yMin, y));
  let d = `M${points[0][0]},${points[0][1]}`;
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = points[i - 1] || points[i];
    const p1 = points[i];
    const p2 = points[i + 1];
    const p3 = points[i + 2] || p2;
    const c1x = p1[0] + (p2[0] - p0[0]) / 6;
    const c1y = clamp(p1[1] + (p2[1] - p0[1]) / 6);
    const c2x = p2[0] - (p3[0] - p1[0]) / 6;
    const c2y = clamp(p2[1] - (p3[1] - p1[1]) / 6);
    d += `C${c1x},${c1y} ${c2x},${c2y} ${p2[0]},${p2[1]}`;
  }
  return d;
}

// Average a recorder history (step function) into buckets [start, start+size).
function bucketAverage(history, start, end, size, factor) {
  const result = [];
  if (!history || !history.length) return result;
  const points = history
    .map((h) => [Number(h.lu !== undefined ? h.lu * 1000 : Date.parse(h.last_updated)), parseFloat(h.s !== undefined ? h.s : h.state)])
    .filter((p) => !isNaN(p[0]))
    .sort((a, b) => a[0] - b[0]);
  for (let b = start; b < end; b += size) {
    const bEnd = Math.min(end, b + size);
    let sum = 0;
    let covered = 0;
    for (let i = 0; i < points.length; i++) {
      const segStart = Math.max(points[i][0], b);
      const segEnd = Math.min(i + 1 < points.length ? points[i + 1][0] : bEnd, bEnd);
      if (segEnd <= segStart || isNaN(points[i][1])) continue;
      sum += points[i][1] * (segEnd - segStart);
      covered += segEnd - segStart;
    }
    result.push(covered > 0 ? (sum / covered) * factor : null);
  }
  return result;
}

// The plan lives on the "Action" sensor. If another sensor of the same device
// was selected, use the Action sensor of that device instead.
function resolvePlanState(hass, entityId) {
  const state = hass.states[entityId];
  if (!state || state.attributes.forecast !== undefined) return state;
  const entry = hass.entities && hass.entities[entityId];
  const device = entry && entry.device_id;
  if (!device) return state;
  const sibling = Object.keys(hass.entities).find(
    (id) =>
      hass.entities[id].device_id === device &&
      hass.states[id] &&
      hass.states[id].attributes.forecast !== undefined,
  );
  return sibling ? hass.states[sibling] : state;
}

class SmartBatteryPlannerCard extends HTMLElement {
  static getStubConfig(hass) {
    return { entity: findPlannerEntity(hass) || "" };
  }

  static getConfigElement() {
    return document.createElement(`${CARD_TYPE}-editor`);
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("entity is required");
    }
    this._config = { show_history: true, show_load: false, ...config };
    this._history = null;
    this._historyAt = 0;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    const state = resolvePlanState(hass, this._config.entity);
    if (state !== this._state) {
      this._state = state;
      this._render();
    }
    this._maybeLoadHistory();
  }

  getCardSize() {
    return 6;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: 6, min_rows: 4 };
  }

  connectedCallback() {
    if (!this._resize) {
      this._resize = new ResizeObserver(() => {
        const width = this._chartWidth();
        if (width && width !== this._width) {
          this._width = width;
          this._render();
        }
      });
    }
    this._resize.observe(this);
  }

  disconnectedCallback() {
    if (this._resize) this._resize.disconnect();
  }

  _chartWidth() {
    const box = this.shadowRoot && this.shadowRoot.querySelector(".chart");
    return Math.round((box && box.clientWidth) || this.clientWidth || 0);
  }

  _t() {
    return TEXT[lang(this._hass)];
  }

  _fmt(options) {
    const tz = this._hass && this._hass.config && this._hass.config.time_zone;
    try {
      return new Intl.DateTimeFormat(lang(this._hass), { ...options, timeZone: tz || undefined });
    } catch (e) {
      return new Intl.DateTimeFormat(lang(this._hass), options);
    }
  }

  async _maybeLoadHistory() {
    if (!this._config.show_history || !this._hass || !this._state) return;
    const fc = this._state.attributes.forecast;
    if (!fc || !fc.day_start || this._historyLoading) return;
    if (Date.now() - this._historyAt < HISTORY_REFRESH_MS) return;
    const ids = [fc.soc_entity, ...(fc.pv_entities || [])].filter(
      (id) => id && this._hass.states[id],
    );
    if (!ids.length || typeof this._hass.callWS !== "function") return;
    this._historyLoading = true;
    try {
      this._history = await this._hass.callWS({
        type: "history/history_during_period",
        start_time: new Date(fc.day_start * 1000).toISOString(),
        end_time: new Date().toISOString(),
        entity_ids: ids,
        minimal_response: true,
        no_attributes: true,
        significant_changes_only: false,
      });
    } catch (e) {
      this._history = null; // history is optional
    }
    this._historyAt = Date.now();
    this._historyLoading = false;
    this._render();
  }

  _ensureDom() {
    if (this.shadowRoot) return;
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        ha-card { padding: 16px; container-type: inline-size; }
        .title { font-size: 1.1em; font-weight: 500; color: var(--primary-text-color); margin-bottom: 10px; }
        .kpis { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px 12px; }
        .kpi { min-width: 0; }
        .kpi.right { text-align: right; }
        @container (max-width: 480px) {
          .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
          .kpi.wide { grid-column: 1 / -1; order: 3; }
          .kpi .value { font-size: 1.1em; }
        }
        .kpi .label { color: var(--secondary-text-color); font-size: 0.8em; }
        .kpi .value { font-size: 1.2em; font-weight: 500; color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .kpi .value.accent { color: #1e88e5; }
        .kpi .extra { color: var(--secondary-text-color); font-size: 0.8em; }
        .chart { position: relative; width: 100%; margin-top: 10px; }
        svg { display: block; width: 100%; overflow: visible; touch-action: pan-y; }
        svg text { fill: var(--secondary-text-color); font-size: 11px; font-family: inherit; }
        .legend { display: flex; flex-wrap: wrap; gap: 4px 14px; margin-top: 6px; font-size: 0.8em; color: var(--secondary-text-color); }
        .legend span { display: inline-flex; align-items: center; gap: 5px; }
        .sw { width: 12px; height: 12px; border-radius: 3px; display: inline-block; }
        .ln { width: 16px; height: 0; border-top: 2px solid; display: inline-block; }
        .tip { position: absolute; pointer-events: none; background: var(--card-background-color, #fff);
               color: var(--primary-text-color); border: 1px solid var(--divider-color); border-radius: 8px;
               padding: 6px 8px; font-size: 0.82em; line-height: 1.45; box-shadow: 0 2px 6px rgba(0,0,0,.15);
               white-space: nowrap; display: none; z-index: 1; }
        .tip i { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 5px; }
        .empty { color: var(--secondary-text-color); padding: 24px 0; }
      </style>
      <ha-card>
        <div class="title"></div>
        <div class="kpis"></div>
        <div class="chart"><div class="tip"></div></div>
        <div class="legend"></div>
      </ha-card>`;
  }

  _render() {
    if (!this._config || !this._hass) return;
    this._ensureDom();
    const t = this._t();
    const root = this.shadowRoot;
    const state = resolvePlanState(this._hass, this._config.entity);
    const title = root.querySelector(".title");
    title.textContent = this._config.title || "";
    title.style.display = this._config.title ? "" : "none";
    const chart = root.querySelector(".chart");
    chart.querySelectorAll("svg, .empty").forEach((el) => el.remove());
    root.querySelector(".kpis").innerHTML = "";
    root.querySelector(".legend").innerHTML = "";

    if (!state) {
      this._empty(chart, `${t.noEntity}: ${this._config.entity}`);
      return;
    }
    if (state.attributes.forecast === undefined) {
      this._empty(chart, `${state.attributes.friendly_name || this._config.entity} ${t.wrongEntity}`);
      return;
    }
    const fc = state.attributes.forecast;
    if (!fc || !fc.t || !fc.t.length) {
      const reason = state.attributes.status && state.attributes.status !== "ok" ? ` (${state.attributes.status})` : "";
      this._empty(chart, `${t.noPlan}${reason}`);
      return;
    }
    this._kpis(fc, t);
    this._chart(chart, fc, t);
  }

  _empty(chart, text) {
    const div = document.createElement("div");
    div.className = "empty";
    div.textContent = text;
    chart.appendChild(div);
  }

  _kpi(label, value, extra, right, accent, wide) {
    const box = document.createElement("div");
    box.className = `kpi${right ? " right" : ""}${wide ? " wide" : ""}`;
    const l = document.createElement("div");
    l.className = "label";
    l.textContent = label;
    const v = document.createElement("div");
    v.className = `value${accent ? " accent" : ""}`;
    v.textContent = value;
    box.append(l, v);
    if (extra) {
      const e = document.createElement("div");
      e.className = "extra";
      e.textContent = extra;
      box.appendChild(e);
    }
    return box;
  }

  _kpis(fc, t) {
    const kpis = this.shadowRoot.querySelector(".kpis");
    const time = this._fmt({ hour: "2-digit", minute: "2-digit" });
    const n = fc.t.length;
    const ends = fc.t.slice(1).map((v) => v * 1000).concat([fc.end * 1000]);
    // current
    kpis.appendChild(this._kpi(t.current, t.actions[fc.a[0]], `${Math.round(fc.s[0])} %`, false, false));
    // next (or running) grid charging block
    const first = fc.a.indexOf("c");
    if (first >= 0) {
      let last = first;
      while (last + 1 < n && fc.a[last + 1] === "c") last++;
      const label = first === 0 ? t.chargingUntil : t.nextCharge;
      const value = first === 0
        ? time.format(new Date(ends[last]))
        : `${time.format(new Date(fc.t[first] * 1000))}–${time.format(new Date(ends[last]))}`;
      kpis.appendChild(this._kpi(label, value, `→ ${Math.round(fc.s[last + 1])} %`, false, true, true));
      const prices = [];
      for (let i = 0; i < n; i++) if (fc.a[i] === "c") prices.push(fc.p[i]);
      const avg = prices.reduce((a, b) => a + b, 0) / prices.length;
      kpis.appendChild(this._kpi(t.avgChargePrice, `${fmtNum(avg * 100, 1)} ct`, null, true, true));
    } else {
      kpis.appendChild(this._kpi(t.nextCharge, t.none, null, false, false, true));
      kpis.appendChild(this._kpi(t.currentPrice, `${fmtNum(fc.p[0] * 100, 1)} ct`, null, true, false));
    }
  }

  _legend(t, hasHistoryPv, hasHistorySoc) {
    const items = [
      `<span><i class="sw" style="background:${PRICE_FILL.h};opacity:.8"></i>${t.price}</span>`,
      `<span><i class="sw" style="background:${PRICE_FILL.c}"></i>${t.actions.c}</span>`,
      `<span><i class="sw" style="background:${PRICE_FILL.d}"></i>${t.actions.d}</span>`,
      `<span><i class="sw" style="background:${PRICE_FILL.f}"></i>${t.actions.f}</span>`,
      `<span><i class="ln" style="border-color:${PV_FORECAST_COLOR}"></i>${t.pvForecast}</span>`,
    ];
    if (hasHistoryPv) {
      items.push(`<span><i class="sw" style="background:${PV_ACTUAL_COLOR};opacity:.6"></i>${t.pvActual}</span>`);
    }
    items.push(`<span><i class="ln" style="border-color:${SOC_COLOR};border-top-style:dashed"></i>${t.socPlan}</span>`);
    if (hasHistorySoc) {
      items.push(`<span><i class="ln" style="border-color:${SOC_COLOR}"></i>${t.soc}</span>`);
    }
    if (this._config.show_load) {
      items.push(`<span><i class="ln" style="border-color:${LOAD_COLOR};border-top-style:dotted"></i>${t.load}</span>`);
    }
    this.shadowRoot.querySelector(".legend").innerHTML = items.join("");
  }

  _historySeries(fc, start, end, size) {
    const out = { pv: null, soc: null };
    if (!this._history || !this._config.show_history) return out;
    const pvIds = (fc.pv_entities || []).filter((id) => this._history[id]);
    if (pvIds.length) {
      let sum = null;
      for (const id of pvIds) {
        const unit = ((this._hass.states[id] || {}).attributes || {}).unit_of_measurement;
        const factor = unit === "kW" ? 1 : 0.001;
        const series = bucketAverage(this._history[id], start, end, size, factor);
        sum = sum
          ? sum.map((v, i) => (v === null && series[i] === null ? null : (v || 0) + (series[i] || 0)))
          : series;
      }
      out.pv = sum;
    }
    if (fc.soc_entity && this._history[fc.soc_entity]) {
      out.soc = bucketAverage(this._history[fc.soc_entity], start, end, size, 1);
    }
    return out;
  }

  _chart(container, fc, t) {
    const width = Math.max(280, this._chartWidth() || 360);
    const now = Date.now();
    const slotMs = fc.t.length > 1 ? (fc.t[1] - fc.t[0]) * 1000 : 15 * 60 * 1000;
    const { t0, t1, visible } = this._chartWindow(fc, this._chartSlots(fc), now);
    if (!visible.length) {
      this._empty(container, t.noPlan);
      return;
    }
    const hist = this._historySeries(fc, t0, Math.min(now, t1), slotMs);
    const g = this._geometry(fc, visible, hist, { t0, t1, width, slotMs });
    const planVisible = visible.filter((s) => s.plan !== undefined);
    const timeAxis = this._drawTimeAxis(g);
    const parts = [
      ...this._drawAxes(g),
      ...this._drawPrices(g, visible),
      ...this._drawPvActual(g, hist),
      ...this._drawPvForecast(g, fc, planVisible),
      ...this._drawLoad(g, fc, planVisible),
      ...this._drawSoc(g, fc, hist, planVisible),
      ...timeAxis.parts,
      ...this._drawNow(g, now, t),
      `<line class="hover" x1="0" x2="0" y1="${g.m.t}" y2="${g.bottom}" stroke="var(--secondary-text-color)" visibility="hidden"/>`,
      `<rect class="hit" x="${g.m.l}" y="${g.m.t}" width="${g.innerW}" height="${g.plotH}" fill="transparent"/>`,
    ];
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${g.height}`);
    svg.setAttribute("height", String(g.height));
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", this._config.title || t.name);
    svg.innerHTML = parts.join("");
    container.insertBefore(svg, container.firstChild);
    this._legend(t, Boolean(hist.pv), Boolean(hist.soc));
    this._interact(svg, container, {
      visible, fc, hist, t0, t1, slotMs, width, m: g.m, innerW: g.innerW, t, hourFmt: timeAxis.hourFmt,
    });
  }

  // Unified slot list: past prices (today) + planned slots.
  _chartSlots(fc) {
    const slots = [];
    const past = (fc.past && fc.past.t) || [];
    for (let i = 0; i < past.length; i++) {
      const start = past[i] * 1000;
      const end = i + 1 < past.length ? past[i + 1] * 1000 : fc.t[0] * 1000;
      slots.push({ start, end, price: fc.past.p[i], code: "past" });
    }
    fc.t.forEach((v, i) => {
      slots.push({
        start: v * 1000,
        end: i + 1 < fc.t.length ? fc.t[i + 1] * 1000 : fc.end * 1000,
        price: fc.p[i],
        code: fc.a[i],
        plan: i,
      });
    });
    return slots;
  }

  _chartWindow(fc, slots, now) {
    const showHistory = this._config.show_history && fc.day_start;
    const t0 = showHistory && slots.length ? Math.min(slots[0].start, fc.day_start * 1000) : fc.t[0] * 1000;
    const hours = Number(this._config.hours);
    const t1 = hours > 0 ? Math.min(fc.end * 1000, now + hours * 3600 * 1000) : fc.end * 1000;
    return { t0, t1, visible: slots.filter((s) => s.end > t0 && s.start < t1) };
  }

  // Scales: price (ct/kWh, left), power (kW, right), state of charge (%).
  _geometry(fc, visible, hist, { t0, t1, width, slotMs }) {
    const m = { l: 40, r: 40, t: 14, b: 34 };
    const plotH = 190;
    const bottom = m.t + plotH;
    const innerW = width - m.l - m.r;
    const x = (ms) => m.l + ((Math.min(Math.max(ms, t0), t1) - t0) / (t1 - t0)) * innerW;
    const prices = visible.map((s) => s.price * 100);
    const pMin = Math.min(0, ...prices);
    let pMax = Math.max(...prices);
    if (pMax - pMin < 1) pMax = pMin + 1;
    pMax += (pMax - pMin) * 0.08;
    const planned = visible.filter((s) => s.plan !== undefined);
    const planPv = planned.map((s) => fc.pv[s.plan] || 0);
    const planLoad = this._config.show_load ? planned.map((s) => fc.l[s.plan] || 0) : [];
    const histPv = (hist.pv || []).filter((v) => v !== null);
    const kMax = Math.max(0.2, ...planPv, ...planLoad, ...histPv) * 1.12;
    return {
      m, plotH, bottom, innerW, width, height: m.t + plotH + m.b, t0, t1, slotMs, pMin, pMax, kMax, x,
      yP: (v) => bottom - ((v - pMin) / (pMax - pMin)) * plotH,
      yK: (v) => bottom - (Math.max(0, v) / kMax) * plotH,
      yS: (v) => bottom - (Math.min(100, Math.max(0, v)) / 100) * plotH,
      bucketX: (i) => x(t0 + i * slotMs + slotMs / 2),
    };
  }

  _drawAxes(g) {
    const parts = [];
    for (const v of niceTicks(g.pMin, g.pMax, 4)) {
      const y = g.yP(v);
      parts.push(`<line x1="${g.m.l}" x2="${g.width - g.m.r}" y1="${y}" y2="${y}" stroke="var(--divider-color)"/>`);
      parts.push(`<text x="${g.m.l - 6}" y="${y + 4}" text-anchor="end">${fmtNum(v, 0)}</text>`);
    }
    parts.push(`<text x="${g.m.l - 6}" y="${g.m.t - 4}" text-anchor="end">ct/kWh</text>`);
    for (const v of niceTicks(0, g.kMax, 4)) {
      if (v <= 0) continue;
      parts.push(`<text x="${g.width - g.m.r + 6}" y="${g.yK(v) + 4}">${fmtNum(v, v < 1 ? 1 : 0)}</text>`);
    }
    parts.push(`<text x="${g.width - g.m.r + 6}" y="${g.m.t - 4}">kW</text>`);
    return parts;
  }

  // Price areas (step), colored by planned action.
  _drawPrices(g, visible) {
    const parts = [];
    const base = g.yP(Math.max(g.pMin, 0));
    for (let i = 0; i < visible.length; ) {
      let j = i;
      while (j + 1 < visible.length && visible[j + 1].code === visible[i].code) j++;
      let d = `M${g.x(visible[i].start)},${base}`;
      for (let k = i; k <= j; k++) {
        const y = g.yP(visible[k].price * 100);
        d += `L${g.x(visible[k].start)},${y}L${g.x(visible[k].end)},${y}`;
      }
      d += `L${g.x(visible[j].end)},${base}Z`;
      const code = visible[i].code;
      parts.push(`<path d="${d}" fill="${PRICE_FILL[code]}" opacity="${PRICE_OPACITY[code]}"/>`);
      i = j + 1;
    }
    if (g.pMin < 0) {
      parts.push(`<line x1="${g.m.l}" x2="${g.width - g.m.r}" y1="${base}" y2="${base}" stroke="var(--secondary-text-color)"/>`);
    }
    return parts;
  }

  // Actual PV (history) as green area.
  _drawPvActual(g, hist) {
    if (!hist.pv) return [];
    const pts = [];
    hist.pv.forEach((v, i) => {
      if (v !== null) pts.push([g.bucketX(i), g.yK(v)]);
    });
    if (pts.length < 2) return [];
    const line = smoothPath(pts, g.m.t, g.bottom);
    return [
      `<path d="${line}L${pts[pts.length - 1][0]},${g.bottom}L${pts[0][0]},${g.bottom}Z" fill="${PV_ACTUAL_COLOR}" opacity="0.25"/>`,
      `<path d="${line}" fill="none" stroke="${PV_ACTUAL_COLOR}" stroke-width="2"/>`,
    ];
  }

  // PV forecast as orange curve, only where sun is expected.
  _drawPvForecast(g, fc, planVisible) {
    const parts = [];
    let run = [];
    const flushRun = () => {
      if (run.length > 1) {
        parts.push(`<path d="${smoothPath(run, g.m.t, g.bottom)}" fill="none" stroke="${PV_FORECAST_COLOR}" stroke-width="2"/>`);
      }
      run = [];
    };
    const pvAt = (k) => (k >= 0 && k < planVisible.length ? fc.pv[planVisible[k].plan] || 0 : 0);
    planVisible.forEach((s, k) => {
      if (pvAt(k) > 0 || pvAt(k - 1) > 0 || pvAt(k + 1) > 0) {
        run.push([g.x((s.start + s.end) / 2), g.yK(pvAt(k))]);
      } else {
        flushRun();
      }
    });
    flushRun();
    return parts;
  }

  _drawLoad(g, fc, planVisible) {
    if (!this._config.show_load) return [];
    const pts = planVisible.map((s) => [g.x((s.start + s.end) / 2), g.yK(fc.l[s.plan] || 0)]);
    return [`<path d="${smoothPath(pts, g.m.t, g.bottom)}" fill="none" stroke="${LOAD_COLOR}" stroke-width="1.5" stroke-dasharray="2 3"/>`];
  }

  // State of charge: actual (solid) + plan (dashed).
  _drawSoc(g, fc, hist, planVisible) {
    const parts = [];
    const polyline = (pts, extra) =>
      `<polyline points="${pts.map((p) => p.join(",")).join(" ")}" fill="none" stroke="${SOC_COLOR}" stroke-width="2"${extra}/>`;
    if (hist.soc) {
      const pts = [];
      hist.soc.forEach((v, i) => {
        if (v !== null) pts.push([g.bucketX(i), g.yS(v)]);
      });
      if (pts.length > 1) parts.push(polyline(pts, ""));
    }
    const socPts = planVisible.map((s) => [g.x(s.start), g.yS(fc.s[s.plan])]);
    const lastPlan = planVisible[planVisible.length - 1];
    socPts.push([g.x(lastPlan.end), g.yS(fc.s[lastPlan.plan + 1])]);
    parts.push(polyline(socPts, ` stroke-dasharray="5 3"`));
    const endSoc = Math.round(fc.s[lastPlan.plan + 1]);
    const endX = socPts[socPts.length - 1][0];
    parts.push(`<text x="${endX - 2}" y="${g.yS(endSoc) - 5}" text-anchor="end" fill="${SOC_COLOR}" style="fill:${SOC_COLOR}">${endSoc} %</text>`);
    return parts;
  }

  // Time axis: hours + date at midnight.
  _drawTimeAxis(g) {
    const parts = [];
    const hourFmt = this._fmt({ hour: "2-digit", minute: "2-digit" });
    const hourOnly = this._fmt({ hour: "numeric", hourCycle: "h23" });
    const hourOf = (date) => {
      const part = hourOnly.formatToParts(date).find((p) => p.type === "hour");
      return part ? Number(part.value) % 24 : date.getHours();
    };
    const dateFmt = this._fmt({ day: "2-digit", month: "short" });
    const hourMs = 3600 * 1000;
    const maxLabels = Math.max(3, Math.floor(g.innerW / 58));
    const stepH = [1, 2, 3, 4, 6, 12].find((s) => (g.t1 - g.t0) / hourMs / s <= maxLabels) || 12;
    for (let tick = Math.ceil(g.t0 / hourMs) * hourMs; tick <= g.t1; tick += hourMs) {
      const date = new Date(tick);
      const hour = hourOf(date);
      const tx = g.x(tick);
      if (hour === 0) {
        parts.push(`<line x1="${tx}" x2="${tx}" y1="${g.m.t}" y2="${g.bottom}" stroke="var(--divider-color)" stroke-dasharray="2 3"/>`);
        parts.push(`<text x="${tx}" y="${g.bottom + 16}" text-anchor="middle" style="font-weight:600">${dateFmt.format(date)}</text>`);
      } else if (hour % stepH === 0) {
        parts.push(`<text x="${tx}" y="${g.bottom + 16}" text-anchor="middle">${hourFmt.format(date)}</text>`);
      }
    }
    return { parts, hourFmt };
  }

  // "Now" marker with vertical tag.
  _drawNow(g, now, t) {
    if (now < g.t0 || now > g.t1) return [];
    const nx = g.x(now);
    return [
      `<line x1="${nx}" x2="${nx}" y1="${g.m.t}" y2="${g.bottom}" stroke="#1e88e5" stroke-width="1.5"/>`,
      `<rect x="${nx - 8}" y="${g.m.t}" width="16" height="40" rx="3" fill="#1e88e5"/>`,
      `<text transform="translate(${nx + 4},${g.m.t + 20}) rotate(-90)" text-anchor="middle" style="fill:#fff;font-size:10px;font-weight:600">${t.now}</text>`,
    ];
  }

  _interact(svg, container, ctx) {
    const tip = container.querySelector(".tip");
    const hover = svg.querySelector(".hover");
    const hit = svg.querySelector(".hit");
    const hide = () => {
      tip.style.display = "none";
      hover.setAttribute("visibility", "hidden");
    };
    const show = (evt) => {
      const rect = svg.getBoundingClientRect();
      const px = ((evt.clientX - rect.left) / rect.width) * ctx.width;
      const ms = ctx.t0 + ((px - ctx.m.l) / ctx.innerW) * (ctx.t1 - ctx.t0);
      const s = ctx.visible.find((slot) => slot.start <= ms && ms < slot.end);
      if (!s) return hide();
      const { fc, t } = ctx;
      hover.setAttribute("x1", px);
      hover.setAttribute("x2", px);
      hover.setAttribute("visibility", "visible");
      const lines = [
        `<b>${ctx.hourFmt.format(new Date(s.start))}–${ctx.hourFmt.format(new Date(s.end))}</b>`,
        `<i style="background:${PRICE_FILL[s.code]}"></i>${t.price}: ${fmtNum(s.price * 100, 1)} ct/kWh`,
      ];
      if (s.plan !== undefined) {
        lines.push(`<i style="background:${PRICE_FILL[s.code]}"></i>${t.actions[s.code]}`);
        lines.push(`<i style="background:${SOC_COLOR}"></i>${t.socPlan}: ${Math.round(fc.s[s.plan])} → ${Math.round(fc.s[s.plan + 1])} %`);
        lines.push(`<i style="background:${PV_FORECAST_COLOR}"></i>${t.pvForecast}: ${fmtNum(fc.pv[s.plan] || 0, 2)} kW`);
        if (this._config.show_load) {
          lines.push(`<i style="background:${LOAD_COLOR}"></i>${t.load}: ${fmtNum(fc.l[s.plan] || 0, 2)} kW`);
        }
      } else {
        const idx = Math.floor((s.start - ctx.t0) / ctx.slotMs);
        if (ctx.hist.soc && ctx.hist.soc[idx] !== null && ctx.hist.soc[idx] !== undefined) {
          lines.push(`<i style="background:${SOC_COLOR}"></i>${t.soc}: ${Math.round(ctx.hist.soc[idx])} %`);
        }
        if (ctx.hist.pv && ctx.hist.pv[idx] !== null && ctx.hist.pv[idx] !== undefined) {
          lines.push(`<i style="background:${PV_ACTUAL_COLOR}"></i>${t.pvActual}: ${fmtNum(ctx.hist.pv[idx], 2)} kW`);
        }
      }
      tip.innerHTML = lines.join("<br>");
      tip.style.display = "block";
      const cx = (px / ctx.width) * rect.width;
      const left = cx + 12 + tip.offsetWidth > rect.width ? Math.max(0, cx - tip.offsetWidth - 12) : cx + 12;
      tip.style.left = `${left}px`;
      tip.style.top = "4px";
    };
    hit.addEventListener("pointermove", show);
    hit.addEventListener("pointerdown", show);
    hit.addEventListener("pointerleave", hide);
  }
}

class SmartBatteryPlannerCardEditor extends HTMLElement {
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
        this.dispatchEvent(
          new CustomEvent("config-changed", { detail: { config: ev.detail.value }, bubbles: true, composed: true }),
        );
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = { show_history: true, show_load: false, ...this._config };
    this._form.schema = [
      { name: "entity", required: true, selector: { entity: { filter: { domain: "sensor", integration: "smart_battery_planner", device_class: "enum" } } } },
      { name: "title", selector: { text: {} } },
      { name: "hours", selector: { number: { min: 6, max: 48, step: 1, mode: "box" } } },
      { name: "show_history", selector: { boolean: {} } },
      { name: "show_load", selector: { boolean: {} } },
    ];
  }
}

if (!customElements.get(CARD_TYPE)) {
  customElements.define(CARD_TYPE, SmartBatteryPlannerCard);
  customElements.define(`${CARD_TYPE}-editor`, SmartBatteryPlannerCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: CARD_TYPE,
    name: TEXT.de.name,
    description: `${TEXT.de.description} / ${TEXT.en.description}`,
    preview: true,
    documentationURL: "https://github.com/xaxix/smart-battery-planner",
  });
}
