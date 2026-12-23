# Protección de OpenCode contra OOM (2026-12-23)

## Causa

`systemd-oomd` mató repetidamente la unidad transitoria
`app-ai.opencode.desktop@<hash>.service` (00:43, 00:44, 00:45, 00:46 y 00:48).
El generador de CachyOS (`/usr/lib/systemd/user-generators/cachyos-oomd-generator`)
marca todos los slices de usuario con `ManagedOOMSwap=kill`,
`ManagedOOMMemoryPressure=kill` y `ManagedOOMMemoryPressureLimit=80%`.
Cuando RAM y swap superaron el 90 %, oomd eligió como víctima el cgroup más
grande, que era OpenCode (allí corren también los comandos lanzados por la
sesión).

Agravantes temporales:

- Las pasadas de pytest dejaban ~1,6 GB por sesión en
  `/tmp/pytest-of-jp` (tmpfs, RAM); dos sesiones antiguas sumaban 3,6 GB.
- Los tests pesados se ejecutaban dentro del cgroup de OpenCode, no aislados.

## Configuración aplicada (usuario, sin tocar systemd del sistema)

1. `~/.config/systemd/user/slice.d/20-no-oomd-swap-kill.conf`

   ```ini
   [Slice]
   ManagedOOMSwap=auto
   ```

   Anula el kill por swap de los slices de usuario; el control por presión de
   memoria sigue activo (`ManagedOOMMemoryPressure=kill`, 80 %).

2. `~/.config/systemd/user/app-ai.opencode.desktop@.service.d/oom.conf`

   ```ini
   [Service]
   ManagedOOMPreference=omit
   OOMScoreAdjust=-500
   ```

   - `omit` escribe el xattr `user.oomd_omit=1` en el cgroup de OpenCode: la
     ruta de presión de memoria de oomd lo ignora (el ancestro monitorizado y
     el cgroup pertenecen al mismo UID 1000; comprobado en systemd 262).
   - `OOMScoreAdjust=-500` aplica al próximo arranque; como `systemd --user`
     no puede bajar de 0, el score efectivo pasa de 200 a 100.

3. `test-lite` y `test-lite-full` usan `build/t` como `TMPDIR` y
   `--basetemp` (disco, no tmpfs), matan al terminar cualquier proceso de
   prueba que conserve `HOME`/`XDG_*`/`cwd` dentro de `build/t`
   (`tests/cleanup_test_env.py`) y borran el directorio. Las pruebas
   pesadas manuales deben lanzarse así:

   ```bash
   systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=2G ./test-lite-full
   ```

   El scope es un cgroup separado del de OpenCode; si el test se pasa de
   memoria, no arrastra al servidor.

## Watchdog de OpenCode

`~/.local/bin/opencode-watchdog` corre como autostart de sesión
(`app-opencode\\x2dwatchdog@autostart.service`, ya activo). Vigila cada 30 s:

- Si la AppImage de OpenCode no está corriendo → relanza la app.
- Si la app está viva pero falta `opencode-cli serve --service` → reinicia la
  app (que vuelve a arrancar el servidor).

El relanzamiento usa `systemd-run --user --collect
--property=ManagedOOMPreference=omit --property=OOMPolicy=continue
--property=OOMScoreAdjust=-500`, así la app relanzada conserva las mismas
protecciones OOM que la unidad normal. El autostart arranca en el próximo
login (`xdg-desktop-autostart.target.wants`) y en esta sesión ya se ha
iniciado manualmente. El log queda en
`~/.local/state/opencode-watchdog.log`.

## Kernel OOM y `OOMPolicy=continue` (23 dic 2026, 07:19)

Con las protecciones de oomd activas volvió a cerrarse, pero esta vez por el
**OOM killer del kernel**: el log mostró `oom_kill_process ... task=cohort.bin,
total-vm:33.8G, anon-rss:11.7G, oom_score_adj:200` dentro del cgroup de
OpenCode, y systemd marcó la unidad como `oom-kill` y la detuvo porque el
valor por defecto es `OOMPolicy=stop`.

Añadido al drop-in de OpenCode:

```ini
OOMPolicy=continue
```

Así, si el kernel mata un hijo pesado (p. ej. un `cohort.bin` de un terminal de
OpenCode), la unidad de OpenCode sigue viva y solo muere el proceso que causó
la falta de memoria.

Nota: `OOMScoreAdjust=-500` sobre una unidad de usuario se clampa: el score
efectivo es 100 (frente a 200 por defecto); el gestor de usuario no puede
bajarlo a negativo.

## Verificación

- `systemctl --user show app.slice -p ManagedOOMSwap -p ManagedOOMMemoryPressure`:
  `swap=auto`, `pressure=kill`.
- `systemctl --user show <unidad-open-code> -p ManagedOOMPreference -p OOMScoreAdjust`:
  `omit`, `-500`; xattr `user.oomd_omit=1` presente en el cgroup actual.
- `/tmp/pytest-of-jp` eliminado; tras `./test-lite` no quedan restos y
  `build/t` se limpia solo.
- `/tmp/opencode` (~950 MB) contiene ficheros propios del usuario; no se tocó.

## Reversión

```bash
rm ~/.config/systemd/user/slice.d/20-no-oomd-swap-kill.conf
rm -rf ~/.config/systemd/user/app-ai.opencode.desktop@.service.d
systemctl --user daemon-reload
```
