#!/usr/bin/env python3
"""Arma los íconos de la app a partir del logo del blog (el rostro de Cristo de la cabecera).

Uso, desde la raíz del repositorio:

    python3 .github/scripts/iconos.py

Lee icons/fuente.png (copia del logo tal como está en el blog) y escribe en icons/:

- logo.png               el medallón de la bienvenida y de la primera pantalla (cuadrado; lo redondea la página)
- icon-192.png, icon-512.png   ícono redondo, con las esquinas transparentes: es el que Android muestra
                         en la pantalla de arranque cuando no usa el recortable
- icon-maskable-512.png  ícono cuadrado y lleno, que cada teléfono recorta a su forma (círculo, etc.)
- apple-touch-icon.png   ícono para iPhone
- favicon-32.png         pestaña del navegador (redondo)

Si cambia el logo del blog: reemplazar icons/fuente.png, correr esto y subir VERSION en sw.js.
Necesita Pillow (pip install pillow).
"""
import argparse
import os

from PIL import Image, ImageDraw


def cuadrado(img, arriba):
    """Recorte cuadrado: centrado a lo ancho; a lo alto, `arriba` va de 0 (borde superior) a 1 (inferior)."""
    w, h = img.size
    lado = min(w, h)
    x = (w - lado) // 2
    y = int(round((h - lado) * arriba))
    return img.crop((x, y, x + lado, y + lado))


def sobre_fondo(img, fondo):
    base = Image.new('RGBA', img.size, fondo)
    base.alpha_composite(img)
    return base.convert('RGB')


def redondo(img, lado):
    """El recorte cuadrado, en círculo y con las esquinas transparentes."""
    img = img.resize((lado, lado), Image.LANCZOS).convert('RGBA')
    g = 4
    mascara = Image.new('L', (lado * g, lado * g), 0)
    ImageDraw.Draw(mascara).ellipse((0, 0, lado * g - 1, lado * g - 1), fill=255)
    img.putalpha(mascara.resize((lado, lado), Image.LANCZOS))
    return img


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--fuente', default='icons/fuente.png')
    p.add_argument('--salida', default='icons')
    p.add_argument('--fondo', default='#ffffff', help='color detrás del logo donde sea transparente y en el margen')
    p.add_argument('--arriba', type=float, default=0.5, help='posición vertical del recorte cuadrado, de 0 a 1')
    p.add_argument('--margen', type=float, default=1.0,
                   help='tamaño del logo dentro del ícono recortable: 1 lo llena; 0.8 lo deja entero en la zona segura')
    a = p.parse_args()

    logo = cuadrado(Image.open(a.fuente).convert('RGBA'), a.arriba)
    lleno = sobre_fondo(logo, a.fondo)
    os.makedirs(a.salida, exist_ok=True)

    def guarda(img, nombre, lado):
        img.resize((lado, lado), Image.LANCZOS).save(os.path.join(a.salida, nombre), optimize=True)

    guarda(lleno, 'logo.png', 408)
    guarda(lleno, 'apple-touch-icon.png', 180)
    for nombre, lado in (('icon-192.png', 192), ('icon-512.png', 512), ('favicon-32.png', 32)):
        redondo(lleno, lado).save(os.path.join(a.salida, nombre), optimize=True)

    lado = 512
    dentro = int(round(lado * a.margen))
    con_margen = Image.new('RGB', (lado, lado), a.fondo)
    con_margen.paste(lleno.resize((dentro, dentro), Image.LANCZOS), ((lado - dentro) // 2, (lado - dentro) // 2))
    con_margen.save(os.path.join(a.salida, 'icon-maskable-512.png'), optimize=True)


if __name__ == '__main__':
    main()
