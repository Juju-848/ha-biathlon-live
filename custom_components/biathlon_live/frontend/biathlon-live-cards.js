/*
 * Biathlon Live – cartes de tableau de bord.
 * Chargées automatiquement par l'intégration biathlon_live (aucune ressource à ajouter).
 *
 *   custom:biathlon-stage-card      Étape à venir / en cours : compte à rebours et horaires des courses
 *   custom:biathlon-standings-card  Classement général hommes / femmes : podium, Français, athlètes suivis
 *   custom:biathlon-calendar-card   Étapes de la saison, Championnats du monde compris
 */

const CARDS_VERSION = "0.1.7";

// Home Assistant remplace le registre des éléments (window.customElements) à son démarrage.
// Une carte déclarée avant ce moment lui reste inconnue (« Erreur de configuration »).
await customElements.whenDefined("home-assistant");

const CALENDAR = "sensor.biathlon_etapes_restantes";
const NEXT_STAGE = "sensor.biathlon_prochaine_etape";

// Mention demandée par l'IBU, avec un lien vers la page d'origine
const STANDINGS_LINK = (text) =>
  `<a class="source" style="text-align:center" href="https://www.biathlonworld.com/standings" target="_blank" rel="noopener">${text}</a>`;
const SOURCE = `<a class="source" href="https://www.biathlonworld.com/calendar" target="_blank" rel="noopener">Source: IBU Datacenter</a>`;

/* ------------------------------------------------------------------ outils */

const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const flagUrl = (iso, w = 80) => `https://flagcdn.com/w${w}/${String(iso).toLowerCase()}.png`;
const flagImg = (iso, w) => (iso ? `<img class="flag" src="${esc(flagUrl(iso, w))}" alt="${esc(iso)}">` : "");

const lang = (hass) => hass?.locale?.language || hass?.language || "fr";

function tz(hass) {
  // Respecte le réglage « fuseau du serveur / du navigateur » de l'utilisateur
  const choice = hass?.locale?.time_zone;
  if (choice === "local" || choice === "browser") return undefined;
  return hass?.config?.time_zone || undefined;
}

const fmt = (hass, date, opts) => new Intl.DateTimeFormat(lang(hass), { timeZone: tz(hass), ...opts }).format(date);
const time = (hass, d) => fmt(hass, d, { hour: "2-digit", minute: "2-digit" });
const dayShort = (hass, d) => fmt(hass, d, { weekday: "short", day: "numeric" });
const dayLong = (hass, d) => fmt(hass, d, { weekday: "long", day: "numeric", month: "long" });
const dayKey = (hass, d) => fmt(hass, d, { year: "numeric", month: "numeric", day: "numeric" });

function dateRange(hass, a, b) {
  const end = fmt(hass, b, { day: "numeric", month: "short" });
  if (dayKey(hass, a) === dayKey(hass, b)) return end;
  if (fmt(hass, a, { month: "numeric" }) === fmt(hass, b, { month: "numeric" })) return `${fmt(hass, a, { day: "numeric" })}–${end}`;
  return `${fmt(hass, a, { day: "numeric", month: "short" })} – ${end}`;
}

function countdown(target, now) {
  const min = Math.max(0, Math.floor((target - now) / 60000));
  return { d: Math.floor(min / 1440), h: Math.floor((min % 1440) / 60), m: min % 60 };
}

/* « J-3 » se compte en jours du calendrier ; le jour même, en heures et minutes */
function countdownShort(hass, target, now) {
  const midnight = (d) => {
    const p = Object.fromEntries(new Intl.DateTimeFormat("en", { timeZone: tz(hass), year: "numeric", month: "numeric", day: "numeric" }).formatToParts(d).map((x) => [x.type, x.value]));
    return Date.UTC(p.year, p.month - 1, p.day);
  };
  const days = (midnight(target) - midnight(now)) / 86400000;
  if (days > 0) return `J-${days}`;
  const c = countdown(target, now);
  return c.h ? `${c.h} h ${String(c.m).padStart(2, "0")}` : `${c.m} min`;
}

const ordinal = (n, cat) => (n === 1 ? (cat === "femmes" ? "1re" : "1er") : `${n}e`);

/* Étapes du calendrier, avec de vraies dates */
function stagesOf(hass) {
  const st = hass.states[CALENDAR];
  return (st?.attributes.calendrier || []).map((e, i) => ({
    ...e,
    key: String(i),
    start: new Date(e.debut),
    end: new Date(e.fin),
    races: (e.courses || []).map((c) => ({ ...c, start: new Date(c.debut), end: new Date(c.fin) })),
  }));
}

const KIND = { mondiaux: "Championnats du monde", jeux: "Jeux olympiques" };

/* ------------------------------------------------------------------ styles communs */

const BASE_CSS = `
  :host {
    --bia-accent: var(--biathlon-accent-color, #1476d4);
    --bia-text: var(--primary-text-color);
    --bia-muted: var(--secondary-text-color);
    --bia-surface: color-mix(in srgb, var(--primary-text-color) 5%, transparent);
    --bia-surface-2: color-mix(in srgb, var(--primary-text-color) 9%, transparent);
    --bia-line: var(--divider-color, color-mix(in srgb, var(--primary-text-color) 12%, transparent));
    display: block;
  }
  ha-card { overflow: hidden; container-type: inline-size; }
  .clickable { cursor: pointer; }
  .clickable:focus-visible, .btn:focus-visible, .tab:focus-visible { outline: 2px solid var(--bia-accent); outline-offset: -2px; }
  .eyebrow { font-size: 11px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--bia-muted); }
  .pill {
    display: inline-flex; align-items: center; gap: 4px; white-space: nowrap;
    font-size: 11px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase;
    padding: 2px 8px; border-radius: 999px; background: var(--bia-surface-2); color: var(--bia-text);
  }
  .pill.live { background: #15803d; color: #fff; }
  .pill.live::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: #fff; animation: blink 1.2s infinite; }
  @keyframes blink { 50% { opacity: .25; } }
  @media (prefers-reduced-motion: reduce) { .pill.live::before { animation: none; } .chev { transition: none; } }
  .flag { width: 28px; height: 19px; object-fit: cover; border-radius: 3px; flex: none;
    box-shadow: 0 0 0 1px color-mix(in srgb, var(--primary-text-color) 15%, transparent); }
  .tabular { font-variant-numeric: tabular-nums; }
  .empty { padding: 24px 16px; text-align: center; color: var(--bia-muted); }
  .chev { transition: transform .2s; color: var(--bia-muted); --mdc-icon-size: 20px; }
  .open > .chev { transform: rotate(180deg); }
  .head { padding: 14px 16px 8px; }
  .head h3 { margin: 0 0 2px; font-size: 18px; line-height: 1.2; font-weight: 800; text-transform: uppercase; color: var(--bia-text); }
  .source { display: block; padding: 4px 16px 10px; text-align: right; font-size: 11px; color: var(--bia-muted); }
  .footer { display: flex; justify-content: center; padding: 4px 0 10px; }
  .btn {
    font: inherit; font-size: 13px; font-weight: 600; color: var(--bia-accent);
    background: none; border: 0; padding: 8px 12px; border-radius: 8px; cursor: pointer;
  }
  .btn:hover { background: var(--bia-surface); }
`;

/* ------------------------------------------------------------------ base des cartes */

class BiathlonCardBase extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._open = new Set();
  }

  setConfig(config) {
    if (!config) throw new Error("Configuration invalide");
    this._config = { affichage: "complet", on_click: "deplier", ...config };
    this._expanded = this._config.affichage !== "compact";
    this._render();
  }

  _entityIds() {
    return [CALENDAR];
  }

  set hass(hass) {
    this._hass = hass;
    const sig = [...this._entityIds().map((id) => hass.states[id]), hass.locale];
    if (this._sig && sig.every((v, i) => v === this._sig[i])) return;
    this._sig = sig;
    this._render();
  }

  connectedCallback() {
    // Compte à rebours et course en cours : vérification chaque minute
    this._timer = setInterval(() => this._render(), 60000);
    this._render();
  }

  disconnectedCallback() {
    clearInterval(this._timer);
  }

  getCardSize() {
    return this._expanded ? 7 : 2;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  _toggle(key) {
    if (!this._open.delete(key)) this._open.add(key);
  }

  /* Clic soumis à l'option « Action au clic » */
  _click(entityId, toggle) {
    if (this._config.on_click === "aucun") return;
    if (this._config.on_click === "plus_d_infos") {
      this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
      return;
    }
    toggle();
  }

  _action(kind, arg, entityId) {
    if (kind === "card") this._click(entityId, () => (this._expanded = !this._expanded));
    else if (kind === "row") this._click(entityId, () => this._toggle(arg));
    else if (kind === "toggle") this._toggle(arg);
    else if (kind === "all") this._showAll = !this._showAll;
    else if (kind === "tab") {
      this._tab = arg;
      this._showAll = false;
    }
    this._render();
  }

  _bind() {
    this.shadowRoot.querySelectorAll("[data-action]").forEach((el) => {
      const run = (ev) => {
        ev.stopPropagation();
        const [kind, arg] = el.dataset.action.split(":");
        this._action(kind, arg, el.dataset.entity);
      };
      el.addEventListener("click", run);
      if (el.tagName !== "BUTTON") {
        el.addEventListener("keydown", (ev) => {
          if (ev.key !== "Enter" && ev.key !== " ") return;
          ev.preventDefault();
          run(ev);
        });
      }
    });
    // Photo absente chez l'IBU : on laisse l'icône placée derrière
    this.shadowRoot.querySelectorAll(".avatar img").forEach((img) => img.addEventListener("error", () => img.remove()));
  }

  _render() {
    if (!this._config || !this._hass) return;
    const html = `<style>${BASE_CSS}${this.constructor.css}</style>${this._html(new Date())}`;
    if (html === this._last) return;
    this._last = html;
    const focused = this.shadowRoot.activeElement?.dataset.action;
    this.shadowRoot.innerHTML = html;
    this._bind();
    if (focused) this.shadowRoot.querySelector(`[data-action="${CSS.escape(focused)}"]`)?.focus();
  }
}

/* ================================================================== CARTE ÉTAPE */

const MOUNTAINS = `<svg class="bg" viewBox="0 0 600 200" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
  <path d="M0 200V128l70-52 46 34 78-78 62 58 44-30 72 66 58-44 82 62 88-58v114z" fill="#fff" opacity=".07"/>
  <path d="M194 32l62 58-26-8-18 16-20-22-24 12-20 2z" fill="#fff" opacity=".16"/>
  <path d="M0 200v-34l96-34 90 36 108-42 96 40 92-30 118 38v26z" fill="#fff" opacity=".1"/>
</svg>`;

class BiathlonStageCard extends BiathlonCardBase {
  static getStubConfig() {
    return { affichage: "complet" };
  }

  static getConfigElement() {
    return document.createElement("biathlon-stage-card-editor");
  }

  static css = `
    .hero { position: relative; color: #fff; padding: 16px; display: grid; gap: 14px;
      background: linear-gradient(150deg, #071a33 0%, #0d3460 62%, color-mix(in srgb, var(--bia-accent) 75%, #0d3460) 130%); }
    .hero .bg { position: absolute; inset: 0; width: 100%; height: 100%; }
    .hero > div { position: relative; min-width: 0; }
    .top { display: flex; gap: 6px; flex-wrap: wrap; }
    .hero .pill { background: rgba(255,255,255,.17); color: #fff; }
    .hero .pill.gold { background: #f5c542; color: #1d1600; }
    .hero .pill.live { background: #15803d; }
    .title { display: flex; align-items: center; gap: 10px; margin-top: 10px; }
    .title .flag { width: 40px; height: 27px; box-shadow: 0 0 0 1px rgba(255,255,255,.25); }
    .title h2 { margin: 0; font-size: 25px; line-height: 1.1; font-weight: 800; letter-spacing: -.01em; text-transform: uppercase; overflow-wrap: anywhere; }
    .sub { font-size: 14px; opacity: .85; margin-top: 4px; }
    .upnext small { display: block; font-size: 11px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; opacity: .75; }
    .upnext .race { font-size: 18px; font-weight: 800; margin-top: 2px; }
    .upnext .when { font-size: 14px; opacity: .85; }
    .count { display: flex; gap: 6px; margin-top: 8px; }
    .count div { background: rgba(255,255,255,.13); border-radius: 8px; padding: 4px 6px; text-align: center; flex: 1; min-width: 0; max-width: 72px; }
    .count b { display: block; font-size: 22px; line-height: 1.15; }
    .count span { font-size: 10px; letter-spacing: .08em; text-transform: uppercase; opacity: .8; }
    .targets { display: flex; align-items: center; flex-wrap: wrap; gap: 7px; margin-top: 12px; font-size: 12px; }
    .targets i { width: 16px; height: 16px; border-radius: 50%; background: #05080d; box-shadow: 0 0 0 2px rgba(255,255,255,.65); }
    .targets i.hit { background: #fff; }
    .targets i.now { background: #22c55e; }
    .targets span { opacity: .85; margin-left: 3px; }
    .toggle { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 12px 16px; }
    .toggle:hover { background: var(--bia-surface); }
    .toggle .hint { color: var(--bia-text); font-size: 14px; margin-top: 2px; }
    .races { padding: 0 0 10px; }
    .day { padding: 10px 16px 4px; }
    .race-row { display: grid; grid-template-columns: 54px 1fr auto; gap: 10px; align-items: center; padding: 7px 16px; color: var(--bia-text); }
    .race-row b { font-weight: 700; }
    .race-row.nxt { border-left: 3px solid var(--bia-accent); padding-left: 13px; font-weight: 700; }
    .race-row.done { color: var(--bia-muted); }
    .race-row.done .n { text-decoration: line-through; }
    .note { padding: 12px 16px; color: var(--bia-muted); font-size: 13px; }
    .compact { display: flex; align-items: center; gap: 12px; padding: 12px 14px; }
    .compact .grow { flex: 1; min-width: 0; }
    .compact .name { font-weight: 800; text-transform: uppercase; color: var(--bia-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .compact .meta { font-size: 13px; color: var(--bia-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .compact .right { text-align: right; flex: none; }
    .compact .big { font-size: 22px; font-weight: 800; color: var(--bia-accent); line-height: 1.1; }
    @container (min-width: 460px) {
      .hero { grid-template-columns: 1.15fr 1fr; align-items: center; padding: 22px; gap: 22px; }
      .title h2 { font-size: 31px; }
      .upnext { background: rgba(5,12,24,.42); border-radius: 12px; padding: 14px 16px; }
      .races { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); }
    }
  `;

  _html(now) {
    const stages = stagesOf(this._hass);
    const e = stages.find((x) => x.end > now);
    if (!e) return `<ha-card><div class="empty">Aucune étape à venir pour le moment.</div></ha-card>`;
    const live = e.races.find((r) => r.start <= now && now < r.end);
    const next = e.races.find((r) => r.start > now);
    return `<ha-card>${this._expanded ? this._full(e, stages, live, next, now) : this._compact(e, live, next, now)}${SOURCE}</ha-card>`;
  }

  _label(e, total) {
    return KIND[e.type] || `Étape ${e.manche ?? ""}${total ? `/${total}` : ""}`;
  }

  _compact(e, live, next, now) {
    const h = this._hass;
    const race = live || next;
    const target = race ? race.start : e.start;
    const right = live
      ? `<span class="pill live">En cours</span>`
      : `<div class="big tabular">${countdownShort(h, target, now)}</div><div class="meta">${dayShort(h, target)} · ${time(h, target)}</div>`;
    return `<div class="compact clickable" tabindex="0" role="button" aria-expanded="false" data-action="card" data-entity="${NEXT_STAGE}">
      ${flagImg(e.pays_iso)}
      <div class="grow">
        <div class="eyebrow">${esc(this._label(e))}</div>
        <div class="name">${esc(e.lieu)}</div>
        <div class="meta">${race ? esc(race.nom) : dateRange(h, e.start, e.end)}</div>
      </div>
      <div class="right">${right}</div>
    </div>`;
  }

  _full(e, stages, live, next, now) {
    const h = this._hass;
    const total = stages.filter((x) => x.type === "coupe_du_monde").length;
    const running = e.start <= now;
    const done = e.races.filter((r) => r.end <= now).length;

    let up = "";
    if (live) {
      up = `<span class="pill live">En cours</span><div class="race">${esc(live.nom)}</div><div class="when">Départ à ${time(h, live.start)}</div>`;
    } else {
      const target = next ? next.start : e.start;
      const c = countdown(target, now);
      up = `<small>${next ? (done ? "Prochaine course" : "Première course") : "Début de l'étape"}</small>
        ${next ? `<div class="race">${esc(next.nom)}</div>` : ""}
        <div class="when">${dayLong(h, target)}${next ? ` · ${time(h, target)}` : ""}</div>
        <div class="count tabular"><div><b>${c.d}</b><span>${c.d > 1 ? "jours" : "jour"}</span></div><div><b>${c.h}</b><span>h</span></div><div><b>${c.m}</b><span>min</span></div></div>`;
    }

    // Une cible par course : blanche = courue, comme une cible touchée
    const targets = e.races.length
      ? `<div class="targets">${e.races.map((r) => `<i class="${r === live ? "now" : r.end <= now ? "hit" : ""}"></i>`).join("")}<span>${
          running ? `${done}/${e.races.length} courses` : `${e.races.length} courses`
        }</span></div>`
      : "";

    const clickable = this._config.affichage === "compact" || this._config.on_click === "plus_d_infos";
    return `<div class="hero ${clickable ? "clickable" : ""}" ${clickable ? `tabindex="0" role="button" data-action="card" data-entity="${NEXT_STAGE}"` : ""}>
        ${MOUNTAINS}
        <div>
          <div class="top">
            <span class="pill ${KIND[e.type] ? "gold" : ""}">${esc(this._label(e, total))}</span>
            <span class="pill">${dateRange(h, e.start, e.end)} ${fmt(h, e.end, { year: "numeric" })}</span>
          </div>
          <div class="title">${flagImg(e.pays_iso)}<h2>${esc(e.lieu)}</h2></div>
          <div class="sub">${esc(e.pays || "")}</div>
          ${targets}
        </div>
        <div class="upnext">${up}</div>
      </div>${this._schedule(e, live, next, now)}`;
  }

  _schedule(e, live, next, now) {
    const h = this._hass;
    const mode = this._config.horaires || "replie";
    if (mode === "masque") return "";
    if (!e.races.length) return `<div class="note">Horaires des courses pas encore disponibles.</div>`;
    const open = mode === "deplie" || this._open.has("horaires");
    const days = new Map();
    e.races.forEach((r) => days.set(dayKey(h, r.start), [...(days.get(dayKey(h, r.start)) || []), r]));
    const toggle =
      mode === "deplie"
        ? ""
        : `<div class="toggle clickable ${open ? "open" : ""}" tabindex="0" role="button" aria-expanded="${open}" data-action="toggle:horaires">
            <div><div class="eyebrow">Horaires des courses</div>${open ? "" : `<div class="hint">${e.races.length} courses sur ${days.size} jour${days.size > 1 ? "s" : ""}</div>`}</div>
            <ha-icon class="chev" icon="mdi:chevron-down"></ha-icon></div>`;
    if (!open) return toggle;
    return `${toggle}<div class="races">${[...days.values()]
      .map(
        (list) => `<div><div class="day eyebrow">${esc(dayLong(h, list[0].start))}</div>${list
          .map(
            (r) => `<div class="race-row ${r.end <= now ? "done" : ""} ${r === (live || next) ? "nxt" : ""}">
              <b class="tabular">${time(h, r.start)}</b><span class="n">${esc(r.nom)}</span>${r === live ? `<span class="pill live">En cours</span>` : ""}</div>`
          )
          .join("")}</div>`
      )
      .join("")}</div>`;
  }
}

/* ================================================================== CARTE CLASSEMENT */

// Points par discipline : absents des pages publiques de l'IBU
const hasDetails = (r) => Object.keys(r.disciplines || {}).length > 0;

const TABS = { hommes: "Hommes", femmes: "Femmes" };
const DISCIPLINES = { SP: "Sprint", PU: "Poursuite", IN: "Individuel", MS: "Mass start" };
const standingsId = (cat) => `sensor.biathlon_classement_${cat}`;
const followIds = (cat) => [1, 2, 3].map((i) => `select.biathlon_suivi_${cat}_${i}`);

class BiathlonStandingsCard extends BiathlonCardBase {
  static getStubConfig() {
    return { affichage: "complet", categorie: "les_deux", nationalites: ["FRA"] };
  }

  static getConfigElement() {
    return document.createElement("biathlon-standings-card-editor");
  }

  static css = `
    .bar { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
    .bar .head { flex: 1; min-width: 0; }
    .tabs { display: flex; gap: 2px; margin: 14px 16px 0 0; padding: 3px; border-radius: 999px; background: var(--bia-surface-2); flex: none; }
    .tab { font: inherit; font-size: 13px; font-weight: 700; border: 0; border-radius: 999px; padding: 6px 12px; cursor: pointer; background: none; color: var(--bia-text); }
    .tab[aria-selected="true"] { background: var(--bia-accent); color: #fff; }
    .g { --medal: #f0b90b; } .s { --medal: #aeb8c2; } .b { --medal: #cd8245; }
    .podium { display: grid; grid-template-columns: 1fr 1.15fr 1fr; align-items: end; gap: 8px; padding: 8px 12px 0; max-width: 560px; margin: 0 auto; }
    .step { display: flex; flex-direction: column; align-items: center; text-align: center; min-width: 0; }
    .avatar { position: relative; border-radius: 50%; overflow: hidden; flex: none; width: 40px; height: 40px;
      background: linear-gradient(160deg, #dbe7f3, #8fa9c4); box-shadow: 0 0 0 2px var(--medal, var(--bia-line)); }
    .avatar ha-icon { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; color: #34506d; }
    .avatar img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; transform: scale(1.3); transform-origin: 50% 25%; }
    .avatar img.ready { background: linear-gradient(160deg, #dbe7f3, #8fa9c4); }
    .step .avatar { width: 74px; height: 74px; margin: 8px 0 10px; box-shadow: 0 0 0 4px var(--medal); }
    .step.g .avatar { width: 98px; height: 98px; }
    .step .avatar ha-icon { --mdc-icon-size: 48px; }
    .nm { font-size: 12px; color: var(--bia-muted); line-height: 1.2; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .step .ln { font-size: 14px; font-weight: 800; text-transform: uppercase; color: var(--bia-text); line-height: 1.2; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .step .pts { display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--bia-muted); margin: 4px 0 8px; }
    .step .pts .flag { width: 18px; height: 12px; }
    .block { width: 100%; border-radius: 10px 10px 0 0; color: #1c1503; font-weight: 900; font-size: 22px; line-height: 1; padding-top: 9px; box-sizing: border-box;
      background: linear-gradient(180deg, color-mix(in srgb, var(--medal) 80%, #fff), var(--medal)); }
    .step.g .block { height: 64px; } .step.s .block { height: 48px; } .step.b .block { height: 36px; }
    .rows { border-top: 1px solid var(--bia-line); }
    .row { display: grid; grid-template-columns: 30px 40px 1fr auto; gap: 10px; align-items: center; padding: 8px 16px; border-bottom: 1px solid var(--bia-line); }
    .rows .row:last-child { border-bottom: 0; }
    .row .pos { font-size: 18px; font-weight: 900; color: var(--bia-text); text-align: center; }
    .row .who { min-width: 0; }
    .row .who .ln { font-weight: 800; color: var(--bia-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .row .who .na { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--bia-muted); margin-top: 2px; }
    .row .who .flag { width: 18px; height: 12px; }
    .row .score { text-align: right; }
    .row .score b { display: block; font-size: 17px; color: var(--bia-text); }
    .row .score small { color: var(--bia-muted); }
    .row.fav { background: var(--bia-surface); }
    .row.solo { display: block; }
    .solo .t { font-weight: 700; color: var(--bia-text); }
    .details { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; padding-top: 6px; }
    .details div { background: var(--bia-surface-2); border-radius: 8px; padding: 6px 2px; text-align: center; min-width: 0; }
    .details b { display: block; color: var(--bia-text); font-size: 16px; }
    .details small { display: block; color: var(--bia-muted); font-size: 11px; }
    @container (max-width: 340px) { .bar { flex-direction: column; gap: 0; } .tabs { margin: 0 16px 6px; } }
    @container (min-width: 460px) {
      .podium { padding: 8px 24px 0; gap: 14px; }
      .step .avatar { width: 94px; height: 94px; }
      .step.g .avatar { width: 122px; height: 122px; }
      .step .ln { font-size: 17px; }
    }
  `;

  _entityIds() {
    return [CALENDAR, ...Object.keys(TABS).flatMap((c) => [standingsId(c), ...followIds(c)])];
  }

  _avatar(r) {
    return `<div class="avatar"><ha-icon icon="mdi:account"></ha-icon>${
      r.photo ? `<img class="ready" src="${esc(r.photo)}" alt="" loading="lazy">` : ""
    }</div>`;
  }

  _details(r, cat) {
    return `<div class="details">${Object.entries(DISCIPLINES)
      .map(([code, label]) => {
        const d = r.disciplines?.[code];
        return `<div><b class="tabular">${d?.position ? ordinal(d.position, cat) : "–"}</b><small>${label}</small><small class="tabular">${d ? `${esc(d.points)} pts` : "&nbsp;"}</small></div>`;
      })
      .join("")}</div>`;
  }

  _key(r, cat) {
    return `${cat}-${r.nom}`;
  }

  _attrs(r, cat) {
    if (!hasDetails(r)) return "";
    const key = this._key(r, cat);
    return `tabindex="0" role="button" aria-expanded="${this._open.has(key)}" data-action="row:${esc(key)}" data-entity="${standingsId(cat)}"`;
  }

  _podium(rows, cat) {
    const steps = [[rows[1], "s"], [rows[0], "g"], [rows[2], "b"]];
    return `<div class="podium">${steps
      .map(([r, cls]) =>
        !r
          ? "<div></div>"
          : `<div class="step ${cls} ${hasDetails(r) ? "clickable" : ""}" ${this._attrs(r, cat)}>
          ${this._avatar(r)}
          <div class="nm">${esc(r.prenom)}</div>
          <div class="ln">${esc(r.nom_famille || r.nom)}</div>
          <div class="pts tabular">${flagImg(r.pays_iso, 40)}${esc(r.points)} pts</div>
          <div class="block">${esc(r.position)}</div>
        </div>`
      )
      .join("")}</div>${rows
      .slice(0, 3)
      .filter((r) => hasDetails(r) && this._open.has(this._key(r, cat)))
      .map((r) => `<div class="row solo"><span class="t">${esc(r.nom)}</span>${this._details(r, cat)}</div>`)
      .join("")}`;
  }

  _row(r, cat, fav) {
    const open = hasDetails(r) && this._open.has(this._key(r, cat));
    const medal = { 1: "g", 2: "s", 3: "b" }[r.position] || "";
    return `<div class="row ${fav ? "fav" : ""} ${medal} ${hasDetails(r) ? "clickable" : ""}" ${this._attrs(r, cat)}>
      <div class="pos tabular">${esc(r.position)}</div>
      ${this._avatar(r)}
      <div class="who"><div class="ln">${esc(r.nom)}</div><div class="na">${flagImg(r.pays_iso, 40)}${esc(r.pays)}</div></div>
      <div class="score"><b class="tabular">${esc(r.points)}</b><small class="tabular">${r.ecart_leader ? `-${esc(r.ecart_leader)}` : "pts"}</small></div>
      ${open ? this._details(r, cat) : ""}
    </div>`;
  }

  _html() {
    const h = this._hass;
    const both = !TABS[this._config.categorie];
    const cat = both ? this._tab || "hommes" : this._config.categorie;
    const st = h.states[standingsId(cat)];
    const a = st?.attributes || {};
    const rows = a.classement || [];

    const tabs = both
      ? `<div class="tabs" role="tablist">${Object.entries(TABS)
          .map(([k, label]) => `<button class="tab" role="tab" aria-selected="${k === cat}" data-action="tab:${k}">${label}</button>`)
          .join("")}</div>`
      : "";
    const first = a.saison_precedente && stagesOf(h)[0];
    const subtitle = first
      ? `Nouvelle saison le ${fmt(h, first.start, { day: "numeric", month: "long" })}`
      : `${both ? "" : `${TABS[cat]} · `}Saison ${a.saison || h.states[CALENDAR]?.attributes.saison || ""}`;
    const head = `<div class="bar"><div class="head clickable" tabindex="0" role="button" aria-expanded="${this._expanded}" data-action="card" data-entity="${standingsId(cat)}">
        <h3>${a.saison_precedente ? `Classement final ${esc(a.saison)}` : "Classement général"}</h3><span class="eyebrow">${esc(subtitle)}</span>
      </div>${tabs}</div>`;
    if (!rows.length) return `<ha-card>${head}<div class="empty">Points indisponibles ici pour le moment.<br>${STANDINGS_LINK("Voir le classement sur le site de l'IBU")}</div></ha-card>`;

    const nat = this._config.nationalites || ["FRA"];
    const followed = [...(this._config.athletes || []), ...followIds(cat).map((id) => h.states[id]?.state)];
    const isFav = (r) => nat.includes(r.pays) || followed.includes(r.nom);
    const podium = this._config.podium !== false && this._expanded;
    const pool = podium ? rows.slice(3) : rows;
    const list = this._showAll ? pool : pool.filter((r) => rows.indexOf(r) < 3 || isFav(r));

    return `<ha-card>${head}
      ${podium ? this._podium(rows, cat) : ""}
      ${list.length ? `<div class="rows">${list.map((r) => this._row(r, cat, this._showAll && isFav(r))).join("")}</div>` : ""}
      ${
        this._config.bouton_tout !== false && rows.length > 3
          ? `<div class="footer"><button class="btn" data-action="all">${this._showAll ? "Réduire" : `Classement complet (${rows.length})`}</button></div>`
          : ""
      }
      ${rows.length > 3 ? "" : STANDINGS_LINK("Classement complet sur le site de l'IBU")}
      ${SOURCE}
    </ha-card>`;
  }
}

/* ================================================================== CARTE CALENDRIER */

class BiathlonCalendarCard extends BiathlonCardBase {
  static getStubConfig() {
    return { nombre: 5 };
  }

  static getConfigElement() {
    return document.createElement("biathlon-calendar-card-editor");
  }

  static css = `
    .stage { display: grid; grid-template-columns: 34px 28px 1fr auto 20px; gap: 10px; align-items: center; padding: 10px 16px; border-top: 1px solid var(--bia-line); }
    .rd { font-weight: 900; color: var(--bia-muted); text-align: center; font-size: 13px; background: var(--bia-surface-2); border-radius: 6px; padding: 3px 0; }
    .rd ha-icon { --mdc-icon-size: 16px; display: block; line-height: 0; }
    .txt { min-width: 0; }
    .nm { font-weight: 800; line-height: 1.2; text-transform: uppercase; color: var(--bia-text); overflow-wrap: anywhere; }
    .ci { font-size: 13px; color: var(--bia-muted); }
    .dt { text-align: right; font-weight: 700; color: var(--bia-text); white-space: nowrap; }
    .dt small { display: block; font-weight: 500; color: var(--bia-muted); }
    .stage.big .rd { background: #f5c542; color: #1d1600; }
    .stage.next { background: linear-gradient(90deg, color-mix(in srgb, var(--bia-accent) 14%, transparent), transparent 70%); border-left: 4px solid var(--bia-accent); padding-left: 12px; }
    .stage.next:not(.big) .rd { background: var(--bia-accent); color: #fff; }
    .stage.past { opacity: .6; }
    .more { grid-column: 1 / -1; display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
    .more div { background: var(--bia-surface-2); border-radius: 8px; padding: 6px 8px; }
    .more small { display: block; color: var(--bia-muted); font-size: 12px; }
    .more b { color: var(--bia-text); font-size: 14px; }
    @container (max-width: 360px) { .stage { grid-template-columns: 28px 24px 1fr auto 16px; gap: 8px; padding: 10px 12px; } .flag { width: 24px; height: 16px; } }
    @container (min-width: 560px) { .more { grid-template-columns: repeat(4, 1fr); } }
  `;

  getCardSize() {
    return 2 + (this._config.nombre || 5);
  }

  _stage(e, next, now) {
    const h = this._hass;
    const open = this._open.has(e.key);
    const big = KIND[e.type];
    let sub = fmt(h, e.end, { year: "numeric" });
    if (e.start <= now && now < e.end) sub = `<span class="pill live">En cours</span>`;
    else if (e === next) sub = countdownShort(h, e.start, now);
    const races = e.races.length
      ? e.races.map((r) => `<div><small>${esc(r.nom)}</small><b class="tabular">${dayShort(h, r.start)} · ${time(h, r.start)}</b></div>`).join("")
      : `<div><small>Horaires</small><b>Pas encore disponibles</b></div>`;
    const cls = [e === next && "next", e.end <= now && "past", big && "big", open && "open"].filter(Boolean).join(" ");
    return `<div class="stage ${cls} clickable" tabindex="0" role="button" aria-expanded="${open}" data-action="row:${e.key}" data-entity="calendar.biathlon_etapes">
      <div class="rd tabular">${big ? `<ha-icon icon="mdi:trophy"></ha-icon>` : esc(e.manche ?? "–")}</div>
      ${flagImg(e.pays_iso) || "<span></span>"}
      <div class="txt"><div class="nm">${esc(e.lieu)}</div><div class="ci">${esc(big || e.pays || "")}</div></div>
      <div class="dt tabular">${dateRange(h, e.start, e.end)}<small>${sub}</small></div>
      <ha-icon class="chev" icon="mdi:chevron-down"></ha-icon>
      ${open ? `<div class="more">${races}</div>` : ""}
    </div>`;
  }

  _html(now) {
    const stages = stagesOf(this._hass);
    if (!stages.length) return `<ha-card><div class="empty">Calendrier indisponible.</div></ha-card>`;
    const upcoming = stages.filter((e) => e.end > now);
    const past = this._config.afficher_passes ? stages.filter((e) => e.end <= now) : [];
    const n = this._expanded ? this._config.nombre || 5 : 3;
    const list = this._showAll ? [...past, ...upcoming] : [...past.slice(-2), ...upcoming.slice(0, n)];
    const hidden = past.length + upcoming.length - list.length;
    return `<ha-card>
      <div class="head clickable" tabindex="0" role="button" aria-expanded="${this._expanded}" data-action="card" data-entity="${CALENDAR}">
        <h3>Calendrier ${esc(this._hass.states[CALENDAR].attributes.saison)}</h3>
        <span class="eyebrow">${upcoming.length ? `${upcoming.length} étape${upcoming.length > 1 ? "s" : ""} à venir sur ${stages.length}` : "Saison terminée"}</span>
      </div>
      ${list.map((e) => this._stage(e, upcoming[0], now)).join("")}
      ${hidden || this._showAll ? `<div class="footer"><button class="btn" data-action="all">${this._showAll ? "Réduire" : `Voir toute la saison (+${hidden})`}</button></div>` : ""}
      ${SOURCE}
    </ha-card>`;
  }
}

/* ================================================================== ÉDITEURS VISUELS */

const dropdown = (name, options) => ({
  name,
  selector: { select: { mode: "dropdown", options: Object.entries(options).map(([value, label]) => ({ value, label })) } },
});
const bool = (name) => ({ name, selector: { boolean: {} } });
const grid = (...schema) => ({ type: "grid", name: "", schema });

const COMMON_SCHEMA = grid(
  dropdown("affichage", { complet: "Complet", compact: "Simple (compact)" }),
  dropdown("on_click", { deplier: "Déplier / replier", plus_d_infos: "Ouvrir la fiche de l'entité", aucun: "Rien" })
);

const LABELS = {
  affichage: "Affichage",
  on_click: "Action au clic",
  horaires: "Horaires des courses",
  categorie: "Classement affiché",
  nationalites: "Toujours afficher les athlètes de ces pays",
  athletes: "Athlètes suivis",
  podium: "Podium avec photos",
  bouton_tout: "Bouton « classement complet »",
  nombre: "Nombre d'étapes affichées",
  afficher_passes: "Afficher aussi les étapes passées",
};

class BiathlonEditorBase extends HTMLElement {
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
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => LABELS[s.name] || s.name;
      this._form.addEventListener("value-changed", (ev) => {
        ev.stopPropagation();
        this._config = { ...ev.detail.value, type: this._config.type };
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this._config }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.schema = [COMMON_SCHEMA, ...this._schema()];
    this._form.data = { affichage: "complet", on_click: "deplier", ...this._defaults, ...this._config };
  }
}

class BiathlonStageEditor extends BiathlonEditorBase {
  _defaults = { horaires: "replie" };

  _schema() {
    return [dropdown("horaires", { replie: "Repliés (clic pour déplier)", deplie: "Toujours affichés", masque: "Masqués" })];
  }
}

class BiathlonStandingsEditor extends BiathlonEditorBase {
  _defaults = { categorie: "les_deux", nationalites: ["FRA"], athletes: [], podium: true, bouton_tout: true };

  _schema() {
    const rows = Object.keys(TABS).flatMap((c) => this._hass.states[standingsId(c)]?.attributes.classement || []);
    const athletes = rows.map((r) => ({ value: r.nom, label: `${r.nom} (${r.pays})` })).sort((x, y) => x.label.localeCompare(y.label));
    const countries = [...new Set(["FRA", ...rows.map((r) => r.pays)])].sort();
    return [
      dropdown("categorie", { les_deux: "Hommes et femmes (onglets)", ...TABS }),
      { name: "athletes", selector: { select: { multiple: true, mode: "dropdown", options: athletes } } },
      { name: "nationalites", selector: { select: { multiple: true, mode: "dropdown", options: countries } } },
      grid(bool("podium"), bool("bouton_tout")),
    ];
  }
}

class BiathlonCalendarEditor extends BiathlonEditorBase {
  _defaults = { nombre: 5, afficher_passes: false };

  _schema() {
    return [{ name: "nombre", selector: { number: { min: 1, max: 12, mode: "slider" } } }, bool("afficher_passes")];
  }
}

/* ================================================================== enregistrement */

const CARDS = [
  ["biathlon-stage-card", BiathlonStageCard, BiathlonStageEditor, "Biathlon – Étape", "Étape à venir ou en cours : compte à rebours et horaires des courses."],
  ["biathlon-standings-card", BiathlonStandingsCard, BiathlonStandingsEditor, "Biathlon – Classement", "Podium avec photos, Français, athlètes suivis et classement complet."],
  ["biathlon-calendar-card", BiathlonCalendarCard, BiathlonCalendarEditor, "Biathlon – Calendrier", "Étapes de la saison et Championnats du monde."],
];

window.customCards = window.customCards || [];
CARDS.forEach(([type, card, editor, name, description]) => {
  if (customElements.get(type)) return;
  customElements.define(type, card);
  customElements.define(`${type}-editor`, editor);
  window.customCards.push({ type, name, description, preview: true, documentationURL: "https://github.com/Juju-848/ha-biathlon-live" });
});

console.info(`%c BIATHLON-LIVE-CARDS %c ${CARDS_VERSION} `, "background:#1476d4;color:#fff;font-weight:700", "background:#071a33;color:#fff");
