# Spotlight mínimo (solo aplicaciones)

## Intención
Conservar el Spotlight de Tahoe Lite (píldora centrada arriba, cristal translúcido con blur
nativo, tinta adaptativa negro/blanco y tipografía SF Pro) reduciendo al mínimo su consumo de
RAM/CPU. Medición actual: plasmashell pasa de 341 MB en reposo a 605 MB al abrir Spotlight
(+264 MB) y retiene 560 MB tras cerrarlo (+219 MB).

## Objetivos
- Mantener exactamente el aspecto y la sensación del Spotlight: píldora + lista de resultados
  desplegable, tinta adaptativa al fondo, blur nativo de KWin, atajo Alt+Espacio y clic en el
  icono del dock.
- Buscar y lanzar aplicaciones usando el catálogo de KDE (`KService`/KSycoca).
- Destruir la ventana y los modelos al cerrarse para no retener memoria.
- Reducir el pico al abrir a ~20–40 MB y dejar plasmashell en reposo cerca de Breeze.

## No-objetivos
- Búsqueda de archivos, acciones del sistema, portapapeles, calculadora, comandos, web/IA/chat.
- Vista previa de archivos y miniaturas KIO.
- Navegador de apps a pantalla completa (`MainView`/`MenuRepresentation`). El icono del dock
  abre/cierra el Spotlight.
- Cambiar el resto del tema (dock, centro de control, avisos) o quitar el muestreo adaptativo.

## Enfoques considerados
1. **Solo aplicaciones (elegido)**: reescribir SpotlightWindow.qml a ~150–250 líneas y
   SpotlightModel a apps-only; eliminar los modos y el grid; destruir al cerrar. Máximo ahorro.
2. Apps + archivos recientes + acciones: mantiene 3 modos; más código y modelos, ahorro menor.
3. Conservar todo con carga diferida: mantener 4 modos, IA, previews y grid en Loaders; ahorra
   menos y conserva dependencias pesadas (KIO thumbnails, red, etc.).

## Diseño
- **UI (`SpotlightWindow.qml`)**: `PlasmaCore.Dialog` sin fondo propio; una `ControlGlass` para
  blur y muestreo; píldora redondeada con `TextField`, icono de lupa, lista de apps con icono,
  nombre y comentario; navegación con flechas/Enter/Esc y clic; sin modos, sin preview, sin chat.
  Colores derivados de `popup.ink` (tinta adaptativa existente) para texto, iconos, rim y hover.
- **Modelo (`SpotlightModel` apps-only)**: lista de servicios `KService` visible (una vez),
  filtro por prefijo/contiene con orden estable, máximo ~60 resultados; roles mínimos
  (nombre, comentario, icono, id de escritorio); `launch(index)` con `KIO::ApplicationLauncherJob`.
  Sin red, sin QProcess, sin búsqueda de archivos, sin calculadora, sin portapapeles.
- **Ciclo de vida**: el applet lanzador crea `SpotlightWindow` al abrir el atajo/icono y lo
  destruye en `visibleChanged(false)`; no se instancia `MenuRepresentation`/`MainView` ni
  `ClipboardModel`/`FilePreview`. Se retiran del paquete instalado los QML/JS que dejan de usarse.
- **Cristal/tinta**: se reutilizan `ControlGlass`/`GlassSettings` y el perfil `launcher.label`
  (flip) ya existentes; el muestreo `ScreenShot2` es temporal y se libera al cerrar.

## Verificación
- Medir RSS de plasmashell recién reiniciado, con Spotlight abierto y tras cerrarlo
  (objetivo: pico pequeño y retenido ~0 respecto al reposo).
- Probar búsqueda/lanzamiento de apps, teclado y ratón, Alt+Espacio y clic en dock.
- Captura sobre fondo blanco y oscuro: tinta negra/blanca correcta y mismo aspecto.
- Sin errores QML nuevos en journal; commit y push a `main`.
