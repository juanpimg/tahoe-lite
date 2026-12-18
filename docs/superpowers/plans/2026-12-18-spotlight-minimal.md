# Spotlight mínimo (solo aplicaciones) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reemplazar el Spotlight actual por una versión mínima solo de aplicaciones que conserve la píldora, el blur nativo, la tinta adaptativa y el atajo Alt+Espacio, bajando su pico de ~+264 MB y la memoria retenida ~+219 MB a casi nada.

**Architecture:** `SpotlightModel` pasa a ser un modelo de aplicaciones basado en `KService` (sin red, archivos, IA, comandos, portapapeles ni previews). `SpotlightWindow.qml` se reescribe como una ventana pequeña con una `ControlGlass`, una píldora y una lista de resultados. El applet lanzador crea la ventana al abrir y la destruye al cerrar; el icono del dock abre/cierra Spotlight, sin `MainView`/`MenuRepresentation` ni modelos pesados.

**Tech Stack:** Qt 6 / QML / C++20, KF6 (`KService`, `KIO::ApplicationLauncherJob`), Plasma Quick `PlasmaCore.Dialog`, `KWindowEffects`/ScreenShot2 ya existentes en `ControlGlass`.

**Spec:** `docs/superpowers/specs/2026-12-18-spotlight-minimal-design.md`

## Global Constraints
- Mantener los avisos de copyright/procedencia GPL en todos los archivos tocados.
- Mantener el aspecto: píldora centrada arriba, cristal translúcido con blur nativo, tinta adaptativa (negra sobre claro, blanca sobre oscuro), tipografía SF Pro.
- Sin daemons nuevos; sin red, `QProcess`, búsqueda de archivos, vistas previas KIO, portapapeles ni IA.
- Instalar librerías `.so` de forma atómica (temporal + `mv`/`install`), nunca sobrescribir en caliente una librería mapeada por KWin.
- Teclado: flechas arriba/abajo, Enter lanza, Esc cierra; clic en resultado lanza; clic fuera cierra.

## Review Focus
- Espacio vacío: con la consulta vacía se muestran todas las apps visibles ordenadas por nombre, sin bloquear la UI.
- Apps `NoDisplay=true` o sin `Exec` no deben aparecer.
- Consulta con mayúsculas/acentos/parcial debe ordenar prefijo antes que contiene y limitar resultados (~60).
- Cerrar con Esc/click fuera/Alt+Espacio y reabrir no debe duplicar ventanas ni dejar memoria retenida.
- El icono del lanzador en el dock no debe crear `appsWindow` ni otros modelos pesados.

---

### Task 1: `SpotlightModel` solo aplicaciones

**Files:**
- Modify: `src/offline/plasmoids/org.kde.mac.tahoe.liquid.taskmanager/launcher/spotlightmodel.h`
- Modify: `src/offline/plasmoids/org.kde.mac.tahoe.liquid.taskmanager/launcher/spotlightmodel.cpp`

**Interfaces:**
- Consumes: `KService::allServices()`, `KService::noDisplay()`, `KIO::ApplicationLauncherJob`.
- Produces: `SpotlightModel` con `Q_INVOKABLE void search(const QString &text)`, `Q_INVOKABLE bool activate(int row)`, roles `display`, `description`, `decoration`, `group`, `url`, `applicationIcon`; enum `Scope { Applications }` o compatibilidad mínima; elimina propiedades/métodos de IA, filtros, cálculo y archivos.

- [ ] **Step 1: Escribir prueba mínima de modelo (QML offscreen o C++):** crear en `tests/test_spotlight_minimal.py` una prueba que compile/use el módulo y compruebe que tras `search("")` hay apps visibles, que `NoDisplay=true` no aparece y que una búsqueda parcial devuelve primero el prefijo. Si el harness de build no está disponible, validar con `dockgeometryprobe`/QML offscreen existente y un `.desktop` temporal.
- [ ] **Step 2: Ejecutar la prueba y verificar que falla** por API pesada/resultados no filtrados.
- [ ] **Step 3: Reescribir `spotlightmodel.h/.cpp`** a modelo apps-only: cargar servicios una vez (lazy en el primer `search`), filtrar `NoDisplay`/sin `Exec`, ordenar por `match` (exacto 4, prefijo 3, contiene 2; desempate alfabético), limitar a 60, `search` síncrono sin debounce/worker/red/DBus, `activate(row)` con `KIO::ApplicationLauncherJob` y `KService::serviceByStorageId`; quitar includes de `QNetwork*`, `QProcess`, `QtConcurrent`, `KFileItem`/preview y propiedades no usadas.
- [ ] **Step 4: Compilar `mactahoelauncher`** (`make -C build/plasmoids/org.kde.mac.tahoe.liquid.taskmanager -j20 mactahoelauncher`) y ejecutar la prueba; corregir hasta PASS.
- [ ] **Step 5: Commit** (`SpotlightModel: solo busqueda de aplicaciones con KService`).

### Task 2: Ventana Spotlight mínima

**Files:**
- Modify: `src/offline/plasmoids/org.kde.mac-tahoe-liquid-kde.launcher/contents/ui/SpotlightWindow.qml` (reescritura ~150–250 líneas)

**Interfaces:**
- Consumes: `Native.SpotlightModel` (Task 1), `Native.ControlGlass`, `Native.GlassSettings`, `Native.LauncherApplications` si hace falta, `LauncherGlass.base()`.
- Produces: `PlasmaCore.Dialog` con `openSearch(smart)` (compatible con llamadas actuales), `visible`, `ink` adaptativo, `inputField` (TextField) y `requestActivate()`; señal/cierre estándar.

- [ ] **Step 1: Reescribir `SpotlightWindow.qml`**: mantener `PlasmaCore.Dialog` (`backgroundHints: NoBackground`, `title: "mttkde-spotlight"`), `GlassSettings`/`ControlGlass` con una sola superficie redondeada (píldora) para blur + muestreo; calcular `ink` adaptativo con `glass.surfaceForeground` y perfil `launcher.label`; píldora con fondo `LauncherGlass.base(savedOpacity)`, borde/rim/hover con colores derivados de `ink`; icono de lupa + `TextField` con placeholder "Búsqueda de Spotlight"/"Spotlight Search" y color `ink`/`inkSoft`; `ListView` debajo con delegate icónico (icono de app, nombre, comentario) y selección/hover adaptativos; `Keys` navegación/Enter/Esc; `TapHandler`/MouseArea para clic y cierre al perder foco; `openSearch(smart)` limpia la consulta y enfoca; `glass.prepareOpening()` antes de mostrar; sin modos, sin previews, sin chat, sin portapapeles, sin `FilePreview`.
- [ ] **Step 2: Verificar QML sin errores** arrancando plasmashell con la ventana instalada y abriendo/cerrando con el atajo; revisar `journalctl --user` sin errores de `SpotlightWindow.qml`.
- [ ] **Step 3: Commit** (`SpotlightWindow: version minima solo aplicaciones`).

### Task 3: Lanzador del dock sin appsWindow y destrucción al cerrar

**Files:**
- Modify: `src/offline/plasmoids/org.kde.mac-tahoe-liquid-kde.launcher/contents/ui/main.qml`
- Modify/delete en `.../launcher/contents/ui/`: retirar QML/JS que queden sin referencias (`MainView.qml`, `MenuRepresentation.qml`, vistas de apps/archivos/portapapeles, etc.) tras buscar referencias con `grep -rn`.

**Interfaces:**
- Consumes: `spotlightComponent.createObject(kicker)`, `SpotlightWindow.openSearch(false)`, `visible` property.
- Produces: `toggleDockApps(anchor)`/`toggleLauncher(anchor)` abren/cierran el Spotlight; `openFloatingSearch(smart)` y el atajo `mac-launchpad-floating-search` siguen funcionando; al ocultarse la ventana se destruye (`destroy()`) y se limpia la propiedad `spotlightWindow` para liberar modelos/QML; sin `appsWindow`, `prepareSpotlightBrowser`, `showSpotlightBrowser`, ni referencias a `MainView`.

- [ ] **Step 1: Simplificar `main.qml`** eliminando `appsWindow`, `MenuRepresentation`, `prepareSpotlightBrowser`, `showSpotlightBrowser`, `toggleDockApps` antiguo y cualquier import/propiedad de portapapeles o búsqueda de archivos; conservar shortcut y toggle; conectar `onVisibleChanged` para destruir la ventana al cerrarse.
- [ ] **Step 2: Retirar archivos QML/JS sin referencias** del paquete lanzador (comprobar antes con grep; conservar `LauncherGlass.js`, iconos usados, `SearchCursor.qml`/`SectionBackButton.qml` si los usa la nueva ventana, `DockCell`/`DockIcon`/`DockToolTip`/`AdaptiveContrast` si los usa el dock).
- [ ] **Step 3: Instalar atómicamente y reiniciar plasmashell**; probar Alt+Espacio, clic en icono del dock, búsqueda con teclado y clic; comprobar que no aparecen errores QML ni procesos extra.
- [ ] **Step 4: Commit** (`Lanzador: abre solo Spotlight minimo y lo destruye al cerrar`).

### Task 4: Verificación y medición final

**Files:**
- Update: `docs/FORK_LITE_AUDIT_PLAN.md` o nota breve en `README.es.md` si procede (opcional).

- [ ] **Step 1: Medir** plasmashell recién reiniciado (RSS), abrir Spotlight (RSS pico), cerrarlo (RSS retenido) con el mismo método (`/proc/PID/status` VmRSS). Objetivo: pico ~+20–40 MB y retenido ~0; plasmashell en reposo cerca de Breeze (~350–400 MB).
- [ ] **Step 2: Verificar visualmente** una captura sobre blanco y otra sobre oscuro: misma píldora, tinta negra/blanca correcta, blur/rim visibles, sin artefactos.
- [ ] **Step 3: Revisar journal** sin errores QML nuevos; comprobar que `kioworker`/`gdbus` extra no aumentan por abrir Spotlight.
- [ ] **Step 4: Commit y push a `main`**.
