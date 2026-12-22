# Auditoría de optimización y plan — Tahoe Lite

Fecha: 2026-12-22
Ámbito: código, assets, tests, instalador, VM y runtime de `/home/jp/Escritorio/Proyectos/tahoe-lite`.
Estado de partida: `29c55ce1`, rama `main`, árbol limpio.

## 1. Resumen ejecutivo

El proyecto ya está estable y ligero en runtime:

- `plasmashell` en el host: más de 5 h de uptime, ~160 MB RSS, <1 % CPU, 0 errores en el journal desde el arranque.
- 0 `kioworker` en reposo; 0 procesos de `panel.colorizer`; `previews=false` y `popups=false`.
- `theme_switch` instalado como binario para `apply`, sin unidades, timer ni autostart.
- VM KDE neon: `tests/vm/qualify_lite.sh` PASS completo (instalar, probe lite, reiniciar, desinstalar).
- Gate `./test-lite`: 224 pasan, 38 omiten.

Por eso **no merece la pena hacer más microoptimizaciones agresivas de RAM** ni reintroducir lazy loading del `mainItem` (ya causó el crash del Centro de Control). Las mejoras que quedan son de tres tipos:

1. **Limpieza de peso muerto**: assets del wizard, colorizer sin usar, cursores/wallpaper de modo claro no usados, cachés.
2. **Ruido de mantenimiento**: 276 fallos de la suite completa por features desactivadas, 26 imports muertos y tests históricos.
3. **Optimizaciones medidas y opcionales**: cachegen de QML, recorte visual de iconos/fuentes/wallpapers y perfilado en VM.

## 2. Metodología

- Inventario de `git`, tamaños `du`/`--apparent-size`, archivos referenciados y configuración activa.
- `ruff` (F401/F811/F821) sobre `src/scripts` y `src/installer`.
- Revisión de `features.json`, pasos del instalador, assets offline, plasmoides instalados y QML/C++.
- Evidencia de runtime: journal de `plasmashell`, `/proc`, Xvfb y última pasada de `qualify_lite.sh`.
- Suite completa histórica de `pytest` como foto de referencia, no como gate lite.

## 3. Estado actual y mediciones

| Métrica | Valor |
|---|---|
| Runtime host | >5 h 40 min, ~160 MB RSS, <1 % CPU, 0 errores |
| `kioworker` en reposo | 0 |
| `panel.colorizer` | 0 procesos; paquete retirado; fuente aún en repo |
| Previews/popups escritorio | `false` / `false` |
| Tema/estilo activo | oscuro fijo; iconos `MacTahoeLiquidKde-Icons-dark`, cursor `MacTahoeLiquidKde-Dark` |
| `theme_switch` | binario + `mac-tahoe-settings`; sin unidades/timer/autostart |
| Gate lite | 224 pasan, 38 omiten (~70 s) |
| `test_theme_switch` | 120 pasan, 4 omiten |
| Pruebas probes VM/Xvfb | 92 pasan |
| VM lite | PASS; install 204,7 s; uninstall 6,8 s; base ~14 GB |
| Repo | `.git` 518 MB; `src` 141 MB; `tests` 14 MB; `build` 14 GB (ignorado) |

## 4. Hallazgos de código y assets

### 4.1 Runtime y memoria

No hay un cuello de botella claro en el tema:

- El 160 MB de `plasmashell` es bajo para Plasma con barra, dock, menú global y popups QML.
- `kioworker` en 0 y colorizer fuera eliminan los focos de consumo que se detectaron al principio.
- El consumo restante de `kwin_wayland` depende del navegador/vídeo y de KWin, no del tema.
- `ControlView` y los modelos nativos del Centro de Control están cargados desde el arranque, pero el intento de cargarlos con un `Loader` como `mainItem` provocó `empty dialog` y caída de Wayland. **No repetir esa arquitectura** sin un contenedor de tamaño válido y pruebas de VM.

Oportunidades a medir, no asumir:

- `src/offline/plasmoids/org.kde.mac.tahoe.liquid.taskmanager/CMakeLists.txt` tiene `set(QT_QML_NO_CACHEGEN TRUE)`. Activar cachegen podría mejorar el arranque del taskmanager; hay que medirlo en la VM (tiempo de arranque y RSS) antes de mantenerlo.
- Lazy loading solo de vistas de detalle dentro de `ControlView` (nunca del `mainItem`), solo si el perfilado demuestra un coste relevante.
- No hay evidencia de fugas tras horas de uso; falta una prueba de soak larga.

### 4.2 Assets pesados

`src/installer/assets` ocupa **71 MB y 226 archivos**:

- 8 imágenes `glass-preset-*.png` suman ~62 MB. No se encontraron referencias de código directas en `src/installer/*.py`; parecen material de previews del editor de cristal, que lite no usa (`acrylic_glass=false`). Conviene verificar `sources.json`/tests antes de borrarlas.
- El resto son previews pequeños de UI/presets.

Instalado en `~/.local/share` (con `du`, que cuenta bloques):

- Iconos: `MacTahoeLiquidKde-Icons` 119 MB + `-dark` 54 MB. Tamaño aparente real: ~29 MB + 9,5 MB. El tema activo es `-Icons-dark`, que hereda del base.
- Cursores: `MacTahoeLiquidKde` 8,2 MB + `MacTahoeLiquidKde-Dark` 8,2 MB. El activo es `-Dark`; el claro solo haría falta si se cambiara a modo claro.
- Fuentes: 18 MB (8 pesos SF Pro Text/Display).
- Wallpapers: 7,1 MB (`images/3840x2160.jpg` 3,8 MB + `images_dark/3840x2160.jpg` 3,5 MB). El tema es oscuro fijo; la imagen clara no se usa en el estado actual.
- Plasmoides instalados: ~4,5 MB; `luisbocanegra.panel.colorizer` ya no está instalado.

Fuentes/repo:

- `src/offline/icons` 33 MB (ZIP prebuilt 26,8 MB + tar.zst 6,6 MB).
- `src/offline/plasmoids/luisbocanegra.panel.colorizer` 3,5 MB retenido pero no usado.
- `src/offline/gtk` 656 KB, `src/offline/kwin-effects` 816 KB, de features desactivadas.
- `tests/__pycache__` ~9,6 MB; se regenera al ejecutar tests.
- `build/vm-cache/prepared/neon` ~14 GB: base de VM reutilizable; no afecta al repo, pero ocupa disco.

### 4.3 Código muerto y deuda

- `src/scripts/steps/` tiene 33 módulos y ~9.900 líneas. Varios pasos están desactivados en lite y algunos no tienen assets: `acrylic_glass` (674), `rounded_corners` (781), `firefox` (728), `oled_care` (613), `plymouth` (560), `clipboard` (286), `gtk` (194), `nautilus` (220), etc. No son runtime, pero engordan el instalador y los tests.
- `ruff` detecta **26 imports sin usar** en `src/scripts` y `src/installer` (por ejemplo `cli.py`, `installer_ui.py`, `glass_surfaces.py`, `steps/apply.py`, `steps/gtk.py`, `utils.py`). Son limpieza mecánica, con cuidado de no borrar re-exports.
- El Spotlight Python antiguo ya fue eliminado; el único Spotlight es el nativo.
- `KPlugin.Id` en los `.so` sigue generando un aviso benigno; el preflight del proyecto lo exige. Arreglarlo es un refactor de preflight/metadatos, no una optimización.
- El wizard PyQt6 (`src/installer`, 73 MB con assets) no está adaptado a lite; README recomienda el backend CLI.

### 4.4 Tests

- Gate lite: 224/38.
- Foto de suite completa sin perfil: **3001 pasan, 270 fallan, 72 omiten**. Fallos concentrados en features retiradas: `test_firefox.py` (48), `test_nautilus_styles.py` (40), `test_plymouth_step.py` (33), `test_multilanguage.py` (31), `test_installer_wizard.py` (30), etc.
- No hay marcador de perfil lite: la suite completa mezcla tests del perfil completo con los del gate. Conviene formalizar markers/ignores o mover los tests de features desactivadas.
- `test-lite` es rápido (~70 s), pero no incluye `test_theme_switch` (120/4, ~100 s) ni los probes VM/Xvfb (92 tests); se ejecutan aparte y están documentados.

### 4.5 Instalador y seguridad

- `safe_copy()` y `sudo_install_file()` usan staging + rename/rollback; no hay sobrescritura directa de `.so` mapeados.
- `layout.py` escribe ahora `previews=false`/`popups=false` en instalaciones limpias.
- `theme_switch` instala el binario necesario para `apply`, pero en modo fijo no programa unidades/timer/autostart.
- La red de la VM prepared es `restrict=on` por defecto; `VM_NET_RESTRICT=off` está documentado para cualificación.
- No se encontraron secretos ni credenciales en el código; el wizard mantiene la UI sin privilegios.

## 5. Plan propuesto

### Fase 0 — Línea base y guardarraíles (hecho)

- Mantener `./test-lite` y `tests/vm/qualify_lite.sh`.
- Medir antes/después con: `du -sh`, `du -sh --apparent-size`, RSS de `plasmashell`, `kioworker`, tiempo de arranque y journal.
- No tocar la sesión viva para iterar; usar Xvfb o VM.

### Fase 1 — Limpieza segura de peso muerto (recomendada primero)

1. Verificar referencias y eliminar `src/installer/assets/glass-preset-*.png` (~62 MB) si solo son previews del editor de cristal desactivado.
2. Eliminar/archivar la fuente `luisbocanegra.panel.colorizer` (~3,5 MB) y sus tests históricos, o dejarla explícitamente como material de upstream.
3. Verificar que el cursor claro y el wallpaper claro no se usan en modo fijo; si se confirma, retirarlos del payload lite (~12 MB instalados).
4. Limpiar `__pycache__`, `tests/__pycache__` (~9,6 MB) y cachés temporales; mantener la base VM solo si se va a seguir cualificando.
5. Corregir los 26 imports sin usar de `ruff`, ejecutando el gate después.
6. Revisar `src/offline/gtk` y `src/offline/kwin-effects` (features desactivadas, ~1,5 MB) y decidir si se archivan.

**Criterio de aceptación:** sin cambios visuales; `./test-lite` y `qualify_lite.sh` en PASS; ahorro medido y documentado.

### Fase 2 — Simplificación de tests y código de features retiradas

1. Añadir un perfil lite de pytest (markers o lista de módulos) para que el ruido de las 276 fallas no tape regresiones reales.
2. Decidir política para los pasos desactivados: conservarlos para upstream en `legacy/` o eliminarlos del fork lite.
3. Si el wizard sigue sin adaptarse, separar sus assets/editor de cristal del paquete que se distribuye en lite.
4. Refactor opcional de `KPlugin.Id` si se quiere journal 100 % limpio; hacerlo con tests de preflight antes.

**Criterio de aceptación:** suite lite sin fallos y sin falsos positivos; documentación de qué queda fuera y por qué.

### Fase 3 — Optimización visual de assets (requiere aprobación)

1. Analizar iconos por contexto/tamaño: `apps`, `actions`, `status`, `mimes`, `places`; retirar tamaños no usados o crear un subconjunto lite sin romper la herencia del tema oscuro.
2. Revisar pesos de fuente realmente usados por QML y panel; conservar Regular/Medium/Semibold/Bold necesarios.
3. Reducir wallpaper a resolución/uso real si se confirma que no se pierde calidad visible.
4. Medir `du` y `--apparent-size` antes/después y validar con una captura final (no muchas) o revisión visual del usuario.

**Criterio de aceptación:** ahorro de disco claro, sin iconos faltantes ni cambios de aspecto.

### Fase 4 — Rendimiento medido (solo si aporta)

1. Probar `QT_QML_NO_CACHEGEN` desactivado/cachegen activo en una rama/VM; medir tiempo de arranque de `plasmashell` y RSS en caliente/frío.
2. Perfilar con `qmlprofiler`/`perf` en VM el Centro de Control y el dock; no optimizar a ciegas.
3. Evaluar lazy loading de vistas de detalle (no del `mainItem`) solo con medición y prueba de ciclo completo.
4. Prueba de soak de varias horas en VM; registrar RSS y journal.

**Criterio de aceptación:** mejora reproducible; si no hay ganancia clara, no se mantiene el cambio.

### Fase 5 — Documentación y cierre

- Actualizar `docs/proyecto/PROYECTO.md`, `PRUEBAS.md`, `AUDITORIA-2026-12-22.md` y `README`.
- Mantener la evidencia VM y el `source.txt` con commit.
- Revisar licencias/procedencia antes de borrar cualquier asset upstream.
- No reescribir historial de Git sin decisión explícita: `.git` 518 MB es histórico; `git gc` ya no tiene basura.

## 6. Backlog priorizado

| Prioridad | Acción | Ahorro/impacto | Riesgo | Fase |
|---|---|---|---|---|
| P1 | Borrar previews de cristal del wizard | ~62 MB repo | Bajo (verificar tests) | 1 |
| P1 | Quitar cursor/wallpaper claro no usados | ~12 MB instalados | Bajo/medio (modo fijo) | 1 |
| P1 | Quitar fuente colorizer + tests | ~3,5 MB + ruido | Bajo/medio | 1 |
| P1 | Limpiar pycache y 26 imports muertos | ~10 MB local + higiene | Bajo | 1 |
| P2 | Perfil de tests lite vs completo | Menos ruido, CI clara | Bajo/medio | 2 |
| P2 | Decidir pasos desactivados (archivar/eliminar) | Mantenimiento | Medio | 2 |
| P2 | `KPlugin.Id` limpio | Journal limpio | Medio | 2 |
| P3 | Recorte de iconos/fuentes/wallpapers | Decenas de MB | Medio/alto visual | 3 |
| P3 | Cachegen QML + perfilado | Arranque/RSS marginal | Medio | 4 |
| P3 | Base VM 14 GB | Disco local | Nulo | 1/5 |

## 7. No objetivos

- No reintroducir un `Loader` como `mainItem` del Centro de Control.
- No añadir daemons ni watchers nuevos.
- No reescribir el compositor ni usar efectos KWin propios.
- No eliminar features upstream sin archivo/nota de procedencia.
- No recortar iconos/fuentes/wallpapers sin validación visual.

## 8. Recomendación

Comenzar por la **Fase 1** (bajo riesgo, ahorro inmediato de ~75 MB en repo y ~12 MB instalados) y después la **Fase 2** (perfil de tests). Dejar la Fase 3 para cuando se quiera revisar el aspecto visual y la Fase 4 solo si el perfilado demuestra una mejora real. El runtime actual ya está en un punto bueno; el mayor retorno ahora está en limpiar el repositorio y el instalador sin tocar el escritorio.

## 9. Ejecución de la Fase 1 (2026-12-22)

Hecho en el primer lote:

- Eliminados los 8 PNG `glass-preset-*.png` de `src/installer/assets` y sus
  8 entradas de `sources.json` (~62 MB menos; `src/installer/assets` pasa de
  71 MB a 11 MB y `src` de 141 MB a ~68 MB).
- `ruff` limpio en `src/scripts` y `src/installer`: 21 imports muertos
  eliminados; los 5 restantes son re-exports usados por tests y llevan
  `noqa: F401`.
- `component-hashes.json` regenerado.
- `__pycache__` de `tests` (~9,6 MB) y de `src` limpios.
- Gate `./test-lite`: **224 pasan, 38 omiten**. `ruff`: **All checks passed**.

Decisiones tomadas (2026-12-22):

- Cursor claro y wallpaper claro se **mantienen**. `steps/cursors.py` instala
  ambos desde un único tarball (`THEMES = ("MacTahoeLiquidKde",
  "MacTahoeLiquidKde-Dark")`), `theme_switch` puede alternar y
  `tests/test_wallpaper_defaults.py` exige el par claro/oscuro. El ahorro
  (~11,5 MB) no compensa romper el cambio de modo ni el contrato del paquete.
- Fuente `luisbocanegra.panel.colorizer` (3,5 MB): se mantiene; sigue
  referenciada por tests y migración. Se decide en Fase 2.
- `tests/test_installer_glass_step.py` sigue fallando por iconos de arranque
  ausentes en lite (fallo preexistente; no es del gate lite).
- Fase 2 y posteriores quedan pendientes por decisión del usuario: la Fase 1
  se cierra en el commit `d7594678`.
