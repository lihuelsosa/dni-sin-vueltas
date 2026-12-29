# Borradores de difusión cívica — DNI sin vueltas

Estos textos son **borradores para revisar y publicar manualmente** si decidís compartir el proyecto o enviar el reporte técnico. No se envió ni publicó nada de forma automática.

---

## 1. Hilo breve de X (`@SosaLihuel`)

### Post 1
```text
En X se matan todo el día, pero @JMilei, @Kicillofok y @jorgemacri se pusieron de acuerdo en algo: hacerte perder el día entre 24 portales rotos para sacar un DNI.

Me cansé y armé DNI sin vueltas. Gratis, sin login y open source:
https://dni-sin-vueltas.lihuelsosa.workers.dev
```

### Post 2
```text
Nación (@renaper_ar) habla de motosierra y tecnología, pero mitramite.renaper.gob.ar está roto porque se les venció la cuota GRATIS de reCAPTCHA y el mapa viejo de sedes da 404.

Mi Argentina solo muestra 143 oficinas y oculta las que tenés a 5 cuadras.
```

### Post 3
```text
El "Estado presente" de @BAProvincia no se queda atrás: 403 delegaciones en un turnero aparte con typos en sus propios partidos (Trenque Launquen, Hipolito Irigoyen) y mails que tiran "del67" sin dirección.

¿Y @gcba? Otro kiosco aparte con miBA y sin efectivo.
```

### Post 4
```text
El resto del país: 22 portales distintos (Misiones caído, Santiago del Estero sin HTTPS). Un quilombo federal que se arreglaba con un JSON abierto de 551 filas.

Todo unificado (buscador, Exprés, 24 hs, traductor PBA y guía DNI trabado):
https://github.com/lihuelsosa/dni-sin-vueltas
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

---

## 3. Difusión en Reddit (auditada por reglas, 29/12/2026)

### A. `r/devsarg` (permitido hoy — flair obligatorio: `proyectos`)
- **Título:** `Crucé los listados oficiales de RENAPER, PBA, CABA y GeoRef AR en una web estática open-source para buscar sedes de DNI/Pasaporte (Python stdlib + Vanilla JS)`
- **Enfoque:** técnico (ETL sin dependencias externas, turnero stateful PBA con `ThreadPoolExecutor`, normalización de typos oficiales y ranking client-side + preguntas concretas de arquitectura/datasets).
- **Repo:** https://github.com/lihuelsosa/dni-sin-vueltas
- **Web:** https://dni-sin-vueltas.lihuelsosa.workers.dev

### B. `r/argentina` (NO publicar martes — solo viernes en `Clasificados 🗞️`)
- **Por qué no salió hoy martes:** la Regla 5 restringe proyectos/webs propios exclusivamente a `Viernes de Clasificados` con flair `Clasificados 🗞️` y aprobación manual de moderación (fuera de los viernes se remueve y puede terminar en ban permanente). Además los martes y viernes son "días de purga" (ban de 24 hs ante cualquier contenido interpretado como político). Evitar mencionar IA (Regla 3).
- **Borrador neutro para un viernes (flair `Clasificados 🗞️`):**
  - **Título:** `DNI sin vueltas: buscador abierto de sedes de DNI y Pasaporte en toda la Argentina (online, gratuito)`
  - **Cuerpo:**
    ```text
    Online / toda la Argentina (proyecto gratuito, sin fines de lucro ni publicidad).

    Armé un buscador que junta en un solo lugar las sedes oficiales para tramitar DNI común, Exprés, 24 hs o Pasaporte cruzando RENAPER Nación, delegaciones de la Provincia de Buenos Aires (con traductor de códigos como del67 o 269), CABA y los portales de las 24 jurisdicciones.

    Te muestra qué turnero corresponde en cada caso (Mi Argentina, PBA o miBA), no pide DNI ni cookies y todos los datos están en JSON/CSV abiertos.

    Web: https://dni-sin-vueltas.lihuelsosa.workers.dev
    Código y datos: https://github.com/lihuelsosa/dni-sin-vueltas
    ```

### C. `r/BuenosAires` (NO publicar todavía — Regla 2 exige participación previa)
- **Por qué no salió hoy:** la Regla 2 permite compartir proyectos propios solo después de haber participado en la comunidad (responder preguntas, comentar y ayudar); actualmente la cuenta `u/LihuelCases` tiene 0 comentarios en ese sub. Además Regla 4 prohíbe posts políticos y Regla 3 prohíbe pedir donaciones.
- **Borrador apolítico para cuando haya participación previa (sin flair, no disponibles en el sub):**
  - **Título:** `Armé un buscador gratuito de sedes de DNI y Pasaporte en CABA y GBA que separa qué va por Mi Argentina, PBA o miBA`
  - **Cuerpo:**
    ```text
    Como en AMBA conviven oficinas de RENAPER Nación (Mi Argentina), delegaciones de PBA (turnero provincial aparte) y sedes de CABA (miBA), armé una web gratuita y sin login que cruza todo en un solo buscador.

    Sirve para ver qué sede hace DNI común, Exprés, 24 hs o Pasaporte, traducir códigos de delegación bonaerenses (como del67 o 269) a dirección real, y acceder al WhatsApp oficial de RENAPER cuando el seguimiento web no carga.

    Web: https://dni-sin-vueltas.lihuelsosa.workers.dev
    Código abierto: https://github.com/lihuelsosa/dni-sin-vueltas
    ```
