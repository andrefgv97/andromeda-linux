"""Imágenes de la pantalla de bienvenida (vinilo, brazo) y vistas previas del tema."""
import os, sys, math
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from componer import componer

SAL = os.environ.get('SALIDA', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'salida')) + '/'
FUENTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../system_files/usr/share/fonts/andromeda') + '/'

def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def vinilo(N=1024):
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    c = (N - 1) / 2
    dx, dy = (x - c) / (N / 2), (y - c) / (N / 2)
    r = np.sqrt(dx * dx + dy * dy); th = np.arctan2(dy, dx)
    rng = np.random.default_rng(78)
    base = np.array([14, 13, 36], np.float32) / 255
    surcos = 0.5 + 0.5 * np.sin(2 * np.pi * r * 70 + rng.normal(0, 0.15, r.shape).astype(np.float32))
    zona = suave(0.36, 0.40, r) * suave(0.985, 0.95, r)
    brillo_anis = (np.abs(np.cos(th - 0.6)) ** 18 + 0.6 * np.abs(np.cos(th + 1.1)) ** 26)  # dos cuñas de luz
    luz = zona * (0.05 + 0.07 * surcos) + zona * brillo_anis * (0.10 + 0.10 * surcos)
    tinte = np.array([0.75, 0.68, 1.0], np.float32)
    rgb = base + luz[..., None] * tinte
    borde = np.exp(-((r - 0.985) / 0.006) ** 2) * 0.35
    rgb += borde[..., None] * np.array([0.8, 0.78, 1.0])
    a = suave(1.0, 0.99, r)
    img = np.dstack([np.clip(rgb, 0, 1), a])
    return Image.fromarray((img * 255).astype(np.uint8), 'RGBA')

BRAZO_SVG = '''<svg xmlns="http://www.w3.org/2000/svg" width="300" height="440" viewBox="0 0 300 440">
  <defs>
    <linearGradient id="metal" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#F4F2FF"/><stop offset="0.45" stop-color="#BDB8E6"/><stop offset="1" stop-color="#6F6AA6"/>
    </linearGradient>
    <radialGradient id="pivote" cx="0.4" cy="0.35" r="0.7">
      <stop offset="0" stop-color="#5A5690"/><stop offset="1" stop-color="#1C1A3E"/>
    </radialGradient>
  </defs>
  <rect x="226" y="8" width="44" height="30" rx="7" fill="url(#pivote)" stroke="#8B82D6" stroke-width="2"/>
  <path d="M248 60 L242 250 Q240 300 170 372" fill="none" stroke="url(#metal)" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M248 60 L242 250 Q240 300 170 372" fill="none" stroke="#FFFFFF" stroke-opacity="0.35" stroke-width="3" stroke-linecap="round"/>
  <circle cx="248" cy="60" r="36" fill="url(#pivote)" stroke="#A78BFA" stroke-width="3"/>
  <circle cx="248" cy="60" r="12" fill="url(#metal)"/>
  <g transform="rotate(38 166 380)">
    <rect x="138" y="362" width="58" height="34" rx="7" fill="url(#metal)" stroke="#5A5690" stroke-width="2"/>
    <rect x="152" y="396" width="20" height="12" rx="3" fill="#22D3EE"/>
  </g>
</svg>
'''

def fuente(nombre, tam):
    return ImageFont.truetype(FUENTES + nombre, tam)

def emblema(d, cx, cy, s, color1=(139, 92, 246), color2=(34, 211, 238)):
    # emblema (galaxia inclinada) dibujado con elipses giradas
    capa = Image.new('RGBA', (int(s * 2.4), int(s * 2.4)), (0, 0, 0, 0))
    dd = ImageDraw.Draw(capa)
    w, h = capa.size
    for rx, ry, col, wd in [(s * 1.05, s * 0.44, color1, max(2, int(s * 0.12))), (s * 0.62, s * 0.25, color2, max(2, int(s * 0.1)))]:
        dd.ellipse([w / 2 - rx, h / 2 - ry, w / 2 + rx, h / 2 + ry], outline=col + (255,), width=wd)
    dd.ellipse([w / 2 - s * 0.19, h / 2 - s * 0.19, w / 2 + s * 0.19, h / 2 + s * 0.19], fill=(255, 247, 232, 255))
    capa = capa.rotate(28, resample=Image.BICUBIC)
    d.alpha_composite(capa, (int(cx - w / 2), int(cy - h / 2)))

def escritorio(W, H):
    img = componer(W, H).convert('RGBA')
    k = W / 1920
    capa = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    alto_barra = int(36 * k)
    d.rectangle([0, 0, W, alto_barra], fill=(18, 16, 46, 150))
    d.line([0, alto_barra, W, alto_barra], fill=(232, 230, 255, 30), width=max(1, int(k)))
    tom = fuente('Tomorrow-Regular.ttf', int(15 * k)); tom_b = fuente('Tomorrow-SemiBold.ttf', int(15 * k))
    x = int(54 * k)
    for i, t in enumerate(['Archivos', 'Editar', 'Ver', 'Ir', 'Ayuda']):
        d.text((x, alto_barra / 2), t, font=tom_b if i == 0 else tom, fill=(232, 230, 255, 235), anchor='lm')
        x += d.textlength(t, font=tom) + int(22 * k)
    d.text((W - int(18 * k), alto_barra / 2), 'lun 7 dic   21:30', font=tom, fill=(232, 230, 255, 240), anchor='rm')
    for i in range(3):
        cx = W - int(190 * k) - i * int(28 * k)
        d.ellipse([cx - 6 * k, alto_barra / 2 - 6 * k, cx + 6 * k, alto_barra / 2 + 6 * k], outline=(232, 230, 255, 200), width=max(1, int(2 * k)))
    # dock flotante
    n = 7; lado = int(56 * k); hueco = int(12 * k); pad = int(12 * k)
    ancho = n * lado + (n - 1) * hueco + 2 * pad + int(70 * k)
    x0 = (W - ancho) // 2; y0 = H - int(24 * k) - lado - 2 * pad
    d.rounded_rectangle([x0, y0, x0 + ancho, y0 + lado + 2 * pad], radius=int(24 * k), fill=(26, 24, 64, 150), outline=(232, 230, 255, 45), width=max(1, int(k)))
    colores = [((167, 139, 250), (76, 47, 184)), ((103, 232, 249), (14, 106, 138)), ((34, 211, 238), (124, 58, 237)),
               ((249, 168, 212), (124, 58, 237)), ((22, 20, 58), (8, 8, 26)), ((59, 47, 143), (18, 15, 46)), ((232, 230, 255), (111, 106, 166))]
    for i, (c1, c2) in enumerate(colores):
        ix = x0 + pad + i * (lado + hueco); iy = y0 + pad
        ico = Image.new('RGBA', (lado, lado), (0, 0, 0, 0)); di = ImageDraw.Draw(ico)
        for yy in range(lado):
            t = yy / lado
            col = tuple(int(c1[j] * (1 - t) + c2[j] * t) for j in range(3)) + (255,)
            di.line([0, yy, lado, yy], fill=col)
        mascara = Image.new('L', (lado, lado), 0); ImageDraw.Draw(mascara).rounded_rectangle([0, 0, lado - 1, lado - 1], radius=int(15 * k), fill=255)
        ico.putalpha(mascara)
        brillo = Image.new('RGBA', (lado, lado), (0, 0, 0, 0)); ImageDraw.Draw(brillo).rounded_rectangle([0, 0, lado - 1, lado // 2], radius=int(15 * k), fill=(255, 255, 255, 50))
        brillo.putalpha(Image.fromarray(np.minimum(np.array(brillo.getchannel('A')), np.array(mascara))))
        ico.alpha_composite(brillo)
        capa.alpha_composite(ico, (ix, iy))
    sx = x0 + pad + n * (lado + hueco)
    d.line([sx, y0 + pad + 8 * k, sx, y0 + pad + lado - 8 * k], fill=(232, 230, 255, 60), width=max(1, int(k)))
    d.rounded_rectangle([sx + hueco, y0 + pad, sx + hueco + lado, y0 + pad + lado], radius=int(15 * k), fill=(255, 255, 255, 30), outline=(232, 230, 255, 60))
    img.alpha_composite(capa)
    emblema(img, int(28 * k), alto_barra / 2, 9 * k)
    return img.convert('RGB')

def splash(W, H):
    img = Image.open(SAL + 'cielo.jpg').convert('RGB').resize((W, H), Image.LANCZOS).convert('RGBA')
    k = W / 1920
    lado = int(min(W, H) * 0.36)
    cx, cy = W // 2, int(H * 0.44)
    v = vinilo().resize((lado, lado), Image.LANCZOS)
    img.alpha_composite(v, (cx - lado // 2, cy - lado // 2))
    g = Image.open(SAL + 'disco.png').resize((int(lado * 0.98), int(lado * 0.98)), Image.LANCZOS)
    img.alpha_composite(g, (cx - g.width // 2, cy - g.height // 2))
    d = ImageDraw.Draw(img)
    marca = fuente('Syncopate-Bold.ttf', int(40 * k)); linux = fuente('Tomorrow-Light.ttf', int(40 * k)); txt = fuente('Tomorrow-Regular.ttf', int(17 * k))
    t1 = 'ANDROMEDA'
    a1 = d.textlength(t1, font=marca) + 8 * k * len(t1); a2 = d.textlength(' Linux', font=linux)
    x = cx - (a1 + a2) / 2; y = cy + lado // 2 + int(56 * k)
    for ch in t1:
        d.text((x, y), ch, font=marca, fill=(244, 242, 255, 255), anchor='ls'); x += d.textlength(ch, font=marca) + 8 * k
    d.text((x, y), ' Linux', font=linux, fill=(196, 181, 253, 255), anchor='ls')
    d.text((cx, y + int(40 * k)), 'Alineando constelaciones…', font=txt, fill=(232, 230, 255, 210), anchor='ms')
    return img.convert('RGB')

if __name__ == '__main__':
    destino = sys.argv[1]
    vinilo().save(destino + '/vinilo.png', optimize=True)
    open(destino + '/brazo.svg', 'w').write(BRAZO_SVG)
    escritorio(1920, 1080).save(destino + '/fullscreenpreview.jpg', quality=86)
    escritorio(1920, 1080).resize((600, 337), Image.LANCZOS).save(destino + '/preview.png', optimize=True)
    splash(1920, 1080).resize((300, 169), Image.LANCZOS).save(destino + '/splash.png', optimize=True)
    splash(1920, 1080).save(destino + '/splash-grande.jpg', quality=86)
    print('ok')
