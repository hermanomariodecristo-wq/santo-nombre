# El Santo Nombre

App de la Fraternidad del Santo Nombre, como app web instalable (PWA).

- `index.html`: la app completa (una sola página).
- `manifest.webmanifest`: nombre, colores e íconos para instalarla en el teléfono.
- `icons/`: el ícono de la app, que es el logo de la cabecera del blog (elsantonombre.org). `fuente.png` es la copia del logo; los demás archivos los arma `.github/scripts/iconos.py` a partir de ella. Si cambia el logo, se reemplaza `fuente.png`, se corre el script y se sube `VERSION` en `sw.js`. Los de ahora se armaron con `python3 .github/scripts/iconos.py --arriba 0 --margen 0.9 --fondo '#98601b'` (recorte desde arriba, un margen del color del fondo del ícono en el recortable).
- `sw.js`: copia local para que abra sin conexión.

Se publica con GitHub Pages desde la rama `gh-pages`, que es copia de `main`: después de cada cambio en `main` hay que subirlo también a `gh-pages` (`git push origin main:gh-pages`), si no, no se ve en la app.

Qué hay que tocar en `index.html` cuando cambia algo:

- Eventos del mes: la lista `EVENTOS` (fecha y hora de España) y el enlace «Ver el cartel del mes». Salen de la página «Eventos» del blog.
- Oraciones con fecha, fuera del horario de cada semana (por ejemplo las vigilias de Adviento): la lista `ORACIONES_FECHA` (fecha y hora de España). Aparecen en «Próximas oraciones» de la pestaña Hoy.
- Cambios del horario en días sueltos (una oración que se suspende o cambia de hora, como en Navidad y Año Nuevo): la lista `ORACIONES_CAMBIOS`. El aviso que los explica es el cartel del Tablón (`#cartel` en el HTML, con su franja `#nav-ir` en Hoy); `CARTEL.hasta` dice hasta cuándo se muestran y después se retiran solos.
- Lista de oraciones del mes (canal «La oración incesante»): la fila «Oraciones de …» dentro de `VIDEOS`. Es el mismo enlace que lleva la página de oficios breves del blog.
- Itinerario: la lista `ITI` (un día por fecha, con cita, fuente y práctica).
- La práctica cotidiana de la semana (tarjeta que abre la pestaña Hoy): el bloque `COTIDIANA`, con el texto tal cual lo trae el post, el post del que viene y los días `desde` y `hasta` en que se muestra. Pasado `hasta`, la tarjeta se retira sola.
- Tablón: la lista `ANUNCIOS` (vacía mientras no haya de dónde cargarla).
- Las últimas entradas del blog se leen solas al abrir la app.
- Orden de la pestaña Hoy: arriba de todo, el evento de hoy o de mañana; después, el video destacado del canal (`ESTRENO_DESTACADO`) y el último post del blog, el más reciente de los dos arriba y el otro debajo (lo acomoda sola `ordenaHoy`); y después la meditación del día.
- Estrenos del canal de YouTube (pestaña Canales): no se tocan a mano. La tarea `.github/workflows/estrenos.yml` corre cada media hora, arma `estrenos.json` con `.github/scripts/estrenos.py` y lo guarda en la rama `datos`, de donde lo lee la app. El `estrenos.json` de esta rama es solo la copia de partida. Sin clave se usa el feed público del canal, que no trae la fecha de los estrenos programados (salen como «Próximamente»); con una clave de la YouTube Data API guardada como secreto `YT_API_KEY` del repositorio, salen con día y hora.
- Listas del canal (pestaña Canales): son las secciones de la pestaña Inicio del canal, en su mismo orden. La misma tarea las trae con la clave y las guarda en `estrenos.json` (campo `listas`); si no puede, la app usa la copia `LISTAS_INICIO` de `index.html`. Para cambiar las listas o su orden alcanza con cambiarlas en Inicio del canal, en YouTube Studio.
