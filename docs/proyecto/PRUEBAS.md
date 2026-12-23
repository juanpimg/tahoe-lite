# Pruebas de Tahoe Lite

## Regla principal

Las iteraciones se prueban **fuera de la sesión real**. El escritorio del
usuario solo se usa para una comprobación final, nunca para reiniciar
`plasmashell` repetidamente.

## Gate lite

```bash
cd /home/jp/Escritorio/Proyectos/tahoe-lite
./test-lite
```

Incluye contratos de estabilidad, layout, launcher, plasmoids, estáticos,
caché de componentes, CLI y Spotlight nativo. Es el comando que debe pasar
antes de cada commit.

## Perfil lite de la suite completa

```bash
./test-lite-full
```

Usa `build/t` como `TMPDIR`/`--basetemp` en disco (no `/tmp`, que es tmpfs) y
lo borra al terminar. Para una pasada pesada manual, aislar en un scope:

```bash
systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=2G ./test-lite-full
```

Ejecuta `pytest tests` con `MTTKDE_TEST_PROFILE=lite`, que omite las suites
de features desactivadas y de la edición Golden Gate según
`tests/lite_profile.py`. Las suites visuales de cristal y menú
(`test_glass_surfaces.py`, `test_continuous_menu.py`) ya usan los valores
lite (0.48/0.55) y no se excluyen. La suite completa sin la variable sigue
disponible para comparar con el proyecto original. Motivos de cada exclusión y
la medición de cachegen: `FASE-2-Y-4-2026-12-22.md`.

## Auditoría de blur nativo

```bash
python3 tests/blur_audit.py
```

Arranca un KWin virtual desechable y comprueba con `WAYLAND_DEBUG=client` que
QQuickWindow, QWidget translúcido y QMenu piden blur nativo, y que una app QML
pura mantiene fondo opaco. No toca la sesión viva. Ver
`BLUR-KWIN-6.8-2026-12-22.md`.

## Entorno rápido: Xvfb + probes QML

Requisitos ya instalados en este equipo:

- `Xvfb` (`xorg-server-xvfb`)
- PyQt6
- Qt 6 / KF6 / Plasma SDK

Comandos:

```bash
cd /home/jp/Escritorio/Proyectos/tahoe-lite

# Contratos de estabilidad lite
LC_ALL=C LANG=C python3 -m pytest tests/test_lite_stability_contracts.py -q

# Layout, launcher y plasmoids
LC_ALL=C LANG=C python3 -m pytest \
  tests/test_layout_step.py tests/test_launcher_presets.py \
  tests/test_plasmoids_step.py -q

# Centro de Control real en Xvfb (máscara, blur, regiones)
LC_ALL=C LANG=C python3 -m pytest \
  tests/test_launcher_presets.py::test_control_center_native_x11_render -q
```

El probe del Centro de Control tarda ~20–25 s y no necesita sesión Plasma.

## Suite completa

```bash
LC_ALL=C LANG=C python3 -m pytest tests -q
```

La suite completa incluye features del proyecto original que lite desactiva.
Con el perfil lite (`./test-lite-full`): **2570 pasan, 774 omiten, 0 fallan**
(~423 s). Sin perfil (suite completa original): **3001 pasan, 270 fallan, 72
omiten**. Los fallos se concentran
en GTK, Plymouth, terminal, Firefox, wallpapers Golden Gate, theme switch y
otros assets retirados; no se consideran regresiones del runtime lite.

## VM de integración (KDE neon)

El repo trae `./vm` (QEMU/KVM) y `tests/vm/qualify.py`. En este equipo ya
están instalados `qemu-full`, `edk2-ovmf`, `cdrtools` y `sshpass`; la base
KDE neon está sellada en `build/vm-cache/prepared/neon` (~13 GB) y las
overlays de trabajo van en `build/vm-qualification/vm/run`.

Nota de red de esta base neon: el camino `--prepared` de `./vm` restringe la
salida a Internet por defecto. Para cualificación se habilita explícitamente:

```bash
export VM_NET_RESTRICT=off
```

Además, tras el reinicio el invitado puede quedarse sin ruta por defecto. Antes
de lanzar `qualify.py` hay que fijar en la overlay:

```bash
sudo ip route replace default via 10.0.2.2 dev ens3
sudo rm -f /etc/resolv.conf
printf 'nameserver 10.0.2.3
nameserver 1.1.1.1
' | sudo tee /etc/resolv.conf
```

Así se evita que `apt` falle con `Temporary failure resolving`.

```bash
export VM_PREPARED_DIR="$PWD/build/vm-bases"
export VM_RUN_DIR="$PWD/build/vm-run"
./vm neon
# preparar la base una vez; luego:
./vm seal neon
python3 tests/vm/qualify.py neon --output build/vm-results/neon --poweroff
```

La VM debe probar: instalación, reinicio, Centro de Control, Wi-Fi/batería/
Bluetooth/notificaciones, dock, barra y desinstalación.

## Medición de memoria

Con la sesión real, una sola vez y sin reiniciar en bucle:

```bash
pid=$(pgrep -x plasmashell | head -1)
awk '/VmRSS/{print int($2/1024)" MB"}' /proc/$pid/status
ps -eo rss,args | grep '/usr/lib/kf6/kioworker' | grep -v grep
```

Referencia actual: ~247 MB en reposo tras reinicio; ~317 MB tras abrir y
cerrar los popups; `kioworker` 1 proceso (~19 MB).

## Journal

```bash
journalctl --user -u plasma-plasmashell.service --since "10 minutes ago" \
  --no-pager | grep -iE 'empty dialog|invalid window|fatal|Binding loop|speaker.svg'
```

Objetivo: sin `empty dialog`, sin `invalid window`, sin `fatal`, sin
`Binding loop` y sin `speaker.svg`.

Resultado real con probes lite-aware (PASS; sin aviso de `theme_switch`):

```bash
# Script versionado: arranca la base, configura red/DNS y ejecuta qualify --lite
tests/vm/qualify_lite.sh
# ['neon']: PASS ... install, dark, reboot, uninstall, uninstalled
```

El script usa `VM_NET_RESTRICT=off`, la ruta `10.0.2.2`, DNS `10.0.2.3`
y `hosts: files dns`; la base preparada debe existir en
`build/vm-cache/prepared/neon`.

La pasada completa del harness sin `--lite` exige GTK y `liquidglass`; no es
una regresión del perfil lite. La base neon conserva el SDK y se reutiliza con
overlays desechables.
