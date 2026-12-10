# El Santo Nombre

App de la Fraternidad del Santo Nombre, como app web instalable (PWA).

- `index.html`: la app completa (una sola página).
- `manifest.webmanifest`: nombre, colores e ícono para instalarla en el teléfono. El ícono es el logo de la cabecera del blog (elsantonombre.org) y se toma de allí.
- `sw.js`: copia local para que abra sin conexión.

Se publica con GitHub Pages desde la rama `main`.

Qué hay que tocar en `index.html` cuando cambia algo:

- Eventos del mes: la lista `EVENTOS` (fecha y hora de España) y el enlace «Ver el cartel del mes». Salen de la página «Eventos» del blog.
- Lista de oraciones del mes (canal «La oración incesante»): la fila «Oraciones de …» dentro de `VIDEOS`. Es el mismo enlace que lleva la página de oficios breves del blog.
- Itinerario: la lista `ITI` (un día por fecha, con cita, fuente y práctica).
- Tablón: la lista `ANUNCIOS` (vacía mientras no haya de dónde cargarla).
- Las últimas entradas del blog se leen solas al abrir la app.
