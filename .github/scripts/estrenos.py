#!/usr/bin/env python3
"""Arma estrenos.json: los estrenos del canal «Fraternidad del Santo Nombre» que muestra la app.

Dos fuentes, las dos oficiales de YouTube:

- Con la variable YT_API_KEY (una clave de la YouTube Data API v3), se pregunta a la API.
  Es la vía completa: trae la fecha y la hora de cada estreno programado.
- Sin clave, o si la API falla, se lee el feed público del canal. El feed no dice si un video
  ya se estrenó ni cuándo se estrena; se toma por programado el que todavía no tiene vistas,
  y se conserva la fecha de estreno que ya se conociera de antes. Un estreno nuevo queda
  entonces como «Próximamente», sin fecha.

El archivo solo se reescribe cuando cambia la lista. Cada video lleva:
  id    el identificador de YouTube
  t     el título
  f     fecha y hora (UTC) del estreno; null si está programado y no se sabe para cuándo
  prox  true si, al armar el archivo, todavía no se había estrenado
La app vuelve a mirar la hora al mostrarlos: un programado cuya hora ya pasó cuenta como estrenado.

Con la clave se guardan además las «listas»: las secciones de la pestaña Inicio del canal que son listas
de reproducción, en el orden en que el canal las muestra (id de la lista y título). Sin clave, o si esa
consulta falla, quedan las que ya estaban.
"""
import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

CANAL = 'UCVW3TaEupCwXr8oJOepbQ5A'          # Fraternidad del Santo Nombre (@elsantonombre)
MAX_PROXIMOS, MAX_ULTIMOS = 6, 10           # la app muestra 3 y 5; el resto es margen
API = 'https://www.googleapis.com/youtube/v3/'
FEED = 'https://www.youtube.com/feeds/videos.xml?channel_id=' + CANAL
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015',
      'm': 'http://search.yahoo.com/mrss/'}


def pide(url, intentos=3):
    """Devuelve el cuerpo de la respuesta. Los mensajes de error no llevan la dirección (puede tener la clave)."""
    ultimo = None
    for n in range(intentos):
        try:
            req = urllib.request.Request(url, headers={'Accept-Encoding': 'identity'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            ultimo = 'respuesta %s' % e.code
            if e.code in (400, 401, 403, 404):
                break
        except Exception as e:                       # red caída, tiempo agotado…
            ultimo = type(e).__name__
        time.sleep(2 + 3 * n)
    raise RuntimeError(ultimo or 'sin respuesta')


def fecha(s):
    """De texto ISO a fecha con zona; None si no se entiende."""
    try:
        d = datetime.fromisoformat(str(s).strip().replace('Z', '+00:00'))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def iso(d):
    return d.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def limpio(v):
    return (isinstance(v, dict) and isinstance(v.get('id'), str) and len(v['id']) == 11
            and isinstance(v.get('t'), str) and v['t'].strip() != '')


def ordena(videos, ahora):
    """Programados (del más cercano al más lejano, sin fecha al final) y luego estrenados (del más nuevo al más viejo)."""
    lejos = datetime.max.replace(tzinfo=timezone.utc)
    prox = [v for v in videos if v['prox']]
    ult = [v for v in videos if not v['prox'] and fecha(v['f'])]
    prox.sort(key=lambda v: (fecha(v['f']) or lejos, v['id']))
    ult.sort(key=lambda v: (fecha(v['f']), v['id']), reverse=True)
    return prox[:MAX_PROXIMOS] + ult[:MAX_ULTIMOS]


def con_api(clave, ahora):
    lista = 'UU' + CANAL[2:]                         # la lista de subidas del canal
    q = urllib.parse.urlencode({'part': 'contentDetails', 'maxResults': 50, 'playlistId': lista, 'key': clave})
    j = json.loads(pide(API + 'playlistItems?' + q))
    ids = [i['contentDetails']['videoId'] for i in j.get('items', []) if i.get('contentDetails', {}).get('videoId')]
    if not ids:
        raise RuntimeError('la lista de subidas vino vacía')
    q = urllib.parse.urlencode({'part': 'snippet,liveStreamingDetails', 'maxResults': 50, 'id': ','.join(ids), 'key': clave})
    j = json.loads(pide(API + 'videos?' + q))
    out = []
    for it in j.get('items', []):
        sn, vivo = it.get('snippet', {}), it.get('liveStreamingDetails', {})
        v = {'id': it.get('id'), 't': (sn.get('title') or '').strip()}
        if sn.get('liveBroadcastContent') == 'upcoming':
            f = fecha(vivo.get('scheduledStartTime'))
            v['f'], v['prox'] = (iso(f) if f else None), True
        else:
            f = fecha(vivo.get('actualStartTime')) or fecha(sn.get('publishedAt'))
            if not f:
                continue
            v['f'], v['prox'] = iso(f), False
        if limpio(v):
            out.append(v)
    if not out:
        raise RuntimeError('la API no devolvió videos')
    return ordena(out, ahora)


def lista_ok(x):
    return (isinstance(x, dict) and isinstance(x.get('id'), str) and re.fullmatch(r'[A-Za-z0-9_-]{10,64}', x['id'])
            and isinstance(x.get('t'), str) and x['t'].strip() != '')


def videos_de_lista(clave, lid, tope=50):
    """Los primeros videos de una lista, en su orden, y cuántos tiene en total. Para verla dentro de la app."""
    q = urllib.parse.urlencode({'part': 'snippet,status', 'maxResults': tope, 'playlistId': lid, 'key': clave})
    j = json.loads(pide(API + 'playlistItems?' + q))
    out = []
    for it in j.get('items', []):
        sn = it.get('snippet', {})
        vid = (sn.get('resourceId') or {}).get('videoId')
        t = (sn.get('title') or '').strip()
        if (it.get('status') or {}).get('privacyStatus') not in (None, 'public', 'unlisted'):
            continue
        if not isinstance(vid, str) or not re.fullmatch(r'[A-Za-z0-9_-]{6,20}', vid):
            continue
        if not t or t in ('Private video', 'Deleted video'):
            continue
        out.append({'id': vid, 't': t})
    total = (j.get('pageInfo') or {}).get('totalResults')
    return out, (total if isinstance(total, int) else len(out))


def listas_de_inicio(clave):
    """Las listas de la pestaña Inicio del canal, en su orden."""
    q = urllib.parse.urlencode({'part': 'snippet,contentDetails', 'channelId': CANAL, 'key': clave})
    j = json.loads(pide(API + 'channelSections?' + q))
    secciones = sorted(j.get('items', []), key=lambda s: s.get('snippet', {}).get('position', 0))
    ids = []
    for sec in secciones:
        # La API escribe el tipo todo en minúsculas («singleplaylist»), aunque la documentación diga otra cosa.
        if str(sec.get('snippet', {}).get('type')).lower() not in ('singleplaylist', 'multipleplaylists'):
            continue
        for pl in sec.get('contentDetails', {}).get('playlists', []) or []:
            if isinstance(pl, str) and pl not in ids:
                ids.append(pl)
    if not ids:
        tipos = {}
        for sec in secciones:
            t = str(sec.get('snippet', {}).get('type'))
            tipos[t] = tipos.get(t, 0) + 1
        raise RuntimeError('la API no informa listas en Inicio; secciones: %s'
                           % (', '.join('%s x%d' % kv for kv in sorted(tipos.items())) or 'ninguna'))
    titulos = {}
    for n in range(0, len(ids), 50):
        q = urllib.parse.urlencode({'part': 'snippet', 'maxResults': 50, 'id': ','.join(ids[n:n + 50]), 'key': clave})
        for it in json.loads(pide(API + 'playlists?' + q)).get('items', []):
            titulos[it.get('id')] = (it.get('snippet', {}).get('title') or '').strip()
    out = [{'id': i, 't': titulos.get(i, '')} for i in ids]
    out = [x for x in out if lista_ok(x)]
    if not out:
        raise RuntimeError('no se pudieron leer los títulos de las listas')
    for x in out:
        try:
            vs, total = videos_de_lista(clave, x['id'])
            if vs:
                x['v'], x['n'] = vs, max(total, len(vs))
        except Exception as e:
            print('::warning::No se pudieron leer los videos de la lista «%s» (%s).' % (x['t'], e))
    return out


def con_feed(anterior, ahora):
    raiz = ET.fromstring(pide(FEED))
    antes = {v['id']: v for v in anterior if limpio(v)}
    out = []
    for e in raiz.findall('a:entry', NS):
        vid = (e.findtext('yt:videoId', '', NS) or '').strip()
        titulo = html.unescape(e.findtext('a:title', '', NS) or '').strip()
        publicado = fecha(e.findtext('a:published', '', NS))
        est = e.find('m:group/m:community/m:statistics', NS)
        try:
            vistas = int(est.get('views')) if est is not None else None
        except (TypeError, ValueError):
            vistas = None
        v = {'id': vid, 't': titulo}
        p = antes.get(vid)
        if p and not p.get('prox'):                      # ya estaba estrenado: se queda con su fecha
            v['f'], v['prox'] = p.get('f'), False
        elif p:                                          # estaba programado
            f = fecha(p.get('f'))
            if f and f <= ahora:                         # llegó su hora
                v['f'], v['prox'] = iso(f), False
            elif vistas:                                 # ya se puede ver: se estrenó antes de lo anotado
                v['f'], v['prox'] = iso(ahora), False
            else:
                v['f'], v['prox'] = (iso(f) if f else None), True
        elif vistas == 0:                                # nuevo y sin vistas: programado, sin fecha conocida
            v['f'], v['prox'] = None, True
        elif publicado:
            v['f'], v['prox'] = iso(publicado), False
        else:
            continue
        if limpio(v) and (v['prox'] or fecha(v['f'])):
            out.append(v)
    if not out:
        raise RuntimeError('el feed vino vacío')
    return ordena(out, ahora)


def lee(ruta):
    try:
        with open(ruta, encoding='utf-8') as fh:
            j = json.load(fh)
        return j if isinstance(j, dict) and isinstance(j.get('videos'), list) else None
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--salida', required=True, help='archivo que se actualiza')
    ap.add_argument('--semilla', help='copia de partida si la salida todavía no existe')
    a = ap.parse_args()

    ahora = datetime.now(timezone.utc)
    previo = lee(a.salida)
    base = previo or (lee(a.semilla) if a.semilla else None) or {'videos': []}
    clave = (os.environ.get('YT_API_KEY') or '').strip()

    videos, fuente = None, None
    if clave:
        try:
            videos, fuente = con_api(clave, ahora), 'api'
        except Exception as e:
            print('::warning::La API de YouTube no respondió (%s); se usa el feed.' % e)
    if videos is None:
        try:
            videos, fuente = con_feed(base['videos'], ahora), 'feed'
        except Exception as e:
            print('::warning::No se pudo leer el feed del canal (%s). El archivo queda como estaba.' % e)
            if previo is None and base['videos']:
                videos, fuente = base['videos'], base.get('fuente', 'copia')   # primera vez: al menos la copia de partida
            else:
                return 0

    listas = None
    if clave and fuente == 'api':
        try:
            listas = listas_de_inicio(clave)
        except Exception as e:
            print('::warning::No se pudieron leer las listas de Inicio del canal (%s); quedan las que estaban.' % e)
    if listas is None:
        listas = [x for x in (base.get('listas') or []) if lista_ok(x)]

    if (previo is not None and previo.get('videos') == videos and previo.get('fuente') == fuente
            and (previo.get('listas') or []) == listas):
        print('Sin cambios (%d videos, %d listas, fuente: %s).' % (len(videos), len(listas), fuente))
        return 0
    nuevo = {'canal': CANAL, 'actualizado': iso(ahora), 'fuente': fuente, 'videos': videos}
    if listas:
        nuevo['listas'] = listas
    with open(a.salida, 'w', encoding='utf-8') as fh:
        json.dump(nuevo, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    print('Actualizado: %d programados, %d estrenados y %d listas (fuente: %s).'
          % (sum(1 for v in videos if v['prox']), sum(1 for v in videos if not v['prox']), len(listas), fuente))
    return 0


if __name__ == '__main__':
    sys.exit(main())
