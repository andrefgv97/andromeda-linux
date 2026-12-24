"""Compara mis nombres con los del guion de t2linux, archivo por archivo."""
import hashlib, sys, tarfile
import firmware_apple as f
suma = lambda d: hashlib.sha256(d).hexdigest()[:16]
suyos = {}
with tarfile.open("/w/suyo.tar") as t:
    for x in t:
        if "brcmbt43" not in x.name or "4377" in x.name:
            suyos[x.name] = suma(t.extractfile(x.name).read())
mios = {n: suma(c) for n, c in f.renombrar(f.de_carpeta(sys.argv[1])).items()}
print(len(suyos), "suyos;", len(mios), "míos")
print("solo suyos:", sorted(suyos.keys() - mios.keys())[:40])
print("solo míos:", sorted(mios.keys() - suyos.keys())[:40])
print("distintos:", [n for n in suyos.keys() & mios.keys() if suyos[n] != mios[n]][:40])
import os
for c, d, a in os.walk(sys.argv[1] + "/wifi"):
    if os.path.basename(c) in f.CHIPS:
        e = [x + " -> " + os.readlink(os.path.join(c, x)) for x in a if os.path.islink(os.path.join(c, x))]
        print(os.path.basename(c), len(a), "archivos,", len(e), "enlaces:", e[:12])
for n in sorted(mios):
    print("  ", n)
total = sum(len(c) for c in f.renombrar(f.de_carpeta(sys.argv[1])).values())
print(f"{total/1e6:.1f} MB")
# Ida y vuelta por un .tar.gz, como lo deja el guion de macOS.
import subprocess
subprocess.run(["tar", "-czf", "/w/crudo.tar.gz", "-C", sys.argv[1], "wifi", "bluetooth"], check=True)
otra = {n: suma(c) for n, c in f.renombrar(f.de_archivo("/w/crudo.tar.gz")).items()}
print("por el .tar.gz:", "igual" if otra == mios else "DISTINTO")
print("solo por el tar:", sorted(otra.keys() - mios.keys()), "faltan por el tar:", sorted(mios.keys() - otra.keys()), "distintos:", [n for n in otra.keys() & mios.keys() if otra[n] != mios[n]])
with tarfile.open("/w/crudo.tar.gz") as t:
    raros = [(x.name, x.type, x.linkname) for x in t.getmembers() if not (x.isreg() or x.issym() or x.isdir())]
    print(len(raros), "raros", raros[:5])
print("bluetooth 4377:", sorted(x for x in os.listdir(sys.argv[1] + "/bluetooth") if "4377" in x))
