# Icono de bandeja de OpenCode para Tahoe Lite

`opencode-tray` vigila el servidor en segundo plano de OpenCode y muestra una
tarjeta glass —con el mismo acabado que los applets de Bluetooth y Centro de
Control— con el estado del servidor/watchdog y la cuota restante de las
suscripciones (`OpenCode Go`, `Claude Pro` y proveedores custom como OpenKodo).

## Requisitos

- PyQt6 y `~/.local/share/shelly-icons/src/48x48/opencode.png` o el icono del
  tema `opencode`.
- `@slkiser/opencode-quota` con `system.exportFile: true`, que escribe
  `~/.cache/opencode/quota-export.json`.

## Instalación en el escritorio

El archivo `~/.config/autostart/opencode-tray.desktop` ejecuta
`~/.local/bin/opencode-tray`. Para usar esta copia del repositorio:

```sh
ln -sfn "$PWD/src/tray/opencode-tray" ~/.local/bin/opencode-tray
systemctl --user restart app-opencode-tray@autostart.service 2>/dev/null || true
```

Si no hay unidad de usuario, basta con cerrar y relanzar `~/.local/bin/opencode-tray`.

## Comportamiento

- Clic o hover sobre el icono: abre la tarjeta centrada justo debajo del icono
  de la barra superior (posición aprendida del clic y guardada en
  `~/.local/state/opencode-tray-icon.json` para Wayland/SNI).
- Clic fuera de la tarjeta, Escape o salida del icono con gracia de 250 ms:
  cierra con animación de fundido y desplazamiento.
- Menú contextual: «Ver cuotas», «Actualizar cuotas», «Parar OpenCode por
  completo…», «Reanudar en segundo plano» y «Salir del icono».

## Tests

```sh
python3 -m pytest -q tests/test_opencode_tray.py
```
