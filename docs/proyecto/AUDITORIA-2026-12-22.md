# Auditoría y plan — Tahoe Lite

Fecha: 2026-12-22
Repositorio: `juanpimg/tahoe-lite` (fork de `lestercorderomurillo/macos-tahoe-liquid-kde`)
Rama: `main`
Último commit: `4536cdaa` — “Lanzador: abre solo Spotlight minimo y lo destruye al cerrar”

## 1. Resumen ejecutivo

El estado estable actual está en el commit `4536cdaa`, sin cambios locales. Las fases 1 y 3 funcionan: no se generan previews del escritorio (1 solo `kioworker` en lugar de 6) y el applet `panel.colorizer` ya no está en la configuración. La fase 2 (carga perezosa de popups) se revirtió porque provocaba un fallo grave del Centro de Control y podía tumbar `plasmashell`.

La causa del fallo fue concreta y reproducible: usar un `Loader` como `mainItem` del `PlasmaCore.Dialog`. En el momento de mostrar la ventana, el `Loader` todavía tenía ancho 0; Plasma mostraba “trying to show an empty dialog”, Wayland rechazaba la geometría (`invalid window geometry size`) y la conexión terminaba en error fatal. Se restauró el `ControlView` directo y se verificó que el Centro de Control abre correctamente (486,4 × 755,2 px) y se cierra con Escape.

El rendimiento actual es razonable para Plasma: `plasmashell` arranca y se mantiene alrededor de 247 MB en reposo; tras abrir y cerrar todos los popups subió a unos 317 MB en la medición actual. En sesiones anteriores llegó a 470–622 MB tras uso intensivo, por lo que conviene medir siempre con el mismo protocolo. `kioworker` queda en 1 proceso (~19 MB) y `kwin_wayland` varía entre 348 y 508 MB según el navegador y el vídeo, no solo por el tema.

Quedan mejoras claras de estabilidad, limpieza y peso: avisos de `Binding loop` al abrir el Centro de Control (~436 líneas por apertura), un SVG que falta en los recursos del taskmanager (`speaker.svg`), advertencias de metadatos (`Id` en `metadata.json`), restos del `panel.colorizer` en el instalador y el layout, un `.git` de 915 MB con 394 MB de basura recuperable, y ausencia de una prueba de regresión para el tamaño de los popups.

## 2. Alcance y método

Se revisaron:

- Estado de Git, historial, tamaño del repositorio y del árbol de trabajo.
- Configuración de Plasma (`plasma-org.kde.plasma.desktop-appletsrc`), applets del panel y del dock.
- Journal de `plasma-plasmashell.service` y errores QML/Wayland.
- Procesos, memoria RSS y número de trabajadores KIO.
- Código QML/C++ de los popups, del taskmanager y del menú global.
- Flujo de instalación (`src/scripts/cli.py`, `steps/layout.py`, `steps/plasmoids.py`, `steps/theme_switch.py`).
- Estado de pruebas y documentación.

No se han tomado capturas nuevas. La verificación visual se sustituyó por la lista de ventanas de KWin vía D-Bus y por el journal, a petición tuya.

## 3. Línea base actual

| Métrica | Valor actual |
|---|---|
| `plasmashell` en reposo | ~247 MB RSS (medición tras reinicio y 20 min) |
| `plasmashell` tras abrir/cerrar popups | ~317 MB RSS |
| `kioworker` | 1 proceso, ~19 MB |
| `kwin_wayland` | 348–508 MB (depende del uso del navegador/vídeo) |
| Previews del escritorio | Desactivadas; 1 `kioworker` |
| `panel.colorizer` en config | Eliminado; 0 procesos |
| Peso instalado del tema | ~222 MB (iconos 189 MB, fuentes 18 MB, wallpapers 7,1 MB, plasma 8 MB) |
| Repositorio | 1,1 GB; `.git` 915 MB; basura de Git 394 MB; `build/` 28 MB |
| Pruebas | `pytest` no instalado; suite estática grande; sin prueba de popups reales |

## 4. Hallazgos

### 4.1 Estabilidad y crash del Centro de Control — P0

**Qué pasó.** La fase 2 sustituyó `mainItem: ControlView { ... }` por `mainItem: Loader { ... }`. El `Loader` tenía:

```qml
width: item ? item.width : 0
height: item ? item.height : 0
```

Al abrir, `prepareContent()` activaba el `Loader` y `glass.prepareOpening()` leía el tamaño del `mainItem` antes de que el binding de ancho se hubiera actualizado. El diálogo se mostraba con ancho 0. El journal lo confirma:

- `QML ControlDialog: trying to show an empty dialog`
- `xdg_surface#…: error 5: invalid window geometry size (0x755)`
- `The Wayland connection experienced a fatal error: Error de protocolo`
- `plasma-plasmashell.service: Failed with result 'exit-code'` y `start-limit-hit`

Además, una versión intermedia asignaba a mano `item.width = item.implicitWidth`, `item.height = ...`, `controlsLoader.width = ...` y `controlsLoader.height = ...`. Eso rompía los bindings de tamaño y generaba miles de `Binding loop detected for property "ink"` mientras el popup estaba abierto.

**Estado.** Se revirtieron los 7 archivos de la fase 2 y se instaló la versión previa. Verificado:

- El Centro de Control abre en `mttkde-control-center@1050,30 486,4×755,2`.
- Wi-Fi, batería, Bluetooth, notificaciones y Spotlight abren y se cierran.
- `plasmashell` sigue vivo; no hay `empty dialog` ni error fatal.

**Decisión recomendada.** No reintroducir la fase 2 tal como estaba. Si se quiere lazy loading, debe hacerse con un `mainItem` siempre dimensionado (por ejemplo, un `Item` contenedor de tamaño válido con el `Loader` dentro) o cargando solo las vistas de detalle, nunca el `mainItem` completo. La estabilidad manda.

### 4.2 Binding loop de `GlassSlider.ink` — P1

Cada apertura del Centro de Control genera cientos de avisos:

- `AudioView.qml:34:9: QML GlassSlider: Binding loop detected for property "ink"`
- `DisplayView.qml:57:25: …`

Medido: ~436 líneas por apertura; 1.776 líneas en 10 minutos con varias aperturas. No es un crash, pero ensucia el journal, fuerza reevaluaciones y puede contribuir al consumo. La causa está en la cadena:

`ink: Style.foreground(this, Window.window, Kirigami.Theme.textColor)`
→ `AdaptiveContrast.resolve()`
→ `ControlGlass.surfaceForeground()`
→ `GlassInk::Transition` / `backdropChanged`.

Plan: separar el cálculo de tinta del binding animado, usar una propiedad intermedia actualizada por señal, o evitar que `ink` dependa de `backdropRevision` durante la animación. Debe verificarse con el journal limpio y abriendo/cerrando el popup varias veces.

### 4.3 Recursos QML que faltan — P1

`AudioStream.qml:126` referencia `symbols/speaker.svg` y `symbols/speaker-off.svg`, pero el `CMakeLists.txt` del taskmanager solo incluye `contents/ui/*.qml` y `contents/ui/*.js` en `QML_SOURCES`, y el glob de artwork solo cubre `contents/icons`. Resultado en cada arranque:

```
qrc:/qt/qml/plasma/applet/org/kde/mac/tahoe/liquid/taskmanager/AudioStream.qml:119:5:
QML QQuickImage*: Cannot open: .../symbols/speaker.svg
```

Plan: añadir `contents/ui/symbols/*.svg` a los recursos del applet, reconstruir e instalar; comprobar que desaparece el aviso y que el icono de audio se ve.

### 4.4 Advertencias de metadatos — P1

`metadata.json` de taskmanager y globalmenu incluyen `KPlugin.Id`. Plasma avisa:

```
The plugin "...taskmanager.so" explicitly states an 'Id' in the embedded metadata.
This value should be removed, the resulting pluginId will not be affected by it
```

**Conclusión:** no se elimina `KPlugin.Id`. El preflight del proyecto y varios tests lo usan para validar que el id coincide con la carpeta; quitarlo obliga a un refactor más amplio del instalador. El aviso de Plasma es benigno y se acepta como limitación conocida. Se añade una prueba de que el `Id` coincide con el directorio para evitar divergencias.

### 4.5 Restos de `panel.colorizer` — P1

La configuración ya no tiene el applet 27, pero el código del instalador y el layout todavía lo añaden:

- `src/scripts/steps/layout.py`: `COLORIZER_ID`, `_ensure_panel_colorizer()`, llamadas en `refresh_installed_packages()`, `set_top_bar()` e `install()`.
- `src/offline/layouts/mac-tahoe.js` líneas 105–122: `bar.addWidget("luisbocanegra.panel.colorizer")` y configuración `nativePanel.background.enabled = false`.
- El paquete instalado `~/.local/share/plasma/plasmoids/luisbocanegra.panel.colorizer` sigue ocupando 3,5 MB.

Consecuencia: una reinstalación o un reset de layout puede volver a añadir el colorizer y sus procesos. Plan: quitar el bloque de `mac-tahoe.js`, quitar las llamadas y constantes de `layout.py` para la edición lite, y eliminar el paquete instalado en la instalación/desinstalación. Verificar que la barra superior sigue viéndose igual.

### 4.6 `theme_switch` y servicios — P2

Con `theme_mode: dark` el timer no se programa, pero `theme_switch` sigue ejecutándose en la instalación:

- `~/.local/bin/mac-tahoe-theme-switch` (2,9 MB) está instalado.
- Ahora mismo no hay unidades systemd ni autostart activos, lo cual es correcto.
- El código de `steps/theme_switch.py` sigue instalando el binario y tiene lógica de watcher/servicio.

**Corregido tras la VM:** `apply` necesita `mac-tahoe-theme-switch` para aplicar iconos/colores/cursor/tema; sin binario, la verificación se queda en Breeze. Por eso se reinstala el binario y el lanzador de Ajustes también en modo fijo. Lo que se elimina es la programación: sin unidades/timer ni autostart. En la VM la fase de aplicación falló con `Theme switcher missing or not executable` y se corrigió restaurando el binario.

### 4.7 Instalador y atomicidad — P2

Lo bueno:

- `safe_copy()` copia a un staging fuera del árbol vigilado por plasmashell y hace rename con rollback.
- `sudo_install_file()` usa archivo temporal + verificación + `os.replace`.
- `install_tree()` reutiliza `safe_copy()`.
- Hay backups de configuración y receipts de componentes.

Riesgos a revisar:

- El instalador gráfico `./install` / `./installer` sigue sin adaptarse al fork; el README ya recomienda el backend CLI.
- Hay que garantizar que ningún `.so` mapeado se sobrescriba en caliente; la instalación atómica ayuda, pero conviene documentar el reinicio de plasmashell.
- `theme_switch` y `layout` todavía tienen rutas heredadas de la edición completa.
- Revisar que `component-hashes.json` se regenere tras cambiar recursos.

### 4.8 Repositorio, assets y documentación — P3

- `.git` ocupa 915 MB; `git count-objects -vH` muestra 491,97 MiB en packs y **394,20 MiB de basura** (`tmp_pack_7OeqhE`). Un `git gc --prune=now` recuperaría gran parte.
- `build/` ocupa 28 MB y está ignorado; se puede limpiar.
- `src/offline` contiene assets muy grandes: ZIP de iconos de 26,8 MB, PNGs de presets de cristal de 7–8 MB, wallpapers de 3,8 MB, fuentes de 2,2 MB, etc. Para lite se pueden excluir del repo o de la instalación los que no se usan.
- Instalado: 189 MB de iconos, 18 MB de fuentes, 7,1 MB de wallpapers, 8 MB de plasmoids y 3,5 MB del colorizer residual.
- Documentación desactualizada: `docs/FORK_LITE_AUDIT_PLAN.md` habla de cifras antiguas (por ejemplo, iconos de ~667 MB); el README debe reflejar el estado actual y la fase 2 aparcada.
- El README dice que el wizard no está adaptado; hay que decidir si se adapta o se oculta/deshabilita en lite.

### 4.9 Pruebas — P3

- `pytest` no está instalado; `./test` intenta instalarlo con el gestor de paquetes (requiere sudo).
- La suite es grande y mayoritariamente estática; no cubre el fallo real que hemos tenido: un popup con `mainItem` de tamaño 0.
- Faltan pruebas de:
  - tamaño válido del `mainItem` antes de `visible = true`;
  - existencia de todos los SVG referenciados por QML;
  - ausencia de `Id` en metadatos;
  - arranque/cierre de los popups y ausencia de firmas de crash en el journal.

## 5. Plan propuesto

### Fase 0 — Asegurar la estabilidad (P0)

1. Mantener revertida la fase 2; confirmar repo e instalado en `4536cdaa`.
2. Añadir una prueba de humo manual/automática: abrir y cerrar el Centro de Control 10 veces y comprobar:
   - ventana con tamaño > 0;
   - sin `empty dialog`;
   - sin `invalid window geometry`;
   - sin `fatal error`;
   - `plasmashell` vivo.
3. Medir RSS antes/después con un protocolo fijo (reinicio, 30 s, 1 apertura, 5 aperturas).
4. Documentar la fase 2 como “no apta” hasta rediseño.

**Criterio de aceptación:** 0 crashes, 0 errores de geometría, popup abre en ~486×755 y se cierra con Escape.

### Fase 1 — Correcciones de bajo riesgo (P1)

1. Añadir `contents/ui/symbols/*.svg` a los recursos del taskmanager y reconstruir.
2. Mantener `KPlugin.Id` (lo exige el preflight) y comprobar que coincide con el directorio; documentar el aviso como aceptado.
3. Corregir el binding loop de `GlassSlider.ink` (ver 4.2) y verificar journal limpio.
4. Quitar el colorizer del lite:
   - eliminar el bloque de `mac-tahoe.js`;
   - eliminar `_ensure_panel_colorizer()` y constantes de `layout.py` para lite;
   - retirar el paquete instalado y las referencias de instalación/desinstalación;
   - comprobar barra superior y ausencia de procesos.
5. Revisar y, si procede, eliminar la instalación de `theme_switch` para lite.
6. Investigar y corregir si son nuestros: `onPressed` invocado como señal, `QQmlContext invalid`, `QSvgHandler: Image filename is empty`.

**Criterio de aceptación:** journal sin esos errores; 0 `Binding loop`; layout y barra sin cambios visibles; 0 procesos colorizer.

### Fase 2 — Peso y memoria (P2)

1. Medir memoria por componente antes de tocar: `plasmashell` en reposo, tras popups, tras varias horas.
2. Evaluar reducción de iconos (189 MB) manteniendo las dos variantes base y los tamaños necesarios.
3. Revisar fuentes (18 MB) y wallpapers (7,1 MB); conservar solo lo que usa el tema.
4. Evaluar lazy loading seguro **solo de vistas de detalle**, nunca del `mainItem`:
   - `ControlView` sigue siendo el `mainItem`;
   - las vistas Wi-Fi/Batería/Bluetooth/Focus se cargan con `Loader` interno al entrar en la sección;
   - se conserva el tamaño del diálogo y se prueba el ciclo completo.
5. Medir y decidir si merece la pena; si no hay ahorro claro, no hacerlo.

**Criterio de aceptación:** reducción medible de peso/RAM sin cambios de comportamiento ni crashes; si no se puede demostrar, se descarta.

### Fase 3 — Repositorio, instalador y documentación (P3)

1. `git gc --prune=now` y limpiar `build/`/pycache; medir `.git`.
2. Revisar `src/installer/assets` y excluir del lite los assets de cristal que no se usan.
3. Actualizar README, `FORK_LITE_AUDIT_PLAN.md` y este documento con el estado real.
4. Revisar el flujo de instalación/desinstalación tras quitar colorizer/theme_switch.
5. Decidir qué hacer con el wizard gráfico (adaptar o dejar claro que no se usa).

**Criterio de aceptación:** repo más pequeño, documentación coherente, instalación/desinstalación sin restos.

### Fase 4 — Pruebas y verificación continua (P3/P4)

1. Añadir pruebas de recursos QML, metadatos y tamaño de popups.
2. Añadir un smoke test que abra cada popup y revise el journal.
3. Ejecutar pruebas focalizadas y registrar resultados.
4. Opcional: script de comprobación posterior a la instalación.

## 6. Prioridad recomendada

1. **Ahora:** fase 0 (ya revertido) + fase 1 (bajo riesgo, mucho valor).
2. **Después:** medir y decidir fase 2 con datos.
3. **Al final:** limpieza de repo/docs y pruebas.

## 7. Decisiones pendientes

- Resuelto: colorizer fuera del instalador/layout y del paquete instalado; `theme_switch` se instala en fijo solo como binario para `apply`, sin programación.
- ¿Se acepta una única captura final para validar visualmente la barra/dock después de tocar el layout, o se valida solo por logs?
- ¿Se reescribe el historial de Git para reducir los 915 MB, o solo se limpia la basura con `git gc`?

## 8. Anexo: comandos de verificación

```bash
# Estado y crash
journalctl --user -u plasma-plasmashell.service --since "10 minutes ago" --no-pager | \
  grep -iE 'empty dialog|invalid window|fatal|Binding loop|speaker.svg|Id.*metadata'

# Memoria
pid=$(pgrep -x plasmashell | head -1)
awk '/VmRSS/{print int($2/1024)" MB"}' /proc/$pid/status

# Kioworkers
ps -eo rss,args | grep '/usr/lib/kf6/kioworker' | grep -v grep

# Colorizer
grep -R "panel.colorizer" ~/.config/plasma-org.kde.plasma.desktop-appletsrc || echo "sin colorizer"
pgrep -af colorizer || echo "sin procesos colorizer"

# Repo
git count-objects -vH
```

## 9. Estado de ejecución del lote A (2026-12-22)

Implementado y verificado en local:

- `contents/ui/symbols/*.svg` añadido a los recursos del taskmanager; `speaker.svg` y `speaker-off.svg` ya están instalados y el error de audio desapareció del journal.
- `mac-tahoe.js` ya no añade `luisbocanegra.panel.colorizer`; `layout.py` ya no contiene la lógica de instalación del colorizer. El paquete instalado se movió a `/tmp/opencode/removed-colorizer` y no quedan procesos ni referencias en la configuración.
- `apply_launcher_default()` acepta el paquete lite sin `MainView.qml` (usa `main.qml` y escribe el marcador de edición). Esto desbloquea la instalación limpia del launcher.
- Añadidas pruebas de contrato en `tests/test_lite_stability_contracts.py`: el `mainItem` del Centro de Control no puede volver a ser un `Loader`, el `Id` debe coincidir con la carpeta, los símbolos deben existir, el layout no puede añadir el colorizer y el launcher lite debe instalar sin `MainView.qml`.
- El backend compiló e instaló taskmanager/globalmenu; el Centro de Control abre en 486,4×755,2 y no aparecen `empty dialog`, `invalid window` ni errores fatales.
- Los sliders de AudioView/DisplayView ya no muestrean el fondo dentro de su binding: usan `palette.windowText` (blanco en oscuro, negro en claro). Medición: **0 `Binding loop` al abrir y 0 durante los 4 s siguientes**, frente a ~426 antes.
- `layout.py` conserva su `deps()` con `qdbus6:qt6-tools`; se restauró tras detectar que el borrado del bloque colorizer se lo había llevado por delante.
- `theme_switch` en modo fijo: el binario se reinstala (necesario para `apply`), pero no se programan unidades/timer ni autostart.
- `git gc --prune=now` recuperó la basura de Git: `.git` bajó de 915 MB a ~517 MB y `size-garbage` quedó en 0. También se limpiaron los `__pycache__` de `src/` y `tests/`.
- El aviso de `KPlugin.Id` en el `.so` sigue ahí; se acepta porque el preflight y los tests del proyecto lo necesitan. La alternativa sería un refactor del instalador, no un cambio de una línea.
- Gate lite: **224 pasan, 38 omiten** (`./test-lite`, ~67 s). `test_theme_switch`: **119 pasan, 4 omiten**.
- La suite completa se usa como foto histórica: **3001 pasan, 270 fallan, 72 omiten**; los fallos son de features/assets retirados del lite, no del gate rápido. El perfil `./test-lite-full` omite esas suites y deja a la vista solo las divergencias reales.

Pendiente de este lote:

- No se han tocado iconos, fuentes ni wallpapers: cualquier reducción de assets necesita una decisión visual aparte.
- Los cambios están en `origin/main` (últimos commits: `7dc46f59`, `ad2da32f`, `8a6d99a5`).

## 10. Auditoría de código y limpieza (2026-12-22)

Aplicado:

- Eliminado el Spotlight Python antiguo (`src/scripts/steps/spotlight.py`) y su test. El Spotlight nativo del launcher sigue siendo el único.
- Eliminado `panel.colorizer` también de los layouts de `look-and-feel` Light/Dark y de las copias instaladas. Ya no puede volver al aplicar el tema global.
- `features.json` sin las claves retiradas `acrylic_glass` y `rounded_corners`.
- `theme_switch` en modo fijo instala el binario y `mac-tahoe-settings`, pero no programa unidades/timer ni autostart.
- Regenerado `component-hashes.json`; eliminados `__pycache__` y basura de Git.
- Añadido `test-lite` como gate rápido; `docs/proyecto/` es la documentación de trabajo.

Pruebas:

- `./test-lite`: **224 pasan, 38 omiten** (~67 s).
- `tests/test_theme_switch.py`: **119 pasan, 4 omiten**.
- Suite completa sin perfil: **3001 pasan, 270 fallan, 72 omiten**; los fallos son de features/assets retirados del lite (GTK, Plymouth, terminal, Firefox, wallpapers Golden Gate, etc.), no del runtime conservado. Con `./test-lite-full` se ejecuta el perfil lite.

Se conserva a propósito:

- Los pasos y tests de features opcionales del proyecto original, para no romper la compatibilidad con upstream; están desactivados por `features.json`.
- La fuente de `luisbocanegra.panel.colorizer`, aunque no se instala ni se añade a ningún layout lite.
- El aviso de `KPlugin.Id` en los `.so`: el preflight y los tests del proyecto lo necesitan.

## 11. Validación en VM KDE neon (2026-12-22)

- Base preparada y sellada en `build/vm-cache/prepared/neon` (~13 GB).
- `tests/vm/qualify.py neon` completó las fases `mount-source`, `prepare`,
  `baseline`, `screen-unlocked`, `apps-profile`, `resolution` e **`install`**
  (204,5 s, exit 0). Todos los cambios de lite se instalaron y la verificación
  del instalador dio OK: iconos, color, cursor, tema Plasma y decoración.
- La fase `dark` falló porque el probe completo exige GTK
  `MacTahoeLiquidKde-Dark`; lite desactiva GTK (`features.json: gtk=false`).
  El probe también exige `liquidglass`, desactivado en lite. Es una
  incompatibilidad del harness full-edition, no un fallo del runtime lite.
- Se corrigió el harness `./vm`: `--prepared` ya permite `VM_NET_RESTRICT=off`
  explícito para cualificación (por defecto sigue restringido).
- La red del invitado necesita ruta `default via 10.0.2.2 dev ens3`, DNS
  `10.0.2.3` y `nsswitch.conf` con `hosts: files dns`; documentado en
  `PRUEBAS.md`.
- Se añadió al layout lite la escritura de `previews=false` y `popups=false`
  en los containments Folder View, con prueba de regresión, para que una
  instalación limpia también use un solo `kioworker`.

### Cualificación lite final (misma fecha)

- Se adaptaron los probes: `--lite` en `qualify.py`, `check_session(include_gtk=...)`
  y `desktop_probe` sin GTK ni `liquidglass` cuando `features.json` los desactiva.
- `python3 tests/vm/qualify.py neon --output ... --poweroff --lite` terminó en
  **PASS** sobre la base neon:
  - `install` 174,31 s
  - `dark` OK
  - `reboot` OK
  - `uninstall` 6,58 s
  - `uninstalled` OK
- Invitado verificado: KDE neon User Edition, Plasma 6.8.4, Qt 6.12.0, systemd;
  paneles lite instalados tras instalar y ausentes tras desinstalar.
- Overlay desechable eliminada; base preparada (~14 GB) y logs de evidencia
  conservados en `build/vm-cache` / `build/vm-qualification`.

### Cierre del aviso de `theme_switch`

- Causa: `_synchronize_appearance` comparaba las claves GTK del snapshot
  (`gtk`, `gnome-gtk-theme`, `gnome-color-scheme`) aunque lite no instala
  tema GTK; el snapshot quedaba en `light` y el retorno era 1.
- Corrección: cuando no existe `~/.themes/MacTahoeLiquidKde-{Dark,Light}`, esas
  claves se ignoran; en la edición completa siguen validándose. Prueba nueva:
  `test_lite_fixed_mode_accepts_absent_gtk_theme`.
- Script versionado `tests/vm/qualify_lite.sh`: arranca la overlay, configura
  red/DNS y ejecuta `qualify.py --lite`. Última pasada: **PASS** (267,6 s
  totales; install 204,67 s; sin `Theme switch failed` en `install.log`).
