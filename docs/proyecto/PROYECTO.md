# Tahoe Lite

**Tahoe Lite** es un fork ligero y no oficial de
[macOS Tahoe Liquid KDE](https://github.com/lestercorderomurillo/macos-tahoe-liquid-kde),
distribuido bajo GPL-3.0-or-later. Conserva la barra superior, el dock, el
menú global y Spotlight, pero elimina el efecto Liquid Glass propio, los
daemons y la mayor parte de los assets opcionales. Usa únicamente el blur
nativo de KWin.

- Repo: `juanpimg/tahoe-lite`
- Rama de trabajo: `main`
- Versión: `0.1.0-lite`
- Carpeta local: `/home/jp/Escritorio/Proyectos/tahoe-lite`

## Estado actual

Estable en lo esencial:

- Centro de Control abre correctamente con `ControlView` directo como
  `mainItem` (486 × 755 px) y se cierra con Escape.
- **0 `Binding loop`** al abrir el Centro de Control; los sliders usan
  `palette.windowText` en vez de muestrear el fondo dentro del binding.
- `speaker.svg` y `speaker-off.svg` están incluidos en los recursos del
  taskmanager.
- `panel.colorizer` eliminado de la configuración, del layout lite y de los
  layouts del look-and-feel; el paquete instalado se retiró.
- `theme_switch` en modo fijo: se instala el binario (lo necesita `apply` para
  aplicar tema/iconos/colores), pero no se programan unidades, timer ni
  autostart.
- `previews=false` y `popups=false` en el escritorio: 1 `kioworker` en
  reposo en vez de 6.
- Basura de Git limpia: `.git` bajó de ~915 MB a ~518 MB.
- **Esquinas de ventana**: efecto KWin Rounded Corners v0.11.0 (fijado por
  hash) activo en lite; ventanas normales y diálogos con las cuatro esquinas
  redondeadas (radio 22); maximizadas y pantalla completa cuadradas.
- **OSD y superficies Plasma**: el plugin de estilo respeta la máscara
  redondeada que PlasmaQuick registra; sin halo cuadrado en el OSD.
- **Icono de bandeja de OpenCode**: `src/tray/opencode-tray` monitoriza el
  servidor y muestra una tarjeta glass con las cuotas de suscripciones, con
  el acabado y las animaciones de los applets nativos (ver
  `src/tray/README.md`).

Validación VM:

- Base KDE neon sellada en `build/vm-cache/prepared/neon` (~14 GB).
- `tests/vm/qualify_lite.sh` **PASS** en KDE neon (Plasma 6.8.4, Qt 6.12.0):
  instalación, probe lite, reinicio, desinstalación y probe final.
- 2026-12-26: `tests/vm/qualify_lite.sh build/vm-qualification/results-lite-2026-12-26`
  **PASS** con `rounded_corners` activo; `shapecorners` aparece en
  `loadedEffects`; ventana normal capturada en KWin aislado con las cuatro
  esquinas redondeadas y maximizada cuadrada (revertido a petición).
- Los probes omiten GTK y `liquidglass` cuando `features.json` los desactiva.
- El aviso de `theme_switch` ya no aparece en instalaciones lite.

Pendiente:

- Sincronizar los cambios compartidos con Golden Gate cuando su checkout esté
  disponible (no está en este equipo).
- Los activos de la Fase 3 se revisaron y se mantienen (ver
  `FASE-3-ACTIVOS-2026-12-26.md`); el aviso `KPlugin.Id` de los `.so` se
  eliminó de los metadatos de los dos plasmoides nativos.

## Arquitectura

| Capa | Lenguaje | Dónde | Función |
|---|---|---|---|
| Interfaz Plasma | QML + JavaScript | `src/offline/plasmoids/**/contents/ui` | Barra, dock, popups, Spotlight, Centro de Control |
| Plugins nativos | C++ / Qt 6 / KF6 | `taskmanager`, `launcher`, `globalmenu`, `controlglass` | Modelos de ventanas, búsqueda, menú global, tinta adaptativa |
| Instalador | Python 3 + PyQt6 | `src/scripts`, `src/installer` | Detección de distro, dependencias, backups, configuración |
| Build | CMake + shell | `CMakeLists.txt`, `install`, `installer` | Compilación e instalación atómica |
| Assets | SVG/PNG/OTF | `src/offline` | Iconos, fuentes, wallpapers, temas |

### Componentes runtime

- Barra superior: `org.kde.plasma.panel` + `globalmenu`,
  `controlcenter`, `wifi`, `battery`, `bluetooth`, `notifications`.
- Dock: `org.kde.mac.tahoe.liquid.taskmanager` y applets de dock.
- Spotlight: `org.kde.mac.tahoe.launcher` (modelo nativo de aplicaciones).
- Tinta adaptativa: `org.kde.mac.tahoe.launcher` (`AdaptiveContrast` y
  `ControlGlass`) con muestreo de KWin ScreenShot2.
- Blur: efecto nativo `blur` de KWin; no hay efecto propio.

## Instalación

Método recomendado (backend CLI, sin wizard):

```bash
cd /home/jp/Escritorio/Proyectos/tahoe-lite
sudo python3 src/scripts/installer_backend.py install
```

Opciones útiles:

```bash
sudo python3 src/scripts/installer_backend.py install --help
sudo python3 src/scripts/installer_backend.py install --only --fonts --icons
sudo python3 src/scripts/installer_backend.py install --no-firefox --save
sudo python3 src/scripts/installer_backend.py install --dark
sudo python3 src/scripts/installer_backend.py uninstall
```

El wizard gráfico (`./install` / `./installer`) sigue siendo el del proyecto
original y no está adaptado al perfil lite; usar el backend CLI.

## Pruebas

Gate rápido y aislado (no toca la sesión):

```bash
cd /home/jp/Escritorio/Proyectos/tahoe-lite
./test-lite
```

La suite completa sin perfil (`python3 -m pytest tests -q`) incluye features
del proyecto original que lite desactiva. Para el recorrido válido de esta
edición usa `./test-lite-full`, que aplica `tests/lite_profile.py` y omite
esas suites. Última medición con perfil: **2570 pasan, 774 omiten, 0 fallan**
(~423 s); sin perfil (suite completa original): **3001 pasan, 270 fallan, 72
omiten**. El perfil lite omite solo features desactivadas y la edición Golden
Gate; los tests visuales de cristal y menú ya corren en el perfil con los
valores de lite.

Los probes QML usan Xvfb; el test
`test_control_center_native_x11_render` abre el Centro de Control en un X
server aislado y verifica máscara, blur y regiones.

Detalles y comandos de VM en [PRUEBAS.md](PRUEBAS.md).

## Decisiones de diseño

- **Estabilidad antes que microoptimización.** La fase 2 (Loader como
  `mainItem`) se revirtió porque provocaba `empty dialog` y crashes de
  Wayland. No se reintroduce sin un contenedor con tamaño válido.
- **Sin daemons nuevos.** Nada de watchers, clipboard ni theme switch en modo
  fijo.
- **Tinta adaptativa en etiquetas/menús; sliders con tinta del tema.** Evita
  bucles de binding y mantiene el contraste en el tema oscuro fijo.
- **Instalación atómica.** `safe_copy` y `sudo_install_file` usan staging +
  rename; no se sobrescriben bibliotecas mapeadas en caliente.
- **Assets visuales intactos.** No se recortan iconos/fuentes/wallpapers sin
  una decisión visual explícita.

## Plan inmediato

1. Cerrar la limpieza actual (tests y `component-hashes`).
2. Ejecutar la suite completa con Xvfb y registrar fallos preexistentes.
3. Montar `./vm neon` con QEMU/KVM para validación de integración
   (instalar, reiniciar, abrir popups, desinstalar).
4. Medir memoria/tiempo con un protocolo fijo y decidir si merece la pena
   tocar assets o lazy loading de detalle.

## Licencia y créditos

GPL-3.0-or-later. Proyecto original: Lester Cordero Murillo y colaboradores.
Conservar `LICENSE`, `LICENSES/`, `NOTICE`, `LICENSING.md`,
`THIRD_PARTY_NOTICES.md` y las cabeceras de procedencia.
