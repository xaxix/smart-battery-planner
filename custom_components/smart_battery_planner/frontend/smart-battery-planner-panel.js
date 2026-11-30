/*
 * Smart Battery Planner sidebar panel: overview and settings of every instance.
 * Settings use the same sections, fields, validation and translations as the
 * options flow (websocket API "smart_battery_planner/*"); no external libraries.
 */
(() => {
const DOMAIN = "smart_battery_planner";
const INTEGRATION_URL = `/config/integrations/integration/${DOMAIN}`;

const TEXT = {
  de: {
    title: "Battery Planner",
    overview: "Übersicht",
    settings: "Einstellungen",
    instance: "Instanz",
    action: "Aktion",
    mode: "Modus",
    soc: "Ladestand",
    source: "Quelle",
    price: "Preis jetzt",
    storedCost: "Kosten gespeicherte Energie",
    storedCostHint: "pro kWh in der Batterie",
    savingsToday: "Ersparnis heute",
    savingsTotal: "Ersparnis gesamt",
    efficiency: "Gemessener Wirkungsgrad",
    assistant: "Anlage & Assistent",
    assistantTitle: "Anlage geändert? Felder neu vorbelegen lassen",
    assistantHint: "Hast du ein Gerät getauscht, eine Mess-Steckdose ergänzt oder eine Integration neu eingerichtet? Der Assistent fragt kurz, wie deine Anlage aufgebaut ist, und schlägt danach für alle Felder passende Entitäten vor – nur von den Geräten, die du angibst. Du prüfst die Vorschläge und speicherst sie.",
    assistantPath: "So geht's: Assistent öffnen → Konfigurieren → Anlage & Assistent.",
    openIntegration: "Assistent öffnen",
    save: "Speichern",
    saving: "Speichert …",
    saved: "Gespeichert – die Integration lädt mit den neuen Einstellungen.",
    noEntries: "Noch keine Instanz eingerichtet. Einstellungen → Geräte & Dienste → Integration hinzufügen → Smart Battery Planner.",
    noCard: "Die Karte ist noch nicht geladen – Seite bitte neu laden.",
    loading: "Lädt …",
    sources: { sensor: "Sensor", fallback: "Zweiter Sensor", estimated: "Geschätzt", stale: "Letzter Wert" },
  },
  en: {
    title: "Battery Planner",
    overview: "Overview",
    settings: "Settings",
    instance: "Instance",
    action: "Action",
    mode: "Mode",
    soc: "State of charge",
    source: "Source",
    price: "Price now",
    storedCost: "Cost of stored energy",
    storedCostHint: "per kWh in the battery",
    savingsToday: "Savings today",
    savingsTotal: "Savings total",
    efficiency: "Measured efficiency",
    assistant: "Installation & assistant",
    assistantTitle: "Installation changed? Pre-fill the fields again",
    assistantHint: "Replaced a device, added a smart plug or set up a new integration? The assistant briefly asks how your installation is built and then suggests matching entities for every field – only from the devices you name. You review the suggestions and save them.",
    assistantPath: "How: Open assistant → Configure → Installation & assistant.",
    openIntegration: "Open assistant",
    save: "Save",
    saving: "Saving …",
    saved: "Saved – the integration reloads with the new settings.",
    noEntries: "No instance set up yet. Settings → Devices & services → Add integration → Smart Battery Planner.",
    noCard: "The card is not loaded yet – please reload the page.",
    loading: "Loading …",
    sources: { sensor: "Sensor", fallback: "Second sensor", estimated: "Estimated", stale: "Last value" },
  },
};

const lang = (hass) => (((hass && (hass.locale?.language || hass.language)) || "en").startsWith("de") ? "de" : "en");

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// ha-form and the selectors are lazy loaded by the frontend; an entities card
// editor pulls them in, so the panel can use them even when opened first.
async function ensureFormElements() {
  if (customElements.get("ha-form")) return;
  try {
    const helpers = await window.loadCardHelpers();
    const card = await helpers.createCardElement({ type: "entities", entities: [] });
    if (card.constructor.getConfigElement) await card.constructor.getConfigElement();
  } catch (e) {
    // fall through: wait a moment for the element below
  }
  await Promise.race([customElements.whenDefined("ha-form"), new Promise((r) => setTimeout(r, 3000))]);
}

class SmartBatteryPlannerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "overview";
    this._entries = null;
    this._entryId = null;
    this._sections = null;
    this._formData = {};
    this._status = {};
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._init();
      return;
    }
    this._updateLive();
  }

  set narrow(value) {
    this._narrow = value;
    const button = this.shadowRoot.querySelector("ha-menu-button");
    if (button) button.narrow = value;
  }

  get _t() {
    return TEXT[lang(this._hass)];
  }

  async _init() {
    this._renderShell();
    await ensureFormElements();
    try {
      await Promise.all([
        this._hass.loadBackendTranslation("options", DOMAIN),
        this._hass.loadBackendTranslation("selector", DOMAIN),
      ]);
    } catch (e) {
      // labels fall back to field names
    }
    const result = await this._hass.callWS({ type: `${DOMAIN}/entries` });
    this._entries = result.entries;
    this._entryId = this._entries.length ? this._entries[0].entry_id : null;
    this._render();
  }

  _localize(key) {
    return (this._hass.localize && this._hass.localize(`component.${DOMAIN}.${key}`)) || "";
  }

  _entry() {
    return (this._entries || []).find((e) => e.entry_id === this._entryId);
  }

  _renderShell() {
    const t = this._t;
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; background: var(--primary-background-color); min-height: 100vh; color: var(--primary-text-color); }
        .toolbar { display: flex; align-items: center; gap: 8px; height: 56px; padding: 0 12px; background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
        .toolbar h1 { font-size: 20px; font-weight: 400; margin: 0; flex: 1; }
        .toolbar select { font: inherit; padding: 4px 8px; border-radius: 6px; border: none; }
        .tabs { display: flex; gap: 4px; padding: 8px 16px 0; max-width: 1100px; margin: 0 auto; }
        .tabs button { font: inherit; padding: 10px 16px; border: none; background: none; color: var(--secondary-text-color); border-bottom: 2px solid transparent; cursor: pointer; }
        .tabs button.active { color: var(--primary-color); border-bottom-color: var(--primary-color); }
        main { max-width: 1100px; margin: 0 auto; padding: 16px; box-sizing: border-box; }
        .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 12px; margin-bottom: 16px; }
        .tile { background: var(--card-background-color); border-radius: 12px; padding: 12px 14px; box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.12)); }
        .tile .label { color: var(--secondary-text-color); font-size: .85em; }
        .tile .value { font-size: 1.35em; margin-top: 4px; }
        .tile .extra { color: var(--secondary-text-color); font-size: .8em; margin-top: 2px; }
        .tile select { font: inherit; margin-top: 6px; width: 100%; padding: 4px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
        .section { background: var(--card-background-color); border-radius: 12px; padding: 16px; margin-bottom: 16px; box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.12)); }
        .section h2 { font-size: 1.2em; font-weight: 500; margin: 0 0 4px; }
        .section .desc { color: var(--secondary-text-color); font-size: .9em; margin-bottom: 12px; }
        .actions { display: flex; align-items: center; gap: 12px; margin-top: 12px; }
        .actions button, .link { font: inherit; padding: 8px 16px; border-radius: 8px; border: none; background: var(--primary-color); color: var(--text-primary-color, #fff); cursor: pointer; text-decoration: none; display: inline-block; }
        .status { font-size: .9em; color: var(--secondary-text-color); }
        .errors { color: var(--error-color, #db4437); font-size: .9em; margin-top: 8px; }
        .hint { background: var(--card-background-color); border-radius: 12px; padding: 16px; margin-top: 16px; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }
        .hint span { flex: 1; min-width: 200px; color: var(--secondary-text-color); }
        .hint-text { flex: 1; min-width: 220px; }
        .hint-text p { margin: 6px 0 0; color: var(--secondary-text-color); }
        .hint-text .path { font-size: .9em; }
      </style>
      <div class="toolbar"><ha-menu-button></ha-menu-button><h1>${esc(t.title)}</h1><span class="picker"></span></div>
      <div class="tabs">
        <button data-tab="overview">${esc(t.overview)}</button>
        <button data-tab="settings">${esc(t.settings)}</button>
      </div>
      <main><div class="status">${esc(t.loading)}</div></main>`;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    menu.hass = this._hass;
    menu.narrow = this._narrow;
    this.shadowRoot.querySelectorAll(".tabs button").forEach((b) =>
      b.addEventListener("click", () => {
        this._tab = b.dataset.tab;
        this._render();
      }),
    );
  }

  _render() {
    const t = this._t;
    this.shadowRoot.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("active", b.dataset.tab === this._tab));
    this._renderPicker();
    const main = this.shadowRoot.querySelector("main");
    if (!this._entries) return;
    if (!this._entries.length) {
      main.innerHTML = `<div class="hint"><span>${esc(t.noEntries)}</span></div>`;
      return;
    }
    if (this._tab === "overview") this._renderOverview(main);
    else this._renderSettings(main);
  }

  _renderPicker() {
    const holder = this.shadowRoot.querySelector(".picker");
    if (!this._entries || this._entries.length < 2) {
      holder.innerHTML = "";
      return;
    }
    holder.innerHTML = `<select aria-label="${esc(this._t.instance)}">${this._entries
      .map((e) => `<option value="${esc(e.entry_id)}" ${e.entry_id === this._entryId ? "selected" : ""}>${esc(e.title)}</option>`)
      .join("")}</select>`;
    holder.querySelector("select").addEventListener("change", (ev) => {
      this._entryId = ev.target.value;
      this._sections = null;
      this._render();
    });
  }

  // ---- overview -------------------------------------------------------------

  _renderOverview(main) {
    const t = this._t;
    main.innerHTML = `<div class="tiles"></div><div class="card"></div>
      <div class="hint"><div class="hint-text"><strong>${esc(t.assistantTitle)}</strong><p>${esc(t.assistantHint)}</p><p class="path">${esc(t.assistantPath)}</p></div><a class="link" href="${INTEGRATION_URL}">${esc(t.openIntegration)}</a></div>`;
    main.querySelector(".link").addEventListener("click", (ev) => {
      ev.preventDefault();
      history.pushState(null, "", INTEGRATION_URL);
      window.dispatchEvent(new CustomEvent("location-changed"));
    });
    const holder = main.querySelector(".card");
    const entry = this._entry();
    if (customElements.get("smart-battery-planner-card") && entry.action) {
      const card = document.createElement("smart-battery-planner-card");
      card.setConfig({ entity: entry.action });
      card.hass = this._hass;
      holder.appendChild(card);
      this._card = card;
    } else {
      holder.innerHTML = `<div class="hint"><span>${esc(t.noCard)}</span></div>`;
      this._card = null;
    }
    this._renderTiles();
  }

  _format(entityId) {
    const state = entityId && this._hass.states[entityId];
    if (!state) return "–";
    if (this._hass.formatEntityState) return this._hass.formatEntityState(state);
    const unit = state.attributes.unit_of_measurement;
    return unit ? `${state.state} ${unit}` : state.state;
  }

  _renderTiles() {
    const tiles = this.shadowRoot.querySelector(".tiles");
    if (!tiles) return;
    const t = this._t;
    const e = this._entry();
    const soc = e.soc && this._hass.states[e.soc];
    const source = soc && soc.attributes.source;
    const tile = (label, value, extra = "") =>
      `<div class="tile"><div class="label">${esc(label)}</div><div class="value">${esc(value)}</div>${extra ? `<div class="extra">${esc(extra)}</div>` : ""}</div>`;
    tiles.innerHTML = [
      tile(t.action, this._format(e.action)),
      `<div class="tile mode"><div class="label">${esc(t.mode)}</div></div>`,
      tile(t.soc, this._format(e.soc), source ? `${t.source}: ${t.sources[source] || source}` : ""),
      tile(t.price, this._format(e.current_price)),
      tile(t.storedCost, this._format(e.stored_cost), t.storedCostHint),
      tile(t.savingsToday, this._format(e.savings_today)),
      tile(t.savingsTotal, this._format(e.savings_total)),
      tile(t.efficiency, this._format(e.efficiency)),
    ].join("");
    this._renderModeSelect(tiles.querySelector(".mode"));
  }

  _renderModeSelect(holder) {
    const entityId = this._entry().mode;
    const state = entityId && this._hass.states[entityId];
    if (!state) return;
    const label = (option) =>
      (this._hass.formatEntityState && this._hass.formatEntityState(state, option)) || option;
    const select = document.createElement("select");
    select.innerHTML = (state.attributes.options || [])
      .map((o) => `<option value="${esc(o)}" ${o === state.state ? "selected" : ""}>${esc(label(o))}</option>`)
      .join("");
    select.addEventListener("change", () =>
      this._hass.callService("select", "select_option", { entity_id: entityId, option: select.value }),
    );
    holder.appendChild(select);
  }

  _updateLive() {
    if (this._card) this._card.hass = this._hass;
    if (this._tab === "overview" && !this.shadowRoot.activeElement) this._renderTiles();
    this.shadowRoot.querySelectorAll("ha-form").forEach((form) => {
      form.hass = this._hass;
    });
  }

  // ---- settings -------------------------------------------------------------

  async _renderSettings(main) {
    const t = this._t;
    if (!this._sections) {
      main.innerHTML = `<div class="status">${esc(t.loading)}</div>`;
      const result = await this._hass.callWS({ type: `${DOMAIN}/settings`, entry_id: this._entryId });
      this._sections = result.sections;
      this._formData = Object.fromEntries(this._sections.map((s) => [s.name, s.data]));
    }
    main.innerHTML = "";
    for (const section of this._sections) main.appendChild(this._sectionCard(section));
  }

  _sectionCard(section) {
    const t = this._t;
    const step = `options.step.${section.name}`;
    const card = document.createElement("div");
    card.className = "section";
    const description = this._localize(`${step}.description`).replace(/\{[^}]+\}/g, "–");
    card.innerHTML = `<h2>${esc(this._localize(`${step}.title`) || section.name)}</h2>
      ${description ? `<div class="desc">${esc(description)}</div>` : ""}
      <div class="form"></div><div class="errors"></div>
      <div class="actions"><button>${esc(t.save)}</button><span class="status"></span></div>`;
    const form = document.createElement("ha-form");
    form.computeLabel = (schema, _data, options) => this._label(step, schema, options, "data");
    form.computeHelper = (schema, options) => this._label(step, schema, options, "data_description");
    form.localizeValue = (key) => this._localize(`selector.${key}`);
    form.hass = this._hass;
    form.schema = section.schema;
    form.data = this._formData[section.name];
    form.addEventListener("value-changed", (ev) => {
      this._formData[section.name] = ev.detail.value;
      form.data = ev.detail.value;
    });
    card.querySelector(".form").appendChild(form);
    card.querySelector("button").addEventListener("click", () => this._save(section, card));
    return card;
  }

  _label(step, schema, options, kind) {
    const path = (options && options.path) || [];
    if (schema.type === "expandable") {
      return kind === "data" ? this._localize(`${step}.sections.${schema.name}.name`) || schema.name : "";
    }
    const key = path.length ? `${step}.sections.${path[0]}.${kind}.${schema.name}` : `${step}.${kind}.${schema.name}`;
    return this._localize(key) || (kind === "data" ? schema.name : "");
  }

  async _save(section, card) {
    const t = this._t;
    const status = card.querySelector(".status");
    const errors = card.querySelector(".errors");
    status.textContent = t.saving;
    errors.textContent = "";
    const result = await this._hass.callWS({
      type: `${DOMAIN}/save`,
      entry_id: this._entryId,
      section: section.name,
      data: this._formData[section.name],
    });
    const codes = Object.entries(result.errors || {});
    if (codes.length) {
      status.textContent = "";
      errors.innerHTML = codes
        .map(([field, code]) => esc(this._localize(`options.error.${code}`) || `${field}: ${code}`))
        .join("<br>");
      return;
    }
    status.textContent = t.saved;
    this._sections = null; // reload values (e.g. mode option mapping) on next visit
  }
}

if (!customElements.get("smart-battery-planner-panel")) {
  customElements.define("smart-battery-planner-panel", SmartBatteryPlannerPanel);
}
})();
