#!/usr/bin/env python3
"""Genera public/data/sedes.json, public/data/sedes.csv y public/data/provincias.json
a partir de fuentes oficiales publicas de RENAPER Nacion, PBA (RPP), CABA (GCBA) y GeoRef AR.

Usa unicamente biblioteca estandar de Python 3.
"""
from __future__ import annotations

import concurrent.futures
import csv
import datetime as dt
import html
import http.cookiejar
import io
import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROVINCIAS_SRC = ROOT / "data" / "provincias.json"
OUT_DIR = ROOT / "public" / "data"

USER_AGENT = "Mozilla/5.0 (compatible; DNISinVueltas/1.0; +https://github.com/lihuelsosa/dni-sin-vueltas)"

RENAPER_SHEET_CSV = (
    "https://docs.google.com/spreadsheets/d/"
    "1E8SBpvLHbLc1fSE2DEQSAaUR5hkvtUzYyp0tVeUELLU/gviz/tq?tqx=out:csv"
)
RENAPER_FUENTE_URL = "https://www.argentina.gob.ar/interior/dni/centros-de-atencion-renaper"
RENAPER_TURNERO_URL = "https://mi.argentina.gob.ar/turnos"

PBA_LISTADO_URL = "https://servicios.rpp.gba.gob.ar/consulta_delegaciones/controls/delegaciones_listado.php"
PBA_TURNOS_ROOT = "https://turnos-documentacion.rpp.gba.gob.ar/"
PBA_PARTIDOS_URL = "https://turnos-documentacion.rpp.gba.gob.ar/controles/partidoPorTramite.php"
PBA_DELEGACIONES_URL = "https://turnos-documentacion.rpp.gba.gob.ar/controles/delegacionPorTramitePartido.php"

GEOREF_PBA_URL = "https://apis.datos.gob.ar/georef/api/departamentos?provincia=06&max=200"

CABA_CDR_CSV = (
    "https://cdn.buenosaires.gob.ar/datosabiertos/datasets/"
    "ministerio-de-gobierno/registro-civil/centros-de-documentacion-rapida.csv"
)
CABA_RC_CSV = (
    "https://cdn.buenosaires.gob.ar/datosabiertos/datasets/"
    "ministerio-de-gobierno/registro-civil/sedes-registro-civil.csv"
)
CABA_FUENTE_URL = "https://data.buenosaires.gob.ar/dataset/registro-civil"
CABA_TURNERO_URL = "https://buenosaires.gob.ar/tramites/dni-nuevo-ejemplar"

TRAMITE_LABELS = {
    "dni": "DNI común",
    "dni_expres": "DNI Exprés",
    "dni_24h": "DNI 24 hs",
    "dni_instante": "DNI al instante",
    "pasaporte": "Pasaporte",
    "pasaporte_expres": "Pasaporte Exprés",
    "pasaporte_instante": "Pasaporte al instante",
    "cambio_domicilio": "Cambio de domicilio",
    "cpi": "CPI",
}

PROVINCIA_ALIASES = {
    "caba": "Ciudad Autónoma de Buenos Aires",
    "capital federal": "Ciudad Autónoma de Buenos Aires",
    "ciudad autonoma de buenos aires": "Ciudad Autónoma de Buenos Aires",
    "buenos aires": "Buenos Aires",
    "catamarca": "Catamarca",
    "chaco": "Chaco",
    "chubut": "Chubut",
    "cordoba": "Córdoba",
    "corrientes": "Corrientes",
    "entre rios": "Entre Ríos",
    "formosa": "Formosa",
    "jujuy": "Jujuy",
    "la pampa": "La Pampa",
    "la rioja": "La Rioja",
    "mendoza": "Mendoza",
    "misiones": "Misiones",
    "neuquen": "Neuquén",
    "rio negro": "Río Negro",
    "salta": "Salta",
    "san juan": "San Juan",
    "san luis": "San Luis",
    "santa cruz": "Santa Cruz",
    "santa fe": "Santa Fe",
    "santiago del estero": "Santiago del Estero",
    "tierra del fuego": "Tierra del Fuego",
    "tierra del fuego, antartida e islas del atlantico sur": "Tierra del Fuego",
    "tucuman": "Tucumán",
}

PBA_PARTIDO_ALIASES = {
    "coronel de marina leonardo rosales": "coronel rosales",
    "general jose de san martin": "general san martin",
    "general juan madariaga": "general madariaga",
    "jose c paz": "jose c paz",
    "25 de mayo": "veinticinco de mayo",
    "9 de julio": "nueve de julio",
    "adolfo gonzalez chaves": "adolfo gonzales chaves",
    "gonzalez chavez": "adolfo gonzales chaves",
    "hipolito irigoyen": "hipolito yrigoyen",
    "leandro m alem": "leandro n alem",
    "san miguel del monte": "monte",
    "trenque launquen": "trenque lauquen",
    "carmen de patagones": "patagones",
    "coronel brandsen": "brandsen",
    "de la costa": "la costa",
    "general lamadrid": "general la madrid",
}


def norm(text: str) -> str:
    s = unicodedata.normalize("NFKD", html.unescape(text or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s


def norm_partido(text: str) -> str:
    n = norm(text)
    return PBA_PARTIDO_ALIASES.get(n, n)


def clean_text(text: str) -> str:
    s = html.unescape(text or "")
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_float(raw: str) -> float | None:
    s = (raw or "").strip().replace(",", ".")
    if not s:
        return None
    try:
        v = float(s)
        if -90 <= v <= 90 or -180 <= v <= 180:
            return round(v, 6)
    except ValueError:
        return None
    return None


def fetch_text(url: str, opener=None, timeout: int = 25, retries: int = 2) -> str:
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            if opener is not None:
                with opener.open(req, timeout=timeout) as resp:
                    return resp.read().decode("utf-8", "replace")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", "replace")
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Error consultando {url}: {last_err}")


def format_tramites_texto(tags: list[str]) -> str:
    labels = [TRAMITE_LABELS[t] for t in tags if t in TRAMITE_LABELS]
    if not labels:
        return ""
    if len(labels) == 1:
        return labels[0]
    return ", ".join(labels[:-1]) + " y " + labels[-1]


def normalize_renaper_tramites(raw: str) -> list[str]:
    low = norm(raw)
    tags: list[str] = []

    def add(tag: str) -> None:
        if tag not in tags:
            tags.append(tag)

    if any(k in low for k in ["dni", "primer ejemplar"]):
        add("dni")
    if "dni expres" in low:
        add("dni_expres")
    if "dni 24" in low:
        add("dni_24h")
    if "dni al instante" in low:
        add("dni_instante")
    if "pasaporte" in low:
        add("pasaporte")
    if "pasaporte expres" in low:
        add("pasaporte_expres")
    if "pasaporte al instante" in low:
        add("pasaporte_instante")
    if "cpi" in low or "pre identificacion" in low:
        add("cpi")

    if not tags:
        add("dni")
    return tags


def extract_renaper(pba_centroids: dict[str, tuple[float, float]] | None = None) -> list[dict]:
    print("[1/4] Descargando oficinas de RENAPER Nacion...")
    raw_csv = fetch_text(RENAPER_SHEET_CSV)
    rows = list(csv.reader(io.StringIO(raw_csv)))
    sedes: list[dict] = []

    for r in rows[1:]:
        if len(r) < 8:
            continue
        codigo = clean_text(r[0])
        nombre = clean_text(r[1])
        if not nombre:
            continue
        domicilio = clean_text(r[2])
        localidad = clean_text(r[3])
        partido = clean_text(r[4])
        prov_raw = clean_text(r[5])
        provincia = PROVINCIA_ALIASES.get(norm(prov_raw), prov_raw)
        if not provincia:
            continue
        horario = clean_text(r[6]) or "Consultar horario en Mi Argentina"
        tramites_raw = clean_text(r[7])
        accesibilidad = clean_text(r[8]) if len(r) > 8 else ""
        cobro = clean_text(r[10]) if len(r) > 10 else ""
        if cobro.upper() == "S/D":
            cobro = ""
        lat = parse_float(r[11]) if len(r) > 11 else None
        lng = parse_float(r[12]) if len(r) > 12 else None
        if lat is not None and (lat < -56 or lat > -21):
            lat = None
        if lng is not None and (lng < -74 or lng > -53):
            lng = None
        coord_precision = "exacta" if (lat is not None and lng is not None) else ""
        if (lat is None or lng is None) and pba_centroids and norm(provincia) == "buenos aires":
            fallback = pba_centroids.get(norm_partido(partido))
            if fallback:
                lat, lng = fallback
                coord_precision = "partido"

        tags = normalize_renaper_tramites(tramites_raw)
        nota_parts = ["Turno por Mi Argentina"]
        if "dni_expres" in tags:
            nota_parts.append("DNI Exprés exige pago online con tarjeta")
        if cobro:
            nota_parts.append(f"cobro en sede: {cobro}")
        turnero_nota = ". ".join(nota_parts)

        sede_id = f"renaper-{codigo or re.sub(r'[^a-z0-9]+', '-', norm(nombre))}"
        sedes.append(
            {
                "id": sede_id,
                "codigo": codigo,
                "jurisdiccion": "renaper",
                "jurisdiccion_label": "RENAPER Nación",
                "nombre": nombre,
                "domicilio": domicilio,
                "localidad": localidad,
                "partido": partido,
                "provincia": provincia,
                "horario": horario,
                "telefono": "",
                "cobro": cobro,
                "accesibilidad": accesibilidad,
                "lat": lat,
                "lng": lng if lat is not None else None,
                "coord_precision": coord_precision,
                "tramites": tags,
                "tramites_texto": format_tramites_texto(tags),
                "turnero_url": RENAPER_TURNERO_URL,
                "turnero_nota": turnero_nota,
                "fuente_url": RENAPER_FUENTE_URL,
            }
        )
    print(f"      -> {len(sedes)} oficinas RENAPER cargadas")
    return sedes


def fetch_georef_pba_centroids() -> dict[str, tuple[float, float]]:
    print("[2/4] Descargando centroides oficiales de partidos PBA (GeoRef AR)...")
    raw = fetch_text(GEOREF_PBA_URL)
    data = json.loads(raw)
    centroids: dict[str, tuple[float, float]] = {}
    for dep in data.get("departamentos", []):
        nombre = dep.get("nombre") or ""
        centro = dep.get("centroide") or {}
        lat = centro.get("lat")
        lon = centro.get("lon")
        if nombre and lat is not None and lon is not None:
            centroids[norm_partido(nombre)] = (round(float(lat), 5), round(float(lon), 5))
    # Casa de la Provincia de Buenos Aires en CABA (Av. Callao 237)
    centroids["ciudad autonoma de buenos aires"] = (-34.6063, -58.3924)
    print(f"      -> {len(centroids)} centroides PBA cargados")
    return centroids


def parse_options(fragment: str) -> list[tuple[str, str]]:
    out = []
    for val, label in re.findall(
        r'<option[^>]*value\s*=\s*["\']?([^"\'>\s]*)["\']?[^>]*>([^<]+)</option>',
        fragment,
        flags=re.I,
    ):
        v = val.strip()
        lbl = clean_text(label)
        if v and lbl:
            out.append((v, lbl))
    return out


def fetch_pba_turnos_index() -> tuple[dict[tuple[str, str], dict], dict[str, str]]:
    """Consulta las combinaciones de tramite x partido x delegacion del turnero oficial PBA."""
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    opener.addheaders = [("User-Agent", USER_AGENT)]

    root_html = fetch_text(PBA_TURNOS_ROOT, opener=opener)
    m_sel = re.search(r'<select[^>]*id="idTipoTramite"[^>]*>(.*?)</select>', root_html, re.S | re.I)
    if not m_sel:
        raise RuntimeError("No se encontro #idTipoTramite en turnos-documentacion.rpp.gba.gob.ar")

    available_tramites = {v: lbl for v, lbl in parse_options(m_sel.group(1))}

    # Mapear dinamicamente los IDs oficiales a nuestras tags canonicas
    target_map: dict[str, str] = {}
    for tid, lbl in available_tramites.items():
        n = norm(lbl)
        if "dni nuevo ejemplar mayor" in n and "extranjero" not in n and "pasaporte" not in n:
            target_map[tid] = "dni"
        elif n == "dni expres":
            target_map[tid] = "dni_expres"
        elif "dni 24 horas" in n:
            target_map[tid] = "dni_24h"
        elif "pasaporte" in n and "expres" in n:
            target_map[tid] = "pasaporte_expres"
        elif "pasaporte para ciudadano argentino" in n and "dni" not in n:
            target_map[tid] = "pasaporte"
        elif "cambio de domicilio mayor" in n:
            target_map[tid] = "cambio_domicilio"

    # Fallbacks por IDs observados
    for fallback_id, tag in [("25", "dni"), ("55", "dni_expres"), ("56", "dni_24h"), ("35", "pasaporte"), ("29", "cambio_domicilio")]:
        if tag not in target_map.values() and fallback_id in available_tramites:
            target_map[fallback_id] = tag

    print(f"      Consultando {len(target_map)} modalidades en turnero PBA: {target_map}")

    # Usar cookie header en requests paralelas
    cookie_header = "; ".join(f"{c.name}={c.value}" for c in cj)

    def get_with_cookie(url: str) -> str:
        last_err = None
        for _ in range(3):
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": USER_AGENT, "Cookie": cookie_header},
                )
                with urllib.request.urlopen(req, timeout=20) as resp:
                    return resp.read().decode("utf-8", "replace")
            except Exception as exc:
                last_err = exc
        raise RuntimeError(f"Error consultando {url}: {last_err}")

    # 1) Partidos por cada tramite
    partidos_by_tid: dict[str, list[tuple[str, str]]] = {}
    for tid in target_map:
        html_p = get_with_cookie(f"{PBA_PARTIDOS_URL}?idTramite={tid}")
        partidos_by_tid[tid] = parse_options(html_p)

    # 2) Delegaciones por (tid, pid) en paralelo moderado
    tasks = [
        (tid, pid, pname)
        for tid, plist in partidos_by_tid.items()
        for pid, pname in plist
    ]
    print(f"      Consultando {len(tasks)} cruces tramite/partido en PBA...")

    enriched: dict[tuple[str, str], dict] = {}
    partido_names: dict[str, str] = {}

    def worker(item: tuple[str, str, str]):
        tid, pid, pname = item
        body = get_with_cookie(f"{PBA_DELEGACIONES_URL}?idTramite={tid}&idPartido={pid}")
        return tid, pid, pname, parse_options(body)

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for tid, pid, pname, delegs in ex.map(worker, tasks):
            tag = target_map[tid]
            pk = norm_partido(pname)
            partido_names[pk] = pname
            for did, dname in delegs:
                dk = norm(dname)
                key = (pk, dk)
                entry = enriched.setdefault(
                    key,
                    {
                        "codigo": did,
                        "partido": pname,
                        "nombre": dname,
                        "tramites": set(),
                    },
                )
                if not entry["codigo"]:
                    entry["codigo"] = did
                entry["tramites"].add(tag)

    return enriched, target_map


def extract_pba(centroids: dict[str, tuple[float, float]]) -> list[dict]:
    print("[3/4] Descargando delegaciones oficiales de PBA (RPP)...")
    listado_html = fetch_text(PBA_LISTADO_URL)
    rows = re.findall(r"<tr[^>]*>\s*(<td.*?)\s*</tr>", listado_html, flags=re.S | re.I)
    parsed_rows = []
    for row_html in rows:
        tds = re.findall(r"<td[^>]*>(.*?)</td>", row_html, flags=re.S | re.I)
        if len(tds) < 4:
            continue
        partido = clean_text(tds[0])
        delegacion = re.sub(r'CDR"\s*', 'CDR "', clean_text(tds[1])).strip()
        domicilio = clean_text(tds[2])
        tramites_txt = clean_text(tds[3])
        if not partido or not delegacion:
            continue
        parsed_rows.append((partido, delegacion, domicilio, tramites_txt))

    print(f"      -> {len(parsed_rows)} filas en delegaciones_listado.php")
    enriched, _ = fetch_pba_turnos_index()
    print(f"      -> {len(enriched)} delegaciones cruzadas con codigo oficial y modalidades")

    # Índice de fallback solo por (partido, domicilio/nombre parcial)
    by_partido_lookup: dict[str, list[dict]] = {}
    for (pk, dk), info in enriched.items():
        by_partido_lookup.setdefault(pk, []).append({"dk": dk, "info": info})

    sedes: list[dict] = []
    used_keys: set[tuple[str, str]] = set()
    tag_order = ["dni", "dni_expres", "dni_24h", "pasaporte", "pasaporte_expres", "cambio_domicilio"]

    for partido, delegacion, domicilio, tramites_txt in parsed_rows:
        pk = norm_partido(partido)
        dk = norm(delegacion)
        info = enriched.get((pk, dk))
        matched_key = (pk, dk) if info else None

        low_txt = norm(tramites_txt)
        atiende_dni_listado = ("dni" in low_txt) or ("pasaporte" in low_txt)
        if info is None and not atiende_dni_listado:
            # Excluir oficinas estrictamente hospitalarias de solo Nacimientos/Defunciones
            continue

        if matched_key:
            used_keys.add(matched_key)

        tags_set: set[str] = set()
        codigo = ""
        if info:
            codigo = str(info["codigo"])
            tags_set.update(info["tramites"])
        if "dni" in low_txt:
            tags_set.add("dni")
        if "pasaporte" in low_txt:
            tags_set.add("pasaporte")
        tags = [t for t in tag_order if t in tags_set]

        lat_lng = centroids.get(pk)
        lat = lat_lng[0] if lat_lng else None
        lng = lat_lng[1] if lat_lng else None
        partido_title = partido.title()
        # Corregir preposiciones comunes en title case
        for prep in [" De ", " Del ", " La ", " Las ", " Los ", " Y "]:
            partido_title = partido_title.replace(prep, prep.lower())

        sede_id = f"pba-{codigo}" if codigo else f"pba-{pk.replace(' ', '-')}-{dk.replace(' ', '-')}"
        nota = "Turnero PBA (sin Mi Argentina, requiere CAPTCHA)"
        if "dni_expres" in tags and "dni_24h" in tags:
            nota = "Turnero PBA (sin Mi Argentina, requiere CAPTCHA). Habilita DNI Exprés y DNI 24 hs"
        elif "dni_expres" in tags:
            nota = "Turnero PBA (sin Mi Argentina, requiere CAPTCHA). Habilita DNI Exprés"

        sedes.append(
            {
                "id": sede_id,
                "codigo": codigo,
                "jurisdiccion": "pba",
                "jurisdiccion_label": "Provincia de Buenos Aires (RPP)",
                "nombre": f"Delegación {delegacion}",
                "domicilio": domicilio,
                "localidad": delegacion,
                "partido": partido_title,
                "provincia": "Buenos Aires",
                "horario": "Lun a Vie, 8 a 13 h (referencia general PBA)",
                "telefono": "148",
                "cobro": "",
                "accesibilidad": "",
                "lat": lat,
                "lng": lng,
                "coord_precision": "partido" if lat is not None else "",
                "tramites": tags,
                "tramites_texto": format_tramites_texto(tags),
                "turnero_url": PBA_TURNOS_ROOT,
                "turnero_nota": nota,
                "fuente_url": PBA_LISTADO_URL,
            }
        )

    # Sumar delegaciones presentes en turnero PBA que no aparecieran con nombre identico en el listado
    extra_count = 0
    for key, info in enriched.items():
        if key in used_keys:
            continue
        pk, dk = key
        # Evitar duplicados por codigo ya incluido
        if any(s["codigo"] == str(info["codigo"]) for s in sedes if s["codigo"]):
            continue
        tags = [t for t in tag_order if t in info["tramites"]]
        lat_lng = centroids.get(pk)
        partido_title = info["partido"].title()
        for prep in [" De ", " Del ", " La ", " Las ", " Los ", " Y "]:
            partido_title = partido_title.replace(prep, prep.lower())
        sedes.append(
            {
                "id": f"pba-{info['codigo']}",
                "codigo": str(info["codigo"]),
                "jurisdiccion": "pba",
                "jurisdiccion_label": "Provincia de Buenos Aires (RPP)",
                "nombre": f"Delegación {info['nombre']}",
                "domicilio": "Consultar domicilio exacto en el turnero PBA",
                "localidad": info["nombre"],
                "partido": partido_title,
                "provincia": "Buenos Aires",
                "horario": "Lun a Vie, 8 a 13 h (referencia general PBA)",
                "telefono": "148",
                "cobro": "",
                "accesibilidad": "",
                "lat": lat_lng[0] if lat_lng else None,
                "lng": lat_lng[1] if lat_lng else None,
                "coord_precision": "partido" if lat_lng else "",
                "tramites": tags,
                "tramites_texto": format_tramites_texto(tags),
                "turnero_url": PBA_TURNOS_ROOT,
                "turnero_nota": "Turnero PBA (sin Mi Argentina, requiere CAPTCHA)",
                "fuente_url": PBA_TURNOS_ROOT,
            }
        )
        extra_count += 1

    print(f"      -> {len(sedes)} delegaciones PBA con DNI/Pasaporte ({extra_count} agregadas desde el turnero)")
    return sedes


def extract_caba() -> list[dict]:
    print("[4/4] Descargando CDRs y Registro Civil de CABA (Buenos Aires Data)...")
    cdr_txt = fetch_text(CABA_CDR_CSV)
    rc_txt = fetch_text(CABA_RC_CSV)
    cdr_rows = list(csv.DictReader(io.StringIO(cdr_txt), delimiter=";"))
    rc_rows = list(csv.DictReader(io.StringIO(rc_txt), delimiter=";"))

    sedes: list[dict] = []
    seen_dirs: set[str] = set()

    for r in cdr_rows:
        num = clean_text(r.get("CENTRO RAPIDO", ""))
        dir_txt = clean_text(r.get("DIRECCION", ""))
        if not dir_txt:
            continue
        seen_dirs.add(norm(dir_txt))
        barrio = clean_text(r.get("BARRIO", "")).title()
        comuna = clean_text(r.get("COMUNA", "")).title()
        tel = clean_text(r.get("TEL", ""))
        horario = clean_text(r.get("HORARIO", "")) or "Lun a Vie, 7:30 a 19 h"
        lat = parse_float(r.get("LAT", ""))
        lng = parse_float(r.get("LNG", ""))
        tags = ["dni", "dni_expres", "pasaporte", "pasaporte_expres"]
        codigo = re.sub(r"\s+", " ", num)
        sedes.append(
            {
                "id": f"caba-cdr-{re.sub(r'[^a-z0-9]+', '-', norm(num))}",
                "codigo": codigo,
                "jurisdiccion": "caba",
                "jurisdiccion_label": "GCBA Registro Civil (CABA)",
                "nombre": f"CDR Comunal {codigo}",
                "domicilio": dir_txt.title(),
                "localidad": barrio,
                "partido": comuna,
                "provincia": "Ciudad Autónoma de Buenos Aires",
                "horario": horario,
                "telefono": tel or "147",
                "cobro": "Débito y billeteras virtuales (sin efectivo)",
                "accesibilidad": "",
                "lat": lat,
                "lng": lng,
                "coord_precision": "exacta" if (lat is not None and lng is not None) else "",
                "tramites": tags,
                "tramites_texto": format_tramites_texto(tags),
                "turnero_url": CABA_TURNERO_URL,
                "turnero_nota": "Turno GCBA con cuenta miBA. Solo débito o billeteras virtuales (sin efectivo)",
                "fuente_url": CABA_FUENTE_URL,
            }
        )

    for r in rc_rows:
        tram = clean_text(r.get("TRAMITES", ""))
        if "dni" not in norm(tram) and "pasaporte" not in norm(tram):
            continue
        dir_txt = clean_text(r.get("DIRECCION", ""))
        if not dir_txt or norm(dir_txt) in seen_dirs:
            continue
        seen_dirs.add(norm(dir_txt))
        circ = clean_text(r.get("CIRCUNSCRIPCION", ""))
        barrio = clean_text(r.get("BARRIO", "")).title()
        comuna = clean_text(r.get("COMUNA", "")).title()
        tel = clean_text(r.get("TEL", ""))
        horario = clean_text(r.get("HORARIO", ""))
        lat = parse_float(r.get("LAT", ""))
        lng = parse_float(r.get("LNG", ""))
        tags = ["dni", "dni_expres", "pasaporte", "pasaporte_expres"]
        sedes.append(
            {
                "id": f"caba-rc-{re.sub(r'[^a-z0-9]+', '-', norm(circ))}",
                "codigo": circ,
                "jurisdiccion": "caba",
                "jurisdiccion_label": "GCBA Registro Civil (CABA)",
                "nombre": f"Registro Civil {circ}",
                "domicilio": dir_txt.title(),
                "localidad": barrio,
                "partido": comuna,
                "provincia": "Ciudad Autónoma de Buenos Aires",
                "horario": horario or "Lun a Vie, 7:30 a 19 h",
                "telefono": tel or "147",
                "cobro": "Débito y billeteras virtuales (sin efectivo)",
                "accesibilidad": "",
                "lat": lat,
                "lng": lng,
                "coord_precision": "exacta" if (lat is not None and lng is not None) else "",
                "tramites": tags,
                "tramites_texto": format_tramites_texto(tags),
                "turnero_url": CABA_TURNERO_URL,
                "turnero_nota": "Turno GCBA con cuenta miBA. Solo débito o billeteras virtuales (sin efectivo)",
                "fuente_url": CABA_FUENTE_URL,
            }
        )

    print(f"      -> {len(sedes)} sedes CABA con DNI/Pasaporte cargadas")
    return sedes


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pba_centroids = fetch_georef_pba_centroids()
    renaper_sedes = extract_renaper(pba_centroids)
    pba_sedes = extract_pba(pba_centroids)
    caba_sedes = extract_caba()

    all_sedes = renaper_sedes + pba_sedes + caba_sedes
    all_sedes.sort(key=lambda s: (norm(s["provincia"]), norm(s["partido"]), norm(s["nombre"])))

    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    by_juris = {
        "renaper": len(renaper_sedes),
        "pba": len(pba_sedes),
        "caba": len(caba_sedes),
    }

    by_prov: dict[str, int] = {}
    for s in all_sedes:
        by_prov[s["provincia"]] = by_prov.get(s["provincia"], 0) + 1

    provincias = json.loads(PROVINCIAS_SRC.read_text(encoding="utf-8"))
    for p in provincias:
        p["cantidad_sedes"] = by_prov.get(p["nombre"], 0)

    payload = {
        "meta": {
            "actualizado_utc": now_iso,
            "total_sedes": len(all_sedes),
            "totales_por_jurisdiccion": by_juris,
            "fuentes": [
                {"nombre": "RENAPER Nación", "url": RENAPER_FUENTE_URL},
                {"nombre": "Provincia de Buenos Aires (RPP listado)", "url": PBA_LISTADO_URL},
                {"nombre": "Provincia de Buenos Aires (turnero)", "url": PBA_TURNOS_ROOT},
                {"nombre": "GeoRef AR (centroides PBA)", "url": GEOREF_PBA_URL},
                {"nombre": "CABA Buenos Aires Data", "url": CABA_FUENTE_URL},
            ],
        },
        "sedes": all_sedes,
    }

    sedes_json_path = OUT_DIR / "sedes.json"
    sedes_json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    prov_json_path = OUT_DIR / "provincias.json"
    prov_json_path.write_text(json.dumps(provincias, ensure_ascii=False, indent=2), encoding="utf-8")

    sedes_csv_path = OUT_DIR / "sedes.csv"
    fieldnames = [
        "id", "codigo", "jurisdiccion", "jurisdiccion_label", "nombre",
        "domicilio", "localidad", "partido", "provincia", "horario",
        "telefono", "cobro", "accesibilidad", "lat", "lng",
        "coord_precision", "tramites", "tramites_texto",
        "turnero_url", "turnero_nota", "fuente_url",
    ]
    with sedes_csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for s in all_sedes:
            row = dict(s)
            row["tramites"] = ",".join(s["tramites"])
            w.writerow(row)

    print("\nResumen final:")
    print(f"  Total sedes: {len(all_sedes)}")
    print(f"  RENAPER Nacion: {by_juris['renaper']}")
    print(f"  PBA (RPP): {by_juris['pba']}")
    print(f"  CABA (GCBA): {by_juris['caba']}")
    print(f"  Jurisdicciones en provincias.json: {len(provincias)}")
    print(f"  Archivos escritos en: {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
