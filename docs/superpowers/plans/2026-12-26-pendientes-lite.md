# Tahoe Lite: mejoras pendientes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** cerrar lo que queda pendiente en Tahoe Lite: esquinas redondeadas en las cuatro esquinas de las ventanas (incluidas maximizadas), recorte aprobado de recursos (Fase 3), cualificación en VM, limpieza del aviso `KPlugin.Id` y cierre documental/publicación en `main`.

**Architecture:** las esquinas de ventana se resuelven activando el efecto KWin ya integrado y parcheado en el repo (`steps/rounded_corners.py` + `rounded_corners_compat.py`, efecto `kwin4_effect_shapecorners`), que es la única vía real porque la decoración Aurorae no puede recortar el área cliente. El recorte de recursos es una tijera de activos empaquetados que solo se aplica tras aprobación visual. La VM desechable de KDE neon valida instalación, escritorio y desinstalación.

**Tech Stack:** Python 3 / pytest, PyQt6, Qt 6 / QML / C++20, KF6, KWin 6.8 (efecto compilado), Bash, QEMU/KVM (`tests/vm/qualify_lite.sh`).

**Spec / contexto:** `docs/proyecto/PROYECTO.md`, `docs/proyecto/FASE-2-Y-4-2026-12-22.md`, `docs/proyecto/AUDITORIA-OPTIMIZACION-2026-12-22.md`, `docs/proyecto/BLUR-KWIN-6.8-2026-12-22.md`, `AGENTS.md`.

## Global Constraints
- Mantener los avisos de copyright/procedencia GPL en todos los archivos tocados.
- Un cambio de apariencia requiere enseñar el candidato real y obtener aprobación explícita antes de fusionar/publicar.
- Perfil lite: sin daemons propios del tema, sin Liquid Glass/Acrylic Glass, blur nativo de KWin, tema oscuro fijo.
- Temporales solo en `build/` (ignorado); pruebas pesadas con `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=2G ...`.
- No iterar sobre la sesión viva; usar Xvfb/KWin virtual o la VM desechable.
- Tras cambiar componentes o recetas: `python3 src/scripts/component_manifest.py --write` y commit de `component-hashes.json`.
- Un cambio compartido se aplica también a Golden Gate si su checkout está disponible; si no está en este equipo, dejarlo anotado como dependencia externa.

## Review Focus
- Ventana maximizada y pantalla completa: maximizada debe conservar las cuatro esquinas redondeadas (contorno del tema); pantalla completa debe quedar cuadrada.
- OSD, tooltips, menús y diálogos: con el efecto activo no deben aparecer halos cuadrados alrededor de píldoras redondeadas ni doble blur.
- Paridad de fuentes al recortar: cualquier peso que use QML/Kvantum/kdeglobals debe seguir instalado; el `fonts.tar.xz` y `fonts.json` deben coincidir en tamaño y SHA-256.
- Iconos/bandeja: recortar no puede dejar iconos de estado o aplicaciones sin resolver; si no hay ahorro claro, se documenta mantenerlos.
- VM limpia: instalar, arrancar, desinstalar y no dejar restos de efecto/shaders/configuración.

---

### Task 1: Candidato aislado de esquinas de ventana y aprobación

**Files:**
- Modify (temporal, no commit): copia de trabajo en `build/t/corners-candidate`
- Test: `tests/test_rounded_corners_step.py`, `tests/test_rounded_corners_compat.py`, `tests/test_corner_rendering.py`
- Evidence: `build/vm-qualification/results-corners-candidate/`

**Interfaces:**
- Consumes: `steps.rounded_corners.download()`, `steps.rounded_corners.build()`, `tests/vm/qualify_lite.sh`.
- Produces: capturas de ventana normal, maximizada, diálogo y pantalla completa en la VM con las cuatro esquinas; decisión de aprobación del mantenedor registrada en el plan/issue.

- [ ] **Step 1: Comprobar/compilar el efecto pinneado en arena aislada**

```bash
systemd-run --user --scope --quiet -p MemoryMax=6G -p MemorySwapMax=2G -- env LC_ALL=C LANG=C PATH="$PATH" \
  python3 - <<'PY'
import sys, os
sys.path.insert(0, os.path.abspath('src/scripts'))
from steps import rounded_corners
assert rounded_corners.download_ready() or (rounded_corners.download(), rounded_corners.download_ready())[1]
assert rounded_corners.build()
print(rounded_corners.build_artifacts())
PY
```

Resultado esperado: existen `kwin4_effect_shapecorners.so` y los shaders `shapecorners*.frag` y `python3 -m pytest -q tests/test_rounded_corners_step.py tests/test_rounded_corners_compat.py tests/test_corner_rendering.py` pasa.

- [ ] **Step 2: Preparar copia candidata con la tarea 2 aplicada en `build/t/corners-candidate`**

Crear un worktree o copia basada en `main` con los cambios de Task 2 (feature `rounded_corners` activa en lite) sin tocar el checkout principal.

- [ ] **Step 3: Capturar candidato en VM desechable**

Ejecutar la cualificación lite desde la copia candidata:

```bash
tests/vm/qualify_lite.sh build/vm-qualification/results-corners-candidate
```

Con la sesión instalada, capturar y guardar en esa carpeta: ventana normal (4 esquinas), ventana maximizada, diálogo, pantalla completa. Comprobar que el efecto está cargado (`qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadedEffects | grep shapecorners`).

- [ ] **Step 4: Mostrar candidato y esperar aprobación explícita**

Enseñar las capturas al mantenedor y describir qué cambia. No hacer commit ni push de Task 2 hasta recibir aprobación.

### Task 2: Integrar Rounded Corners en el perfil lite

**Files:**
- Modify: `features.json` (añadir `"rounded_corners": true`)
- Modify: `src/scripts/cli.py` (`ALL_FEATURES`, `INSTALL_ORDER`, `FEATURE_DESC`)
- Modify: `src/scripts/installer_choices.py` (default `rounded_corners=True`; dejar de forzarlo a `False` en `validate`)
- Modify: `src/scripts/locales/*.json` solo si aparece una clave nueva de traducción
- Modify: `tests/test_installer_wizard.py`, `tests/test_static.py`, `tests/test_lite_stability_contracts.py`
- Test: `tests/test_cli.py`, `tests/test_installer_wizard.py`, `tests/test_static.py`, `tests/test_corner_rendering.py`, `tests/test_rounded_corners_step.py`, `tests/test_rounded_corners_compat.py`, `tests/test_kwin_plugin_compat.py`, `tests/test_preflight.py`

**Interfaces:**
- Consumes: `steps/rounded_corners.py`, `steps/apply.py` (`("rounded_corners", "kwin4_effect_shapecornersEnabled")`), `kwin_plugin_compat.py`.
- Produces: feature `rounded_corners` instalada por defecto en lite; `--no-rounded-corners` la desactiva; KWin arranca con `kwin4_effect_shapecornersEnabled=true`.

- [ ] **Step 1: Escribir/actualizar pruebas que fallen**

- `tests/test_lite_stability_contracts.py`: añadir `test_lite_enables_rounded_window_corners_without_liquid_glass` que compruebe que `rounded_corners` es `True` en los defaults lite y que `acrylic_glass`/`backdrop_blur_mix` siguen prohibidos en `validate()`.
- `tests/test_static.py`: quitar `rounded_corners` del conjunto `retired` (solo queda `acrylic_glass`).
- `tests/test_installer_wizard.py`: actualizar las expectativas de `rounded_corners: False` a `True` en las líneas de defaults/validación que hoy asumen lite sin efecto.
- `tests/test_cli.py`: quitar el `skip` implícito activando el test existente `test_rounded_corners_flag_is_first_class`.

- [ ] **Step 2: Ejecutar y verificar que fallan**

Run: `python3 -m pytest -q tests/test_lite_stability_contracts.py tests/test_static.py tests/test_cli.py`
Expected: FAIL en las aserciones nuevas de `rounded_corners`.

- [ ] **Step 3: Implementar la integración**

En `features.json` añadir `"rounded_corners": true`. En `src/scripts/cli.py` añadir `"rounded_corners"` a `ALL_FEATURES`, `INSTALL_ORDER` (después de `window_decorations`) y `FEATURE_DESC` (`"Rounded window corners"`; reutilizar la traducción existente de `rounded_corners` o actualizar catálogos con el flujo de `build_translations.py`). En `src/scripts/installer_choices.py` poner `rounded_corners=True` en `defaults()` y quitar `rounded_corners=False` de la línea que fuerza los efectos lite, manteniendo `acrylic_glass=False` y `backdrop_blur_mix=False`.

- [ ] **Step 4: Ejecutar pruebas focalizadas**

Run:
```bash
systemd-run --user --scope --quiet -p MemoryMax=6G -- env LC_ALL=C LANG=C PATH="$PATH" \
  python3 -m pytest -q tests/test_cli.py tests/test_installer_wizard.py tests/test_static.py \
  tests/test_lite_stability_contracts.py tests/test_corner_rendering.py \
  tests/test_rounded_corners_step.py tests/test_rounded_corners_compat.py \
  tests/test_kwin_plugin_compat.py tests/test_preflight.py
```
Expected: PASS.

- [ ] **Step 5: Manifiesto y commit**

Run: `python3 src/scripts/component_manifest.py --write`
Commit con `features.json`, `src/scripts/cli.py`, `src/scripts/installer_choices.py`, tests y `component-hashes.json`.

### Task 3: Verificar esquinas en la VM y aplicar en la sesión viva (tras aprobación)

**Files:**
- Evidence: `build/vm-qualification/results-lite-2026-12-26/`
- Documentación: `docs/proyecto/PROYECTO.md`, `docs/proyecto/FASE-2-Y-4-2026-12-22.md`

**Interfaces:**
- Consumes: Task 2 y `tests/vm/qualify_lite.sh`.
- Produces: evidencia VM registrada y escritorio real con las cuatro esquinas.

- [ ] **Step 1: Cualificación VM completa**

Run: `tests/vm/qualify_lite.sh build/vm-qualification/results-lite-2026-12-26`
Expected: `status: pass` en `result.json`; comprobar en la salida que el efecto `shapecorners` está activo y que instalación/desinstalación no dejan restos.

- [ ] **Step 2: Gate lite**

Run: `./test-lite`
Expected: todos los tests pasan (los omitidos conocidos se mantienen).

- [ ] **Step 3: Instalar en la sesión viva**

Con el instalador normal (`./install` o backend con permisos) aplicar el cambio; reiniciar `plasmashell`/KWin si procede y volver a abrir una ventana normal y otra maximizada para confirmar las 4 esquinas y que el OSD no tiene halo cuadrado.

- [ ] **Step 4: Commit y push de la evidencia/documentación**

Actualizar `docs/proyecto/PROYECTO.md` y `FASE-2-Y-4` con el resultado; commit y push a `origin/main`.

### Task 4: Auditoría de recursos de la Fase 3 (sin borrar aún)

**Files:**
- Create: `docs/proyecto/FASE-3-ACTIVOS-2026-12-26.md`
- Read: `src/offline/fonts/fonts.json`, `src/offline/fonts/fonts.tar.xz`, `src/offline/icons/prebuilt/`, `src/offline/wallpapers/MacTahoe/`, `src/offline/cursors/`

**Interfaces:**
- Consumes: `font_bundle.unpacked_fonts`, `prebuilt_icons.parts/archive`.
- Produces: informe con pesos de fuente usados y tamaños; propuesta concreta de recorte y ahorro estimado.

- [ ] **Step 1: Listar contenidos y tamaños**

Run:
```bash
tar -tJf src/offline/fonts/fonts.tar.xz
python3 - <<'PY'
import json
m=json.load(open('src/offline/fonts/fonts.json'))
for name, meta in m['files'].items(): print(name, meta['size'])
PY
rg -n "SF-Pro-(Display|Text)-(Regular|Medium|Semibold|Bold)|font\.weight|Font\.(Light|Thin|Heavy|Black)" src/offline src/scripts | head -80
```

- [ ] **Step 2: Escribir el informe**

Documentar en `docs/proyecto/FASE-3-ACTIVOS-2026-12-26.md`: pesos realmente referenciados, tamaños de cada archivo, ahorro si se recortan pesos no usados; confirmar que wallpaper claro y cursor claro se mantienen por decisión previa; medir si merece la pena tocar iconos o documentar que se mantienen.

- [ ] **Step 3: Commit del informe**

Commit del documento en `docs/proyecto/`.

### Task 5: Recorte de fuentes aprobado (solo pesos no usados)

**Files:**
- Modify: `src/offline/fonts/fonts.tar.xz`, `src/offline/fonts/fonts.json`, posiblemente `src/offline/fonts/SF-Pro-Display-Regular.otf`
- Test: `tests/test_fonts.py`, `tests/test_owned_assets.py`

**Interfaces:**
- Consumes: informe de Task 4.
- Produces: bundle de fuentes reducido con `fonts.json` (`archive_sha256`, `files[].size/sha256`) coherente y validado por `font_bundle.unpacked_fonts`.

- [ ] **Step 1: Esperar visto bueno del informe de Task 4**

No recortar nada sin aprobación explícita de la lista de pesos a quitar.

- [ ] **Step 2: Regenerar `fonts.tar.xz` y `fonts.json`**

Crear el archivo con `tar --sort=name --mtime='UTC 2026-01-01' --owner=0 --group=0 -cJf src/offline/fonts/fonts.tar.xz -C <dir> <archivos aprobados>`; recalcular `archive_sha256` y el mapa `files` (tamaño + sha256) en `fonts.json`; si queda un `.otf` suelto no usado, eliminarlo del repo.

- [ ] **Step 3: Pruebas y manifiesto**

Run: `python3 -m pytest -q tests/test_fonts.py tests/test_owned_assets.py && python3 src/scripts/component_manifest.py --write`
Expected: PASS y `component-hashes.json` actualizado.

- [ ] **Step 4: Commit**

Commit de los activos y el manifiesto.

### Task 6: Recorte de iconos: decidir y, si procede, regenerar el ZIP

**Files:**
- Modify (solo si se aprueba): `src/offline/icons/prebuilt/MacTahoeLiquidKde-Icons.zip.*`, `MacTahoeLiquidKde-Icons.zip.sha256`
- Test: `tests/test_icons_step.py`, `tests/test_icon_toolset.py`, `tests/test_component_cache.py`

**Interfaces:**
- Consumes: `prebuilt_icons.parts/archive/extract`, informe Task 4.
- Produces: decisión documentada; si hay recorte, ZIP troceado + checksum válidos.

- [ ] **Step 1: Evaluar ahorro y riesgo**

Medir tamaño instalado/aparente de los tamaños 16/22/24 duplicados entre claro y oscuro (ver `AUDITORIA-OPTIMIZACION-2026-12-22.md`). Si el ahorro es pequeño o rompe iconos, documentar en el informe que se mantienen y saltar al Step 4.

- [ ] **Step 2: Si se aprueba, regenerar el ZIP desde el toolset**

Usar el flujo de empaquetado de iconos del repo para regenerar el ZIP, trocearlo en `.001`…, actualizar `.sha256` y comprobar `prebuilt_icons.extract` con un `staging` temporal.

- [ ] **Step 3: Pruebas y manifiesto**

Run: `python3 -m pytest -q tests/test_icons_step.py tests/test_icon_toolset.py tests/test_component_cache.py && python3 src/scripts/component_manifest.py --write`
Expected: PASS.

- [ ] **Step 4: Commit**

Commit de la decisión (o de los activos regenerados y manifiesto).

### Task 7: Eliminar el aviso `KPlugin.Id` de los `.so`

**Files:**
- Modify: `src/offline/plasmoids/org.kde.mac.tahoe.liquid.globalmenu/metadata.json`
- Modify: `src/offline/plasmoids/org.kde.mac.tahoe.liquid.taskmanager/metadata.json`
- Modify: `src/scripts/preflight.py`, `src/scripts/steps/plasmoids.py`, `src/scripts/steps/global_theme.py`
- Modify: `src/scripts/locales/*.json` solo si cambia un mensaje traducido
- Test: `tests/test_static.py`, `tests/test_lite_stability_contracts.py`, `tests/test_globalmenu_step.py`, `tests/test_plasmoids_step.py`, `tests/test_preflight.py`, `tests/test_multilanguage.py`

**Interfaces:**
- Consumes: KPackage bundle/id directory names.
- Produces: `.so` sin `KPlugin.Id` embebido; los consumidores aceptan ausencia de `KPlugin.Id` usando el nombre del directorio/pluginId.

- [ ] **Step 1: Pruebas que fallen o documento del comportamiento**

Añadir en `tests/test_lite_stability_contracts.py` un test que exija que `metadata.json` de ambos plasmoides no declare `KPlugin.Id`; actualizar `test_component_metadata_id_matches_its_directory` para verificar el id por directorio.

- [ ] **Step 2: Quitar `"Id"` de los dos `metadata.json`**

Mantener el resto de metadatos; en los scripts usar `KPlugin.Id` si existe, si no el nombre del directorio (`path.name` / `pluginId`). Mantener compatibilidad con paquetes antiguos que sí lo traen.

- [ ] **Step 3: Pruebas y manifiesto**

Run:
```bash
systemd-run --user --scope --quiet -p MemoryMax=6G -- env LC_ALL=C LANG=C PATH="$PATH" \
  python3 -m pytest -q tests/test_static.py tests/test_lite_stability_contracts.py \
  tests/test_globalmenu_step.py tests/test_plasmoids_step.py tests/test_preflight.py tests/test_multilanguage.py
python3 src/scripts/component_manifest.py --write
```
Expected: PASS. (Si hay que tocar textos traducidos, regenerar catálogos con el flujo existente antes del test de multilenguaje.)

- [ ] **Step 4: Commit**

Commit de metadatos, scripts, tests y manifiesto.

### Task 8: Limpieza, documentación y paridad Golden Gate

**Files:**
- Delete: `build/temporal/anim`, `build/temporal/aura`, `build/temporal/glyphs`, `build/temporal/candidate-home`, `build/temporal/anim_test.qml`, `build/temporal/settings-no-liquid-glass.png`
- Modify: `docs/proyecto/PROYECTO.md`, `docs/proyecto/README.md`, `docs/proyecto/PRUEBAS.md`, `TESTING.md` (solo lo que aplique)
- Note: checkout de Golden Gate si existe

**Interfaces:**
- Consumes: resultados de Tasks 1–7.
- Produces: árbol limpio, documentación al día, nota de sincronización con Golden Gate.

- [ ] **Step 1: Limpiar temporales ignorados**

Borrar solo los restos de `build/temporal` listados; no borrar `build/vm-cache` ni las cualificaciones.

- [ ] **Step 2: Actualizar documentación**

Registrar en `PROYECTO.md` el estado final (esquinas 4/4, activos, tests); añadir en `docs/proyecto/README.md` el enlace al nuevo informe de Fase 3; actualizar `TESTING.md` con los tests nuevos y la evidencia VM.

- [ ] **Step 3: Paridad con Golden Gate**

Comprobar si existe un checkout hermano de Golden Gate en este equipo. Si existe, aplicar los cambios compartidos (`menu-style`, feature `rounded_corners`, docs) y ejecutar su gate lite; si no existe, anotarlo en `docs/proyecto/PROYECTO.md` como pendiente externo.

- [ ] **Step 4: Cierre**

Run: `./test-lite` y `python3 src/scripts/component_manifest.py --write` (debe quedar sin cambios pendientes).
Commit final y push a `origin/main`.

- [ ] **Step 5: Versión / release**

No crear etiqueta ni cambiar `VERSION` (`0.1.0-lite`) sin decisión del mantenedor: el workflow `release.yml` solo publica en el repo canónico `lestercorderomurillo/macos-tahoe-liquid-kde`. En este fork, la entrega es el commit/push a `origin/main`; si el mantenedor quiere un release propio, definir antes versión y flujo.
