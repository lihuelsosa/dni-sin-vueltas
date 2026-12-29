# DNI sin vueltas

Herramienta cívica abierta y sin fines de lucro para encontrar dónde tramitar DNI y Pasaporte en toda la Argentina sin navegar entre portales desconectados de Nación, provincias y CABA.

Sitio en vivo: https://dni-sin-vueltas.lihuelsosa.workers.dev

## Qué resuelve

- **Unifica sedes oficiales en un solo buscador:** Centros de Documentación Rápida (CDR) de **RENAPER Nación**, delegaciones del **Registro Provincial de las Personas (PBA)** con sus códigos numéricos (`del67`, `269`, etc.) y modalidades reales (`DNI común`, `DNI Exprés`, `DNI 24 hs`, `Pasaporte`), sedes **GCBA (CABA)** y los portales oficiales de las **24 jurisdicciones** del país.
- **Te manda al turnero correcto de entrada:** distingue qué sedes usan `Mi Argentina`, cuáles usan el turnero provincial (`turnos-documentacion.rpp.gba.gob.ar`) y cuáles usan `miBA`, evitando perder tiempo buscando una delegación en el sistema equivocado.
- **Traductor de códigos de delegación PBA:** permite buscar `67`, `del67`, `del67@gob.gba.gov.ar` o `269` y ver al instante localidad, partido, dirección y trámites habilitados.
- **Guía práctica cuando el DNI se traba:** incluye el camino operativo actual por WhatsApp oficial de RENAPER (`+54 9 11 5126-1789`), generador local de mensaje (100% en el navegador, sin enviar ni guardar datos), enlaces a reclamos formales y tarifas de referencia.

## Privacidad

- Sin cookies, sin trackers, sin analítica y sin registro de usuarios.
- No solicita ni almacena DNI, CUIL ni números de trámite en ningún servidor.
- El botón "Ordenar por cercanía" calcula la distancia localmente en tu navegador usando `navigator.geolocation`.

## Fuentes oficiales

- **RENAPER Nación (CSV público usado en `argentina.gob.ar`):** `https://www.argentina.gob.ar/interior/dni/centros-de-atencion-renaper`
- **Provincia de Buenos Aires (listado oficial de delegaciones):** `https://servicios.rpp.gba.gob.ar/consulta_delegaciones/controls/delegaciones_listado.php`
- **Provincia de Buenos Aires (turnero de documentación):** `https://turnos-documentacion.rpp.gba.gob.ar/`
- **Centroides oficiales de partidos PBA (GeoRef AR):** `https://apis.datos.gob.ar/georef/api/departamentos?provincia=06&max=200`
- **CABA (Buenos Aires Data — Registro Civil y CDR):** `https://data.buenosaires.gob.ar/dataset/registro-civil`
- **24 jurisdicciones:** ver `data/provincias.json`.

## Cómo actualizar los datos

El script de extracción usa únicamente la biblioteca estándar de Python 3:

```bash
python scripts/actualizar_datos.py
```

Genera:
- `public/data/sedes.json`
- `public/data/sedes.csv`
- `public/data/provincias.json`

Para correr las verificaciones de integridad:

```bash
python -m unittest discover -s tests -v
```

## Aviso

Proyecto independiente sin afiliación gubernamental. Los horarios, modalidades y aranceles pueden cambiar: verificá siempre la confirmación final en el portal oficial correspondiente antes de concurrir. Las correcciones son bienvenidas vía issue o pull request.

## Licencia

MIT
