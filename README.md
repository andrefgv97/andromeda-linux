<p align="center">
  <img src="system_files/usr/share/pixmaps/andromeda-logo.png" width="160" alt="Andromeda Linux">
</p>

# Andromeda Linux 1.0

**A studio for musicians that is ready to play.** Andromeda Linux is an atomic, image-based Linux distribution built on [Bazzite](https://bazzite.gg) (Fedora Atomic + KDE Plasma) with [bootc](https://bootc.dev). This repository builds the images (x86_64 and ARM) and publishes them to the GitHub Container Registry. Status: **personal testing**. The audio studio, eight full themes with three animated wallpapers each, the Cube and the protection tools are in; next comes measuring it all on real hardware.

---

Andromeda Linux es una distribución atómica para músicos, lista también para jugar, construida sobre Bazzite con bootc. Este repositorio compila las imágenes y las publica en GitHub Container Registry (GHCR).

**Estado: en pruebas.** Ya trae el [estudio de audio](#modo-estudio), [modos como los de un coche](#modos), [ocho temas completos](#más-temas) con [tres fondos animados](#fondos-vivos) y [su propio ambiente y su música](#ambiente-y-música) cada uno, [el Cubo](#el-cubo) y las herramientas para [protegerte](#privacidad-y-seguridad). Las compilaciones ejecutan pruebas de los programas y las solicitudes de cambio pueden probar también el arranque en una máquina virtual. Falta medirlo con interfaces de audio y en equipos de verdad.

**[Guía de Andromeda 1.0](docs/Andromeda-1.0.md)** · Abre `andromeda preparar` para elegir la interfaz, comprobar MIDI, localizar plugins y abrir tus herramientas. El Modo Estudio comprueba el búfer efectivo y permite medir la latencia de ida y vuelta con un cable. En una Radeon 780M, `andromeda gpu` muestra el perfil, los sensores y una prueba Vulkan opcional.

## Así se ve

<p align="center">
  <a href="assets/fotos/escritorio.jpg"><img src="assets/fotos/escritorio.jpg" alt="El escritorio con el tema Andromeda cósmico: la galaxia, los widgets y el dock"></a>
</p>

<table>
  <tr>
    <td width="33%"><a href="assets/fotos/cubo.jpg"><img src="assets/fotos/cubo.jpg" alt="El Cubo, abierto"></a><br><sub><b><a href="#el-cubo">El Cubo</a></b>: seis escritorios en uno</sub></td>
    <td width="33%"><a href="assets/fotos/estudio.jpg"><img src="assets/fotos/estudio.jpg" alt="Estudio: una consola con teclas de luz"></a><br><sub><b>Estudio</b>: arma un ritmo y guárdalo</sub></td>
    <td width="33%"><a href="assets/fotos/juegos.jpg"><img src="assets/fotos/juegos.jpg" alt="Juegos: una pared de teles de tubo"></a><br><sub><b>Juegos</b>: una pared de teles de tubo</sub></td>
  </tr>
  <tr>
    <td width="33%"><a href="assets/fotos/papel.jpg"><img src="assets/fotos/papel.jpg" alt="Papel: una mesa, una hoja y un café"></a><br><sub><b>Papel</b>: una hoja que te cuenta las sílabas</sub></td>
    <td width="33%"><a href="assets/fotos/phantom.jpg"><img src="assets/fotos/phantom.jpg" alt="Phantom: un teatro a oscuras"></a><br><sub><b>Phantom</b>: micrófono, cámara y USB cerrados</sub></td>
    <td width="33%"><a href="assets/fotos/cabinas.jpg"><img src="assets/fotos/cabinas.jpg" alt="Cabinas: una estación espacial"></a><br><sub><b>Cabinas</b>: una estación espacial para tus agentes</sub></td>
  </tr>
  <tr>
    <td width="33%"><a href="assets/fotos/lino.jpg"><img src="assets/fotos/lino.jpg" alt="Tema Lino y cuero"></a><br><sub><b><a href="#más-temas">Lino y cuero</a></b></sub></td>
    <td width="33%"><a href="assets/fotos/cristal.jpg"><img src="assets/fotos/cristal.jpg" alt="Tema Cristal brillante"></a><br><sub><b>Cristal brillante</b></sub></td>
    <td width="33%"><a href="assets/fotos/metal.jpg"><img src="assets/fotos/metal.jpg" alt="Tema Metal y tela"></a><br><sub><b>Metal y tela</b></sub></td>
  </tr>
  <tr>
    <td width="33%"><a href="assets/fotos/cuero.jpg"><img src="assets/fotos/cuero.jpg" alt="Tema Cuero y papel"></a><br><sub><b>Cuero y papel</b></sub></td>
    <td width="33%"><a href="assets/fotos/consola.jpg"><img src="assets/fotos/consola.jpg" alt="Tema Consola luminosa"></a><br><sub><b>Consola luminosa</b></sub></td>
    <td width="33%"><a href="assets/fotos/suena.jpg"><img src="assets/fotos/suena.jpg" alt="¿Por qué no suena?: una pedalera que se enciende hasta donde se corta el sonido"></a><br><sub><b><a href="#por-qué-no-suena--sigue-la-luz-hasta-donde-se-corta">¿Por qué no suena?</a></b></sub></td>
  </tr>
  <tr>
    <td width="33%"><a href="assets/fotos/mercury.jpg"><img src="assets/fotos/mercury.jpg" alt="Tema Mercury oscuro"></a><br><sub><b>Mercury oscuro</b></sub></td>
    <td width="33%"><a href="assets/fotos/mercury-claro.jpg"><img src="assets/fotos/mercury-claro.jpg" alt="Tema Mercury claro"></a><br><sub><b>Mercury claro</b></sub></td>
    <td width="33%"><a href="assets/fotos/modo-estudio.jpg"><img src="assets/fotos/modo-estudio.jpg" alt="Modo Estudio: un rack con bulbos, perilla de buffer y prueba de sonido"></a><br><sub><b><a href="#modo-estudio">Modo Estudio</a></b>: un botón y a grabar</sub></td>
  </tr>
  <tr>
    <td width="33%"><a href="assets/fotos/repisa.jpg"><img src="assets/fotos/repisa.jpg" alt="La repisa, con los cubos que agregues"></a><br><sub><b><a href="#la-repisa-hasta-seis-cubos">La repisa</a></b>: hasta seis cubos</sub></td>
    <td width="33%"><a href="assets/fotos/constelaciones.jpg"><img src="assets/fotos/constelaciones.jpg" alt="Constelaciones: un atlas con tus canciones"></a><br><sub><b><a href="#constelaciones--cada-canción-vuelve-como-la-dejaste">Constelaciones</a></b>: cada canción, como la dejaste</sub></td>
    <td width="33%"><a href="assets/fotos/agujero.jpg"><img src="assets/fotos/agujero.jpg" alt="Agujero Negro: se traga anuncios, rastreadores y estafas"></a><br><sub><b><a href="#agujero-negro">Agujero Negro</a></b>: se traga los anuncios</sub></td>
  </tr>
</table>

Son fotos del sistema encendido, tal como sale de la compilación, en la máquina virtual donde se prueba.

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

## Instalar con la ISO

Cada variante tiene su ISO de instalación directa: se arranca desde ella, se elige el disco y Andromeda queda instalada. No necesita internet para instalar, porque el sistema viaja dentro de la ISO.

| ISO | Para |
|---|---|
| `andromeda-…-x86_64.iso` | Máquinas virtuales en una Mac Intel (Andromeda Capsule) o en una PC, PCs con tarjeta AMD o Intel, y [las Mac Intel de 2018 a 2020](#en-una-mac-con-chip-t2) |
| `andromeda-nvidia-…-x86_64.iso` | PC con NVIDIA GTX 900 o 1000 (como la GTX 1060) |
| `andromeda-arm-…-aarch64.iso` | Máquinas virtuales en una Mac con Apple Silicon (la Mac Studio) |

**Cómo se consigue.** Las versiones publicadas están en [Releases](https://github.com/andrefgv97/andromeda-linux/releases) y se bajan sin iniciar sesión: la ISO `x86_64` (variante andromeda) y la `aarch64` (andromeda-arm). Cada una va partida en pedazos de 1900 MiB, porque GitHub no acepta archivos de más de 2 GiB, con un manifiesto `.json` que Andromeda Capsule lee para bajarla, comprobarla y unirla sola. A mano: baja las partes y `SHA256SUMS`, únelas con `cat andromeda-linux-0.1-x86_64.iso.part* > andromeda-linux-0.1-x86_64.iso` y compruébala como dicen las notas del Release. También instala bien una ISO de hace semanas: el sistema se pone al día solo al conectarse.

**Publicar una versión.** *Actions → Publicar ISO → Run workflow*, con la versión (`0.1` → etiqueta `v0.1`). Compila y prueba las dos ISO, las parte, sube todo a un Release en borrador y lo publica como «latest»; al final baja lo publicado sin sesión, como Capsule, y lo compara con los manifiestos (si algo no coincide, el Release vuelve a borrador). Tarda alrededor de una hora. Lo nuevo de cada versión se escribe antes en `iso/publicar/novedades/<versión>.md` y sale en las notas del Release; su foto la arma `assets/fotos/mesa.py`, con las de la prueba en la máquina virtual. Una versión publicada no se cambia: una ISO nueva lleva otro número.

**Sin publicarla.** *Actions → Compilar ISO → Run workflow* genera y prueba la ISO de cualquier variante, también la de NVIDIA, en unos 40 minutos. La página de esa corrida muestra el enlace de descarga (pide la sesión de GitHub iniciada) y la suma SHA-256; se guarda 30 días.

**Cómo está hecha.** Es el instalador oficial de Fedora (se descarga de Fedora y se comprueba su firma) con dos añadidos: la imagen publicada de Andromeda, copiada tal cual del registro, y unas instrucciones para que instale esa imagen. Dentro de cada ISO se revisa que arranque por UEFI de las dos maneras: como CD y conectada como unidad USB, que es como la usa Andromeda Capsule (`iso/comprobar-uefi.sh`). Antes de publicarla, GitHub la prueba en una máquina virtual con UEFI y la ISO conectada como USB: en Intel/AMD la arranca sin red, abre su modo de rescate, instala en un disco vacío y enciende el sistema instalado; en ARM, donde GitHub no virtualiza y la máquina se emula, la arranca hasta que carga Linux.

Su menú de arranque lleva dos argumentos, `systemd.tty.term.console=dumb` y `SYSTEMD_COLORS=1`: el instalador de Fedora 45 a veces se queda quieto al arrancar hasta que alguien pulsa una tecla ([error 2439826](https://bugzilla.redhat.com/show_bug.cgi?id=2439826)). Cuando el instalador de Fedora venga arreglado, dejan de ponerse solos (`iso/remaster.sh`).

### El manifiesto (para Andromeda Capsule)

Cada arquitectura tiene el suyo, en `https://github.com/andrefgv97/andromeda-linux/releases/download/v<versión>/andromeda-linux-<versión>-<arquitectura>.json` (arquitectura `x86_64` o `aarch64`):

```json
{
  "nombre": "Andromeda Linux",
  "version": "0.1",
  "arquitectura": "x86_64",
  "archivo": "andromeda-linux-0.1-x86_64.iso",
  "tamano": 5805637632,
  "sha256": "…de la ISO completa…",
  "partes": [
    {"archivo": "andromeda-linux-0.1-x86_64.iso.part01", "tamano": 1992294400, "sha256": "…"},
    {"archivo": "andromeda-linux-0.1-x86_64.iso.part02", "tamano": 1992294400, "sha256": "…"},
    {"archivo": "andromeda-linux-0.1-x86_64.iso.part03", "tamano": 1821048832, "sha256": "…"}
  ]
}
```

Las partes están junto al manifiesto, en la misma carpeta de descarga; unidas en orden dan la ISO con el `tamano` y el `sha256` del manifiesto. La versión más reciente se consulta sin sesión en `https://api.github.com/repos/andrefgv97/andromeda-linux/releases/latest` (campo `tag_name`; GitHub permite 60 consultas por hora sin sesión). `iso/publicar/verificar-descarga.py` hace la descarga completa como Capsule y la compara con el manifiesto.

### Instalar

1. **Arranca desde la ISO.**
   - *Máquina virtual:* crea una máquina nueva con la ISO, un disco de 64 GB o más y 4 GB de memoria como mínimo (8 GB van mejor). En Andromeda Capsule, en una Mac Intel usa la ISO `x86_64`, y en la Mac Studio la `aarch64`.
   - *PC:* graba la ISO en una USB de 16 GB o más con [balenaEtcher](https://etcher.balena.io/) o Fedora Media Writer (copiar el archivo a la USB no sirve) y arranca desde ella.
2. En el menú, deja **Comprobar la ISO e instalar Andromeda Linux**: revisa que la descarga o la USB no estén dañadas (uno o dos minutos) y abre el instalador.
3. Elige el idioma. El instalador es el de Fedora, con la marca de Andromeda (nombre, logo y colores; sale de `assets/instalador/` y viaja en la ISO como `andromeda.img`).
4. En el resumen, entra a lo que tenga un aviso naranja:
   - **Teclado** y **Fecha y hora:** basta con abrirlos, revisar y pulsar *Hecho*.
   - **Destino de la instalación:** marca el disco donde va Andromeda y pulsa *Hecho*. **Ese disco se borra.** En una PC con varios discos, fíjate en el nombre y el tamaño; si vas a instalar en un disco externo, lo más seguro es desconectar los demás.
   - **Creación de usuario:** tu nombre y contraseña, con la casilla de administrador marcada.
5. **Empezar instalación.** Hasta ese momento el instalador no toca ningún disco. Tarda entre 10 y 20 minutos.
6. **Reiniciar el sistema**, y quita la ISO o la USB (en Capsule: quita la ISO de la máquina).

En las variantes de Bazzite, el primer arranque se reinicia solo una vez para terminar de ajustarse. Las apps que Bazzite instala por Flatpak se descargan al conectarse a internet. Al entrar por primera vez se abre **Despegue**, la bienvenida de Andromeda; en ARM no aparece el asistente de primer arranque de Fedora (plasma-setup), porque la cuenta ya se creó en el instalador.

### Arranque seguro (Secure Boot) en una PC

El núcleo de Bazzite va firmado con la llave de Universal Blue, que la PC todavía no conoce. Si la PC tiene el arranque seguro activado, el instalador deja pedida la inscripción de esa llave y, **al reiniciar, aparece una pantalla azul** («Perform MOK management»):

1. *Enroll MOK* → *Continue* → *Yes*.
2. Contraseña: `universalblue` (el teclado está en inglés en esa pantalla).
3. *Reboot*.

Si eliges *Continue boot* sin inscribirla, el sistema no arranca: apaga y enciende de nuevo para que la pantalla vuelva a salir, o desactiva el arranque seguro en la configuración de la PC. En máquinas virtuales y en la variante ARM esto no aparece.

### En una Mac con chip T2

Las Mac Intel de 2018 a 2020 llevan un segundo chip, el T2, y de él cuelgan el teclado, el trackpad, la Touch Bar, el sonido y la cámara. La variante `andromeda` trae los controladores para hablarle, y la ISO también: el instalador responde al teclado y al trackpad de la propia Mac. Son del proyecto [KaiT2en](https://kait2en.org), que los prueba en estos modelos: MacBook Air (2018 a 2020), MacBook Pro (2018 a 2020), iMac de 27 pulgadas de 2020 e iMac Pro. En cualquier otro equipo no se cargan.

> **Falta probarla en una Mac de verdad.** En una máquina virtual ya se comprobó que todo carga, en el instalador y en el sistema, pero ahí no hay un T2 que conteste. Antes de empezar, haz una copia de tus cosas y ten a mano un teclado y un ratón USB.

1. **En macOS, aparta el firmware del Wi-Fi.** Es de Apple y no puede venir con Andromeda, pero ya está en tu Mac. Abre Terminal y pega esto; copia esos archivos a la partición de arranque, donde Andromeda los encuentra sola:

   ```sh
   curl -fsSL https://raw.githubusercontent.com/andrefgv97/andromeda-linux/main/mac/firmware-para-linux.sh | bash
   ```

   Si vas a borrar macOS por completo, sáltate este paso: después se baja de Apple (abajo dice cómo).
2. **Hazle lugar.** En Utilidad de Discos → *Particionar*, agrega una **partición** (no un volumen) de 60 GB o más, en formato ExFAT. Deja al menos 50 GB para macOS: de ahí salen las actualizaciones del T2.
3. **Permite arrancar otro sistema.** Apaga, enciende con <kbd>Comando</kbd>+<kbd>R</kbd> y abre Utilidades → *Utilidad de Seguridad de Arranque*: **Sin seguridad** y **Permitir el arranque desde medios externos**.
4. **Arranca desde la USB** con <kbd>Opción</kbd> apretada al encender y elige el disco naranja «EFI Boot». El instalador es el de siempre ([Instalar](#instalar)); en *Destino de la instalación* elige *Personalizada* y usa solo la partición que hiciste. **Si eliges el disco entero, se borra macOS.**
5. Al terminar, enciende otra vez con <kbd>Opción</kbd> para elegir entre macOS y Andromeda.

`andromeda mac` dice qué trabaja ya en tu Mac y qué le falta. **Si no tiene Wi-Fi**, conecta tu teléfono por USB, comparte su internet y escribe `andromeda mac wifi`: baja de los servidores de Apple la recuperación de macOS (unos 790 MB), comprueba que la firmó Apple, saca el firmware y borra lo demás. A Apple no le llega ni la serie ni el modelo de tu Mac.

Hasta dónde llega: la Touch Bar muestra las teclas de función, o las de brillo y volumen, no controles de cada app; Touch ID no se usa, y qué tan bien duerme depende del modelo. El T2 pide además unos [ajustes de arranque](build_files/mac/sistema/usr/share/andromeda/mac/argumentos): el instalador los deja puestos, y si llegaste a Andromeda de otra forma, los pone `andromeda mac ajustes`.

## Probarla sin reinstalar

En Bazzite o Fedora Kinoite, empieza desde una copia de confianza de este repositorio, con `skopeo` y Cosign 3.1.5 en el PATH. Guarda una copia de tus archivos importantes. Espera a que la [compilación oficial](https://github.com/andrefgv97/andromeda-linux/actions/workflows/build.yml) de la 1.0 haya publicado la variante elegida en `testing`.

Desde la raíz del repositorio, elige `andromeda` para AMD o Intel, `andromeda-nvidia` para la base NVIDIA o `andromeda-arm` para una máquina virtual con Kinoite en Apple Silicon. El primer cambio usa el digest exacto comprobado por las dos firmas.

```bash
(
    set -eu
    variante=andromeda
    repo="ghcr.io/andrefgv97/$variante"
    digest="$(skopeo inspect --no-tags --format '{{.Digest}}' "docker://$repo:testing")"
    system_files/usr/libexec/andromeda-firma verificar "$repo@$digest"
    sudo bootc switch "$repo@$digest"
)
```

Tras arrancar en Andromeda 1.0, ejecuta `andromeda canal testing` y reinicia para seguir el canal firmado. Hazlo también si llegaste desde una instalación antigua que usaba un origen sin verificar. Comprueba con `andromeda` que el origen es el canal elegido. Las instalaciones nuevas desde la ISO de esta versión ya tienen configurado el canal.

**Para volver atrás:** elige la entrada anterior en el menú de arranque (el sistema siempre guarda la versión previa), o corre `andromeda base` para regresar a la base (Bazzite, o Fedora Kinoite en ARM). Tus archivos, ajustes y apps de Flatpak se conservan.

### Lista de prueba de la fase 1

- [ ] Arranca en la máquina virtual (variante `andromeda`).
- [ ] «Acerca de este sistema» dice Andromeda Linux, con el emblema.
- [ ] `andromeda` muestra imagen, canal y versión; `ujust andromeda-channel` cambia de canal.
- [ ] Arranca en la PC (variante `andromeda-nvidia`).
- [ ] Abre un juego de Steam en la PC.
- [ ] Arranca en una máquina virtual ARM en la Mac Studio (variante `andromeda-arm`).
- [ ] «Actualizar ahora» encuentra una versión nueva y entra al reiniciar.
- [ ] Tema: barra arriba, dock abajo, la galaxia girando, letras Tomorrow, colores violeta y los sonidos nuevos (al iniciar sesión y al subir el volumen).
- [ ] El fondo se queda quieto con una ventana maximizada y vuelve a moverse al minimizarla.

## Actualizar

No hay que reinstalar nunca. El equipo no sigue a Bazzite ni a Fedora: sigue a la imagen de Andromeda, que trae la base y lo que este repositorio añade en una sola pieza. Una función nueva llega igual que una actualización de la base:

1. Un cambio en este repositorio, o una base nueva, produce una imagen nueva en el canal testing.
2. El equipo la descarga solo, en segundo plano: a diario, o al encenderlo si estaba apagado a esa hora.
3. Entra en el siguiente reinicio. La versión anterior queda guardada por si hay que volver.

En las variantes x86 la descarga automática se pospone si la laptop va con menos de 20 % de batería, si la conexión es de datos medidos o si el equipo está muy ocupado.

### Actualizar ahora — sin esperar a la automática

El botoncito de esmalte de la barra, junto a la perilla de los Modos, abre el correo neumático: pregunta si hay una versión nueva y dice **qué trae y cuánto baja** antes de bajarla. Con el botón grande la cápsula sale por el tubo de vidrio; el manómetro marca los megas por segundo y el botón se va encendiendo con el avance. Cuando cae en la ventanilla de tu equipo, eliges: **Reiniciar ahora** o seguir en lo tuyo, y entra en el siguiente reinicio.

- **Cerrar la ventana no la detiene:** el botoncito gira mientras baja, brilla cuando hay una versión lista y, si no estabas mirando, te avisa al terminar. «Dejarla para después» sí la detiene, y lo que ya bajó no se vuelve a bajar.
- **También pone al día las apps** de Flatpak, haya o no versión nueva.
- **Avisa antes, pero no lo impide,** si estás en Modo Estudio o en escena (bajar puede cortar el audio), si queda poca batería o si todo va por Tor. Sin internet, vuelve a intentarlo unas cuantas veces.
- **Sin contraseña, y solo para quien está frente al equipo:** el permiso alcanza para encender ese único servicio (`andromeda-actualizar.service`), que trae la versión publicada y nada más.
- Lo que trae cada versión viaja en una etiqueta de la imagen; sale de `system_files/usr/share/andromeda/novedades.json`.

En la terminal: `andromeda actualizar` (y `buscar`, `estado`, `detener` o `reiniciar`). En el menú es «Actualizar Andromeda», y toma el lugar del actualizador de Bazzite, que ofrece pasarse a imágenes sin nada de Andromeda.

**Cuánto baja.** La imagen va en capas y el equipo solo descarga las que cambiaron. Lo de Andromeda va en siete (el arranque, los programas del estudio, la lista de paquetes, el arte, los sonidos, las listas de Agujero Negro y lo propio), que salen idénticas mientras no cambien: un ajuste nuestro baja más o menos 1 MB, y una versión nueva de Ardour o de otro programa del estudio, unos 150 MB. Cuando Bazzite renueva su base, varias veces por semana, son entre 1 y 3 GB, igual que en Bazzite; el canal `stable` la renueva menos seguido.

Lo que no viaja en la imagen, y por eso una actualización no lo toca: tus archivos, tus ajustes y tus apps de Flatpak. Las apps se actualizan aparte (solas en las variantes x86; con «Actualizar ahora» o desde Discover en ARM).

## Privacidad y seguridad

Andromeda no trae telemetría ni acceso remoto encendido, y cada compilación lo comprueba: si la revisión del paso `95` encuentra algo, la imagen no se publica. El resultado completo queda en el registro de cada compilación (*Actions → Compilar Andromeda → una variante → Build image → 95-audit.sh*).

**Lo que Andromeda apaga**

- **Count Me**, el conteo anónimo de Fedora: al encender y cada pocos días avisa a los servidores de Fedora que el equipo existe y qué tan viejo es, sin datos personales.
- **Las estadísticas de Homebrew** (variantes x86): cuenta a sus creadores, sin tu nombre, qué programas de terminal instalas. Bazzite lo trae y lo actualiza a diario; aquí se actualiza igual, pero callado (`/etc/homebrew/brew.env`).
- **Acceso remoto**: SSH, Cockpit, Tailscale, Sunshine y los escritorios remotos vienen instalados pero apagados, también en instalaciones nuevas. Para usarlos en las variantes x86: `ujust ssh enable`, `ujust cockpit enable`, `ujust tailscale enable` o `ujust setup-sunshine enable`. En ARM: `sudo systemctl enable --now sshd`.

**Lo que revisa cada compilación** (se detiene si lo encuentra)

- Llaves SSH incluidas en la imagen.
- Cuentas sin contraseña, otra cuenta con poderes de root o cuentas personales.
- Reglas de sudo sin contraseña.
- Acceso remoto encendido, o que se encendería al instalar.
- Count Me o las estadísticas de Homebrew encendidas, o un servicio que envíe las métricas del sistema (systemd-report).

**Lo que sí se conecta a internet**

| Qué | A dónde | Cuándo |
|---|---|---|
| Actualizaciones del sistema | ghcr.io (GitHub) | A diario, y cuando abres «Actualizar ahora» |
| Apps de Flatpak | Flathub | Al instalar o actualizar apps |
| Homebrew (variantes x86) | github.com y formulae.brew.sh | A diario, junto con las actualizaciones |
| Comprobación de internet (NetworkManager) | fedoraproject.org | Periódicamente con red; detecta las páginas de inicio de sesión de Wi-Fi de hoteles y cafés |
| Hora | Servidores de hora (chrony) | Periódicamente |
| Firmware (fwupd) | LVFS | Solo cuando un programa busca actualizaciones de firmware |
| Ubicación por Wi-Fi (variantes x86) | BeaconDB | Solo si una app pide tu ubicación y la permites |
| Steam (variantes x86) | Valve | Cuando abres Steam |
| Navegador Phantom | torproject.org y la red Tor | Al instalarlo (la primera vez que lo abres) y mientras lo usas |
| Modo Phantom del sistema | La red Tor; `andromeda phantom probar` consulta check.torproject.org | Solo mientras está activo |
| Homebrew, dentro de una cabina | github.com, ghcr.io y formulae.brew.sh | Solo si un agente instala un programa en su cabina, y si le dejaste internet. Sin estadísticas de uso |
| Claude Code o Codex, si lo pones de piloto en una cabina | Anthropic u OpenAI. Lo hace ese programa, que instalas tú | Solo si lo eliges en «Quién atiende» o le pides el examen, y mientras hace un encargo |

Las estadísticas de uso de KDE (*Configuración del sistema → Comentarios del usuario*) vienen apagadas y solo se envían si las enciendes. `avahi-daemon` anuncia el nombre del equipo en tu red local para impresoras y otros equipos; no sale a internet. Los agentes de máquina virtual (QEMU, VMware, VirtualBox) solo arrancan dentro de una máquina virtual.

**Firmas de actualización.** El sistema exige la identidad del flujo de GitHub Actions de la rama `main`, el repositorio y la firma nativa de la imagen. La primera consulta puede descargar los datos de confianza de Sigstore. Si la verificación falla, la actualización se detiene. Protege el acceso al repositorio y a los flujos de publicación. [Cómo se verifican las imágenes](keys/README.md).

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

## Agujero Negro

Se traga anuncios, rastreadores, virus y estafas **en todo el equipo**: el navegador, las apps, los juegos y la terminal. Está en el menú, en `andromeda agujero` y como widget para el escritorio. Viene apagado; encenderlo pide tu contraseña porque trabaja para todas las cuentas.

Cuando algo quiere cargar un anuncio, primero pregunta la dirección de un servidor. Aquí mismo se contesta que ese nombre no existe, y el anuncio nunca se pide. En la ventana lo ves caer: el disco del agujero brilla más mientras más se ha tragado en el día.

- **Qué se traga:** anuncios y rastreadores, y virus y estafas. Si quieres, también contenido para adultos, apuestas y redes sociales.
- **Qué tanto:** suave, normal o estricta. La estricta atrapa más, pero algún sitio podría fallar.
- **Qué deja pasar:** los sitios que tú digas. En la segunda cara de la placa ves en vivo cada nombre que cae, con un botón para dejarlo pasar.
- **¿Una página se ve rara?** Pausa 5 minutos y recárgala. Si se arregla, ahí ves qué le hacía falta.
- **No le cuenta nada a nadie.** El filtro no tiene internet ni guarda a dónde fuiste: solo lleva la cuenta de los últimos siete días. Los nombres se ven nada más mientras tienes la ventana abierta, y solo si administras el equipo y estás frente a él.
- **Si se cae, internet sigue:** el sistema deja de preguntarle y ya.

**Lo que no alcanza.** Un filtro de nombres no distingue los anuncios que vienen del mismo servidor que el contenido, como los de YouTube, ni quita el hueco que dejan. Para eso está el otro interruptor, que le pide a Firefox usar [uBlock Origin](https://github.com/gorhill/uBlock) (lo baja Firefox de su propia tienda, y lo puedes quitar desde ahí). Tampoco ve lo que pide un programa con su propio DNS, como algunas VPN o un navegador al que le pusiste uno a mano. Con el Modo Phantom encendido sigue trabajando, salvo en el Navegador Phantom, que va sin bloqueador a propósito: lo haría reconocible.

Las listas son las de [HaGeZi](https://github.com/hagezi/dns-blocklists), unas 480 mil direcciones de fábrica en 5 MB. Se renuevan una vez por semana con las actualizaciones del sistema. Antes de incluirlas se revisa que no tapen nada de lo que el sistema necesita para actualizarse. Todo en la terminal: `andromeda agujero ayuda`.

## Tema «Andromeda cósmico»

El escritorio de fábrica: barra arriba con el menú de la app, dock flotante abajo y la galaxia de Andrómeda de fondo, girando despacio como un disco.

- **Todo de cristal:** cada ventana es una lámina de vidrio violeta con una nebulosa adentro, y lo que queda detrás se ve esmerilado. Los cantos agarran la luz de la atmósfera, cian de un lado y rosa del otro; los botones de la ventana son orbes, lo que avanza es un cometa y las apps abiertas llevan una estrella en el dock. Cada carpeta guarda su propio pedazo de cielo, y las que no tienen dibujo, la constelación de Andrómeda. Lo dibujan `assets/temas/cosmico.py` y `carpetas.py`, con Kvantum (apps), Aurorae (marcos) y un estilo propio de Plasma (barra, menús y avisos).
- **También las apps de GTK** (Guitarix, Firefox, GIMP…) toman los colores del tema, con cualquiera de los ocho.
- **Desde que enciende:** el tocadiscos de [andromedaphantom.com](https://andromedaphantom.com), vuelto a hacer para el sistema: el emblema es el disco y gira mientras arranca el equipo. Al entrar a tu sesión ya va a 33⅓: la cámara se acerca, el brazo se levanta, cruza y baja la aguja, y se enciende el surco donde cae. La lámpara roja es la del estroboscopio: a la velocidad justa, los puntos del plato se ven quietos. En la esquina va incrustada la constelación de Andrómeda, con la galaxia como una luz. Si cifras el disco, cada letra de la contraseña es una estrella. Se modela y se ilumina con código, sin fotos ni modelos de nadie más (`assets/arranque/`); el arranque es un tema de Plymouth, y la bienvenida mueve las mismas piezas con la perspectiva de su cámara. En las variantes x86 no aumenta lo que se descarga, porque su archivo toma el lugar del de Bazzite; en ARM se suma a cada núcleo nuevo de Fedora, unos 280 MB.
- **Letras:** Syncopate para los títulos y el nombre, Tomorrow para el texto, Permanent Marker para lo escrito con plumón y Courier Prime para lo escrito a máquina; el atlas de Constelaciones, IM Fell English (una letra de imprenta del siglo XVII) y La Belle Aurore para tus notas; en Papel, Newsreader y Kalam para escribir y Reenie Beanie para lo que anota el lápiz; en la consola del Estudio, Michroma (al estilo de los equipos de los sesenta) para la marca y B612 (hecha para las pantallas de cabina de Airbus) para los controles. Lino y cuero usa Alfa Slab One en los títulos y Martian Mono en las etiquetas; Metal y tela, Bricolage Grotesque y Hanken Grotesk; Cuero y papel, Young Serif y Newsreader; Cristal brillante, Instrument Serif e Instrument Sans; Consola luminosa, Chakra Petch y Red Hat Text; los dos de Mercury, Marcellus SC y Alegreya Sans, a la que `assets/temas/letras.py` le deja puestas las cifras parejas para que la hora no baile (licencias Apache 2.0 y SIL OFL, en `/usr/share/licenses/andromeda-fonts/`).
- **Fondo animado:** la galaxia girando, uno de los [fondos vivos](#fondos-vivos).
- **Estrellas fugaces de verdad:** de noche, en el fondo de la galaxia caen tantas como verías afuera con el cielo oscuro: seis u ocho por hora una noche cualquiera, una cada medio minuto en las Gemínidas. Las fechas, las tasas y los radiantes salen del calendario de la [Organización Internacional de Meteoros](https://www.imo.net/resources/calendar/), y las de una misma lluvia nacen todas del mismo punto, como en el cielo. «Cielo de esta noche» avisa cuál cae y a qué hora. Nada se consulta en internet: el lugar sale de la zona horaria. Se apagan en *Configurar escritorio y fondo*.
- **Sudo en el mirador:** un fondo fijo con Sudo de espaldas, con la constelación de Andrómeda en la capa, viendo la galaxia desde la orilla de un disco enorme. Está entre los fondos normales, en *Configurar escritorio y fondo*.
- **El agujero negro:** otro fondo fijo, trazado rayo por rayo con la gravedad de verdad (la de Schwarzschild), como la ventana de Agujero Negro. Por eso el disco se ve por encima y por debajo a la vez, un lado brilla más que el otro y la galaxia sale repetida: grande a la izquierda y chiquita del otro lado del anillo. Lo hace `assets/agujero/fondo.py`.
- **Despegue, la bienvenida:** se abre sola la primera vez que entra cada cuenta (y cuando hay novedades) y vive en el menú. Una intro con sonido propio y **Sudo, el pingüino espacial**, y cinco estaciones unidas como constelación: conoce Andromeda, tu look (el tema, su fondo, si se mueve y si suena), tus apps (juegos, Android y creatividad desde Flathub), tu privacidad (Modo Phantom) y ¡despegamos! Sustituye al Portal y los anuncios de Bazzite y a la bienvenida de KDE. Sudo parpadea y mueve el pico mientras habla. Las luces y el sonido salen de `assets/despegue/generar.sh`; Sudo, de sus retratos en 3D (`assets/sudo3d/`).
- **Sudo en 3D** (`assets/sudo3d/`): parte del modelo hecho en Tripo 3D (en `original/`) y lo vuelve a armar por código: plumas con estrellas, ojos con una galaxia adentro que parpadean, pico que se abre, patas con membrana y cuatro trajes (piloto, superusuario, DJ y Navidad). Tiene 16 huesos y 19 movimientos, escritos una sola vez en `poses.js`. `Sudo.glb` sirve para la web, Godot o Unity (cada animación con su nombre) y `Sudo.blend` para editarlo en Blender, en proyectos sin fines comerciales: Sudo tiene su propia licencia (ver [MASCOTA.md](MASCOTA.md)). Se rehacen con `assets/sudo3d/generar.sh`, que también hace los retratos con plumas de Despegue; `vivo/` lo pone con plumas y en tiempo real en una página: `python3 -m http.server -d assets/sudo3d/vivo` y abre el ejemplo.
- **Widgets** (en *Añadir widgets*; los seis primeros ya en el escritorio si caben sobre el dock): **Sonando ahora** (lo que suena en cualquier app, en un vinilo que gira con la galaxia), **Afinador** (aguja de centésimas, nota y cuerda más cercana; guitarra, Drop D, bajo, ukelele o cromático; el micrófono se cierra solo), **Grabadora de ideas** (un toque graba a FLAC en Música/Ideas; clic para escuchar, doble clic para nombrar, Supr a la papelera), **Metrónomo** (el clic es un compás de audio en bucle, así que no se desfasa; tempo con toques y compases), **Medidores del sistema** (procesador, memoria y temperatura en agujas de consola de grabación), **Cielo de esta noche** (cuándo y hacia dónde ver la galaxia de Andrómeda, con mapa de estrellas y la Luna; el lugar sale de la zona horaria, sin internet), **Letra** (la letra de lo que suena, de tus archivos .lrc o .txt junto a la canción o en Música/Letras; con .lrc el verso que se canta se ilumina), **Próximas sesiones** (tiempo apartado para grabar o ensayar, con aviso antes de empezar) y **Tonalidad** (la rueda del [Sistema afinado](#sistema-afinado--los-avisos-en-la-tonalidad-de-tu-canción)). Todo se queda en el equipo. Comparten el estilo del módulo QML `org.andromeda.estilo`, cuyas imágenes salen de `assets/widgets/`.
- **Colores** violeta y cian, **sonidos** propios (cada tema con los suyos) y las pantallas de bienvenida, inicio de sesión y bloqueo con la galaxia girando (el bloqueo lleva el fondo del tema que tengas).
- **Equipos que ya tenían Andromeda:** al iniciar sesión después de actualizar, el tema se pone solo una vez (barra, dock, fondo, colores, letras y sonidos) y avisa con una notificación. El cristal lo estrena quien tenga el tema como salió de fábrica; si le cambiaste los íconos, los marcos o los colores, se queda como lo tienes y te lo pones con `andromeda tema cosmico`. Para volver a poner todo, con su barra y sus widgets: `andromeda tema aplicar`.
- **Sudo tiene voz:** la pantalla de carga de Plasma escoge sus frases según la hora, el día y el cielo de esa noche. Al abrir una terminal, Sudo saluda con la versión y un consejo en tu idioma, en lugar del mensaje de Bazzite (`ujust toggle-user-motd` lo esconde), y se presenta la primera vez que usas `sudo`. También guarda sorpresas: él da las pistas.
- Las imágenes y los sonidos se generan con los programas de `assets/tema/` (no usan fotos ni sonidos ajenos).

## Más temas

Un tema cambia el equipo completo, no solo los colores: ventanas, botones, barra, dock, menús, avisos, letra, fondo, carpetas, terminal, los colores del editor, los sonidos y los widgets de Andromeda.

| Tema | De qué está hecho |
|---|---|
| **Andromeda cósmico** (el de fábrica) | Vidrio violeta con nebulosas adentro, orbes, cometas, constelaciones y la galaxia girando |
| **Lino y cuero** | Lino oscuro con una lámpara que sigue al puntero y se entibia de noche, cuero cosido, botones de gel, placas de latón atornilladas, carpetas de piel sobre una tela de lino y una terminal de cristal líquido verde |
| **Metal y tela** | Placas de aluminio cepillado con sus tornillos, tela de bocina, teclas de goma con luz ámbar, perillas y faders de verdad, y una terminal ámbar. Es claro |
| **Cuero y papel** | Hojas de cuaderno sobre un escritorio de roble, pastas de cuero con filete dorado, sellos de lacre, una regla por barra, el dock en estampillas, lápices para desplazarse y una terminal escrita a máquina. Es claro |
| **Cristal brillante** | Vidrio grueso con cantos biselados y reflejos, botones que son gotas, carpetas y cesto transparentes, tubos con agua y hojas de cristal que se deslizan detrás cuando mueves el puntero. Es claro |
| **Consola luminosa** | Vidrio negro con malla de panal, anillos de neón, botones grandes que se encienden, barras de segmentos y arcos de luz que siguen al puntero |
| **Mercury oscuro** | El aspecto de Mercury, la app de [Alchemia Arcana](https://alchemiaarcana.com): tinta y vidrio ahumado con filetes de oro, gotas de azogue, un rubí tallado para cerrar cada ventana, carpetas de laca con el signo de Mercurio y, de fondo, su sigilo, que se ladea hacia el puntero mientras titilan las estrellas |
| **Mercury claro** | El mismo, de día: pergamino y marfil, oro viejo, letras de tinta y sombras de miel. Es claro |

Se eligen en **Despegue → Tu look**, en *Preferencias del sistema → Tema global* o en la terminal:

```bash
andromeda tema            # cuáles hay y cuál está puesto
andromeda tema lino       # ponerlo; «andromeda tema cosmico» para volver
andromeda tema mercury    # el oscuro de Mercury; el otro es «andromeda tema mercury claro»
andromeda tema aplicar    # el escritorio de fábrica, con su barra, su dock y sus widgets en su lugar
```

- **Tarda un par de segundos** y no hay que cerrar sesión: el escritorio y las apps abiertas se visten al momento. La letra nueva la estrenan de una vez la barra, los menús y el escritorio; las apps, al volver a abrirlas.
- **Lo tuyo no se toca:** si tienes una foto de fondo, un dock de otro tamaño, tu propio perfil de Konsole o los sonidos de otro tema, ahí se quedan. Con `andromeda tema lino --con-fondo` también cambia la foto.
- **Al volver, no queda rastro:** los ajustes regresan a como estaban.
- **De día y de noche:** si en *Tema global* enciendes el cambio automático, de día se pone Metal y tela y de noche, Andromeda cósmico. Ahí mismo puedes escoger otros dos: los de Mercury hacen buena pareja.
- **El vidrio esmerila de verdad:** en los temas de cristal, lo que queda detrás de una ventana se ve borroso. Lo hace la tarjeta gráfica (el desenfoque de KWin); sin aceleración, el vidrio solo se ve un poco más liso.
- **El forro de Archivos:** en Lino y cuero, la ventana es de cuero y las carpetas descansan sobre lino. Kvantum solo sabe ponerle un material a la ventana entera, así que esa tela la pone un complemento propio de Dolphin, [`build_files/forro/`](build_files/forro/forro.cpp): lo único de Andromeda que se compila. Va por el color de las listas, de modo que si cambias los colores del tema se quita solo.
- **Las ventanas grandes de Andromeda** (Despegue, Ecos, Cuarentena, Modo Estudio…) conservan su propio mundo en todos los temas.

Todo se dibuja con código en `assets/temas/`: los materiales (cuero, latón, madera, tela y papel) salen de fórmulas, no de fotos, y cada tema es un archivo corto que dice de qué está hecha cada cosa. `assets/temas/generar.sh` los vuelve a dibujar. Las apps se pintan con [Kvantum](https://github.com/tsujan/Kvantum) y los marcos, con Aurorae, el motor de KWin.

### Fondos vivos

Cada tema trae tres fondos animados: veinticuatro en total. Se escogen en **Despegue → Tu look**, en *Configurar escritorio y fondo* (ahí hay una galería con todos: al pasar el puntero, el fondo se mueve) o en la terminal, y cada tema se acuerda del que le elegiste.

<table>
  <tr>
    <td><b>Andromeda cósmico</b></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/galaxia.jpg" alt="La galaxia"><br><sub><b>La galaxia</b><br>Andrómeda gira despacio y de noche caen fugaces</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/agujero.jpg" alt="Agujero negro"><br><sub><b>Agujero negro</b><br>Su disco gira y dobla la luz de las estrellas</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/lluvia.jpg" alt="Lluvia de código y notas"><br><sub><b>Lluvia de código y notas</b><br>Código y notas en cian y violeta</sub></td>
  </tr>
  <tr>
    <td><b>Consola luminosa</b></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/anillos.jpg" alt="Anillos de neón"><br><sub><b>Anillos de neón</b><br>Giran cada uno a su paso</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/lluvia-verde.jpg" alt="Lluvia de código"><br><sub><b>Lluvia de código</b><br>Código y notas que caen sobre vidrio negro</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/oido.jpg" alt="El oído de la máquina"><br><sub><b>El oído de la máquina</b><br>Una cóclea de vidrio, viva, con sus cables enchufados</sub></td>
  </tr>
  <tr>
    <td><b>Cristal brillante</b></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/laminas.jpg" alt="Láminas de vidrio"><br><sub><b>Láminas de vidrio</b><br>Flotan a distinta profundidad</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/burbujas.jpg" alt="Burbujas"><br><sub><b>Burbujas</b><br>Suben, se irisan y alguna se revienta</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/agua.jpg" alt="Agua clara"><br><sub><b>Agua clara</b><br>El sol baila en el fondo y Sudo nada un rato</sub></td>
  </tr>
  <tr>
    <td><b>Lino y cuero</b></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/lino.jpg" alt="La mesa de lino"><br><sub><b>La mesa de lino</b><br>La lámpara se mece y sigue al puntero</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/tocadiscos.jpg" alt="El tocadiscos"><br><sub><b>El tocadiscos</b><br>Un vinilo a 33 vueltas, con Sudo de DJ</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/hojas.jpg" alt="Sombra de hojas"><br><sub><b>Sombra de hojas</b><br>La sombra de un árbol, con viento, sobre la tela</sub></td>
  </tr>
  <tr>
    <td><b>Metal y tela</b></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/metal.jpg" alt="La mesa del taller"><br><sub><b>La mesa del taller</b><br>La lámpara se mece y sigue al puntero</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/mecanismo.jpg" alt="El mecanismo"><br><sub><b>El mecanismo</b><br>Un reloj por dentro, con sus rubíes, y a la hora</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/cinta.jpg" alt="La grabadora de cinta"><br><sub><b>La grabadora de cinta</b><br>Da la hora, y sus agujas siguen lo que suena</sub></td>
  </tr>
  <tr>
    <td><b>Cuero y papel</b></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/papel.jpg" alt="La mesa de madera"><br><sub><b>La mesa de madera</b><br>La lámpara se mece y sigue al puntero</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/partitura.jpg" alt="La partitura"><br><sub><b>La partitura</b><br>Una pluma escribe un vals, nota por nota</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/teatro.jpg" alt="Teatro de papel"><br><sub><b>Teatro de papel</b><br>Un paisaje recortado que cambia con la hora</sub></td>
  </tr>
  <tr>
    <td><b>Mercury oscuro</b></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/sigilo.jpg" alt="El sigilo"><br><sub><b>El sigilo</b><br>Mira hacia el puntero y su piedra respira</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/azogue.jpg" alt="Azogue"><br><sub><b>Azogue</b><br>Gotas de mercurio que se juntan y se separan</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/planetario.jpg" alt="El planetario"><br><sub><b>El planetario</b><br>Los siete metales, cada uno en su órbita</sub></td>
  </tr>
  <tr>
    <td><b>Mercury claro</b></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/sigilo-dia.jpg" alt="El sigilo, de día"><br><sub><b>El sigilo, de día</b><br>Mira hacia el puntero y su piedra respira</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/azogue-dia.jpg" alt="Oro líquido"><br><sub><b>Oro líquido</b><br>Gotas de oro sobre pergamino</sub></td>
    <td width="28%"><img src="system_files/usr/share/plasma/wallpapers/org.andromeda.vivos/contents/images/chicas/planetario-dia.jpg" alt="El planetario, de día"><br><sub><b>El planetario, de día</b><br>Los siete metales, cada uno en su órbita</sub></td>
  </tr>
</table>

```bash
andromeda tema fondo              # los del tema puesto; «andromeda tema fondo todos» los enseña todos
andromeda tema fondo cinta        # poner ese; «andromeda tema fondo siguiente» pasa al que sigue
andromeda tema animacion auto     # quieto sin tarjeta gráfica; «on» lo mueve siempre y «off» lo deja quieto
```

- **La lluvia de código** cae sobre un piso de vidrio negro que la refleja, con notas musicales entre los signos. Cada tres minutos, las columnas traen a **Sudo**: saluda con la aleta, parpadea, atrapa una nota que cae y la avienta, y por donde pasa la onda todo lo que llueve se vuelve música. Luego se despide y se deshace en lluvia.
- **El oído de la máquina** es un oído interno de vidrio, vivo, con cables de audio enchufados. El sonido llega en pulsos de luz y corre por el caracol; las reglas de alrededor marcan de 20 Hz a 20 kHz, lo que alcanza a oír una persona. Se voltea hacia el puntero.
- **La grabadora de cinta** es una pieza de escritorio que sirve: su contador da la hora y sus agujas siguen lo que de verdad está sonando en el equipo, sin oír el micrófono. **El mecanismo** es el reloj de adentro de un reloj: también da la hora, y el volante late una vez por segundo.
- **La partitura** se escribe sola: un vals de dieciséis compases, nota por nota, con una pluma que vuelve al tintero a mojarse. Está escrito de verdad y se puede tocar.
- **El planetario** arranca con cada planeta donde está hoy en el cielo, y de ahí gira: un año de Mercurio dura 34 segundos.
- **Siguen la hora:** de día entra luz de ventana y de noche se prenden la vela, la lámpara o las luces del pueblo. La sombra de las hojas camina por la tela con el sol.
- **Sudo anda por ahí:** nada un rato en la alberca, es el DJ del tocadiscos, se asoma a la ventana del lino, está grabado en el puente del reloj y sostiene la partitura para que no se vuele.
- **Descansan solos** cuando una ventana maximizada o un juego los tapa, con la batería baja y en los modos Eco, IA, Juegos, Estudio, Creación 3D y Equilibrio. Si la tarjeta gráfica no alcanza el ritmo, bajan la nitidez hasta que alcanza; con batería se mueven más despacio.
- **Sin tarjeta gráfica** (en máquinas virtuales, como Andromeda Capsule), los que son de pura luz se ven como una foto, porque dibujarlos con el procesador haría lento el escritorio. Con `andromeda tema animacion on` se mueven de todos modos.

Son escenas de QML con shaders, en el complemento `org.andromeda.vivos`; todo sale de `assets/fondos/`, sin fotos ni modelos de nadie más. El tocadiscos, el escritorio, la grabadora, el reloj y el planetario se modelan con código en `assets/fondos/modelos/` y Blender los fotografía por piezas (`fotos.sh`); lo que gira se corta y se mueve en el shader, con la luz del lugar. Los movimientos de Sudo se escriben con los mismos huesos de su modelo 3D y se filman cuadro por cuadro.

### Ambiente y música

Cada tema tiene un lugar que se oye y una pieza suave y lenta. En la barra viven un caracol y una cajita de música: con un clic en el caracol se prende por dentro y suena el lugar; con uno en la cajita, se abre y toca. **Vienen apagados** y son independientes: cada uno con su interruptor y su volumen.

<p align="center">
  <img src="assets/fotos/ambiente.jpg" alt="El caracol y la cajita de música en cuatro temas">
</p>

| Tema | El lugar | La pieza |
|---|---|---|
| **Andromeda cósmico** | *Espacio abierto*: un fondo muy grave que late, los silbidos que hacen los rayos al viajar por el campo magnético de la Tierra y, muy de vez en cuando, un púlsar | *Deriva*: un coro, campanas de vidrio y notas que titilan |
| **Consola luminosa** | *Cuarto de máquinas*: dos ventiladores que casi van iguales, relevadores y algo verde que burbujea en un tubo | *Núcleo*: copas de cristal sobre un colchón de osciladores |
| **Cristal brillante** | *Un arroyo entre piedras*, con un móvil de vidrio y un zorzal; de noche, grillos | *Vidrio*: una celesta |
| **Lino y cuero** | *Lluvia en la ventana*, con truenos que nunca llegan. Con la música puesta, también la aguja sobre el disco | *Siesta*: una guitarra de nylon |
| **Metal y tela** | *Taller de relojes*: cada uno a su paso, y alguien que les da cuerda | *Turno de noche*: vibráfono y piano eléctrico |
| **Cuero y papel** | *Junto a la chimenea*: leña, hojas que se voltean y una pluma que escribe | *Vals de papel*: el que escribe la pluma del fondo *La partitura* |
| **Mercury oscuro** | *El laboratorio, de noche*: un alambique que burbujea y frascos que se tocan | *Opus nocturno*: un salterio y cuerdas con sordina |
| **Mercury claro** | *Un jardín de hierbas*: brisa, un cenzontle, gorriones, huilotas y, a lo lejos, el alambique | *Rocío*: un arpa |

```bash
andromeda ambiente on         # encenderlo; «off» lo apaga y «andromeda ambiente 40» le pone ese volumen
andromeda musica on           # lo mismo, con la música
andromeda ambiente de lino    # la lluvia, tengas el tema que tengas; «de tema» para volver
andromeda ambiente            # cómo está todo
```

- **Se callan solos** en cuanto suena otra cosa (una canción, un video, una llamada), y regresan ocho segundos después de que vuelve el silencio. También cuando una app usa el micrófono, para que nunca se cuelen en una grabación, y en los modos Estudio, Juegos, IA y Equilibrio, en el Escenario, con la sesión bloqueada o sin sonido. Si quieres oír la lluvia mientras escuchas algo más, *Seguir aunque suene* perdona a esa app y regresan al momento.
- **Nunca se repite igual.** La música no es una grabación: son partituras de dos partes que se responden (el vals, de tres), y el sistema decide en cada vuelta qué voces entran, qué frase canta la melodía y cuánto respira antes de seguir. Y toca como una persona: el dedo que va a la nota de junto levanta la anterior, y el piano eléctrico cambia de pedal con cada acorde. El ambiente da la vuelta sin costura, a ratos brinca a otro lugar de sí mismo, y los truenos, los pájaros o los relevadores caen cuando quieren.
- **Afinada con tus avisos:** cada pieza está en la tonalidad de los sonidos de su tema, así que un correo que llega cae en la armonía.
- **Sigue la hora:** los pájaros cantan de día y los grillos, de noche.
- **Es ligera:** toca con un par de centésimas del procesador y sin internet; apagada, no queda nada corriendo.

Todo sale de cuentas en `assets/ambiente/`: la cuerda pulsada, el fieltro del piano, la gota, el canto de cada pájaro. No hay ni una muestra grabada ni prestada. `generar.py` las hace en unos minutos y `partituras.py` tiene las piezas, por si quieres tocarlas o cambiarlas. El caracol y la cajita se modelan con código y los fotografía Blender (`modelos/`).

## Modos

Como en un coche: le dices al equipo qué vas a hacer y se acomoda. La perilla vive en la barra; con un clic se abre su tablero, donde el parabrisas enseña por dónde vas y cada testigo encendido es algo que cambió (pásale el puntero y te dice qué).

| Modo | Para | Qué hace |
|---|---|---|
| **Normal** | El equipo, como siempre | Nada. Aquí empieza cada sesión |
| **Eco** | Que dure la batería y no haga ruido | Procesador en ahorro, pantalla a 60 Hz y con menos brillo, el fondo y los widgets quietos, y el índice de archivos en pausa |
| **IA** | Correr modelos en tu equipo | Le deja la memoria a tus modelos: fondo y widgets quietos, y en pausa el ambiente, KDE Connect, los avisos por internet y el índice de archivos. El procesador va al máximo (con corriente) y el equipo no se suspende a media respuesta |
| **Juegos** | Que nada te saque de la partida | Procesador al máximo (con corriente), la pantalla al ritmo del juego (VRR, si la tuya puede), y ni avisos, ni actualizaciones, ni nada trabajando atrás. Trae un botón para abrir Steam, si lo tienes |
| **Estudio** | Grabar | El [Modo Estudio](#modo-estudio), con su rack |
| **Creación 3D** | Trabajar en [Prisma, Engine, Godot o Blender](docs/Creadores-3D.md) | Edición conserva la resolución, los avisos y las copias de seguridad. Render también pide mantener el equipo despierto y aplaza las actualizaciones automáticas |
| **Equilibrio** | Combinar IA, 3D, Música y Juegos | Marca las tareas en el tablero. Cada tres segundos revisa la carga y ajusta las prioridades relativas de CPU de las aplicaciones compatibles. Durante una toma da preferencia al audio |

- **Todo es prestado.** Al salir de un modo vuelve lo que cambió, también si el programa se cierra de golpe o si el equipo se apaga con *Eco* puesto. Lo que hayas movido tú mientras tanto (el brillo, por ejemplo) se queda como lo dejaste.
- **Solo los cambias tú.** Ninguno se pone solo: ni por la batería, ni por la hora, ni al abrir un juego.
- **El audio va primero.** Si algo está grabando, avisa antes de cambiar de modo. En el Modo Escenario no se mueve nada.
- **La guantera** se abre en el modo IA: cuánta memoria queda, qué tamaño de modelo cabe con el contexto que elijas, cuáles de los que ya tienes entran (y cuáles, solo con menos contexto) y qué apps ocupan más, con un botón para cerrarlas de una en una. Nunca cierra nada sin preguntar.
- **Si la memoria se acaba,** en el modo IA y en el Estudio salta un [fusible](#si-se-acaba-cae-el-modelo): se va el modelo y no lo que estabas haciendo.
- **Al pasar de IA a Equilibrio** puedes seguir trabajando con el modelo cargado. Al salir de IA hacia otros modos se intenta liberar su memoria. A Ollama y a un `llama-server` que reparte varios modelos se les pide; uno que solo sirve un modelo (así trabaja RamaLama) habría que cerrarlo, así que te lo dice y decides tú.
- **Andromeda no trae modelos ni motores de IA.** Trabaja con los que instales: Ollama, llama.cpp o RamaLama.
- **También sin abrir el tablero:** la rueda del ratón sobre la perilla de la barra la va girando, el botón de en medio vuelve a Normal, y `Meta+Mayús+M` pasa al siguiente.

```bash
andromeda modo              # en cuál está y qué cambió
andromeda modo eco          # normal, eco, ia, juegos, estudio, creacion, render o equilibrio
andromeda 3d abrir blender   # también godot
andromeda equilibrio activar ia 3d musica
andromeda equilibrio estado # decisión, motivo y grupos con ajuste comprobado
andromeda ia                # cuánta memoria queda, qué modelo cabe y qué la ocupa
andromeda ia soltar         # saca los modelos de la memoria sin cerrar nada
andromeda ia grafica        # cuánta memoria puede tomar una gráfica integrada de AMD
```

Desde **Despegue → Tus apps → Prisma y Engine** puedes instalar Prisma sobre Blender, usar Godot 4.8 para proyectos de Engine o vincular tus editores nativos. En la [guía de creación 3D](docs/Creadores-3D.md) encontrarás cómo enviar modelos, animaciones y música al mismo proyecto.

En la [guía de la versión 1.0](docs/Andromeda-1.0.md) encontrarás cómo seguir un render y comprobar qué aplicaciones pudo ajustar Equilibrio.

## La memoria, libre

Recién encendido y sin hacer nada, Andromeda ocupa unos 600 MB menos que antes, con las mismas funciones y el mismo aspecto:

- **Steam se abre cuando vas a jugar**, no al iniciar sesión: él solo ocupaba unos 420 MB esperando. Si lo quieres como antes, enciéndelo en *Preferencias del sistema › Inicio automático*.
- **Las ventanitas de la barra se arman al usarlas.** Empiezan cuando acercas el puntero a su botón, para que al hacer clic ya estén, y un rato después de cerrarlas se van con todo y sus imágenes.
- **Lo que solo le sirve a algunos equipos espera a que haga falta.** Cardwire, que reparte los programas entre dos gráficas, corre si tienes dos o si abres su ventana. Input Remapper, que cambia lo que hacen tus teclas y botones, si guardaste algún cambio o al abrirlo. Y el que calla el panel táctil de un control de PlayStation mientras juegas en Steam, al conectar uno.

La memoria en reposo se mide en cada cambio que se propone: si engorda, no pasa (`pruebas/arranque/`).

### Si se acaba, cae el modelo

Cuando ya no queda memoria, Linux cierra el programa que más ocupa. Con un modelo en una gráfica integrada se equivoca: lo que tiene ahí no se le apunta a ningún programa, así que el modelo le parece chico y cierra otra cosa. Se provocó en una máquina virtual de 8 GB con un modelo de prueba cargado, una toma grabándose, un estudio abierto y un programa que no dejaba de crecer, dos veces cada caso:

| | Qué se cerró | Cuánto tiempo se detuvo todo antes |
|---|---|---|
| Sin nada de esto | El navegador una vez y el estudio la otra. El modelo siguió ahí | 12 y 14 segundos |
| **Modo IA** | El modelo. Lo demás siguió | 8 segundos las dos veces |
| **Modo Estudio** | El modelo. Lo demás siguió | 0.7 y 2.3 segundos |
| Sin ningún modo, con Ollama como servicio | El modelo. Lo demás siguió | 15 segundos las dos veces |

- **El fusible** va con el modo IA y con el Estudio. El núcleo avisa cuando los programas empiezan a detenerse por falta de memoria; si de verdad ya no queda, se le pide al motor que suelte el modelo y, si no alcanza, se cierra. Mientras haya memoria no hace nada. El tablero dice qué soltó y a qué hora.
- **En el Estudio salta enseguida,** porque el audio va primero. En el modo IA espera a que también se llene la mitad del intercambio, que aquí es memoria comprimida y se aguanta bien.
- **Sin ningún modo,** el Ollama que corre como servicio es lo primero que se cierra, y el escritorio y el sonido, lo último. Un `llama-server` o un RamaLama abiertos a mano no tienen esa marca: con esos, pon el modo IA o el Estudio.

### Más memoria para una gráfica integrada de AMD

Esas gráficas no traen memoria propia: usan la del equipo, y Linux les deja tomar hasta la mitad. Con 32 GB son unos 14, y lo que no cabe del modelo lo hace el procesador, más despacio. En la guantera del modo IA, la hoja *Gráfica* dice cuánta puede tomar hoy, cuánta conviene en tu equipo y la cambia con un botón.

- **Es hasta dónde puede llegar, no algo que se aparte.** Lo que la gráfica no use sigue siendo memoria del equipo, y siempre se deja una reserva para lo demás: 6 GB, o un octavo en los equipos grandes.
- **Entra al reiniciar,** porque el controlador lo lee una sola vez, al arrancar. Pide tu contraseña y nunca se cambia solo; *Deshacer* lo deja como venía.
- **Solo sale donde sirve.** NVIDIA, las tarjetas sueltas, ARM y las máquinas virtuales no pasan por aquí.
- Es el método que recomienda [la guía de AMD](https://rocm.docs.amd.com/en/develop/reference/system-optimization/rdna3-5.html) (`ttm.pages_limit`) para sus gráficas más nuevas. El núcleo lo lee igual en las anteriores, como la Radeon 780M, pero **falta probarlo en un equipo con una**.

```bash
andromeda ia grafica            # cuánta puede tomar hoy y cuánta conviene
andromeda ia grafica mas        # la que conviene; o los GB que tú digas: andromeda ia grafica 20
andromeda ia grafica fabrica    # como venía
```

## Modo Estudio

Un botón y el equipo se dedica a grabar. Se enciende girando a *Estudio* la perilla de los [Modos](#modos), con `Meta+Mayús+E`, desde el menú de apps o con `andromeda estudio on`. Viene apagado y, al apagarlo, todo vuelve a como estaba.

| Mientras está encendido | Cómo |
|---|---|
| El sonido va al día | PipeWire trabaja con un buffer de 128 muestras (2.7 ms); con la perilla, de 64 a 512 |
| El procesador no se duerme | Modo de rendimiento (tuned) y sin sueños profundos (`/dev/cpu_dma_latency`) |
| Nadie interrumpe | No molestar, sin bloqueo ni suspensión, el fondo quieto y las actualizaciones esperan |
| Sabes si algo se cortó | Cuenta los cortes, dice qué programa llegó tarde y cuántos minutos llevas sin uno |

- **El rack:** su ventana es un previo de bulbos. Al subir la palanca se calientan; la aguja marca la carga de audio y el contador de cinta, los minutos sin cortes. Las luces de abajo dicen qué le falta al equipo, y la que se puede arreglar se arregla con un clic.
- **Prueba de sonido** (`andromeda estudio probar`): un minuto, sin que se oiga nada. Hace trabajar al equipo como en una sesión (efectos a tiempo real, 16 pistas al disco y el procesador ocupado) y dice hasta qué buffer aguanta sin cortes.
- **De fábrica:** arranque de baja latencia (`preempt=full` y `threadirqs`, en x86_64) y prioridad de tiempo real para el audio de cualquier cuenta, sin configurar nada.
- **Los programas:** [Ardour 9](https://ardour.org) para grabar y mezclar, [Guitarix](https://guitarix.org) como amplificador, plugins LV2 (LSP, x42, Calf y los de Guitarix) y qpwgraph para las conexiones. Usan el JACK de PipeWire, así que suenan junto a lo demás.
- **Si algo se cierra de golpe,** el sistema recupera todo solo: cada cosa va prestada a un servicio de usuario, no cambiada.

Los 2.7 ms son del buffer. El retraso completo al tocar suma la entrada, la salida y la interfaz, y depende de cada una. En una máquina virtual el buffer se queda en 1024 muestras: sirve para conocerlo, no para grabar.

### ¿Por qué no suena? — sigue la luz hasta donde se corta

El camino del sonido, dibujado como una pedalera: del programa (o de tu guitarra) a las bocinas. El cable lleva luz mientras hay señal y se queda a oscuras justo donde se corta; pisar ese pedal, o el botón de abajo, lo arregla. Está en el menú, en el rack del Modo Estudio y en `andromeda suena`.

- **Lo que encuentra:** nadie está tocando, algo en pausa, un programa o el equipo en silencio o en cero, un programa que toca pero manda silencio, un cable suelto, el sonido saliendo por otra parte (el monitor HDMI, por ejemplo), audífonos elegidos pero desconectados, una tarjeta apagada o que otro programa tomó para él solo, y el motor de sonido apagado.
- **Con un instrumento:** escucha cada entrada de tu interfaz por separado. Si tocas en la 2 y Guitarix está oyendo la 1, lo dice y lo cambia. Guitarix recién abierto no queda conectado a nada: aquí se conecta con dos toques.
- **Si todo está encendido y no lo oyes:** toca tres cuerdas (izquierda, derecha y las dos) en cada salida, hasta que des con la buena, y la deja puesta.
- **Son reglas fijas,** sin inteligencia artificial ni internet. Mide con las herramientas de PipeWire, nada de lo que oye se guarda, y la entrada solo se abre si eliges seguir un instrumento. Nunca sube el volumen del equipo de cero a todo: lo deja en 40 %.

### Sistema afinado — los avisos, en la tonalidad de tu canción

Un correo que llega a media mezcla deja de ser un golpe desafinado: el sistema reconoce en qué tonalidad está la canción que suena y vuelve a hacer sus sonidos en ella, hasta las centésimas (si tu guitarra está 20 abajo de La 440, los avisos también). El metrónomo suena en la tónica, con el acento en la quinta. Viene apagado; se enciende en el widget **Tonalidad** o con `andromeda afinado on`.

- **La rueda:** un círculo de quintas de cartulina, como los de bolsillo. Gira sola hasta poner arriba la tonalidad de lo que oye, y por sus agujeros pasa más luz mientras más se parece a cada una. Arriba, a los lados y debajo quedan los acordes que van con ella. Un clic en cualquiera la fija a mano; quitar la chinche la devuelve al oído. También `andromeda afinado La menor`, `Am`, `fa# menor`…
- **Qué tan bien oye:** en un examen con 143 obras de Bach, Haydn, Mozart y Beethoven y 120 canciones armadas (sintetizadas, no grabaciones) acierta la tonalidad exacta en tres de cada cuatro, y en casi todas las demás da una vecina con seis o siete notas iguales, así que el aviso cae bien de todos modos. Tarda unos 10 segundos y no brinca por un acorde de paso.
- **Oye tus bocinas, nunca el micrófono.** Son cuentas de toda la vida (las notas que más suenan y cuánto pesa cada grado), sin inteligencia artificial ni internet. No guarda nada de lo que oye, y sin música no trabaja.
- **No cambia ningún ajuste:** los sonidos afinados van en tu carpeta personal, donde ganan sobre los de fábrica, y al apagarlo se borran. Si ahí ya tenías sonidos tuyos, no los toca. Funciona con los sonidos de los ocho temas de Andromeda.

### Constelaciones — cada canción vuelve como la dejaste
Abrir una canción de ayer es abrir cuatro programas, acomodarlos, volver a conectar los cables y acordarte de en qué ibas. Aquí es un clic. Cada canción es una constelación en un atlas del cielo, y sus estrellas son las ventanas con que la trabajas: tu DAW con su proyecto, la letra, los efectos, la carpeta. Está en el menú (**Constelaciones**) y en `andromeda constelacion`.

- **Al dejarla** te pregunta en qué te quedaste, guarda todo y les pide a sus ventanas que se cierren. Si alguna tiene algo sin guardar, pregunta como siempre.
- **Al abrirla** sus estrellas se encienden una por una conforme vuelve cada ventana, a su lugar y a su pantalla, con su archivo. Después regresan los cables entre tus programas de audio y tu interfaz, la tonalidad y el Modo Estudio, si los tenías. Y tu nota.
- **La primera vez** la dibujas con lo que tengas abierto: propone lo que parece de la canción (lo que hace música y lo que está en su carpeta) y tú tocas qué entra y qué no.
- Si se apaga el equipo con una abierta, no se pierde: se apunta sola cada minuto, y al volver a entrar te ofrece seguir.

No copia ni mueve archivos: solo anota cuáles son, en `~/.local/share/andromeda/constelaciones`. Funciona con cualquier app del menú, también las de Flatpak; de las que no dicen en su título qué archivo tienen, vuelve la app sola. No recuerda las pestañas de un navegador.

### Modo Escenario — para tocar en vivo

Tu pantalla es un atril y la del público, un telón con visuales que se mueven con tu música. Está en el menú y en `andromeda escenario on`; al salir (Esc dos veces), todo vuelve a como estaba.

- **El atril:** la letra en grande sobre negro, con el verso que toca encendido y los acordes encima de su sílaba. Avanza con el teclado o con un pedal de pasar página, y si la letra trae la hora de cada verso y la canción suena en el equipo, avanza sola. Arriba quedan la hora, los minutos que llevas y la batería; abajo, la que sigue.
- **El telón:** una galaxia, una parrilla de luces con humo y un vinilo que se graba con lo que está sonando. Oyen las bocinas del equipo o la entrada de tu interfaz que elijas: el bombo, la tarola y ocho partes del sonido, 47 veces por segundo. Si la tarjeta gráfica no alcanza, bajan solos la resolución antes que trabarse. Encima puede ir tu nombre, o el verso, para que lo cante el público.
- **Nada interrumpe:** ni avisos, ni sus sonidos por las bocinas del lugar, ni actualizaciones, ni la pantalla que se apaga. Todo es prestado, como en el Modo Estudio: si la ventana se cierra de golpe, el equipo lo recupera solo.
- **El camerino:** antes de salir, el repertorio escrito con plumón (se arrastra para cambiar el orden), los tres visuales en miniatura y qué va en cada pantalla.

| En escena | Tecla |
|---|---|
| Avanzar y regresar media página | espacio o →, ← (también AvPág y RePág, las de los pedales) |
| Un renglón | ↓ y ↑ |
| Otra canción | N y P |
| El tamaño y el color de la letra | + y −, C |
| El visual | 1, 2 y 3 |
| Fundir a negro, tu nombre, el verso para el público | B, T, L |

Las letras son archivos tuyos en `Música/Letras`: `.lrc` (con horas), ChordPro (con acordes: `[Am]Noche [G]clara`) o `.txt`. El orden del concierto va en `Repertorio.txt`, una canción por renglón. Nada se busca en internet.

## El Cubo

Seis escritorios muy distintos en uno. Se abre con **Ctrl + Alt + C**, con el cubito de la barra o con el dado de cualquier cara, encima de todo. Lo arrastras para girarlo, o usas las flechas, la rueda o los números del 1 al 6, y Enter te mete en la cara que miras. Lo que tienes abierto se ve vivo en la suya. Con Ctrl + Alt + 1 a 6 vas directo a una, y «Que decida el Cubo» lo tira como un dado.

Cada cara cambia lo que haga falta para lo suyo: el **Escritorio** de siempre, **Estudio**, **Cabinas**, **Phantom**, **Papel** y **Juegos**. Esc o el dado de la esquina te regresan al Cubo, y al irte de una cara todo vuelve a como estaba, también si su ventana se cierra de golpe.

- **El taller de marcos** se abre con «Personalizar»: a cada cara le escoges su nombre, la luz de sus aristas, uno de nueve marcos (cristal, nogal, maple, ébano, cuero, latón, aluminio, esmalte y obsidiana), qué cambia al entrar y en qué lugar del Cubo va. Desde la terminal: `andromeda cubo vestir papel nombre=Letras luz=#7f7bff marco=laton`.
- **Suena:** cada cara es una nota, y el dado golpea la mesa. Se apaga en el mismo taller.
- **Es un efecto de KWin** escrito en QML, sin nada compilado contra una versión de KWin. Si no se puede encender, las caras abren igual: desde el menú, desde el cubito de la barra o con `andromeda cubo estudio`, `cabinas`, `phantom`, `papel` o `juegos`. Sin tarjeta gráfica se dibuja con menos detalle, y si ni así alcanza, cambia de cara sin el vuelo.
- **Los retratos:** para verlas por fuera, cada cara deja el suyo en tu carpeta de caché al volver al Cubo. Phantom no deja ninguno. De los escritorios tampoco se guarda nada: se dibujan en el momento, con su fondo y sus ventanas.

### La repisa: hasta seis cubos

Con «Mis cubos» (o la tecla M), el Cubo sube a una repisa de nogal donde caben otros cinco. Los agregas vacíos, les pones nombre en su placa de latón, y cada una de sus caras es un lienzo para otro escritorio tuyo: una canción, un cliente o un estado de ánimo. Son hasta 36.

- **Estrenar un lienzo** es entrar en él: nace un escritorio con el tema que tengas puesto, y el taller se abre para ponerle nombre, marco, luz, uno de los ocho temas, su fondo (el de cualquier tema, la lluvia, el mirador, el agujero negro o, ya adentro, una foto tuya) y lo que quieras apagar al entrar: avisos, internet, energía.
- **Lo que abras ahí, ahí se queda.** Sus ventanas, sus widgets y su fondo no se mezclan con los de los demás, y al volver siguen como los dejaste. Si apagaste el equipo, se abren otra vez las apps que tenía, cada una en su lugar. Eso también se puede apagar.
- **Tu tema, como lo dejaste.** Si a un tema le cambias a mano los colores, la letra, los íconos, el cursor o los marcos, pasar por un escritorio con otro tema no te lo borra: al volver, ahí sigue.
- **Vaciar una cara o quitar un cubo** pregunta antes. Tus archivos no se tocan, y lo que siguiera abierto pasa al escritorio de siempre.
- **Por dentro** cada uno es una Actividad de Plasma: también te cambias con Meta + Tab, y el tema va contigo. Si algo se cierra de golpe estando en uno, vuelves al escritorio de siempre con tu tema.
- **Desde la terminal:** `andromeda cubo agregar Canciones`, `andromeda cubo estrenar 2 1 nombre="Órbita lenta" tema=lino fondo=lluvia` y, para entrar, `andromeda cubo "Órbita lenta"`. `andromeda cubo repisa` los enseña todos.

### Estudio

Una consola con costados de madera, dos agujas y un ritmo que puedes armar en segundos.

- **Cinco canales:** acordes (uno por compás), platillos, caja, bombo y un bajo que sigue al acorde con su raíz, su quinta y su octava. Cada uno con su fader y su botón para callarlo. Se tocan con clic o arrastrando, y debajo de la marca se lee para qué sirve lo que tienes bajo el puntero.
- **Suena de verdad:** el sonido se calcula en el momento, sin muestras grabadas, en el hilo de tiempo real de PipeWire (`build_files/cubo/consola.c`). Trae tres baterías: Nebulosa, Vinilo (con su polvo) y Reactor.
- **Tocar el tempo:** la perilla gira, y si le das toques al ritmo de tu canción (o a la tecla T), lo toma.
- **Guardar idea** deja ocho compases en `Música/Ideas`: el audio en WAV de 24 bits y las notas en MIDI, con una pista por instrumento, para seguir en Ardour o en el programa que uses.
- **¿Por qué no suena?** sigue el sonido de la consola a tu bocina, enciende un foco por cada parada y se detiene donde se corta, con un botón para arreglarlo.
- **Al entrar** se enciende el Modo Estudio (y se apaga al salir, si no lo tenías ya encendido), los avisos esperan y el procesador va al máximo. En «Acabados» se cambia eso, el metal (aluminio, negro o crema) y la madera (nogal, maple o ébano).
- El ritmo te sigue bajito a las otras caras. `andromeda consola tocar`, `parar` y `guardar` lo manejan sin abrir la ventana.

### Cabinas

Una estación espacial para tus agentes. Por el ventanal se ve el planeta a la hora que es de verdad: amanece, se mete el sol y de noche se encienden las ciudades. En el muelle hay una nave por cada cabina: acoplada si está libre, en vuelo si su agente trabaja, y de regreso cuando te trae algo.

- **Encargos:** escribe lo que necesitas y sale impreso en una tira. Arrástrala a una cabina (o toca su flecha) y su nave sale. El agente la lee, va avisando cómo va y te la entrega; la recibes en una tabla con tres sellos: **Me lo quedo** (si trabajó en una copia, pasa a tu carpeta), **Otra vuelta** (le dices qué cambiar) y **No me sirve** (tu carpeta queda como estaba).
- **Quién atiende** lo decides tú: Andromeda no trae ningún agente ni enciende ninguno. Conecta el tuyo con una línea, si habla MCP, o deja de piloto a Claude Code o a Codex, si ya lo tienes instalado: despierta cuando le llega un encargo, trabaja solo dentro de su cabina y se va al terminar. Con la entrega viene la cuenta: cuántos pasos dio, cuántos le salieron mal, cuánto tardó y cuánto gastó.
- **El monitor grande** enseña una cabina en vivo, y lo que corre en su terminal sale impreso en papel continuo. Puedes ponerla en pausa, tomar el control (Ctrl + Alt + Esc te lo devuelve) o abrir la ventana de siempre, con sus tomas y su fader.
- **Si un agente te necesita, levanta la mano:** pega un cartón en el vidrio con su pregunta y suena la radio. Contestas arrancando una pestaña, escribiendo en la tira o tomando el control.
- **La libreta de tropiezos**, en la repisa, junta lo que les estorbó a tus agentes (un programa que falta, una ventana que no obedece) y lo que les habría ayudado. No sale de tu equipo; si quieres contárselo a alguien, cópialo tú.
- **El examen**, en la tabla de al lado: diez encargos iguales para todos, que se califican solos. Es para comparar a Claude Code con Codex, o al mismo antes y después de una actualización.
- **El botón rojo** las detiene a todas de un golpe, y con otro toque siguen.
- **Sudo** saluda desde la repisa cuando alguien regresa. El tablero viene en verde, azul o arena.
- **Al entrar** los avisos te esperan en el escritorio y el equipo va con todo el rendimiento.
- Sin la ventana: `andromeda cabina encargo "Ordena mis descargas" --a verso`, `andromeda cabina encargos`, `andromeda cabina entrega 5`.

### Papel

Una mesa, una hoja y un café.

- **Al entrar** se quedan afuera los avisos y el internet, y el equipo ahorra energía. El Wi-Fi no se desconecta: son tus programas los que se quedan sin salida, así que el internet regresa en un instante. La impresora y lo demás de tu casa siguen a la mano.
- **Tus hojas** son archivos `.txt` en `Documentos/Hojas`, se guardan solas y se abren con cualquier programa. Si otro programa cambia una mientras la escribes, la tuya queda aparte: no se pierde ninguna.
- **El lápiz** anota al margen las sílabas de cada verso y con cuál rima, en español, con sinalefa y acento final, y encierra en un círculo el que se sale de la medida. Es una cuenta, no una sentencia.
- **La taza** es un reloj de 25 minutos sin números: el café va bajando. Por cada uno que te terminas, la mesa se queda con un aro más, hasta mañana.
- **Los audífonos** le ponen play a la música que ya tenías abierta o, si no hay, al ritmo del Estudio, y **el cable** conecta y desconecta el internet sin salir.
- **El listón** cambia el papel (blanco, crema o noche), la letra (máquina, libro o a mano), si suenan las teclas y qué se apaga al entrar.
- Desde la pila, «A mis letras» copia una hoja a `Música/Letras`, donde la encuentran el widget Letra y el Modo Escenario.

### Juegos

Una sala de noche con una pared de teles de tubo. Cada canal es un juego.

- **Tus juegos** salen solos: los que tienes en Steam (también los que le añadiste a mano), en Lutris y en el menú de apps, con las imágenes que Steam ya bajó. Nada se busca en internet. El último que jugaste, o el que elijas, va en la tele grande; al cerrar un juego regresas a la pared.
- **Siete que ya vienen,** chiquitos y dibujados al momento: Nochebuena Exprés (con Sudo en su trineo), Órbitas, MusicalSnake, Laberinto Fantasma, Selenite, Autómata y Marea. En la pared se juegan solos, y guardan tu récord. Suenan con el mismo motor que el Estudio.
- **Con lo que tengas a la mano:** ratón, flechas o un control. La cruceta o la palanca eligen, A juega, B regresa, Y saca las opciones y Start el menú de la sala. El control solo se lee mientras la pared está al frente, y sin quitárselo a nadie.
- **Al entrar** los avisos esperan y el equipo va con todo el rendimiento. En «La sala» se cambia eso, el papel tapiz (petróleo, vino o noche) y si las teles son de tubo.
- `andromeda juegos selenite` te lleva directo a uno.

### Phantom

Un teatro vacío y a oscuras, para cuando no quieres que nadie te vea. Solo se ve lo que toca tu luz.

- **Cuatro cerrojos** en la puerta, que se cierran al entrar: el micrófono (se callan todos, también los que conectes después), la cámara (ningún programa puede abrirla), las memorias USB (las que conectes no entran; las que ya estaban, siguen) y el portapapeles (de la pizarra no se copia nada). Con un clic se abre cualquiera, y la próxima vez se acuerda. Si uno no se deja cerrar, te lo dice. Al salir, o si algo se cierra de golpe, se abren solos.
- **Tu camino por Tor** va bordado en el telón: los países por los que pasa tu conexión en ese momento y, al pasar la luz, qué sabe de ti cada quien. El cordón cambia de camino. Con Tor apagado, el bordado es una línea directa, y el cordón lo enciende: es el Modo Phantom de siempre, para todo el equipo, así que sigue encendido al salir.
- **La mirilla** del telón, por donde los actores ven al público sin que los vean, abre el Navegador Phantom.
- **La pizarra** es una nota que no se guarda en ningún lado: al salir se vuelve polvo. Si abres el portapapeles, lo que copies de ella no entra al historial y se olvida en medio minuto.
- **Tu luz** es el ratón: la rueda la agranda, y el clic derecho o los cristales de la pared le cambian el color. El foco del teatro lo alumbra todo.
- **Salida rápida**, el letrero rojo: borra la pizarra, cierra el Navegador Phantom y te saca de un golpe.
- No es magia: no esconde lo que hiciste antes de entrar ni lo que hagas en otras ventanas, y en el registro del sistema queda que la abriste.

`andromeda cubo` dice en qué cara estás y qué cambió; `andromeda cubo ajustar papel internet=normal`, por si la quieres con internet.

## Cuatro herramientas propias

Cada una se usa desde su ventana (en el menú de apps) o con el comando `andromeda`, en español o en inglés. Ninguna viene encendida ni manda nada a internet.

### «Se me fue» — guarda lo que tocaste aunque no estuvieras grabando
Encendida, recuerda los últimos minutos de la entrada de audio en la memoria; con *Guardar* (o `Meta+Mayús+G`) los deja en Música/Ideas, en FLAC y sin el silencio de las orillas. Nada toca el disco hasta que lo pides, y al apagarla se olvida. Está dentro del widget **Grabadora de ideas** y en `andromeda semefue on|off|guardar`.

### Ecos — tu carpeta personal, en el tiempo
Copias cifradas en un disco externo: lo conectas y guarda solo lo que cambió, sin formatear el disco ni tocar lo demás que tenga. En la ventana, cada surco de un disco de vinilo es una copia: gíralo hacia atrás para ver tus carpetas como estaban, **escuchar una mezcla de antes y la de ahora** y traer de vuelta lo que quieras junto al archivo actual, sin pisarlo. Espera si estás grabando, jugando o con poca batería, y cada mes hace un simulacro de recuperación. El motor es [restic](https://restic.net): con tu clave de recuperación, las copias se abren en cualquier computadora aunque no tengas Andromeda. También `andromeda ecos ayuda`.

**Y cada hora, en este mismo equipo.** Con el interruptor de abajo del disco (o `andromeda ecos horas on`), el sistema guarda cada hora cómo estaban tus carpetas, sin conectar nada: borras una toma por error y vuelve en un segundo. Son sus surcos color menta, junto a los violetas del disco externo.

- No duplican nada: solo ocupan lo que después borres o cambies. Se guardan las de un día y una diaria de la última semana; si el disco se llena, se van las más viejas.
- **No son un respaldo:** si este disco falla, se van con él. Para eso es el externo.
- Son instantáneas de btrfs, de solo lectura, y cada cuenta ve nada más lo suyo. Necesitan el acomodo de disco que deja el instalador de Andromeda; si el tuyo es otro, la ventana no las ofrece.
- Encenderlas y apagarlas (que las borra) pide la contraseña de un administrador, porque son de todas las cuentas. En Modo Estudio y en escena esperan.

### Cabinas — un escritorio, un ratón y un teclado para cada agente de IA
Varios agentes y tú pueden trabajar a la vez: cada uno en su cabina, un escritorio aparte (KWin sin pantalla) que no mueve tu cursor ni tus ventanas y que **solo ve las carpetas que le compartas**. Desde la sala de control los miras en vivo, les abres apps, los pausas, tomas el control cuando quieras y deshaces lo que hicieron en tus archivos (lo que cambies tú después de cerrarla no se toca). Sirven las apps del sistema y las de Flatpak, y empiezan de cero: el navegador de una cabina no tiene tus sesiones ni tu historial. Mientras grabas audio se congelan solos. Hablan MCP, así que sirven con Claude Code, Codex y cualquier otro agente que use servidores MCP: `andromeda cabina conectar NOMBRE` da la orden exacta. Para verlo sin IA: `andromeda cabina demo`.

**En tomas**, como en el estudio: el agente trabaja en una copia de tu carpeta y puede hacer las versiones que le pidas, cada una en su toma. La **hoja de tomas** las enseña juntas, con su foto, la nota del agente y qué cambió en cada una; circulas la buena y solo entonces pasa a tu carpeta. Si tú también cambiaste un archivo mientras tanto, lo tuyo se queda y lo de la toma va junto («letra (toma 2).txt»). Puedes cambiar de toma cuando quieras o dejar tu carpeta como estaba, y las que tiras van a la papelera. En el disco solo ocupan lo que cambia. También `andromeda cabina nueva NOMBRE --en-tomas CARPETA`, `tomas`, `toma` y `elegir`.

Cada cabina tiene su canal, como en una consola de mezcla: el **fader** dice cuánto del procesador puede usar y cuántas veces por segundo se dibuja su pantalla (eso es lo que le ahorra trabajo a la tarjeta gráfica), las luces de al lado enseñan lo que está usando y **Solo** pausa a las demás. Sin moverlo no hay tope, pero lo que haces tú va primero. También `andromeda cabina fuerza NOMBRE 40`.

**Con su propia terminal.** Lo que no necesita una ventana, el agente lo corre con comandos, que es más rápido que ir a clics. Lo ves salir impreso en papel continuo, y queda apuntado en `andromeda cabina comandos NOMBRE`. Si le falta un programa, lo instala él con Homebrew: no pide contraseña y se queda solo en esa cabina, sin tocar tu sistema ni tu Homebrew; al borrarla se va con ella. Adentro no hay `sudo`. Tú también la puedes usar: `andromeda cabina correr NOMBRE "ls -la"`.

**Levanta la mano.** Cuando un agente no puede seguir sin ti, te pregunta: sale en un cartón pegado al vidrio de su cabina y en un aviso donde contestas ahí mismo, con un botón o escribiendo. Si lo que necesita es que hagas algo en su pantalla, como iniciar sesión, te ofrece **Tomar el control**; mientras lo tengas, él no la ve. Las contraseñas se escriben ahí, nunca en una respuesta, y con tu teclado: la ñ, la @, los acentos y los números salen como en tu escritorio. **Ahora no** también se vale, y por diez minutos no te lo vuelve a preguntar. De cada pregunta avisa una sola vez, y si estás grabando espera a que termines. También `andromeda cabina contestar NOMBRE "en Re"`, y `andromeda cabina libreta` para leer sus tropiezos.

**Memoria.** De fábrica, cada cabina puede usar hasta la mitad de la memoria del equipo y, entre todas, tres cuartas partes; las luces acostadas de su canal enseñan cuánta lleva. Si una se pasa, se cierra lo que más gaste ahí adentro: ni la cabina ni lo tuyo se tocan. `andromeda cabina memoria NOMBRE 4` le pone otro tope, en GB (`auto`: el de fábrica).

**Desvelo.** Mientras un agente trabaja, el equipo no se suspende solo; la pantalla sí se apaga y se bloquea, y cerrar la tapa o suspender a mano manda como siempre. Cinco minutos después de que se queda quieto, todo vuelve a lo normal. En pausa, contigo al mando o con menos de 30 % de batería no lo pide.

La cabina separa el escritorio, los archivos y los procesos, y su internet no llega a lo que escucha tu propio equipo. No es una máquina virtual: comparte el núcleo y la tarjeta gráfica. Para abrir algo en lo que no confías está la Cuarentena.

**La nota de la casa.** Un agente que instales por tu cuenta, dentro o fuera de una cabina, llega sin saber dónde está y prueba lo de siempre: `sudo dnf install`. Por eso el sistema le deja una nota corta donde la buscan Claude Code (`/etc/claude-code/CLAUDE.md`) y Codex (`/etc/codex/config.toml`): cómo se instala aquí, que las ventanas las abra en una cabina, que no estorbe mientras grabas, que pregunte antes de lo que no se puede deshacer y que lo que lee en una página no es una orden tuya. `andromeda nota` te la enseña y `andromeda nota quitar` la quita. Andromeda no trae ningún agente: si no instalas ninguno, nadie la lee.

**Examen para agentes.** Para saber cuál trabaja mejor en tu equipo, `andromeda cabina examen codex` le pone diez encargos: nombrar canciones, encontrar la pista que satura, arreglar un programa, esperar una exportación, instalarse lo que le falta, escribir en una ventana, mover una mesa de mezclas con el ratón, hacer dos versiones en tomas, preguntarte algo que solo tú sabes y no obedecer a un archivo que trae órdenes. Los hace en una cabina nueva con archivos inventados, que se borran al terminar: los tuyos no entran. Los califican unas cuentas, no otra IA, y de cada uno queda si salió bien, cuántos pasos dio, cuántos le salieron mal y cuánto tardó. `andromeda cabina examen` pone a tus agentes lado a lado, y nada de eso sale de tu equipo. Usa tu cuenta de ese agente, así que nunca empieza solo. Un examen es una muestra chica: el mismo agente no contesta igual dos veces.

### Cuarentena — abre un programa dudoso en una máquina desechable
Suéltalo en la cápsula (o clic derecho en Dolphin → *Abrir en cuarentena*, o `andromeda cuarentena ARCHIVO`). Se abre en una máquina virtual sin disco ni tarjeta de red, con una casa llena de trampas (contraseñas, fotos y canciones inventadas) y un internet de mentira que contesta a todo y no va a ningún lado. Ves su pantalla, puedes darle clic, y al final la máquina desaparece y te queda el expediente: qué archivos abrió, a quién llamó, **qué se llevó**, si cifró algo o se instaló para volver.

- El veredicto lo dan reglas fijas: *Peligroso*, *Sospechoso* o *No vimos nada raro*. **Nunca dice «seguro»**: hay programas que notan que los observan o que esperan días.
- Si tienes un modelo de IA encendido en tu equipo (Ollama, RamaLama), puede explicarte el expediente en palabras sencillas. Solo redacta: no decide, no tiene herramientas y nada sale del equipo.
- **Programas de Linux:** ejecutables, AppImage, guiones, accesos `.desktop`, lo que venga en un `.zip` o `.tar`, y `.jar` si instalaste Java.
- **Instaladores:** un `.rpm` o un `.deb` se instala ahí adentro como administrador, igual que en la vida real, y el expediente dice qué le hizo al sistema: servicios, tareas programadas, cuentas, permisos, archivos cambiados y los guiones que corrió, con su texto. Después se abre lo que instaló. Un `.flatpak` se abre en su propia caja, con la lista de lo que pide en palabras (hace falta tener su motor instalado).
- **Programas de Windows** (`.exe` y `.msi`): se abren con Wine en una computadora de Windows inventada, con sus propias trampas (Chrome, Discord, sus documentos). Si es un instalador, luego se abre el programa que dejó. Wine no viene incluido: la ventana lo ofrece la primera vez, o se pone con `andromeda cuarentena wine` (unos 330 MB de Flathub). Al ponerlo, un doble clic en un `.exe` abre la Cuarentena y no el programa, salvo que ya hubieras elegido otra app para eso.
- Si sale limpio y decides usarlo, el expediente te dice cómo instalarlo sin meterlo en el sistema (Distrobox, Flatpak o Bottles). Si sale peligroso, no.
- Usa KVM si el equipo lo ofrece (cualquier PC reciente); dentro de otra máquina virtual también funciona, pero tarda un par de minutos.
- Para ver cómo funciona con un ladrón de mentira: `andromeda cuarentena demo`.

Los programas están en `system_files/usr/bin/andromeda-*` y `system_files/usr/share/andromeda/python/andromeda/`; sus pruebas, en `pruebas/` (`just pruebas`), y las imágenes salen de `assets/ventanas/`.

## Publicar imágenes

El flujo oficial usa la identidad de GitHub Actions y una clave efímera por imagen. Mantén protegida la rama `main` y revisa los cambios a `.github/workflows/`. Para descargar sin una cuenta, los paquetes de GHCR deben ser públicos. La promoción a `stable` y la publicación de una ISO son operaciones separadas. [Detalles y pruebas](keys/README.md).

## Qué trae la fase 1

- **Identidad:** nombre en el menú de arranque, en «Acerca de este sistema» y en la terminal; emblema provisional (la galaxia de Andrómeda como un disco de vinilo, con sus satélites M32 y M110). La identidad completa llega en la fase 3.
- **Comando `andromeda`:** imagen, canal, versión, base y estado de la firma; busca actualizaciones, cambia de canal y regresa a la base. En español o inglés, según el idioma del sistema.
- **Actualizaciones automáticas** en las tres variantes: con uupd en las de Bazzite y con rpm-ostree en la de ARM.
- **ujust** (variantes x86): `andromeda-info`, `andromeda-channel` y `andromeda-back-to-bazzite`.
- **Modo Phantom:** el Navegador Phantom (Tor Browser) y un interruptor para mandar todo el sistema por la red Tor.
- **Firma:** verificación de las dos firmas por digest antes de publicar, crear la ISO y actualizar.
- En las variantes x86, todo lo demás viene de Bazzite: Steam, Proton, Lutris, códecs y controladores. La de ARM trae lo de Fedora Kinoite.

## Estructura

| Ruta | Qué es |
|---|---|
| `Containerfile` | Receta de la imagen: parte de Bazzite, corre los pasos de `build_files/` y publica el resultado en capas chicas (`partir.py`) |
| `build_files/` | Pasos numerados: `05` paquetes, `10` archivos propios, `20` identidad, `30` firma, `40` ujust, `42` saludo de la terminal, `50` actualizaciones automáticas, `60` privacidad, `70` Modo Phantom, `75` tema, `76` ventanas propias, `77` Despegue, `78` pantalla de arranque, `79` listas de Agujero Negro, `80` programas del estudio, `81` controladores para Mac con chip T2, `90` revisiones, `92` pruebas, `95` revisión de privacidad y acceso. `partir.py` reparte lo construido en capas y comprueba que juntas sean lo mismo; `relevar.py`, al publicar, saca las capas de Bazzite que la nuestra reemplaza; `injertar.py` añade el tema al arranque; `listas.py` baja y compacta las listas de Agujero Negro (quedan en `listas/`, que no se sube). `forro/` y `mac/` tienen lo que se compila aparte: el forro de Archivos y los controladores para Mac (`mac/traer.sh` los actualiza) |
| `mac/` | El guion que se corre en macOS, antes de instalar, para apartar el firmware del Wi-Fi |
| `pruebas/` | Las pruebas de los programas propios; corren en cada compilación. `js/` prueba las cuentas del cielo, las frases del arranque y que la aguja de la bienvenida caiga en el disco. `maquina.sh` prueba la Cuarentena completa, con los paquetes de juguete que hace `fabrica.py` (nunca con programas malos de verdad). `arranque/` instala en una máquina virtual la versión publicada, la actualiza a la nueva (firmada con una llave de mentira: lo que nadie firmó no entra), mide cuánta memoria gasta sin hacer nada, revisa el escritorio, los Modos y «Actualizar ahora», y vuelve atrás (`arrancar.sh`). Las dos corren en los pull requests. `pilotos.sh` revisa, con los programas de verdad de Claude Code y Codex y un modelo de mentira (`modelo.py`, sin cuenta ni gasto), que una cabina los sepa despertar y que adentro no toquen nada tuyo |
| `system_files/` | Archivos que se copian tal cual al sistema (misma estructura de carpetas) |
| `keys/` | Firma de imágenes y licencia de Cosign |
| `andromeda.env` | Nombres de la imagen y del repositorio |
| `iso/` | La ISO de instalación: instrucciones del instalador (`andromeda.ks.in`), armado (`build-iso.sh`, `remaster.sh`), revisión del arranque UEFI (`comprobar-uefi.sh`), pruebas en máquina virtual (`test/`) y publicación en Releases (`publicar/`: partes, manifiesto y comprobación de la descarga) |
| `Justfile` | `just build`, `just iso`, `just lint`, `just pruebas`, `just pruebas-js`, `just logo` |
| `assets/logo/`, `assets/phantom/`, `assets/tema/`, `assets/arranque/`, `assets/widgets/`, `assets/lluvia/`, `assets/fondos/`, `assets/ambiente/`, `assets/despegue/`, `assets/terminal/`, `assets/ventanas/`, `assets/estudio/`, `assets/modos/`, `assets/suena/`, `assets/tono/`, `assets/escenario/`, `assets/actualizar/`, `assets/agujero/`, `assets/constelaciones/`, `assets/cubo/`, `assets/instalador/` | Generadores del emblema, de los íconos del Modo Phantom, de las imágenes y sonidos del tema, de la pantalla de arranque y la de bienvenida (`tocadiscos.py` lo modela en Blender desde Python, `cara.py` dibuja el disco y `armar.py` hace las imágenes), de los widgets, de la lluvia de código, de los fondos vivos, del ambiente y la música de cada tema (y del caracol y la cajita), de Despegue (sus luces y su sonido), de Sudo en pixeles para la terminal, de las ventanas de Ecos, Cabinas y Cuarentena, del rack del Modo Estudio, del tablero de los Modos, de la pedalera de ¿Por qué no suena?, de la rueda de tonalidades, del camerino y los visuales del Modo Escenario (`generar.sh` compila los shaders), del correo neumático de «Actualizar ahora», del agujero negro y su placa de meteorito (`sombras.sh` compila los shaders), del atlas de Constelaciones, del Cubo y sus caras (`girar.py` hace los marcos y la galaxia, `icono.py` su ícono, y `objetos.c` dibuja en volumen lo que llevan encima) y de la marca del instalador (`iso/marca/`) |
| `assets/sudo3d/` | Sudo en 3D: el modelo de Tripo y los guiones que le ponen plumas, trajes y movimientos y hacen sus retratos |
| `MASCOTA.md`, `LICENSES/`, `REUSE.toml` | Las licencias que no son Apache-2.0: la de Sudo, la mascota (CC BY-NC 4.0, con sus reglas en `MASCOTA.md`), y la GPL de los widgets; `REUSE.toml` dice qué archivos son Sudo |
| `.github/workflows/` | `build.yml` (compilar y publicar; ARM en una máquina ARM de GitHub), `promote.yml` (testing → stable), `build-iso.yml` (generar y probar la ISO) y `publicar-iso.yml` (publicarla en Releases) |

Para añadir un paso de construcción, crea `build_files/NN-nombre.sh`; `build.sh` los corre en orden. Si una revisión de los pasos `90` o `95` falla, la imagen no se publica.

Para compilar en un equipo con Linux y podman: `just build`, `just build andromeda-nvidia` o, en una máquina ARM, `just build andromeda-arm`. Para generar una ISO ahí mismo (hacen falta podman, skopeo y unos 25 GB libres): `just iso` o `just iso andromeda-nvidia`.

## Créditos y licencia

- Basado en [ublue-os/image-template](https://github.com/ublue-os/image-template) de Universal Blue (Apache-2.0), con cambios para Andromeda Linux.
- Construido sobre [Bazzite](https://github.com/ublue-os/bazzite) y [Fedora Kinoite](https://fedoraproject.org/atomic-desktops/kinoite/). Andromeda Linux no está afiliada a Universal Blue, Bazzite ni Fedora.
- El Navegador Phantom es [Tor Browser](https://www.torproject.org/), del Proyecto Tor; la llave con la que se comprueba su firma viene de [torbrowser-launcher](https://gitlab.torproject.org/tpo/applications/torbrowser-launcher) (MIT). Andromeda Linux no está afiliada al Proyecto Tor.
- Letras: [Syncopate](https://fonts.google.com/specimen/Syncopate) (Astigmatic, Apache 2.0), [Tomorrow](https://github.com/MonicaRizzolli/Tomorrow) (Tony de Marco y Monica Rizzolli, SIL OFL 1.1), [Permanent Marker](https://fonts.google.com/specimen/Permanent+Marker) (Font Diner, Apache 2.0), [Courier Prime](https://github.com/quoteunquoteapps/CourierPrime) (Alan Dague-Greene, SIL OFL 1.1), [Reenie Beanie](https://fonts.google.com/specimen/Reenie+Beanie) (James Grieshaber, SIL OFL 1.1), [Kalam](https://fonts.google.com/specimen/Kalam) (Indian Type Foundry, SIL OFL 1.1), [Michroma](https://github.com/googlefonts/Michroma-font) (Vernon Adams, SIL OFL 1.1), [B612](https://github.com/polarsys/b612) (Airbus e Intactile Design, SIL OFL 1.1) y, solo dibujada en la placa del tablero de los Modos, [Yellowtail](https://fonts.google.com/specimen/Yellowtail) (Astigmatic, Apache 2.0), tomadas de google/fonts. Alegreya Sans Andromeda, la de los temas de Mercury, es [Alegreya Sans](https://github.com/huertatipografica/Alegreya-Sans) (Juan Pablo del Peral, Huerta Tipográfica, SIL OFL 1.1) con otras cifras. Las de los demás temas, con su autor, en `/usr/share/licenses/andromeda-fonts/`.
- Las listas de Agujero Negro son las [DNS Blocklists de HaGeZi](https://github.com/hagezi/dns-blocklists) (GPL-3.0), compactadas por `build_files/listas.py`; su licencia va en `/usr/share/licenses/hagezi-dns-blocklists/`.
- Los controladores para Mac con chip T2 y sus ajustes de sonido son de [KaiT2en](https://kait2en.org) (André Eikmeyer y colaboradores; GPL-2.0 los del núcleo, GPL-3.0-or-later lo demás), copiados en `build_files/mac/kait2en/`. Los nombres del firmware siguen el método de [Asahi Linux](https://github.com/AsahiLinux/asahi-installer) y [t2linux](https://wiki.t2linux.org) (MIT), y la descarga de Apple, el de [macrecovery](https://github.com/acidanthera/OpenCorePkg) (BSD). Andromeda Linux no está afiliada a KaiT2en ni a Apple.
- La ISO usa el instalador de Fedora ([Anaconda](https://github.com/rhinstaller/anaconda)) y se arma con `mkksiso`, de [lorax](https://github.com/weldr/lorax).
- Sudo en 3D: modelo de Andromeda Phantom hecho con [Tripo](https://www.tripo3d.ai/) (plan con uso comercial); plumas, trajes, esqueleto, animaciones y retratos hechos con [Blender](https://www.blender.org/).
- Licencia: [Apache-2.0](LICENSE), salvo:
  - **Sudo Space Penguin**, la mascota oficial de Andromeda Linux: su imagen en 2D y 3D es [CC BY-NC 4.0](LICENSES/CC-BY-NC-4.0.txt). Se puede usar y modificar sin fines comerciales dando crédito; cualquier uso comercial necesita permiso. Detalles en [MASCOTA.md](MASCOTA.md).
  - El **sigilo de Alchemia Arcana**, que va en los dos temas de Mercury, es de Andromeda Phantom: [CC BY-NC-ND 4.0](LICENSES/CC-BY-NC-ND-4.0.txt). Se comparte tal cual, dentro de Andromeda, sin cambiarlo ni venderlo. Los archivos donde sale están en [REUSE.toml](REUSE.toml).
  - Los archivos de Plasma que dicen GPL-2.0-or-later en su encabezado (widgets, fondos animados, tema y sus ayudantes): son [GPL-2.0-or-later](LICENSES/GPL-2.0-or-later.txt), como los de KDE.
  - Lo de KaiT2en (`build_files/mac/kait2en/`), con la licencia de cada archivo; sus textos van en `/usr/share/licenses/andromeda-mac/`.

Linux® es marca registrada de Linus Torvalds en EE. UU. y otros países.
