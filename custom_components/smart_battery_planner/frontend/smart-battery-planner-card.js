/*
 * Smart Battery Planner card - visualizes the battery plan.
 * Shipped with the integration (no extra installation, no external libraries).
 * Data source: attribute "forecast" of the integration's "Action" sensor.
 */
const CARD_TYPE = "smart-battery-planner-card";

const TEXT = {
  de: {
    name: "Smart Battery Planner",
    description: "Zeigt den geplanten Ablauf: Strompreis, Aktionen, Ladestand, PV und Verbrauch.",
    price: "Preis",
    soc: "Ladestand",
    pv: "PV-Prognose",
    load: "Verbrauch",
    now: "jetzt",
    noPlan: "Noch kein Plan vorhanden (keine Preise oder kein Ladestand?).",
    noEntity: "Entität nicht gefunden",
    nextCharge: "Nächstes Netzladen",
    actions: { c: "Aus Netz laden", h: "Halten", d: "Entladen", f: "PV einspeisen" },
    entity: "Aktions-Sensor",
    title: "Titel",
    hours: "Stunden",
  },
  en: {
    name: "Smart Battery Planner",
    description: "Shows the plan: electricity price, actions, state of charge, PV and consumption.",
    price: "Price",
    soc: "State of charge",
    pv: "PV forecast",
    load: "Consumption",
    now: "now",
    noPlan: "No plan yet (no prices or no state of charge?).",
    noEntity: "Entity not found",
    nextCharge: "Next grid charging",
    actions: { c: "Charge from grid", h: "Hold", d: "Discharge", f: "Feed in PV" },
    entity: "Action sensor",
    title: "Title",
    hours: "Hours",
  },
};

const ACTION_COLORS = { c: "#1e88e5", h: "#9e9e9e", d: "#ef6c00", f: "#00897b" };
const ACTION_OPACITY = { c: 0.3, h: 0.1, d: 0.3, f: 0.3 };
const SOC_COLOR = "#43a047";
const PV_COLOR = "#fbc02d";
const LOAD_COLOR = "#ab47bc";

function lang(hass) {
  const l = (hass && ((hass.locale && hass.locale.language) || hass.language)) || "en";
  return l.toLowerCase().startsWith("de") ? "de" : "en";
}

function findPlannerEntity(hass) {
  return Object.keys(hass.states).find(
    (id) => id.startsWith("sensor.") && hass.states[id].attributes.forecast !== undefined,
  );
}

class SmartBatteryPlannerCard extends HTMLElement {
  static getStubConfig(hass) {
    return { entity: findPlannerEntity(hass) || "", hours: 24 };
  }

  static getConfigElement() {
    return document.createElement(`${CARD_TYPE}-editor`);
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("entity is required");
    }
    this._config = { hours: 24, ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    const state = hass.states[this._config.entity];
    if (state !== this._state) {
      this._state = state;
      this._render();
    }
  }

  getCardSize() {
    return 7;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: 7, min_rows: 5 };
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

  _timeFormat() {
    const tz = this._hass && this._hass.config && this._hass.config.time_zone;
    try {
      return new Intl.DateTimeFormat(lang(this._hass), {
        hour: "2-digit",
        minute: "2-digit",
        timeZone: tz || undefined,
      });
    } catch (e) {
      return new Intl.DateTimeFormat(lang(this._hass), { hour: "2-digit", minute: "2-digit" });
    }
  }

  _ensureDom() {
    if (this.shadowRoot) return;
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        ha-card { padding: 16px; }
        .header { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; flex-wrap: wrap; }
        .title { font-size: 1.2em; font-weight: 500; color: var(--primary-text-color); }
        .chip { display: inline-flex; align-items: center; gap: 6px; font-size: 0.95em; color: var(--primary-text-color); }
        .dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
        .sub { color: var(--secondary-text-color); font-size: 0.85em; margin-top: 2px; }
        .chart { position: relative; width: 100%; margin-top: 8px; }
        svg { display: block; width: 100%; overflow: visible; }
        svg text { fill: var(--secondary-text-color); font-size: 11px; font-family: inherit; }
        .legend { display: flex; flex-wrap: wrap; gap: 4px 14px; margin-top: 8px; font-size: 0.85em; color: var(--secondary-text-color); }
        .legend span { display: inline-flex; align-items: center; gap: 5px; }
        .sw { width: 12px; height: 12px; border-radius: 3px; display: inline-block; }
        .ln { width: 14px; height: 0; border-top: 2px solid; display: inline-block; }
        .tip { position: absolute; pointer-events: none; background: var(--card-background-color, #fff);
               color: var(--primary-text-color); border: 1px solid var(--divider-color); border-radius: 8px;
               padding: 6px 8px; font-size: 0.85em; line-height: 1.4; box-shadow: 0 2px 6px rgba(0,0,0,.15);
               white-space: nowrap; display: none; z-index: 1; }
        .empty { color: var(--secondary-text-color); padding: 24px 0; }
      </style>
      <ha-card>
        <div class="header">
          <div><div class="title"></div><div class="sub"></div></div>
          <div class="chip"></div>
        </div>
        <div class="chart"><div class="tip"></div></div>
        <div class="legend"></div>
      </ha-card>`;
  }

  _render() {
    if (!this._config || !this._hass) return;
    this._ensureDom();
    const t = this._t();
    const root = this.shadowRoot;
    const state = this._hass.states[this._config.entity];
    root.querySelector(".title").textContent = this._config.title || t.name;
    const chart = root.querySelector(".chart");
    chart.querySelectorAll("svg, .empty").forEach((el) => el.remove());

    if (!state) {
      root.querySelector(".chip").textContent = "";
      root.querySelector(".sub").textContent = "";
      root.querySelector(".legend").innerHTML = "";
      this._empty(chart, `${t.noEntity}: ${this._config.entity}`);
      return;
    }
    const fc = state.attributes.forecast;
    this._header(state, fc, t);
    if (!fc || !fc.t || !fc.t.length) {
      root.querySelector(".legend").innerHTML = "";
      this._empty(chart, t.noPlan);
      return;
    }
    this._chart(chart, fc, t);
    this._legend(t);
  }

  _empty(chart, text) {
    const div = document.createElement("div");
    div.className = "empty";
    div.textContent = text;
    chart.appendChild(div);
  }

  _header(state, fc, t) {
    const root = this.shadowRoot;
    const code = fc && fc.a ? fc.a[0] : null;
    const chip = root.querySelector(".chip");
    chip.innerHTML = "";
    if (code) {
      const dot = document.createElement("span");
      dot.className = "dot";
      dot.style.background = ACTION_COLORS[code];
      const label = document.createElement("span");
      const soc = fc.s && fc.s.length ? ` · ${Math.round(fc.s[0])} %` : "";
      label.textContent = `${t.actions[code]}${soc}`;
      chip.append(dot, label);
    }
    const next = state.attributes.next_charge;
    root.querySelector(".sub").textContent = next
      ? `${t.nextCharge}: ${this._timeFormat().format(new Date(next))}`
      : "";
  }

  _legend(t) {
    const legend = this.shadowRoot.querySelector(".legend");
    const items = Object.keys(ACTION_COLORS).map(
      (k) => `<span><i class="sw" style="background:${ACTION_COLORS[k]};opacity:${Math.min(1, ACTION_OPACITY[k] * 2)}"></i>${t.actions[k]}</span>`,
    );
    items.push(`<span><i class="ln" style="border-color:var(--primary-text-color)"></i>${t.price}</span>`);
    items.push(`<span><i class="ln" style="border-color:${SOC_COLOR}"></i>${t.soc}</span>`);
    items.push(`<span><i class="sw" style="background:${PV_COLOR};opacity:.5"></i>${t.pv}</span>`);
    items.push(`<span><i class="ln" style="border-color:${LOAD_COLOR};border-top-style:dashed"></i>${t.load}</span>`);
    legend.innerHTML = items.join("");
  }

  _chart(container, fc, t) {
    const width = Math.max(260, this._chartWidth() || 360);
    const n = fc.t.length;
    const starts = fc.t.map((v) => v * 1000);
    const ends = starts.slice(1).concat([fc.end * 1000]);
    const now = Date.now();
    const t0 = Math.max(starts[0], now - (ends[0] - starts[0]));
    const t1 = Math.min(ends[n - 1], t0 + Number(this._config.hours || 24) * 3600 * 1000);
    const idx = [];
    for (let i = 0; i < n; i++) if (ends[i] > t0 && starts[i] < t1) idx.push(i);
    if (!idx.length) {
      this._empty(container, t.noPlan);
      return;
    }

    const m = { l: 38, r: 38, t: 8, b: 22 };
    const topH = 130;
    const botH = 110;
    const gap = 26;
    const height = m.t + topH + gap + botH + m.b;
    const innerW = width - m.l - m.r;
    const x = (ms) => m.l + ((Math.min(Math.max(ms, t0), t1) - t0) / (t1 - t0)) * innerW;

    // Price scale (ct/kWh)
    const prices = idx.map((i) => fc.p[i] * 100);
    let pMin = Math.min(0, ...prices);
    let pMax = Math.max(...prices);
    if (pMax - pMin < 1) pMax = pMin + 1;
    const pPad = (pMax - pMin) * 0.12;
    pMax += pPad;
    if (pMin < 0) pMin -= pPad;
    const yP = (v) => m.t + topH - ((v - pMin) / (pMax - pMin)) * topH;

    // Power scale (kW) and SoC (%)
    const bTop = m.t + topH + gap;
    const kw = idx.map((i) => Math.max(fc.pv[i] || 0, fc.l[i] || 0));
    const kMax = Math.max(0.2, ...kw) * 1.15;
    const yK = (v) => bTop + botH - (v / kMax) * botH;
    const yS = (v) => bTop + botH - (v / 100) * botH;

    const parts = [];
    // Action bands
    let i0 = 0;
    while (i0 < idx.length) {
      let i1 = i0;
      while (i1 + 1 < idx.length && fc.a[idx[i1 + 1]] === fc.a[idx[i0]]) i1++;
      const code = fc.a[idx[i0]];
      const xa = x(starts[idx[i0]]);
      const xb = x(ends[idx[i1]]);
      parts.push(
        `<rect x="${xa}" y="${m.t}" width="${Math.max(0, xb - xa)}" height="${topH}" fill="${ACTION_COLORS[code] || "#999"}" opacity="${ACTION_OPACITY[code] || 0.2}"/>`,
      );
      i0 = i1 + 1;
    }
    // Grid lines + price axis
    const ticks = niceTicks(pMin, pMax, 4);
    for (const v of ticks) {
      const y = yP(v);
      parts.push(`<line x1="${m.l}" x2="${width - m.r}" y1="${y}" y2="${y}" stroke="var(--divider-color)" stroke-width="1"/>`);
      parts.push(`<text x="${m.l - 6}" y="${y + 4}" text-anchor="end">${fmt(v)}</text>`);
    }
    parts.push(`<text x="${m.l - 6}" y="${m.t - 0}" text-anchor="end" dy="-1">ct</text>`);
    if (pMin < 0) {
      parts.push(`<line x1="${m.l}" x2="${width - m.r}" y1="${yP(0)}" y2="${yP(0)}" stroke="var(--secondary-text-color)" stroke-width="1"/>`);
    }
    // Price step line
    let d = "";
    idx.forEach((i, k) => {
      const y = yP(fc.p[i] * 100);
      d += `${k === 0 ? "M" : "L"}${x(starts[i])},${y}H${x(ends[i])}`;
    });
    parts.push(`<path d="${d}" fill="none" stroke="var(--primary-text-color)" stroke-width="2"/>`);

    // Bottom panel: grid, PV area, load line, SoC line
    for (const v of [0, 50, 100]) {
      const y = yS(v);
      parts.push(`<line x1="${m.l}" x2="${width - m.r}" y1="${y}" y2="${y}" stroke="var(--divider-color)" stroke-width="1"/>`);
      parts.push(`<text x="${width - m.r + 6}" y="${y + 4}" fill="${SOC_COLOR}">${v}%</text>`);
    }
    for (const v of niceTicks(0, kMax, 3)) {
      if (v <= 0) continue;
      parts.push(`<text x="${m.l - 6}" y="${yK(v) + 4}" text-anchor="end">${fmt(v)}</text>`);
    }
    parts.push(`<text x="${m.l - 6}" y="${bTop}" text-anchor="end" dy="-1">kW</text>`);
    let pv = `M${x(starts[idx[0]])},${yK(0)}`;
    idx.forEach((i) => {
      pv += `L${x(starts[i])},${yK(fc.pv[i] || 0)}H${x(ends[i])}`;
    });
    pv += `V${yK(0)}Z`;
    parts.push(`<path d="${pv}" fill="${PV_COLOR}" opacity="0.45"/>`);
    let ld = "";
    idx.forEach((i, k) => {
      ld += `${k === 0 ? "M" : "L"}${x(starts[i])},${yK(fc.l[i] || 0)}H${x(ends[i])}`;
    });
    parts.push(`<path d="${ld}" fill="none" stroke="${LOAD_COLOR}" stroke-width="1.5" stroke-dasharray="4 3"/>`);
    let sd = "";
    idx.forEach((i, k) => {
      sd += `${k === 0 ? "M" : "L"}${x(starts[i])},${yS(fc.s[i])}`;
    });
    const last = idx[idx.length - 1];
    sd += `L${x(ends[last])},${yS(fc.s[last + 1] !== undefined ? fc.s[last + 1] : fc.s[last])}`;
    parts.push(`<path d="${sd}" fill="none" stroke="${SOC_COLOR}" stroke-width="2.5" stroke-linejoin="round"/>`);

    // Time axis
    const fmtTime = this._timeFormat();
    const hourMs = 3600 * 1000;
    const span = (t1 - t0) / hourMs;
    const maxLabels = Math.max(2, Math.floor(innerW / 64));
    const stepH = [1, 2, 3, 4, 6, 12].find((s) => span / s <= maxLabels) || 12;
    let tick = Math.ceil(t0 / hourMs) * hourMs;
    while (tick <= t1) {
      const date = new Date(tick);
      const hour = Number(fmtTime.formatToParts(date).find((p) => p.type === "hour").value);
      if (hour % stepH === 0) {
        const tx = x(tick);
        parts.push(`<line x1="${tx}" x2="${tx}" y1="${height - m.b}" y2="${height - m.b + 4}" stroke="var(--divider-color)"/>`);
        parts.push(`<text x="${tx}" y="${height - 4}" text-anchor="middle">${fmtTime.format(date)}</text>`);
      }
      tick += hourMs;
    }
    // Now marker
    if (now >= t0 && now <= t1) {
      const nx = x(now);
      parts.push(`<line x1="${nx}" x2="${nx}" y1="${m.t}" y2="${height - m.b}" stroke="var(--primary-color, #03a9f4)" stroke-width="1.5" stroke-dasharray="3 3"/>`);
      parts.push(`<text x="${nx + 3}" y="${m.t + 11}" fill="var(--primary-color, #03a9f4)">${t.now}</text>`);
    }
    parts.push(`<line class="hover" x1="0" x2="0" y1="${m.t}" y2="${height - m.b}" stroke="var(--secondary-text-color)" stroke-width="1" visibility="hidden"/>`);
    parts.push(`<rect class="hit" x="${m.l}" y="${m.t}" width="${innerW}" height="${height - m.t - m.b}" fill="transparent"/>`);

    const svgNs = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNs, "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("height", String(height));
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", this._config.title || t.name);
    svg.innerHTML = parts.join("");
    container.insertBefore(svg, container.firstChild);
    this._interact(svg, container, {
      idx, starts, ends, fc, x, t, width, height, m, innerW, t0, t1, fmtTime, topH, gap,
    });
  }

  _interact(svg, container, ctx) {
    const tip = container.querySelector(".tip");
    const hover = svg.querySelector(".hover");
    const hit = svg.querySelector(".hit");
    const show = (evt) => {
      const rect = svg.getBoundingClientRect();
      const px = ((evt.clientX - rect.left) / rect.width) * ctx.width;
      const ms = ctx.t0 + ((px - ctx.m.l) / ctx.innerW) * (ctx.t1 - ctx.t0);
      const i = ctx.idx.find((k) => ctx.starts[k] <= ms && ms < ctx.ends[k]);
      if (i === undefined) return hide();
      const fc = ctx.fc;
      const t = ctx.t;
      hover.setAttribute("x1", px);
      hover.setAttribute("x2", px);
      hover.setAttribute("visibility", "visible");
      const lines = [
        `<b>${ctx.fmtTime.format(new Date(ctx.starts[i]))}–${ctx.fmtTime.format(new Date(ctx.ends[i]))}</b>`,
        `${t.actions[fc.a[i]] || ""}`,
        `${t.price}: ${fmt(fc.p[i] * 100)} ct/kWh`,
        `${t.soc}: ${Math.round(fc.s[i])} → ${Math.round(fc.s[i + 1] !== undefined ? fc.s[i + 1] : fc.s[i])} %`,
        `${t.pv}: ${fmt(fc.pv[i] || 0)} kW · ${t.load}: ${fmt(fc.l[i] || 0)} kW`,
      ];
      tip.innerHTML = lines.join("<br>");
      tip.style.display = "block";
      const cx = (px / ctx.width) * rect.width;
      const left = Math.min(Math.max(0, cx + 12), rect.width - tip.offsetWidth);
      tip.style.left = `${cx + 12 + tip.offsetWidth > rect.width ? Math.max(0, cx - tip.offsetWidth - 12) : left}px`;
      // Keep the tooltip away from the finger: other panel than the pointer.
      const py = ((evt.clientY - rect.top) / rect.height) * ctx.height;
      const inTop = py < ctx.m.t + ctx.topH + ctx.gap / 2;
      tip.style.top = inTop ? `${((ctx.m.t + ctx.topH + ctx.gap) / ctx.height) * rect.height}px` : "8px";
    };
    const hide = () => {
      tip.style.display = "none";
      hover.setAttribute("visibility", "hidden");
    };
    hit.addEventListener("pointermove", show);
    hit.addEventListener("pointerdown", show);
    hit.addEventListener("pointerleave", hide);
  }
}

function niceTicks(min, max, count) {
  const span = max - min;
  if (span <= 0) return [min];
  const raw = span / count;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((f) => f * mag).find((s) => span / s <= count) || 10 * mag;
  const ticks = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) ticks.push(Math.round(v * 1000) / 1000);
  return ticks;
}

function fmt(v) {
  const abs = Math.abs(v);
  const digits = abs >= 10 ? 0 : 1;
  return (Math.round(v * Math.pow(10, digits)) / Math.pow(10, digits)).toString();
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
    this._form.data = this._config;
    this._form.schema = [
      { name: "entity", required: true, selector: { entity: { domain: "sensor", integration: "smart_battery_planner" } } },
      { name: "title", selector: { text: {} } },
      { name: "hours", selector: { number: { min: 6, max: 48, step: 1, mode: "box" } } },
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
