"""Sonidos de los seis temas de Andromeda, hechos con síntesis (como los pads del lienzo).
Escribe temas de sonido freedesktop: <tema>/index.theme y <tema>/stereo/<evento>.oga"""
import os, subprocess, tempfile
import numpy as np
from scipy.signal import lfilter
from scipy.io import wavfile

SR = 48000
rng = np.random.default_rng(440)

def env(n0, n, dur, vol, ataque):
    t = np.arange(n) / SR - n0 / SR
    e = np.zeros(n)
    a = max(ataque, 0.001)
    m1 = (t >= 0) & (t < a)
    e[m1] = 0.0001 * (vol / 0.0001) ** (t[m1] / a)
    m2 = (t >= a) & (t < dur)
    e[m2] = vol * (0.0001 / vol) ** ((t[m2] - a) / max(dur - a, 1e-4))
    return e

def biquad(tipo, f, q):
    w = 2 * np.pi * min(f, SR * 0.45) / SR
    al = np.sin(w) / (2 * q)
    c = np.cos(w)
    if tipo == 'lowpass':
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
    elif tipo == 'highpass':
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    else:  # bandpass (ganancia de pico 0 dB)
        b = [al, 0, -al]
    a = [1 + al, -2 * c, 1 - al]
    return np.array(b) / a[0], np.array(a) / a[0]

def filtrar(x, tipo, f0, q=0.7, f1=None, n_rampa=None):
    if f1 is None:
        b, a = biquad(tipo, f0, q)
        return lfilter(b, a, x)
    out = np.zeros_like(x); zi = np.zeros(2); bloque = 64
    for i in range(0, len(x), bloque):
        frac = min(1.0, i / max(n_rampa, 1))
        f = f0 * (f1 / f0) ** frac
        b, a = biquad(tipo, f, q)
        y, zi = lfilter_estado(b, a, x[i:i + bloque], zi)
        out[i:i + bloque] = y
    return out

def lfilter_estado(b, a, x, zi):
    # Forma directa II transpuesta con estado explícito (para cambiar coeficientes por bloque)
    y = np.empty_like(x)
    z1, z2 = zi
    for k, v in enumerate(x):
        o = b[0] * v + z1
        z1 = b[1] * v - a[1] * o + z2
        z2 = b[2] * v - a[2] * o
        y[k] = o
    return y, np.array([z1, z2])

def onda(tipo, fase):
    if tipo == 'sine':
        return np.sin(fase)
    # formas con armónicos limitados para que no suenen ásperas
    salida = np.zeros_like(fase)
    for h in range(1, 40):
        if tipo == 'square' and h % 2 == 0:
            continue
        if tipo == 'triangle' and h % 2 == 0:
            continue
        if tipo == 'square':
            amp = 4 / (np.pi * h)
        elif tipo == 'triangle':
            amp = 8 / (np.pi ** 2 * h * h) * (-1) ** ((h - 1) // 2)
        else:  # sawtooth
            amp = 2 / (np.pi * h) * (-1) ** (h + 1)
        salida += amp * np.sin(h * fase)
    return salida

class Mezcla:
    def __init__(self, dur):
        self.n = int(SR * (dur + 0.25))
        self.l = np.zeros(self.n); self.r = np.zeros(self.n)
    def poner(self, x, n0, pan=0.0):
        n1 = min(self.n, n0 + len(x)); x = x[:n1 - n0]
        self.l[n0:n1] += x * np.sqrt((1 - pan) / 2) * np.sqrt(2)
        self.r[n0:n1] += x * np.sqrt((1 + pan) / 2) * np.sqrt(2)
    def tono(self, f, t, dur, tipo='sine', vol=0.2, ataque=0.005, hasta=None, rampa=None, detune=0,
             vibrato=None, filtro=None, corte=2000, q=0.7, corte_hasta=None, pan=0.0):
        n = int(SR * (dur + 0.05)); tt = np.arange(n) / SR
        f = f * 2 ** (detune / 1200)
        if hasta:
            rp = rampa or dur
            frec = np.where(tt < rp, f * (hasta * 2 ** (detune / 1200) / f) ** (tt / rp), hasta * 2 ** (detune / 1200))
        else:
            frec = np.full(n, f)
        if vibrato:
            prof = vibrato[1] * (1 / vibrato[1]) ** (np.minimum(tt, dur) / dur)
            frec = frec + prof * np.sin(2 * np.pi * vibrato[0] * tt)
        fase = 2 * np.pi * np.cumsum(frec) / SR
        x = onda(tipo, fase)
        if filtro:
            x = filtrar(x, filtro, corte, q, corte_hasta, int(SR * dur * 0.75) if corte_hasta else None)
        x *= env(0, n, dur, vol, ataque)
        self.poner(x, int(SR * t), pan)
    def ruido(self, t, dur, filtro='bandpass', corte=2000, q=1.0, hasta=None, vol=0.2, ataque=0.003, pan=0.0):
        n = int(SR * (dur + 0.02))
        x = rng.uniform(-1, 1, n)
        x = filtrar(x, filtro, corte, q, hasta, n if hasta else None)
        x *= env(0, n, dur, vol, ataque)
        self.poner(x, int(SR * t), pan)
    def campana(self, f, t, dur, vol=0.14, parciales=(1, 2.76, 5.4), pan=0.0):
        for i, p in enumerate(parciales):
            self.tono(f * p, t, dur / (1 + i * 0.8), vol=vol / (1 + i * 1.6), ataque=0.002, pan=pan)
    def madera(self, f, t, vol=0.22, pan=0.0):
        self.tono(f, t, 0.45, vol=vol, ataque=0.002, pan=pan)
        self.tono(f * 3.93, t, 0.08, vol=vol * 0.35, ataque=0.001, pan=pan)
    def final(self):
        st = np.stack([self.l, self.r], axis=1)
        st = np.tanh(st * 1.6) / 1.6           # compresión suave, como el compresor del lienzo
        pico = np.max(np.abs(st)) or 1
        st = st / pico * 0.6
        # silencio al final recortado y desvanecimiento corto para que no haga clic
        umbral = np.where(np.max(np.abs(st), axis=1) > 1e-3)[0]
        fin = (umbral[-1] + int(SR * 0.05)) if len(umbral) else len(st)
        st = st[:min(fin, len(st))]
        cola = min(len(st), int(SR * 0.02)); st[-cola:] *= np.linspace(1, 0, cola)[:, None]
        return st

# ---- Recetas: las 24 del lienzo, más apagar, aviso, dispositivos y campana --------
def receta(tema, evento):
    m = Mezcla(3.2); T = m.tono; R = m.ruido
    if tema == 'cosmico':
        if evento == 'encender':
            for i, f in enumerate([220, 329.63, 554.37, 880]):
                T(f, i * 0.12, 2.6, 'triangle' if i < 2 else 'sine', 0.08, 0.5, detune=-6, pan=-0.3 + i * 0.2)
                T(f, i * 0.12, 2.6, 'sine', 0.05, 0.5, detune=7, pan=0.3 - i * 0.2)
            R(0, 1.6, corte=300, hasta=3000, q=1.2, vol=0.05, ataque=0.6)
        elif evento == 'apagar':
            for i, f in enumerate([880, 554.37, 329.63, 220]):
                T(f, i * 0.1, 1.5, 'triangle' if i > 1 else 'sine', 0.07, 0.08, detune=-5)
            R(0, 1.0, corte=2500, hasta=300, q=1.2, vol=0.04, ataque=0.2)
        elif evento == 'notificacion':
            m.campana(987.77, 0, 1.1, 0.12, pan=-0.15); m.campana(1318.51, 0.14, 1.4, 0.12, pan=0.15)
        elif evento == 'aviso':
            m.campana(1174.66, 0, 0.9, 0.11); T(587.33, 0.02, 0.5, 'triangle', 0.08, 0.01)
        elif evento == 'error':
            T(293.66, 0, 0.28, 'triangle', 0.16, filtro='lowpass', corte=900)
            T(220, 0.16, 0.4, 'triangle', 0.16, filtro='lowpass', corte=700)
        elif evento in ('volumen', 'campana'):
            T(1760, 0, 0.07, vol=0.12); R(0, 0.02, 'highpass', 4000, vol=0.05)
        elif evento == 'conectar':
            m.campana(1318.51, 0, 0.6, 0.1); m.campana(1975.53, 0.09, 0.8, 0.1)
        elif evento == 'desconectar':
            m.campana(1975.53, 0, 0.6, 0.1); m.campana(1318.51, 0.09, 0.8, 0.1)
    elif tema == 'cristal':
        if evento == 'encender':
            for i, f in enumerate([1046.5, 1318.51, 1567.98, 2093]):
                m.campana(f, i * 0.09, 1.3, 0.1, (1, 2.76, 5.4, 8.9), pan=-0.4 + i * 0.27)
            R(0.3, 0.9, 'highpass', 7000, vol=0.02, ataque=0.3)
        elif evento == 'apagar':
            for i, f in enumerate([2093, 1567.98, 1318.51, 1046.5]):
                m.campana(f, i * 0.09, 1.1, 0.09, (1, 2.76, 5.4), pan=0.4 - i * 0.27)
        elif evento == 'notificacion':
            m.campana(1567.98, 0, 1.5, 0.14, (1, 2.76, 5.4, 8.9))
        elif evento == 'aviso':
            m.campana(1396.91, 0, 0.9, 0.11, (1, 2.76, 5.4))
        elif evento == 'error':
            for d in (0, 0.18):
                m.campana(1318.51, d, 0.5, 0.09); m.campana(1396.91, d, 0.5, 0.09)
        elif evento in ('volumen', 'campana'):
            m.campana(2637, 0, 0.25, 0.08, (1, 2.76))
        elif evento == 'conectar':
            m.campana(1567.98, 0, 0.5, 0.1, (1, 2.76)); m.campana(2093, 0.08, 0.7, 0.1, (1, 2.76))
        elif evento == 'desconectar':
            m.campana(2093, 0, 0.5, 0.1, (1, 2.76)); m.campana(1567.98, 0.08, 0.7, 0.1, (1, 2.76))
    elif tema == 'metal':
        if evento == 'encender':
            R(0, 0.12, corte=3200, q=6, vol=0.18)
            T(1180, 0, 0.5, vol=0.06); T(2950, 0, 0.35, vol=0.04)
            T(320, 0.12, 0.7, vol=0.1, vibrato=(28, 60))
            T(110, 0.5, 0.35, vol=0.2, hasta=60, rampa=0.3)
        elif evento == 'apagar':
            T(320, 0, 0.6, vol=0.1, vibrato=(22, 50))
            R(0.35, 0.1, corte=2600, q=5, vol=0.15); T(90, 0.38, 0.3, vol=0.18, hasta=55, rampa=0.25)
        elif evento == 'notificacion':
            R(0, 0.025, 'highpass', 2500, vol=0.16); R(0.06, 0.025, 'highpass', 2500, vol=0.14)
            T(2093, 0.08, 0.5, vol=0.06); T(5023, 0.08, 0.3, vol=0.025)
        elif evento == 'aviso':
            R(0, 0.03, 'highpass', 2200, vol=0.15); T(1760, 0.02, 0.45, vol=0.06)
        elif evento == 'error':
            T(180, 0, 0.6, vol=0.16, vibrato=(16, 55)); R(0, 0.05, corte=1800, q=4, vol=0.1)
        elif evento in ('volumen', 'campana'):
            R(0, 0.018, 'highpass', 3500, vol=0.18); T(3100, 0, 0.06, vol=0.04)
        elif evento == 'conectar':
            R(0, 0.02, 'highpass', 3000, vol=0.15); T(1567.98, 0.02, 0.3, vol=0.05); T(2349.32, 0.1, 0.35, vol=0.05)
        elif evento == 'desconectar':
            R(0, 0.02, 'highpass', 3000, vol=0.15); T(2349.32, 0.02, 0.3, vol=0.05); T(1567.98, 0.1, 0.35, vol=0.05)
    elif tema == 'papel':
        if evento == 'encender':
            R(0, 0.35, corte=2600, q=0.8, vol=0.09, ataque=0.05)
            T(120, 0.32, 0.25, vol=0.26, hasta=55, rampa=0.18); R(0.32, 0.12, 'lowpass', 500, vol=0.14)
            for i, f in enumerate([523.25, 659.25, 783.99]):
                m.madera(f, 0.6 + i * 0.07, 0.16, pan=-0.3 + i * 0.3)
        elif evento == 'apagar':
            for i, f in enumerate([783.99, 659.25, 523.25]):
                m.madera(f, i * 0.08, 0.15, pan=0.3 - i * 0.3)
            R(0.3, 0.3, corte=2200, q=0.8, vol=0.07, ataque=0.05)
        elif evento == 'notificacion':
            m.madera(783.99, 0); m.madera(1046.5, 0.13)
        elif evento == 'aviso':
            m.madera(698.46, 0, 0.2)
        elif evento == 'error':
            for d in (0, 0.16):
                T(160, d, 0.16, vol=0.24, hasta=120, rampa=0.1); R(d, 0.06, 'lowpass', 900, vol=0.12)
        elif evento in ('volumen', 'campana'):
            R(0, 0.012, corte=5200, q=2, vol=0.14)
        elif evento == 'conectar':
            m.madera(659.25, 0, 0.17); m.madera(987.77, 0.09, 0.17)
        elif evento == 'desconectar':
            m.madera(987.77, 0, 0.17); m.madera(659.25, 0.09, 0.17)
    elif tema == 'lino':
        if evento == 'encender':
            R(0, 0.1, 'lowpass', 250, vol=0.12)
            for i, f in enumerate([174.61, 220, 261.63, 329.63]):
                T(f, 0, 2.0, 'triangle', 0.07, 0.25, pan=-0.3 + i * 0.2)
            T(349.23, 0.2, 1.6, 'sawtooth', 0.025, 0.4, filtro='lowpass', corte=1200)
        elif evento == 'apagar':
            for i, f in enumerate([329.63, 261.63, 220, 174.61]):
                T(f, i * 0.09, 1.3, 'triangle', 0.07, 0.03)
            R(0.4, 0.12, 'lowpass', 250, vol=0.1)
        elif evento == 'notificacion':
            T(2000, 0, 0.03, 'square', 0.05, filtro='highpass', corte=1500)
            T(523.25, 0.03, 0.6, 'triangle', 0.14, 0.01); T(698.46, 0.17, 0.8, 'triangle', 0.14, 0.01)
        elif evento == 'aviso':
            T(2000, 0, 0.03, 'square', 0.05, filtro='highpass', corte=1500); T(622.25, 0.03, 0.7, 'triangle', 0.13, 0.01)
        elif evento == 'error':
            R(0, 0.2, 'lowpass', 220, vol=0.2); T(100, 0, 0.25, vol=0.18, hasta=70, rampa=0.2)
        elif evento in ('volumen', 'campana'):
            R(0, 0.03, 'lowpass', 1200, vol=0.12); T(880, 0, 0.05, 'triangle', 0.05)
        elif evento == 'conectar':
            T(440, 0, 0.4, 'triangle', 0.12, 0.01); T(659.25, 0.1, 0.5, 'triangle', 0.12, 0.01)
        elif evento == 'desconectar':
            T(659.25, 0, 0.4, 'triangle', 0.12, 0.01); T(440, 0.1, 0.5, 'triangle', 0.12, 0.01)
    elif tema == 'consola':
        if evento == 'encender':
            for f in (110, 164.81, 220):
                T(f, 0, 1.6, 'sawtooth', 0.05, 0.05, detune=-8, filtro='lowpass', corte=200, corte_hasta=5000, q=6, pan=-0.4)
                T(f, 0, 1.6, 'sawtooth', 0.05, 0.05, detune=8, filtro='lowpass', corte=200, corte_hasta=5000, q=6, pan=0.4)
            T(55, 0, 1.5, vol=0.12, ataque=0.3)
            for i, f in enumerate([440, 554.37, 659.25, 880]):
                T(f, 1.0 + i * 0.07, 0.12, 'square', 0.05, filtro='lowpass', corte=4000, pan=-0.3 + i * 0.2)
        elif evento == 'apagar':
            for f in (220, 164.81, 110):
                T(f, 0, 1.0, 'sawtooth', 0.05, 0.02, filtro='lowpass', corte=4000, corte_hasta=150, q=6)
            T(55, 0, 0.9, vol=0.1, ataque=0.05)
        elif evento == 'notificacion':
            for i, f in enumerate([659.25, 830.61, 987.77]):
                T(f, i * 0.06, 0.12, 'square', 0.06, filtro='lowpass', corte=4500, pan=-0.2 + i * 0.2)
            T(1318.51, 0.18, 0.3, vol=0.06)
        elif evento == 'aviso':
            T(880, 0, 0.1, 'square', 0.06, filtro='lowpass', corte=4000); T(880, 0.14, 0.1, 'square', 0.06, filtro='lowpass', corte=4000)
        elif evento == 'error':
            T(220, 0, 0.35, 'square', 0.07, hasta=146.83, rampa=0.3, filtro='lowpass', corte=1400)
            T(110, 0, 0.35, 'sawtooth', 0.05, hasta=73.42, rampa=0.3, filtro='lowpass', corte=900)
        elif evento in ('volumen', 'campana'):
            T(1500, 0, 0.04, 'square', 0.05, filtro='lowpass', corte=5000)
        elif evento == 'conectar':
            T(659.25, 0, 0.1, 'square', 0.06, filtro='lowpass', corte=4500); T(987.77, 0.08, 0.14, 'square', 0.06, filtro='lowpass', corte=4500)
        elif evento == 'desconectar':
            T(987.77, 0, 0.1, 'square', 0.06, filtro='lowpass', corte=4500); T(659.25, 0.08, 0.14, 'square', 0.06, filtro='lowpass', corte=4500)
    return m.final()

TEMAS = {
    'cosmico': ('Andromeda cósmico', 'Andromeda Cosmic', 'Pads y campanas de vidrio', 'Pads and glass bells'),
    'cristal': ('Andromeda: Cristal brillante', 'Andromeda: Glossy Glass', 'Campanas de cristal', 'Crystal bells'),
    'metal': ('Andromeda: Metal y tela', 'Andromeda: Metal and Cloth', 'Aluminio y resortes', 'Aluminum and springs'),
    'papel': ('Andromeda: Cuero y papel', 'Andromeda: Leather and Paper', 'Papel, un sello y madera', 'Paper, a stamp and wood'),
    'lino': ('Andromeda: Cuero y lino', 'Andromeda: Leather and Linen', 'Latón, tela y cuero', 'Brass, cloth and leather'),
    'consola': ('Andromeda: Consola luminosa', 'Andromeda: Glowing Console', 'Sintetizador y barridos', 'Synth and sweeps'),
}
# evento de la receta → nombres del estándar freedesktop que lo usan
EVENTOS = {
    'encender': ['desktop-login', 'service-login'],
    'apagar': ['desktop-logout', 'service-logout'],
    'notificacion': ['message-new-instant', 'message-new-email', 'dialog-information', 'message', 'window-attention'],
    'aviso': ['dialog-warning', 'battery-low', 'power-unplug'],
    'error': ['dialog-error', 'battery-caution', 'suspend-error'],
    'volumen': ['audio-volume-change'],
    'campana': ['bell', 'bell-window-system'],
    'conectar': ['device-added', 'power-plug'],
    'desconectar': ['device-removed'],
}

def escribir(destino):
    for tema, (es, en, desc_es, desc_en) in TEMAS.items():
        carpeta = os.path.join(destino, f'andromeda-{tema}', 'stereo')
        os.makedirs(carpeta, exist_ok=True)
        with open(os.path.join(destino, f'andromeda-{tema}', 'index.theme'), 'w', encoding='utf-8') as f:
            f.write(f'[Sound Theme]\nName={en}\nName[es]={es}\nComment={desc_en}, by Andromeda Linux\n'
                    f'Comment[es]={desc_es}, de Andromeda Linux\nInherits=ocean,freedesktop\nDirectories=stereo\n\n'
                    '[stereo]\nOutputProfile=stereo\n')
        for evento, nombres in EVENTOS.items():
            audio = receta(tema, evento)
            with tempfile.NamedTemporaryFile(suffix='.wav') as tmp:
                wavfile.write(tmp.name, SR, (audio * 32767).astype(np.int16))
                base = os.path.join(carpeta, nombres[0] + '.oga')
                subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp.name, '-c:a', 'libvorbis', '-q:a', '5',
                                '-metadata', f'title={es}: {nombres[0]}', '-metadata', 'artist=Andromeda Linux',
                                '-f', 'ogg', base], check=True)
            for otro in nombres[1:]:
                destino_otro = os.path.join(carpeta, otro + '.oga')
                if os.path.lexists(destino_otro):
                    os.remove(destino_otro)
                os.symlink(nombres[0] + '.oga', destino_otro)
        print('tema', tema, 'listo')

if __name__ == '__main__':
    import sys
    escribir(sys.argv[1])
