import csv
import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
DATA = PUBLIC / "data"

FORBIDDEN_NUMBER_SHA256 = {
    "4874210b732b464b8cbbf786563a47d745dd24451f7e61e16c3905e16ee19186",
    "c0d20eae80c42e1581c4c52d02be1b100c7d805aee38313e914c9436b35730e4",
    "38652538fb221aec7bf121e4f37abe641940499509bc07e50f11d4644dd2e024",
}
FORBIDDEN_TEXT_SHA256 = {
    "d8b02829673999df91ca9ffb279b14b918bea1f90e8333b8ee3ccd9dbad56dad",
    "71225951f12bd267824456f863f5a7d665bd073fa2d1ec042e4387ba78cfe147",
}


class TestDatosDNISinVueltas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sedes_payload = json.loads((DATA / "sedes.json").read_text(encoding="utf-8"))
        cls.sedes = cls.sedes_payload["sedes"]
        cls.provincias = json.loads((DATA / "provincias.json").read_text(encoding="utf-8"))

    def test_archivos_existen_y_csv_coincide(self):
        self.assertTrue((DATA / "sedes.json").is_file())
        self.assertTrue((DATA / "sedes.csv").is_file())
        self.assertTrue((DATA / "provincias.json").is_file())
        with (DATA / "sedes.csv").open("r", encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), len(self.sedes))

    def test_conteos_minimos_y_24_jurisdicciones(self):
        self.assertEqual(len(self.provincias), 24)
        by_j = {}
        for s in self.sedes:
            by_j[s["jurisdiccion"]] = by_j.get(s["jurisdiccion"], 0) + 1
        self.assertGreaterEqual(by_j.get("renaper", 0), 140)
        self.assertGreaterEqual(by_j.get("pba", 0), 400)
        self.assertGreaterEqual(by_j.get("caba", 0), 5)

    def test_campos_obligatorios(self):
        for s in self.sedes:
            self.assertTrue(s.get("nombre"), f"Sede sin nombre: {s}")
            self.assertTrue(s.get("provincia"), f"Sede sin provincia: {s}")
            url = s.get("turnero_url", "")
            self.assertTrue(url.startswith("https://") or url.startswith("http://"), f"URL invalida: {url}")
            self.assertGreaterEqual(len(s.get("tramites", [])), 1, f"Sede sin tramites: {s}")

    def test_casos_reales_verificados(self):
        # 1) RENAPER 7147 — Santa Brigida 24: solo DNI comun (sin dni_expres)
        r7147 = [s for s in self.sedes if s["jurisdiccion"] == "renaper" and s["codigo"] == "7147"]
        self.assertEqual(len(r7147), 1)
        self.assertIn("Santa Brígida 24", r7147[0]["domicilio"])
        self.assertIn("dni", r7147[0]["tramites"])
        self.assertNotIn("dni_expres", r7147[0]["tramites"])

        # 2) PBA 269 — Jose Leon Suarez (Independencia 7261): dni, dni_expres, dni_24h
        p269 = [s for s in self.sedes if s["jurisdiccion"] == "pba" and s["codigo"] == "269"]
        self.assertEqual(len(p269), 1)
        self.assertIn("Independencia 7261", p269[0]["domicilio"])
        self.assertIn("dni", p269[0]["tramites"])
        self.assertIn("dni_expres", p269[0]["tramites"])
        self.assertIn("dni_24h", p269[0]["tramites"])

        # 3) PBA 67 — Capilla del Señor (Exaltacion de la Cruz)
        p67 = [s for s in self.sedes if s["jurisdiccion"] == "pba" and s["codigo"] == "67"]
        self.assertEqual(len(p67), 1)
        self.assertIn("Capilla del Señor", p67[0]["nombre"])
        self.assertIn("Exaltacion", p67[0]["partido"])

    def test_pba_duplicados_resueltos(self):
        esperados = {
            "210": "Lavalle 240",
            "145": "España 607",
            "126": "Diagonal Estrada 56",
            "167": "Sebastian de la Calle",
            "157": "Fray Justo Santa María de Oro 70",
        }
        for codigo, domicilio_fragment in esperados.items():
            hits = [s for s in self.sedes if s["jurisdiccion"] == "pba" and s["codigo"] == codigo]
            self.assertEqual(len(hits), 1, f"Codigo PBA {codigo} duplicado o faltante: {len(hits)}")
            self.assertIn(domicilio_fragment, hits[0]["domicilio"])
        sin_dom = [
            s for s in self.sedes
            if s["jurisdiccion"] == "pba" and s.get("domicilio", "").startswith("Consultar domicilio")
        ]
        self.assertLessEqual(len(sin_dom), 3, f"Demasiadas sedes PBA sin domicilio: {sin_dom}")

    def test_cero_sedes_sin_coordenadas(self):
        sin_coords = [
            (s["jurisdiccion"], s["codigo"], s["nombre"], s["partido"])
            for s in self.sedes
            if not isinstance(s.get("lat"), (int, float)) or not isinstance(s.get("lng"), (int, float))
        ]
        self.assertEqual(sin_coords, [], f"Hay sedes sin coordenadas: {sin_coords}")

    def test_sin_ids_duplicados(self):
        ids = [s["id"] for s in self.sedes]
        self.assertEqual(len(ids), len(set(ids)), "Hay IDs duplicados en sedes.json")

    def test_provincias_urls_validas(self):
        for p in self.provincias:
            for field in ("portal_url", "portal_secundario_url"):
                url = p.get(field, "")
                if not url:
                    continue
                if url == "http://turnos.sde.gob.ar":
                    continue
                self.assertTrue(
                    url.startswith("https://"),
                    f"URL no HTTPS en {p['nombre']} ({field}): {url}",
                )

    def test_sin_fuga_pii_personal(self):
        targets = []
        for sub in ("public", "data", "scripts", "tests"):
            base = ROOT / sub
            if base.is_dir():
                targets.extend(p for p in base.rglob("*") if p.is_file() and p.suffix in {".html", ".js", ".css", ".json", ".csv", ".py", ".md"})
        for fname in ("README.md", "DIFUSION_CIVICA.md"):
            fp = ROOT / fname
            if fp.is_file():
                targets.append(fp)

        for path in targets:
            txt = path.read_text(encoding="utf-8", errors="ignore")
            low = txt.lower()
            for num in re.findall(r"\b\d{8,11}\b", txt):
                digest = hashlib.sha256(num.encode("utf-8")).hexdigest()
                self.assertNotIn(digest, FORBIDDEN_NUMBER_SHA256, f"Posible dato personal en {path}")
            for candidate in re.findall(r"[a-z]+ \d{4}|[a-z0-9._%+-]+@gmail", low):
                digest = hashlib.sha256(candidate.encode("utf-8")).hexdigest()
                self.assertNotIn(digest, FORBIDDEN_TEXT_SHA256, f"Posible dato personal en {path}")

    def test_sin_codigos_pba_duplicados(self):
        codes = [s["codigo"] for s in self.sedes if s["jurisdiccion"] == "pba" and s["codigo"]]
        self.assertEqual(len(codes), len(set(codes)), "Hay codigos PBA duplicados entre sedes distintas")

    def test_sin_separadores_prohibidos_en_ui(self):
        prohibidos = ["·", "▪", "•", "◆", "✦", "———"]
        for fname in ["index.html", "styles.css", "app.js"]:
            txt = (PUBLIC / fname).read_text(encoding="utf-8")
            for sym in prohibidos:
                self.assertNotIn(sym, txt, f"Separador prohibido {sym!r} encontrado en {fname}")


if __name__ == "__main__":
    unittest.main()
