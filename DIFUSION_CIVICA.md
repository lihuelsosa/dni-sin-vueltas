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
