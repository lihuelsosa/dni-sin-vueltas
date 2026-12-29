(function () {
  "use strict";

  const PAGE_SIZE = 40;

  const state = {
    sedes: [],
    meta: null,
    provincias: [],
    provByName: new Map(),
    userPos: null,
    filtered: [],
    shown: PAGE_SIZE,
  };

  function norm(text) {
    return String(text || "")
      .normalize("NFKD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9\s]/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function safeHttpUrl(url) {
    const s = String(url || "").trim();
    return /^https?:\/\//i.test(s) ? s : "#";
  }

  function extractDelegacionCode(raw) {
    const sRaw = String(raw || "").trim().toLowerCase();
    const mailMatch = sRaw.match(/^del(\d+)(?:@gob\.gba\.gov\.ar)?$/);
    if (mailMatch) return mailMatch[1];
    const sNorm = norm(raw);
    const labelMatch = sNorm.match(/^delegacion\s*(\d+)$/);
    if (labelMatch) return labelMatch[1];
    const plainMatch = sNorm.match(/^(\d{1,6})$/);
    if (plainMatch) return plainMatch[1];
    return "";
  }

  const PARTIDO_SEARCH_ALIASES = {
    "general pueyrredon": "mar del plata",
    "la matanza": "san justo ramos mejia isidro casanova gonzalez catan laferrere",
    "general san martin": "san martin ballester suarez",
  };

  const CITY_TO_PROVINCIA = {
    "bariloche": "Río Negro",
    "san carlos de bariloche": "Río Negro",
    "viedma": "Río Negro",
    "cipolletti": "Río Negro",
    "general roca": "Río Negro",
    "rosario": "Santa Fe",
    "santa fe": "Santa Fe",
    "rafaela": "Santa Fe",
    "venado tuerto": "Santa Fe",
    "cordoba": "Córdoba",
    "villa maria": "Córdoba",
    "rio cuarto": "Córdoba",
    "carlos paz": "Córdoba",
    "villa carlos paz": "Córdoba",
    "mendoza": "Mendoza",
    "godoy cruz": "Mendoza",
    "guaymallen": "Mendoza",
    "san rafael": "Mendoza",
    "las heras": "Mendoza",
    "mar del plata": "Buenos Aires",
    "bahia blanca": "Buenos Aires",
    "la plata": "Buenos Aires",
    "tandil": "Buenos Aires",
    "quilmes": "Buenos Aires",
    "lanus": "Buenos Aires",
    "avellaneda": "Buenos Aires",
    "tigre": "Buenos Aires",
    "moron": "Buenos Aires",
    "san isidro": "Buenos Aires",
    "vicente lopez": "Buenos Aires",
    "lomas de zamora": "Buenos Aires",
    "san martin": "Buenos Aires",
    "palermo": "Ciudad Autónoma de Buenos Aires",
    "belgrano": "Ciudad Autónoma de Buenos Aires",
    "caballito": "Ciudad Autónoma de Buenos Aires",
    "flores": "Ciudad Autónoma de Buenos Aires",
    "recoleta": "Ciudad Autónoma de Buenos Aires",
    "almagro": "Ciudad Autónoma de Buenos Aires",
    "boedo": "Ciudad Autónoma de Buenos Aires",
    "villa urquiza": "Ciudad Autónoma de Buenos Aires",
    "devoto": "Ciudad Autónoma de Buenos Aires",
    "villa devoto": "Ciudad Autónoma de Buenos Aires",
    "caba": "Ciudad Autónoma de Buenos Aires",
    "capital federal": "Ciudad Autónoma de Buenos Aires",
    "ushuaia": "Tierra del Fuego",
    "rio grande": "Tierra del Fuego",
    "tolhuin": "Tierra del Fuego",
    "posadas": "Misiones",
    "iguazu": "Misiones",
    "puerto iguazu": "Misiones",
    "obera": "Misiones",
    "parana": "Entre Ríos",
    "concordia": "Entre Ríos",
    "gualeguaychu": "Entre Ríos",
    "resistencia": "Chaco",
    "saenz pena": "Chaco",
    "corrientes": "Corrientes",
    "goya": "Corrientes",
    "salta": "Salta",
    "oran": "Salta",
    "tartagal": "Salta",
    "tucuman": "Tucumán",
    "san miguel de tucuman": "Tucumán",
    "yerba buena": "Tucumán",
    "jujuy": "Jujuy",
    "san salvador de jujuy": "Jujuy",
    "neuquen": "Neuquén",
    "san martin de los andes": "Neuquén",
    "plottier": "Neuquén",
    "trelew": "Chubut",
    "comodoro rivadavia": "Chubut",
    "puerto madryn": "Chubut",
    "esquel": "Chubut",
    "rio gallegos": "Santa Cruz",
    "calafate": "Santa Cruz",
    "el calafate": "Santa Cruz",
    "caleta olivia": "Santa Cruz",
    "santa rosa": "La Pampa",
    "general pico": "La Pampa",
    "san juan": "San Juan",
    "san luis": "San Luis",
    "villa mercedes": "San Luis",
    "catamarca": "Catamarca",
    "la rioja": "La Rioja",
    "formosa": "Formosa",
    "santiago del estero": "Santiago del Estero",
    "la banda": "Santiago del Estero",
  };

  function hasWord(hay, needle) {
    if (!hay || !needle) return false;
    return (" " + hay + " ").indexOf(" " + needle + " ") !== -1;
  }

  function inferProvinciaFromQuery(q) {
    if (!q || q.length < 3) return "";
    if (Object.prototype.hasOwnProperty.call(CITY_TO_PROVINCIA, q)) {
      return CITY_TO_PROVINCIA[q];
    }
    for (let i = 0; i < state.provincias.length; i++) {
      const pName = state.provincias[i].nombre;
      const pNorm = norm(pName);
      if (pNorm === q || (pNorm.length >= 4 && hasWord(pNorm, q))) {
        return pName;
      }
    }
    const cityKeys = Object.keys(CITY_TO_PROVINCIA);
    for (let i = 0; i < cityKeys.length; i++) {
      const ck = cityKeys[i];
      if (ck.length >= 5 && hasWord(q, ck)) {
        return CITY_TO_PROVINCIA[ck];
      }
    }
    return "";
  }

  function scoreSede(s, q, qCode, tokens) {
    let score = 0;
    if (qCode && s.codigo === qCode) score += 1000;

    if (s._prov === q) score += 500;
    else if (q.length >= 3 && hasWord(s._prov, q)) score += 260;

    if (s._part === q || s._loc === q) score += 420;
    else if (hasWord(s._part, q) || hasWord(s._loc, q)) score += 240;
    else if (s._part.indexOf(q) !== -1 || s._loc.indexOf(q) !== -1) score += 120;

    if (hasWord(s._nom, q)) score += 220;
    else if (s._nom.indexOf(q) !== -1) score += 100;

    for (let i = 0; i < tokens.length; i++) {
      const t = tokens[i];
      if (
        s._prov.indexOf(t) !== -1 ||
        s._part.indexOf(t) !== -1 ||
        s._loc.indexOf(t) !== -1 ||
        s._nom.indexOf(t) !== -1 ||
        (s._alias && s._alias.indexOf(t) !== -1)
      ) {
        score += 60;
      } else if (s._dom.indexOf(t) !== -1) {
        score += 15;
      }
    }
    return score;
  }

  function haversineKm(lat1, lng1, lat2, lng2) {
    const rad = Math.PI / 180;
    const dLat = (lat2 - lat1) * rad;
    const dLng = (lng2 - lng1) * rad;
    const a =
      Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos(lat1 * rad) * Math.cos(lat2 * rad) *
      Math.sin(dLng / 2) * Math.sin(dLng / 2);
    return 6371 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  }

  function formatKm(km, precision) {
    const val = km < 10 ? km.toFixed(1).replace(".", ",") : Math.round(km).toString();
    if (precision === "partido") {
      return "Aprox. " + val + " km al centro del partido";
    }
    return "Aprox. " + val + " km";
  }

  function mapsUrl(sede) {
    if (sede.lat != null && sede.lng != null && sede.coord_precision === "exacta") {
      return "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(sede.lat + "," + sede.lng);
    }
    const dom = sede.domicilio && sede.domicilio.indexOf("Consultar domicilio") === 0 ? "" : sede.domicilio;
    const parts = dom
      ? [dom, sede.localidad, sede.partido, sede.provincia, "Argentina"]
      : [sede.nombre, sede.partido, sede.provincia, "Argentina"];
    return "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(parts.filter(Boolean).join(", "));
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function renderSedeRow(sede, distanceKm) {
    const row = el("article", "sede-row");

    const colMain = el("div", "sede-col");
    colMain.appendChild(el("h3", "sede-name", sede.nombre));
    const orgParts = [sede.jurisdiccion_label];
    if (sede.codigo) {
      orgParts.push(
        sede.jurisdiccion === "pba"
          ? "Código " + sede.codigo
          : sede.jurisdiccion === "renaper"
            ? "Oficina " + sede.codigo
            : "Sede " + sede.codigo
      );
    }
    colMain.appendChild(el("p", "sede-org", orgParts.join(", ")));

    const colAddr = el("div", "sede-col");
    colAddr.appendChild(el("p", "sede-addr", sede.domicilio || "Domicilio no informado"));
    const locParts = [];
    if (sede.localidad && norm(sede.localidad) !== norm(sede.partido)) locParts.push(sede.localidad);
    if (sede.partido) locParts.push(sede.partido);
    if (sede.provincia) locParts.push(sede.provincia);
    colAddr.appendChild(el("p", "sede-loc", locParts.join(", ")));
    if (distanceKm != null) {
      colAddr.appendChild(el("p", "sede-dist", formatKm(distanceKm, sede.coord_precision)));
    }

    const colInfo = el("div", "sede-col");
    colInfo.appendChild(el("p", "sede-tramites", sede.tramites_texto || "DNI"));
    if (sede.turnero_nota) {
      colInfo.appendChild(el("p", "sede-nota", sede.turnero_nota));
    }
    const horarioParts = [];
    if (sede.horario) horarioParts.push(sede.horario);
    if (sede.telefono) horarioParts.push("Tel. " + sede.telefono);
    if (horarioParts.length > 0) {
      colInfo.appendChild(el("p", "sede-horario", horarioParts.join(", ")));
    }

    const colActions = el("div", "sede-actions");
    const turnoLink = el("a", "btn btn-primary", "Sacar turno");
    turnoLink.href = safeHttpUrl(sede.turnero_url);
    turnoLink.target = "_blank";
    turnoLink.rel = "noopener noreferrer";
    colActions.appendChild(turnoLink);

    const mapLink = el("a", "btn btn-secondary", "Ver mapa");
    mapLink.href = mapsUrl(sede);
    mapLink.target = "_blank";
    mapLink.rel = "noopener noreferrer";
    colActions.appendChild(mapLink);

    row.appendChild(colMain);
    row.appendChild(colAddr);
    row.appendChild(colInfo);
    row.appendChild(colActions);
    return row;
  }

  function updateProvinciaCard(selectedProv) {
    const card = document.getElementById("provincia-card");
    const info = selectedProv ? state.provByName.get(selectedProv) : null;
    if (!info) {
      card.hidden = true;
      return;
    }
    card.hidden = false;
    document.getElementById("prov-nombre").textContent = info.nombre;
    const metaParts = [info.organismo];
    if (info.telefono) metaParts.push("Teléfono " + info.telefono);
    document.getElementById("prov-meta").textContent = metaParts.join(", ");
    document.getElementById("prov-nota").textContent = info.modalidad_nota || "";

    const primary = document.getElementById("prov-portal");
    primary.href = safeHttpUrl(info.portal_url);
    primary.textContent = "Abrir portal provincial";

    const sec = document.getElementById("prov-secundario");
    if (info.portal_secundario_url && info.portal_secundario_url !== info.portal_url) {
      sec.hidden = false;
      sec.href = safeHttpUrl(info.portal_secundario_url);
    } else {
      sec.hidden = true;
    }
  }

  function applyFilters(resetShown) {
    if (resetShown) state.shown = PAGE_SIZE;

    const rawQ = document.getElementById("q").value.trim();
    const q = norm(rawQ);
    const qCode = extractDelegacionCode(rawQ);
    const tokens = q ? q.split(" ").filter(Boolean) : [];
    const prov = document.getElementById("f-provincia").value;
    const tram = document.getElementById("f-tramite").value;
    const juris = document.getElementById("f-jurisdiccion").value;

    updateProvinciaCard(prov || inferProvinciaFromQuery(q));

    let items = state.sedes.filter(function (s) {
      if (prov && s.provincia !== prov) return false;
      if (juris && s.jurisdiccion !== juris) return false;
      if (tram && (!Array.isArray(s.tramites) || s.tramites.indexOf(tram) === -1)) return false;
      if (q) {
        if (qCode && s.codigo === qCode) return true;
        return tokens.every(function (t) {
          return s._search.indexOf(t) !== -1;
        });
      }
      return true;
    });

    if (state.userPos) {
      items = items.map(function (s) {
        const dist =
          s.lat != null && s.lng != null
            ? haversineKm(state.userPos.lat, state.userPos.lng, s.lat, s.lng)
            : null;
        return { sede: s, dist: dist, score: 0 };
      });
      items.sort(function (a, b) {
        if (a.dist == null && b.dist == null) return 0;
        if (a.dist == null) return 1;
        if (b.dist == null) return -1;
        return a.dist - b.dist;
      });
    } else if (q) {
      items = items.map(function (s, idx) {
        return { sede: s, dist: null, score: scoreSede(s, q, qCode, tokens), idx: idx };
      });
      items.sort(function (a, b) {
        if (b.score !== a.score) return b.score - a.score;
        return a.idx - b.idx;
      });
    } else {
      items = items.map(function (s) {
        return { sede: s, dist: null, score: 0 };
      });
    }

    state.filtered = items;
    renderResults();
  }

  function renderResults() {
    const list = document.getElementById("results-list");
    const countEl = document.getElementById("results-count");
    const moreWrap = document.getElementById("results-more-wrap");
    const btnMore = document.getElementById("btn-more");

    list.innerHTML = "";
    const total = state.filtered.length;
    countEl.textContent =
      total === 1 ? "1 sede encontrada" : total.toLocaleString("es-AR") + " sedes encontradas";

    if (total === 0) {
      const empty = el("div", "empty-state");
      empty.appendChild(el("p", "", "No hay sedes que coincidan con ese filtro."));
      empty.appendChild(
        el(
          "p",
          "",
          "Probá quitar el filtro de trámite o seleccioná tu provincia arriba para ir directo al portal del Registro Civil provincial."
        )
      );
      list.appendChild(empty);
      moreWrap.hidden = true;
      return;
    }

    const slice = state.filtered.slice(0, state.shown);
    const frag = document.createDocumentFragment();
    for (let i = 0; i < slice.length; i++) {
      frag.appendChild(renderSedeRow(slice[i].sede, slice[i].dist));
    }
    list.appendChild(frag);

    if (total > state.shown) {
      const remaining = total - state.shown;
      moreWrap.hidden = false;
      btnMore.textContent = "Ver más sedes (" + remaining.toLocaleString("es-AR") + " restantes)";
    } else {
      moreWrap.hidden = true;
    }
  }

  function renderProvincesDirectory() {
    const wrap = document.getElementById("provinces-directory");
    const select = document.getElementById("f-provincia");
    wrap.innerHTML = "";

    const fragDir = document.createDocumentFragment();
    const fragSel = document.createDocumentFragment();

    state.provincias.forEach(function (p) {
      const opt = document.createElement("option");
      opt.value = p.nombre;
      opt.textContent =
        p.cantidad_sedes > 0
          ? p.nombre + " (" + p.cantidad_sedes + ")"
          : p.nombre;
      fragSel.appendChild(opt);

      const row = el("div", "prov-row");
      const nameWrap = el("div", "");
      nameWrap.appendChild(el("span", "prov-row-name", p.nombre));
      nameWrap.appendChild(
        el(
          "span",
          "prov-row-count",
          p.cantidad_sedes > 0
            ? p.cantidad_sedes + (p.cantidad_sedes === 1 ? " sede indexada" : " sedes indexadas")
            : "Ir al portal provincial"
        )
      );

      const org = el("div", "prov-row-org", p.organismo);
      const link = el("a", "prov-row-link", "Abrir portal oficial");
      link.href = safeHttpUrl(p.portal_url);
      link.target = "_blank";
      link.rel = "noopener noreferrer";

      row.appendChild(nameWrap);
      row.appendChild(org);
      row.appendChild(link);
      fragDir.appendChild(row);
    });

    select.appendChild(fragSel);
    wrap.appendChild(fragDir);
  }

  function runDelegacionLookup() {
    const raw = document.getElementById("del-input").value.trim();
    const out = document.getElementById("del-results");
    out.innerHTML = "";

    const pbaSedes = state.sedes.filter(function (s) {
      return s.jurisdiccion === "pba";
    });

    if (!raw) {
      const sample = ["67", "269", "273", "285"]
        .map(function (c) {
          return pbaSedes.find(function (s) {
            return s.codigo === c;
          });
        })
        .filter(Boolean);
      const frag = document.createDocumentFragment();
      sample.forEach(function (s) {
        frag.appendChild(renderSedeRow(s, null));
      });
      out.appendChild(frag);
      return;
    }

    const code = extractDelegacionCode(raw);
    const q = norm(raw);
    const matches = pbaSedes.filter(function (s) {
      if (code) return s.codigo === code;
      return s._search.indexOf(q) !== -1;
    });

    if (matches.length === 0) {
      const empty = el("div", "empty-state");
      empty.appendChild(
        el(
          "p",
          "",
          "No se encontró una delegación de PBA con ese código o nombre. Probá solo el número (ejemplo: 67 o 269) o el nombre del partido."
        )
      );
      out.appendChild(empty);
      return;
    }

    const frag = document.createDocumentFragment();
    matches.slice(0, 30).forEach(function (s) {
      frag.appendChild(renderSedeRow(s, null));
    });
    out.appendChild(frag);
  }

  function updateRenaperMessage() {
    const rawTramite = document.getElementById("msg-tramite").value.replace(/\D/g, "");
    const padded = rawTramite ? rawTramite.padStart(11, "0") : "[TU_NRO_DE_TRAMITE_11_DIGITOS]";
    const nombre = document.getElementById("msg-nombre").value.trim();
    const nombreTxt = nombre ? ", a nombre de " + nombre : "";
    const msg =
      "Hola, quiero consultar el estado y lugar físico de retiro de mi DNI. " +
      "Trámite N° " + padded + nombreTxt + ". " +
      "El seguimiento web no permite consultar y necesito confirmar si sigue en custodia en algún registro civil o si volvió a RENAPER. Gracias.";
    document.getElementById("msg-output").value = msg;
  }

  function switchTab(tabName) {
    const valid = ["buscar", "delegacion", "trabado"];
    const active = valid.indexOf(tabName) !== -1 ? tabName : "buscar";

    document.querySelectorAll(".nav-link").forEach(function (link) {
      link.classList.toggle("is-active", link.dataset.tab === active);
    });
    valid.forEach(function (name) {
      const panel = document.getElementById("panel-" + name);
      if (panel) panel.hidden = name !== active;
    });
    if (active === "delegacion") {
      runDelegacionLookup();
    }
  }

  function bindEvents() {
    document.querySelectorAll(".nav-link").forEach(function (link) {
      link.addEventListener("click", function (ev) {
        ev.preventDefault();
        const tab = link.dataset.tab;
        history.replaceState(null, "", "#" + tab);
        switchTab(tab);
      });
    });

    document.getElementById("search-form").addEventListener("submit", function (ev) {
      ev.preventDefault();
      applyFilters(true);
    });
    document.getElementById("q").addEventListener("input", function () {
      applyFilters(true);
    });
    document.getElementById("f-provincia").addEventListener("change", function () {
      applyFilters(true);
    });
    document.getElementById("f-tramite").addEventListener("change", function () {
      applyFilters(true);
    });
    document.getElementById("f-jurisdiccion").addEventListener("change", function () {
      applyFilters(true);
    });

    document.getElementById("btn-more").addEventListener("click", function () {
      state.shown += PAGE_SIZE;
      renderResults();
    });

    document.getElementById("btn-clear").addEventListener("click", function () {
      document.getElementById("q").value = "";
      document.getElementById("f-provincia").value = "";
      document.getElementById("f-tramite").value = "";
      document.getElementById("f-jurisdiccion").value = "";
      state.userPos = null;
      document.getElementById("geo-status").textContent = "";
      applyFilters(true);
    });

    document.getElementById("btn-geo").addEventListener("click", function () {
      const status = document.getElementById("geo-status");
      if (!navigator.geolocation) {
        status.textContent = "Tu navegador no permite geolocalización.";
        return;
      }
      status.textContent = "Buscando tu ubicación...";
      navigator.geolocation.getCurrentPosition(
        function (pos) {
          state.userPos = { lat: pos.coords.latitude, lng: pos.coords.longitude };
          status.textContent = "Ordenado por cercanía (calculado localmente en tu navegador).";
          applyFilters(true);
        },
        function () {
          status.textContent = "No se pudo obtener la ubicación. Podés buscar por localidad o partido.";
        },
        { enableHighAccuracy: false, timeout: 10000 }
      );
    });

    document.getElementById("del-input").addEventListener("input", runDelegacionLookup);

    document.getElementById("msg-tramite").addEventListener("input", updateRenaperMessage);
    document.getElementById("msg-nombre").addEventListener("input", updateRenaperMessage);
    document.getElementById("btn-copy-msg").addEventListener("click", function () {
      const out = document.getElementById("msg-output");
      const status = document.getElementById("copy-status");
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(out.value).then(
          function () {
            status.textContent = "Mensaje copiado.";
          },
          function () {
            out.select();
            document.execCommand("copy");
            status.textContent = "Mensaje copiado.";
          }
        );
      } else {
        out.select();
        document.execCommand("copy");
        status.textContent = "Mensaje copiado.";
      }
    });
  }

  function init() {
    bindEvents();
    updateRenaperMessage();

    Promise.all([
      fetch("data/sedes.json").then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      }),
      fetch("data/provincias.json").then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      }),
    ])
      .then(function (results) {
        const sedesPayload = results[0];
        const provincias = results[1];

        state.meta = sedesPayload.meta || {};
        state.sedes = (sedesPayload.sedes || []).map(function (s) {
          s._prov = norm(s.provincia);
          s._part = norm(s.partido);
          s._loc = norm(s.localidad);
          s._nom = norm(s.nombre);
          s._dom = norm(s.domicilio);
          s._alias = PARTIDO_SEARCH_ALIASES[s._part] || "";
          s._search = norm(
            [s.nombre, s.domicilio, s.localidad, s.partido, s.provincia, s.codigo, s.jurisdiccion_label, s._alias].join(" ")
          );
          return s;
        });
        state.provincias = provincias || [];
        state.provByName = new Map();
        state.provincias.forEach(function (p) {
          state.provByName.set(p.nombre, p);
        });

        const total = state.sedes.length;
        const j = (state.meta && state.meta.totales_por_jurisdiccion) || {};
        document.getElementById("meta-total").textContent =
          total.toLocaleString("es-AR") + " sedes indexadas";
        const dateStr = state.meta.actualizado_utc
          ? state.meta.actualizado_utc.slice(0, 10)
          : "";
        document.getElementById("meta-updated").textContent =
          "RENAPER " + (j.renaper || 0) + ", PBA " + (j.pba || 0) + ", CABA " + (j.caba || 0) +
          (dateStr ? ", datos al " + dateStr : "");

        renderProvincesDirectory();
        applyFilters(true);

        const hash = (location.hash || "").replace("#", "");
        if (hash === "delegacion" || hash === "trabado" || hash === "buscar") {
          switchTab(hash);
        }
      })
      .catch(function (err) {
        document.getElementById("meta-total").textContent = "Error cargando datos";
        document.getElementById("results-list").textContent =
          "No se pudieron cargar las sedes oficiales (" + err.message + ").";
      });
  }

  document.addEventListener("DOMContentLoaded", init);
})();
