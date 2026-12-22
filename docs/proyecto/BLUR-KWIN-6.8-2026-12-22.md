# Blur ausente en KWin 6.8 — diagnóstico y arreglo

Fecha: 2026-12-22. Reporte: el diálogo de autenticación de Polkit se ve
translúcido pero el texto de detrás queda nítido (sin blur).

## Causa

1. El perfil lite retiró el efecto KWin propio (`liquidglass`/acrylic-glass)
   y dejó el blur nativo (`kwinrc [Plugins] blurEnabled=true`, cargado y
   activo según `org.kde.KWin /Effects`).
2. KWin 6.7+ eliminó `org_kde_kwin_blur` y solo anuncia
   `ext_background_effect_manager_v1`. El blur solo se aplica a ventanas que
   registran una región de blur (KF6 `KWindowEffects::enableBlurBehind`, que
   usa el protocolo nuevo en KF6 6.33/KWin 6.8).
3. El diálogo de Polkit (`polkit-kde-agent`, QML `QuickAuthDialog.qml`) es un
   proceso híbrido: crea `QApplication` con el estilo `MacTahoe` (que envuelve
   Kvantum) y una ventana `Kirigami.AbstractApplicationWindow`. Kvantum fija
   `QPalette::Window` al color del tema con alfa 140/255:
   `#2a2a2a8C` en oscuro y `#f5f5f58C` en claro. Kirigami pinta el fondo con
   ese color.
4. Las ventanas QtWidgets piden blur mediante Kvantum (`BlurHelper`), pero la
   ventana QQuick de Kirigami no lo pide: no hay petición de región de blur, así
   que KWin la deja translúcida sin difuminar el fondo (texto visible y nítido).

## Evidencia

- Sonda `KWindowEffects::isEffectAvailable(BlurBehind)` en la sesión real:
  `0` inmediato (antes de que llegue `capabilities`) y `1` tras 500 ms de bucle
  de eventos. KWin sí ofrece blur.
- Sonda de paleta offscreen: estilo Fusion → `Window (239,239,239,255)`;
  estilo `MacTahoe`/`kvantum` → `Window (42,42,42,140)`;
  `Kirigami.Theme.backgroundColor` con `MacTahoe` → `(42,42,42,140)`.
- En un KWin 6.8.4 virtual anidado (`--virtual --socket wayland-nested`,
  sin tocar la sesión viva), una ventana QQuickView con estilo `MacTahoe`:
  - antes del arreglo: 0 llamadas `set_blur_region` en `WAYLAND_DEBUG=client`;
  - con el plugin modificado: 4 llamadas `set_blur_region`, más
    `get_background_effect` y `capabilities(1)`.

## Arreglo

`src/offline/menu-style/menu_style.cpp`:

- `MenuStyle::polish(QApplication *)` comprueba que el `QPalette::Window` de la
  app sea translúcido (`alpha < 255`).
- Si lo es, instala un filtro de eventos de aplicación (`QuickWindowBlur`).
  En `Show`/`PlatformSurface` de cada `QQuickWindow` de nivel superior pide
  `KWindowEffects::enableBlurBehind(window, true)` (región completa), siempre
  que la paleta siga siendo translúcida y la ventana visible.
- No añade librerías ni procesos: reutiliza `KWindowEffects` ya enlazado por el
  plugin y no cuesta nada en apps con paleta opaca (como Fusion/light opaco).

## Estado de aplicación

- Código y test de contrato: `tests/test_lite_stability_contracts.py::
  test_style_plugin_requests_native_blur_for_translucent_quick_windows`.
- Prueba aislada: el plugin compilado en `build/temporal/menu-style-build` se
  cargó con `QT_PLUGIN_PATH` en el KWin virtual y envió `set_blur_region`.
- **Aplicado en el host el 2026-12-22 23:52**: compilado en Release,
  sustituido atómicamente `/usr/lib/qt6/plugins/styles/libmactahoestyle.so`
  (SHA-256 `41d3ae91acf91d2662a009c65bd86013f9d952e28eb09b3460d7ed958f9b464c`)
  y reiniciado `plasma-polkit-agent.service` (PID 724247, active). El
  diálogo de la captura se había aceptado y cerrado a las 23:27, así que el
  reinicio no canceló ninguna autenticación.
- Las aplicaciones ya abiertas conservan el plugin antiguo; hay que
  reiniciarlas o cerrar sesión para que lo carguen. La próxima petición de
  autenticación de Polkit ya usa el agente nuevo.

## Auditoría de superficies (2026-12-23)

```bash
python3 tests/blur_audit.py
```

Arranca un `kwin_wayland --virtual` desechable (bajo `build/`, sin tocar la
sesión viva), compila el plugin de estilo desde el repo y ejecuta clientes con
`WAYLAND_DEBUG=client`. Resultado:

| Superficie | Resultado |
| --- | --- |
| QQuickWindow en app MacTahoe (paleta alfa 140) | 4 `set_blur_region` → PASS |
| QWidget normal (QMainWindow) | opaco (`alphaBuffer=0`), no necesita blur → PASS |
| QWidget translúcido explícito con Kvantum | 2 `set_blur_region` → PASS |
| QMenu de MacTahoe | 1 `set_blur_region` → PASS |
| QGuiApplication/Kirigami puro | fondo `(239,239,239,255)` opaco → PASS |

Notas:

- En un compositor sin entrada real, un `QMenu` se descarta en la primera
  trama (sin gesto de puntero), antes de que llegue `capabilities`; la sonda
  lo abre dos veces para que KWindowEffects ya esté inicializado en la segunda.
- El `QPalette::Window` translúcido de Kvantum solo afecta a ventanas QQuick
  que no piden blur (el caso de Polkit). Las ventanas QtWidgets normales de
  KWin 6.8 quedan con búfer opaco sino se marcan translúcidas a propósito.
- La auditoría cubre peticiones de protocolo, no píxeles; las esquinas
  redondeadas del blur se validan visualmente en el diálogo real.
