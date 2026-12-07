<p align="center">
  <img src="system_files/usr/share/pixmaps/andromeda-logo.png" width="160" alt="Andromeda Linux">
</p>

# Andromeda Linux

**A studio for musicians that is ready to play.** Andromeda Linux is an atomic, image-based Linux distribution built on [Bazzite](https://bazzite.gg) (Fedora Atomic + KDE Plasma) with [bootc](https://bootc.dev). This repository builds the images (x86_64 and ARM) and publishes them to the GitHub Container Registry. Status: **phase 1, "Hello, Andromeda"** (personal testing).

---

Andromeda Linux es una distribución atómica para músicos, lista también para jugar, construida sobre Bazzite con bootc. Este repositorio compila las imágenes y las publica en GitHub Container Registry (GHCR).

**Estado: fase 1, «Hola, Andromeda».** El sistema ya se presenta como Andromeda (menú de arranque, «Acerca de este sistema» y la terminal), trae el comando `andromeda` y los canales testing y stable. El estudio de audio llega en la fase 2.

## Variantes

| Imagen | Para | Base |
|---|---|---|
| `ghcr.io/andrefgv97/andromeda` | Tarjetas AMD o Intel, y máquinas virtuales | `bazzite:stable` |
| `ghcr.io/andrefgv97/andromeda-nvidia` | NVIDIA GTX 900 y 1000 (Maxwell y Pascal, como la GTX 1060) | `bazzite-nvidia:stable`, controlador 580 de soporte largo |
| `ghcr.io/andrefgv97/andromeda-arm` | ARM (aarch64): máquinas virtuales en una Mac con Apple Silicon, como la Mac Studio | `quay.io/fedora/fedora-kinoite:45` |

Las tarjetas NVIDIA GTX 16 y RTX usan otro controlador: tendrán su propia variante (`andromeda-nvidia-open`, sobre `bazzite-nvidia-open`) antes de que la distro sea pública.

**Sobre ARM:** Bazzite solo existe para x86_64, así que `andromeda-arm` parte de Fedora Kinoite. Trae todo lo de Andromeda, pero no Steam ni el resto de lo que Bazzite añade para jugar. Está pensada para máquinas virtuales; instalarla directo en una Mac con Apple Silicon requeriría Asahi Linux, que queda fuera de la 1.0.

## Canales

- **testing**: cada compilación. Se compila al subir cambios y, a diario, solo si la base (Bazzite o Fedora Kinoite) cambió.
- **stable**: una versión de testing ya probada. Se promueve a mano en *Actions → Promover a stable*; ahí mismo se puede regresar stable a una versión anterior.

Cada versión queda también con fecha (`testing-45.20261204`, `stable-45.20261204`) por si hace falta volver a ella.

## Probarla

Antes de empezar, los paquetes de GHCR tienen que ser públicos (paso 3 de «Configuración inicial»). Mientras sean privados, el equipo no tiene permiso para descargar la imagen ni sus actualizaciones.

1. Instala Bazzite con la ISO que corresponde a tu tarjeta (en la máquina virtual, la de AMD/Intel; en la PC con GTX 1060, la de NVIDIA GTX 9xx/10xx).
2. Abre una terminal y cámbiate a Andromeda:

   ```bash
   # máquina virtual o tarjeta AMD/Intel
   sudo bootc switch ghcr.io/andrefgv97/andromeda:testing
   # PC con GTX 1060
   sudo bootc switch ghcr.io/andrefgv97/andromeda-nvidia:testing
   ```

3. Reinicia. Si abres el menú de arranque (con Esc mientras enciende), la entrada dice «Andromeda Linux».
4. Escribe `andromeda` en la terminal para ver la imagen, el canal y la versión.

**En la Mac Studio (ARM):** crea una máquina virtual ARM (con UTM o con tu Andromeda Capsule) e instala Fedora Kinoite 45 con su ISO para aarch64. Después, desde su terminal:

```bash
sudo bootc switch ghcr.io/andrefgv97/andromeda-arm:testing
```

Cuando la firma esté configurada, corre una vez `andromeda canal testing`: a partir de ahí, cada actualización se instala solo si trae la firma de Andromeda.

**Para volver atrás:** elige la entrada anterior en el menú de arranque (el sistema siempre guarda la versión previa), o corre `andromeda base` para regresar a la base (Bazzite, o Fedora Kinoite en ARM). Tus archivos, ajustes y apps de Flatpak se conservan.

### Lista de prueba de la fase 1

- [ ] Arranca en la máquina virtual (variante `andromeda`).
- [ ] «Acerca de este sistema» dice Andromeda Linux, con el emblema.
- [ ] `andromeda` muestra imagen, canal y versión; `ujust andromeda-channel` cambia de canal.
- [ ] Arranca en la PC (variante `andromeda-nvidia`).
- [ ] Abre un juego de Steam en la PC.
- [ ] Arranca en una máquina virtual ARM en la Mac Studio (variante `andromeda-arm`).
- [ ] `andromeda actualizar` encuentra una versión nueva y entra al reiniciar.

## Actualizar

No hay que reinstalar nunca. El equipo no sigue a Bazzite ni a Fedora: sigue a la imagen de Andromeda, que trae la base y lo que este repositorio añade en una sola pieza. Una función nueva llega igual que una actualización de la base:

1. Un cambio en este repositorio, o una base nueva, produce una imagen nueva en el canal testing.
2. El equipo la descarga solo, en segundo plano: a diario, o al encenderlo si estaba apagado a esa hora.
3. Entra en el siguiente reinicio. La versión anterior queda guardada por si hay que volver.

Para no esperar: `andromeda actualizar` y reinicia (en las variantes x86 hace lo mismo que `ujust update`). El comando `andromeda` avisa si ya hay una versión esperando el reinicio.

En las variantes x86 la descarga automática se pospone si la laptop va con menos de 20 % de batería, si la conexión es de datos medidos o si el equipo está muy ocupado; `andromeda actualizar` no hace esas pausas.

Lo que no viaja en la imagen, y por eso una actualización no lo toca: tus archivos, tus ajustes y tus apps de Flatpak. Las apps se actualizan aparte (solas en las variantes x86; desde Discover en ARM).

## Privacidad y seguridad

Andromeda no trae telemetría ni acceso remoto encendido, y cada compilación lo comprueba: si la revisión del paso `95` encuentra algo, la imagen no se publica. El resultado completo queda en el registro de cada compilación (*Actions → Compilar Andromeda → una variante → Build image → 95-audit.sh*).

**Lo que Andromeda apaga**

- **Count Me**, el conteo anónimo de Fedora: al encender y cada pocos días avisa a los servidores de Fedora que el equipo existe y qué tan viejo es, sin datos personales. Era lo único de la base que enviaba algo sin que lo pidieras.
- **Acceso remoto**: SSH, Cockpit, Tailscale, Sunshine y los escritorios remotos vienen instalados pero apagados, también en instalaciones nuevas. Para usarlos en las variantes x86: `ujust ssh enable`, `ujust cockpit enable`, `ujust tailscale enable` o `ujust setup-sunshine enable`. En ARM: `sudo systemctl enable --now sshd`.

**Lo que revisa cada compilación** (se detiene si lo encuentra)

- Llaves SSH incluidas en la imagen.
- Cuentas sin contraseña, otra cuenta con poderes de root o cuentas personales.
- Reglas de sudo sin contraseña.
- Acceso remoto encendido, o que se encendería al instalar.
- Count Me encendido, o un servicio que envíe las métricas del sistema (systemd-report).

**Lo que sí se conecta a internet**

| Qué | A dónde | Cuándo |
|---|---|---|
| Actualizaciones del sistema | ghcr.io (GitHub) | A diario |
| Apps de Flatpak | Flathub | Al instalar o actualizar apps |
| Comprobación de internet (NetworkManager) | fedoraproject.org | Periódicamente con red; detecta las páginas de inicio de sesión de Wi-Fi de hoteles y cafés |
| Hora | Servidores de hora (chrony) | Periódicamente |
| Firmware (fwupd) | LVFS | Solo cuando un programa busca actualizaciones de firmware |
| Ubicación por Wi-Fi (variantes x86) | BeaconDB | Solo si una app pide tu ubicación y la permites |
| Steam (variantes x86) | Valve | Cuando abres Steam |
| Navegador Phantom | torproject.org y la red Tor | Al instalarlo (la primera vez que lo abres) y mientras lo usas |
| Modo Phantom del sistema | La red Tor; `andromeda phantom probar` consulta check.torproject.org | Solo mientras está activo |

Las estadísticas de uso de KDE (*Configuración del sistema → Comentarios del usuario*) vienen apagadas y solo se envían si las enciendes. `avahi-daemon` anuncia el nombre del equipo en tu red local para impresoras y otros equipos; no sale a internet. Los agentes de máquina virtual (QEMU, VMware, VirtualBox) solo arrancan dentro de una máquina virtual.

**Mientras no haya llave de firma**, el equipo acepta cualquier imagen que se publique en tu cuenta de GitHub, así que esa cuenta es la llave de todo: protégela con verificación en dos pasos. Con la firma configurada (paso 2 de abajo), solo acepta imágenes firmadas con tu llave.

## Modo Phantom

Privacidad máxima cuando la quieras. Tiene dos partes:

**Navegador Phantom** (siempre disponible, en el menú de aplicaciones). Es el [Tor Browser](https://www.torproject.org/es/) oficial, sin cambios:

- Sale a internet por la red Tor: los sitios ven una dirección de Tor, no tu IP.
- No guarda historial, cookies ni caché: al cerrarlo no queda nada.
- No deja que te sigan: cada sitio queda aislado de los demás y todos los usuarios de Tor se ven iguales. No usa listas de bloqueo; evita el rastreo por diseño.

La primera vez se descarga del Proyecto Tor (unos 120 MB), se comprueba su firma y se instala en tu carpeta personal. Después se actualiza solo.

**Modo Phantom del sistema** (un interruptor: app «Modo Phantom», o en la terminal):

```bash
andromeda phantom on        # todo el equipo sale por Tor
andromeda phantom probar    # con qué IP te ven los sitios
andromeda phantom off       # conexión normal
```

Encendido, todo lo que sale del equipo va por Tor, sea de la app que sea. Lo que no puede ir por Tor (llamadas y juegos en línea por UDP, IPv6, `ping`, la red local, contenedores y máquinas virtuales con red propia) se bloquea en lugar de salir con tu IP real. Si Tor se cae, nada sale. Sigue activo después de reiniciar, hasta que lo apagues; al iniciar sesión un aviso te lo recuerda.

Mientras está activo:

- Todo va más lento, y Steam, los juegos en línea y las descargas grandes funcionan mal. Las actualizaciones del sistema se pausan y se reanudan solas al apagarlo.
- Para que tampoco quede historial, navega con el Navegador Phantom: tu navegador de siempre sigue guardando el suyo, y si entras a tus cuentas (correo, redes) esos sitios saben quién eres aunque no vean tu IP.

Qué no es: no te vuelve invisible. Tu proveedor de internet puede ver que usas Tor (no qué haces), y el Modo Phantom no cambia lo que tú mismo escribes o inicias sesión. Para situaciones de riesgo real existe [Tails](https://tails.net/index.es.html), un sistema hecho solo para eso.

## Configuración inicial (una sola vez)

1. **Repositorio público.** *Settings → General → Danger Zone → Change visibility → Public*. En repositorios públicos GitHub Actions es gratis y sin límite, y cualquier equipo puede descargar la imagen sin iniciar sesión.
2. **Llave de firma.** En la Mac:

   ```bash
   brew install cosign
   COSIGN_PASSWORD="" cosign generate-key-pair   # crea cosign.key y cosign.pub
   pbcopy < cosign.key                           # copia la llave privada
   ```

   - En GitHub: *Settings → Secrets and variables → Actions → New repository secret*. Nombre: `SIGNING_SECRET`; valor: pega lo copiado.
   - Sube `cosign.pub` a la carpeta `keys/` del repositorio (*Add file → Upload files*).
   - Guarda `cosign.key` en un lugar seguro y nunca la subas al repositorio.
3. **Paquetes públicos.** Después de la primera compilación, en tu perfil → *Packages*, abre `andromeda`, `andromeda-nvidia` y `andromeda-arm`. Si dicen *Private*: *Package settings → Change visibility → Public* (este cambio es definitivo).

Si algún día cambias de llave, cambia las dos a la vez (el secreto y `keys/cosign.pub`), y en cada equipo ya instalado copia la llave pública nueva a `/etc/pki/containers/andromeda.pub` antes de actualizar.

## Qué trae la fase 1

- **Identidad:** nombre en el menú de arranque, en «Acerca de este sistema» y en la terminal; emblema provisional (la galaxia de Andrómeda como un disco de vinilo, con sus satélites M32 y M110). La identidad completa llega en la fase 3.
- **Comando `andromeda`:** imagen, canal, versión, base y estado de la firma; busca actualizaciones, cambia de canal y regresa a la base. En español o inglés, según el idioma del sistema.
- **Actualizaciones automáticas** en las tres variantes: con uupd en las de Bazzite y con rpm-ostree en la de ARM.
- **ujust** (variantes x86): `andromeda-info`, `andromeda-channel` y `andromeda-back-to-bazzite`.
- **Modo Phantom:** el Navegador Phantom (Tor Browser) y un interruptor para mandar todo el sistema por la red Tor.
- **Firma:** con `keys/cosign.pub`, el sistema solo acepta imágenes de Andromeda firmadas con esa llave.
- En las variantes x86, todo lo demás viene de Bazzite: Steam, Proton, Lutris, códecs y controladores. La de ARM trae lo de Fedora Kinoite.

## Estructura

| Ruta | Qué es |
|---|---|
| `Containerfile` | Receta de la imagen: parte de Bazzite y corre los pasos de `build_files/` |
| `build_files/` | Pasos numerados: `05` paquetes, `10` archivos propios, `20` identidad, `30` firma, `40` ujust, `50` actualizaciones automáticas, `60` privacidad, `70` Modo Phantom, `90` revisiones, `95` revisión de privacidad y acceso |
| `system_files/` | Archivos que se copian tal cual al sistema (misma estructura de carpetas) |
| `keys/` | Llave pública de firma |
| `andromeda.env` | Nombres de la imagen y del repositorio |
| `Justfile` | `just build`, `just lint`, `just logo` |
| `assets/logo/`, `assets/phantom/` | Generadores del emblema y de los íconos del Modo Phantom |
| `.github/workflows/` | `build.yml` (compilar y publicar; ARM en una máquina ARM de GitHub) y `promote.yml` (testing → stable) |

Para añadir un paso de construcción, crea `build_files/NN-nombre.sh`; `build.sh` los corre en orden. Si una revisión de los pasos `90` o `95` falla, la imagen no se publica.

Para compilar en un equipo con Linux y podman: `just build`, `just build andromeda-nvidia` o, en una máquina ARM, `just build andromeda-arm`.

## Créditos y licencia

- Basado en [ublue-os/image-template](https://github.com/ublue-os/image-template) de Universal Blue (Apache-2.0), con cambios para Andromeda Linux.
- Construido sobre [Bazzite](https://github.com/ublue-os/bazzite) y [Fedora Kinoite](https://fedoraproject.org/atomic-desktops/kinoite/). Andromeda Linux no está afiliada a Universal Blue, Bazzite ni Fedora.
- El Navegador Phantom es [Tor Browser](https://www.torproject.org/), del Proyecto Tor; la llave con la que se comprueba su firma viene de [torbrowser-launcher](https://gitlab.torproject.org/tpo/applications/torbrowser-launcher) (MIT). Andromeda Linux no está afiliada al Proyecto Tor.
- Licencia: [Apache-2.0](LICENSE).

Linux® es marca registrada de Linus Torvalds en EE. UU. y otros países.
