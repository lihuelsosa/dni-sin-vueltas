# Borradores de difusión cívica — DNI sin vueltas

Estos textos son **borradores para revisar y publicar manualmente** si decidís compartir el proyecto o enviar el reporte técnico. No se envió ni publicó nada de forma automática.

---

## 1. Hilo breve de X (`@SosaLihuel`)

### Post 1
```text
Armé DNI sin vueltas, una web abierta y gratuita para encontrar dónde tramitar DNI o Pasaporte en toda la Argentina sin perder horas entre portales que no se hablan entre sí.

Web: https://dni-sin-vueltas.lihuelsosa.workers.dev
Código y datos: https://github.com/lihuelsosa/dni-sin-vueltas
```

### Post 2
```text
Cruza datos oficiales públicos de RENAPER Nación, Provincia de Buenos Aires, CABA y los portales de las 24 jurisdicciones.

Filtrás por localidad, barrio o trámite (común, Exprés, 24 hs, Pasaporte) y te manda al turnero real: Mi Argentina, PBA o miBA.
```

### Post 3
```text
También resuelve dos dolores reales:
- Traductor de códigos PBA (pegás del67 o 269 y ves la dirección).
- Ruta por WhatsApp de RENAPER para DNI trabado, porque mitramite.renaper.gob.ar tiene caída la consulta y vencida la cuota de reCAPTCHA.
```

### Post 4
```text
Ojalá algún equipo técnico de @renaper_ar @BAProvincia @gcba @Kicillofok @JMilei tome la posta: arreglar mitramite.renaper.gob.ar y publicar un listado abierto único de sedes.

Sin login, sin cookies ni trackers. Si falta una sede, issue o PR en GitHub.
```

---

## 2. Mail técnico cívico para `consultas@renaper.gob.ar`

- **Para:** `consultas@renaper.gob.ar`
- **Asunto:** Reporte técnico ciudadano: formulario de consulta caído en mitramite.renaper.gob.ar y unificación de datos abiertos

```text
Hola, equipo de RENAPER:

Les escribo con un reporte técnico concreto que detecté hoy (29 de diciembre de 2026) al intentar consultar el estado de un trámite de DNI:

1. En https://mitramite.renaper.gob.ar/ el contenedor del formulario de consulta llega vacío desde el servidor (sin el elemento #form-miargentina ni el campo de trámite), por lo que dist/js/main.js arroja un TypeError y no permite realizar la consulta.
2. En esa misma página, el widget de Google reCAPTCHA muestra el aviso "This site is exceeding reCAPTCHA Enterprise free quota."

Además, para facilitar que la ciudadanía encuentre rápido si una sede corresponde a Nación o a un Registro Civil provincial (y si habilita DNI Exprés o 24 hs), armé una herramienta cívica abierta y sin fines de lucro que cruza las planillas públicas de RENAPER, PBA, CABA y los portales de las 24 jurisdicciones:
https://dni-sin-vueltas.lihuelsosa.workers.dev
https://github.com/lihuelsosa/dni-sin-vueltas

Si alguna vez les sirve publicar las sedes de Nación y provincias bajo un mismo esquema abierto (con dirección, coordenadas, modalidades y enlace al turnero correcto), el código y el esquema JSON/CSV están disponibles bajo licencia MIT.

Saludos,
Lihuel Sosa
```
