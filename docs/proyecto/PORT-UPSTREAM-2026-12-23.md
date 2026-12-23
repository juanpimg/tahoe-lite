# Port selectivo de upstream (2026-12-23)

Base del fork: v0.113.2 (`890b11a4`). Upstream consultado: v0.116.2
(`40524cf0`). No se hizo merge completo: se portaron solo los cambios que
aplican a componentes activos en lite.

## Portado

- **Rendimiento de escritorio (`9f7d47c2`)** en su parte lite:
  `dock-flush`, `mttkde-dock-follows-screen`, Centro de Control
  (Bluetooth con carga diferida, `FocusDeadline`, WiFi/Media/Notification),
  `dockseparator`, notificaciones y el launcher nativo del taskmanager
  (`clipboardmodel.h`, `dockwavecontroller`, `panelwallpaper`).
  Excluidas las partes de `panel.colorizer`, `acrylic-glass` y widgets de
  escritorio (no instalados en lite).
- **Arreglos del Dock**:
  - `49e0ef81` tamaño/alineación de badges de no leídos.
  - `1961b253` Dock por pantalla sin deslizamiento falso al abrir apps.
  - `23497dc3` anclaje de menús magnificados a la celda en reposo
    (solo QML del Dock; no la parte de Settings/updates).
- **Builds nativos y apply** (`7bcc2923`/`42545f69` y `cd7c5883`):
  `_native_build.py` (Ninja si existe, menor prioridad/nice, reutilización
  verificada de artefactos, versiones de SDK Plasma/Qt, invalidación al
  actualizar), `distro.qt6_version`, `component_manifest` incluye
  `glassink.h` compartido con `menu-style`, salidas esperadas en
  `globalmenu`/`kvantum`/`plasmoids`, y timeouts más holgados en
  `steps/apply.py`. Portados sus tests relacionados.

## No portado

- Watcher/notificador de updates (`a8073010`, `4945eadb`, `85615dc6`,
  `64998b86`): desactivado en lite.
- Compresión xz de volúmenes de iconos y cover del wizard (`ac0e9567`):
  bajo retorno en lite / wizard no adaptado.
- Ajustes de `acrylic-glass`, `plymouth`, `spotlight`, `clipboard` y
  `rounded_corners`: features desactivadas.
- Commits de release, `VERSION`, docs y evidencias de upstream.

## Ajustes propios de lite

- `tests/test_ink_readback.py` se mantiene en la versión base: la prueba
  nueva de `9f7d47c2` cruza `panelwallpaper` con el efecto
  `acrylic-glass`, que lite no compila.
- `tests/test_launcher_presets.py`: el bus D-Bus del Centro de Control usa
  un directorio corto en `/tmp` porque la ruta del checkout supera el
  límite de 108 bytes de sockets Unix.
- `test-lite` y `test-lite-full` usan `build/t` como `TMPDIR` y
  `--basetemp` (disco, no tmpfs) y lo limpian al acabar.
- `component-hashes.json` regenerado con el nuevo `component_manifest`.

## Verificación

- Módulos portados (dock, ink, taskmanager QML, builds/caché, preflight):
  **158 pasan, 12 omiten** en un scope aislado de 4 GB.
- `./test-lite`: **265 pasan, 38 omiten** (~80 s).
- `./test-lite-full` (scope aislado `MemoryMax=6G`): **2581 pasan, 776 omiten,
  0 fallan** (~449 s). El `trap` de limpieza de `build/t` devolvió código 1 por
  una carrera al borrar un directorio vacío de un test; los tests pasaron todos
  y el trap ahora tolera ese caso (`|| true`).
