> **Documento histórico (2026-12-22).** Este plan describe la primera aproximación al fork lite. La auditoría y el plan vigentes están en [`proyecto/AUDITORIA-2026-12-22.md`](proyecto/AUDITORIA-2026-12-22.md). Las cifras de assets y los pasos de fases que aparecen abajo pueden estar desactualizados.

# Auditoría y plan — Fork ligero y opaco de macos-tahoe-liquid-kde

- Repo base: `~/tahoe-lite` — rama `dev`, versión `0.112.1` (commit `bdb41610`)
- Origen: https://github.com/lestercorderomurillo/macos-tahoe-liquid-kde
- Licencia: GPL-3.0-or-later (LICENSE, LICENSES/, NOTICE, LICENSING.md). Cada archivo lleva cabecera
  "COPYRIGHT AND PROVENANCE NOTICE": hay que conservarla y acreditar el origen en el README del fork.

---

## 1. Cómo funciona el proyecto

### 1.1 Entradas y capas
| Pieza | Ruta | Qué es |
|---|---|---|
| Lanzador GUI | `installer` / `install` (idénticos), `uninstall` | Abre `src/installer/installer_ui.py` (wizard PyQt6) |
| Backend | `src/scripts/installer_backend.py` | Llama a `cli.run_install` / `run_uninstall` |
| Orquestador CLI | `src/scripts/cli.py` | Flags, features.json, preflight, deps, build, pasos, finish |
| Wizard | `src/installer/` (11.3k LOC, 250 ficheros) | Ventana, páginas, materiales de cristal, traducciones, assets |
| Pasos | `src/scripts/steps/` (33 módulos, 10.1k LOC) | Cada uno: `deps()`, `build()`, `install()`, `uninstall()` |
| Utilidades | `src/scripts/` (130 ficheros) | theme_switch, glass_surfaces, material_templates, backup, receipts… |
| Assets offline | `src/offline/` (428 MB) | icons 273 MB, wallpapers 77 MB, fonts 40 MB, gtk 11 MB, plasmoids 9 MB, desktop-widgets 6.9 MB, terminal 6.1 MB… |
| Tests / VM | `tests/` (3.7 MB) | Pruebas y validaciones; `tests/vm/` prepara VMs |
| Capturas | `src/screenshots/` (30 MB, `export-ignore`) | No se necesita para instalar |

### 1.2 Flujo de instalación (cli.py)
1. `parse_args` → `load_features()` lee `features.json` → `apply_overrides` (`--only`, `--no-X`, `--dark`, `--save`…).
2. `verify_plasma()` (≥6.6), preflight.
3. `_prepare_downloads` (features con fase download).
4. `_run_builds_or_abort`: compila C++ (plasmoids, kvantum engine + menu-style, acrylic_glass, rounded_corners, globalmenu…).
5. `_check_deps`: instala paquetes de sistema que falten según `deps()` de cada paso (pacman/AUR).
6. `_run_install_steps`: recorre `INSTALL_ORDER` y llama al `install` de cada feature.
7. `_finish_install`: `oled_care`, `apply.install` (look-and-feel, colores, fondo, reinicia plasmashell),
   `layout` (barra superior + dock), `theme_switch` (watcher/programación), verificaciones (`acrylic_glass.verify_active`…).
8. Desinstalación: `_run_uninstall_steps` + restauración de backups.

### 1.3 Features (features.json — todas true por defecto)
| Feature | Qué hace | Dónde | Coste / notas |
|---|---|---|---|
| wallpapers | Copia packs de fondos | `steps/wallpapers.py` | 77 MB offline |
| fonts | SF Pro / SF Mono + regla fontconfig | `steps/fonts.py` | 40 MB offline → ~115 MB instalado |
| cursors | Tema de cursores | `steps/cursors.py` | 0.9 MB |
| plasma_theme | Tema Plasma Light/Dark | `steps/plasma_theme.py` | 436 KB; llama a `glass_surfaces.apply_plasma_surface_defaults` que deja opacidades 0.55/0.12 |
| window_decorations | Aurorae (semáforo) | `steps/window_decorations.py` | 812 KB |
| kvantum | Estilo Qt + motor Kvantum + menu-style | `steps/kvantum.py` | compila 2 C++; aplica opacidades 0.60/0.01 |
| color_schemes | Paletas claro/oscuro | `steps/color_schemes.py` | pequeño |
| icons | Extrae ZIP prebuilt y instala TODOS los temas | `steps/icons.py`, `prebuilt_icons.py` | 273 MB zip → ~667 MB instalado (10+ variantes) |
| plasmoids | Compila/instala widgets C++/QML: taskmanager (dock), launcher (Spotlight/Launchpad), globalmenu, menú; opcional widgets de escritorio liquid-glass | `steps/plasmoids.py` | 9 MB offline + build; corre dentro de plasmashell |
| globalmenu | Applet menú global | `steps/globalmenu.py` | build C++ |
| acrylic_glass | **Liquid Glass**: efecto KWin compilado `liquidglass` + KCM; escribe kwinrc `[Effect-liquidglass]`; parchea SVG con transparencias; activa efecto | `steps/acrylic_glass.py`, `offline/kwin-effects` | compilación C++ + sudo install en /usr; CPU del compositor |
| rounded_corners | Efecto KWin de esquinas redondeadas (descarga/compila) | `steps/rounded_corners.py` | 781 LOC |
| global_theme | Paquetes look-and-feel | `steps/global_theme.py` | pequeño |
| layout | Crea barra superior + dock (paneles Plasma con los widgets propios) | `steps/layout.py` (1004 LOC) | fuerza dock `opacity=translucent`, `panelOpacity=2`, `patch_dock_transparency()` |
| sounds | Sonidos del sistema | `steps/sounds.py` | 0.5 MB |
| gtk | Tema GTK 2/3/4 | `steps/gtk.py` | 11 MB offline |
| terminal | Perfil de Kitty | `steps/terminal.py` | 6.1 MB offline |
| firefox | CSS de Firefox | `steps/firefox.py` | 1.2 MB |
| sddm | Tema pantalla de login | `steps/sddm.py` | toca SDDM |
| plymouth | Splash de arranque | `steps/plymouth.py` | toca initramfs |
| apps | Ajustes de apps | `steps/apps.py` | pequeño |
| nautilus / nautilus_bookmarks | Instala Nautilus y bookmarks | `steps/nautilus.py` | paquete extra |
| portals | Enruta portales a KDE | `steps/portals.py` | pequeño |
| oled_care | Timer/cron de pixel shift (opt-in) | `steps/oled_care.py` | desactivado por defecto |
| clipboard | Daemon C++ `mac-tahoe-clipd` + popup Meta+V | `steps/clipboard.py` | ~49 MB RAM en reposo |
| apply_theme, kconf_update | Internos | `steps/apply.py`, `steps/kconf_update.py` | |

Pasos fuera de `ALL_FEATURES`:
- **theme_switch** (siempre se ejecuta): copia `mac-tahoe-theme-switch`, instala watcher `watch-system` (0.6 % CPU, ~28 MB),
  servicio/timer systemd `mac-tahoe-liquid-kde-theme.service/.timer` (modo auto 06:00/18:00), autostart `…gtk-sync`.
  Con `theme_mode` fijo (`dark`/`light`) el timer no se programa.
- **spotlight.py**: presente pero **no está en ALL_FEATURES/INSTALL_ORDER** en esta versión (código no conectado).
  El "Spotlight" real del tema es el **widget launcher** que instala `plasmoids` (`mac-launchpad-floating-search` / `org.kde.mac.tahoe.launcher`).

### 1.4 Dónde está la transparencia / el blur (a tocar en el fork)
| Sitio | Qué hace |
|---|---|
| `steps/acrylic_glass.py` + `src/offline/kwin-effects` | Efecto KWin `liquidglass` + config kwinrc (`BlurStrength`, `RefractionWidth`, `Highlight*`, `ComponentMaterialProfiles` JSON) |
| `glass_surface_settings.py` / `glass_surfaces.py` | Parchea SVGs (plasma desktoptheme, Kvantum) cambiando `opacity` de las superficies |
| `glass_surfaces.apply_plasma_surface_defaults()` | Opacidad 0.55 (light) / 0.12 (dark) en `dialogs/background.svgz`, `widgets/background.svgz`, `tooltip`, etc. (llamado por `plasma_theme`) |
| `glass_surfaces.apply_kvantum_surface_defaults()` | Opacidad 0.60 / 0.01 en SVG de Kvantum |
| `steps/layout.py` (`verify_dock_glass`, `configure_dock`) | Fuerza dock `floating=true`, `opacity="translucent"`, `panelOpacity=2` |
| `theme_switch.patch_dock_transparency()` | Parchea `plasmashellrc` a translúcido |
| `steps/rounded_corners.py` | Efecto KWin adicional |
| Widgets `plasmoids` / `desktop-widgets` | Shaders liquid-glass en widgets (posibles blur propios) |

### 1.5 Huella medida de una instalación completa (prueba anterior)
- Instalado en `~/.local/share`: iconos ~667 MB, fuentes ~115 MB, wallpapers ~77 MB, plasma ~29 MB, aurorae ~0.6, sounds ~0.5 → **~890 MB**.
- Repo: 1.1 GB (de ellos .git 492 MB; src/offline 428 MB).
- Procesos permanentes: `mac-tahoe-clipd` ~49 MB, `watch-system` ~28 MB (0.6 % CPU), servicio `gtk-sync`;
  `plasmashell` ~500–750 MB y `kwin_wayland` ~300 MB con `liquidglass` activo (~31 % CPU medido).
- Estado: `~/.local/state/mac-tahoe-liquid-kde` 1.7 MB.

---

## 2. Plan del fork "Tahoe Lite" (opaco, sin blur, mínimo consumo)

### Objetivos
- Mantener: apariencia macOS (iconos, colores, decoración, tipografía), **dock**, **Spotlight/Launchpad**, barra superior/menú global.
- Quitar: blur/transparencias, efecto Liquid Glass, daemons innecesarios, variantes y assets de sobra.
- Resultado: 0 procesos nuevos en reposo; peso instalado objetivo ~150–250 MB; sin compilaciones de efectos KWin.

### No-objetivos
- No reescribir el tema desde cero; partir del código GPL existente conservando avisos de copyright y crédito.
- No mantener paridad con las opciones de cristal del original (se eliminan del wizard).

### Decisiones a confirmar antes de codificar
1. **Dock y Spotlight**: (A) mantener los widgets propios del tema (mejor aspecto macOS; `plasmoids` sigue compilando taskmanager/launcher; se les quita el glass) o
   (B) versión ultraligera: dock = panel flotante nativo de Plasma ("Solo iconos") y Spotlight = **KRunner** con Meta+Espacio (elimina la compilación de widgets y baja RAM de plasmashell).
   Recomendación: **B** para "mínimo consumo"; **A** si se quiere el dock/spotlight exactos del tema.
2. Nombre del fork y repo GitHub (el usuario debe pulsar Fork o crear repo; aquí preparamos rama `lite`).

### Fases

**Fase 0 — Base y licencia**
- Crear rama `lite` en `~/tahoe-lite`; mantener LICENSE/LICENSES/NOTICE/cabeceras.
- README propio del fork: "Fork of lestercorderomurillo/macos-tahoe-liquid-kde (GPL-3.0)", cambios y créditos.
- `VERSION` propia (p. ej. `0.1.0-lite`).

**Fase 1 — Perfil lite por defecto**
- `features.json` por defecto:
  - **true**: wallpapers(recortado), fonts(recortado), cursors, plasma_theme, window_decorations, kvantum, color_schemes, icons(solo 2), plasmoids (o false si opción B), globalmenu, global_theme, layout, apply_theme, kconf_update.
  - **false**: acrylic_glass, rounded_corners, sounds, gtk (o true estático sin watcher), terminal, firefox, sddm, plymouth, apps, nautilus, nautilus_bookmarks, portals, oled_care, clipboard.
  - `theme_mode`: `"dark"` (estático; evita timer/watcher de theme_switch).
- Ajustar defaults del wizard/CLI (`installer_choices.py`, `wizard_window.py`) y quitar elecciones de cristal.

**Fase 2 — Todo opaco**
- `glass_surfaces.apply_plasma_surface_defaults`: opacidad 1.0 (colores sólidos light/dark coherentes).
- `glass_surfaces.apply_kvantum_surface_defaults`: opacidad 1.0.
- `steps/layout.py`: quitar `opacity="translucent"` / `panelOpacity=2`; dejar panel opaco; quitar `patch_dock_transparency()`.
- Revisar SVG base de `src/offline/plasma-theme` y `kvantum`/aurorae con alpha < 1 (panel, dialogs, tooltips) y forzar opacos.
- Quitar `glass_surface_settings.py`, parcheo SVG de transparencias y `material_templates` del flujo de instalación.
- Revisar widgets (`plasmoids.py`, `desktop-widgets`) y desactivar shaders/blur.

**Fase 3 — Fuera efecto KWin Liquid Glass y builds pesados**
- Quitar `acrylic_glass` de `ALL_FEATURES`/`INSTALL_ORDER`/`FEATURE_DESC`, `steps/acrylic_glass.py`, `offline/kwin-effects`; limpiar llamadas en `apply.py`, `theme_switch.py`, wizard/KCM de materiales.
- Quitar `rounded_corners`.
- Revisar `deps()`: quitar paquetes de desarrollo que ya no hagan falta (si opción B, también los de plasmoids/globalmenu).

**Fase 4 — Fuera daemons y servicios**
- `clipboard`: false, borrar step/offline; devolver Meta+V a Klipper.
- `theme_switch`: modo fijo → sin `mac-tahoe-liquid-kde-theme.service/.timer`, sin `watch-system` ni cron; sin autostart `gtk-sync` (o gtk estático sin watcher).
- `oled_care`: fuera.
- `spotlight.py`: borrar (no está conectado); si opción B, configurar KRunner con Meta+Espacio y plugins de búsqueda.

**Fase 5 — Aligerar assets**
- Iconos: dejar solo `MacTahoeLiquidKde-Icons` y `-dark` (2 temas base). Rehacer/recortar el zip prebuilt (273 MB → ~50–80 MB) y adaptar `prebuilt_icons.THEMES/OVERLAYS` e `icon_selection.select`. Instalado: 667 MB → ~100–130 MB.
- Fuentes: solo pesos básicos (Regular/Medium/Semibold/Bold + SF Mono Regular/Bold) → 40 MB → ~15 MB.
- Wallpapers: 1–2 packs → 77 MB → ~10–20 MB.
- Borrar del fork lo no usado si sus features van off: `offline/{terminal,firefox,gtk,plymouth,nautilus,sounds,desktop-widgets,clipboard}`, `src/screenshots`, docs de glass, tests que referencien glass (o se dejan aparte).

**Fase 6 — Instalador**
- Simplificar wizard: quitar páginas/controles de glass (`material_controls`, `acrylic_glass_editor`, `glass_preview_renderer`).
- Adaptar `cli.py` para que no llame a `verify_active`/`refresh_acrylic_glass`/material presets.
- Mantener `install`, `installer`, `uninstall` y el backup/restore funcionando.

**Fase 7 — Validación y medición**
- Snapshot btrfs antes de instalar; probar en VM si se puede (`tests/vm`).
- Comprobar: sin procesos extra, sin servicios theme/clipboard/gtk-sync; `kwin` sin efectos del tema; todo opaco; dock/Spotlight funcionando; desinstalación limpia.
- Medir: tamaño instalado, RAM/CPU en reposo vs Breeze.

**Fase 8 — Publicar**
- El usuario crea el Fork en GitHub (o repo nuevo) y subimos rama `lite`; README con crédito y cambios.

### Notas de riesgo
- `cli.py` y el wizard están muy acoplados a glass/materiales; hay que tocar con cuidado y usar los tests como referencia.
- No instalar el fork en el sistema hasta validar; usar snapshot previo.
- Al desinstalar/actualizar, el `theme_switch`/apply original puede reactivar transparencias si queda código antiguo.

---

## 3. Decisiones actualizadas (17-dic-2026)

- **Blur**: se usa el **efecto Blur nativo de KWin** (plugin `blur`, ya disponible en Plasma 6.8.4) en lugar del efecto propio
  `liquidglass`. Se elimina todo el código/efecto liquidglass (refraction, highlights, lentes, KCM, builds) y se deja
  `[Plugins] blurEnabled=true` con fuerza moderada. Las superficies del tema conservan su translucidez suave para que el
  blur nativo se vea (no se fuerza opacidad 1.0 en plasma/Kvantum). Quitar `_disable_conflicting_blurs()` del tema
  (que apagaba blur/glass).
- **Widgets de escritorio**: fuera los widgets de escritorio liquid-glass (`offline/desktop-widgets`,
  `plasmoids.install_desktop_widgets`, opción `desktop_widgets=false`).
- **Se conservan** los widgets de la barra superior + dock + launcher/Spotlight del tema (`plasmoids` sigue activo, con
  taskmanager/launcher/globalmenu/menú). Queda descartada la opción ultraligera de panel nativo + KRunner: el foco es
  el tema propio, aligerado.
- **Resto del plan igual**: perfil lite en `features.json` (fuera acrylic_glass, rounded_corners, clipboard, oled_care,
  sddm, plymouth, firefox, terminal, nautilus, portals, sounds…), quitar daemons/timers (theme_switch estático,
  gtk-sync, clipd), recortar iconos a 2 variantes base, fuentes básicas, 1–2 wallpapers y borrar assets no usados.
