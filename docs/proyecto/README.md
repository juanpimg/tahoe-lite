# Tahoe Lite — documentación del proyecto

Carpeta de trabajo: `/home/jp/Escritorio/Proyectos/tahoe-lite`

Documentos principales:

- **[PROYECTO.md](PROYECTO.md)** — guía única: qué es, estado actual, arquitectura, instalación, decisiones y plan.
- **[PRUEBAS.md](PRUEBAS.md)** — entorno aislado, comandos rápidos y validación en VM.
- **[AUDITORIA-2026-12-22.md](AUDITORIA-2026-12-22.md)** — auditoría detallada de estabilidad, rendimiento y limpieza.
- **[AUDITORIA-OPTIMIZACION-2026-12-22.md](AUDITORIA-OPTIMIZACION-2026-12-22.md)** — auditoría de optimización y plan de mejoras.
- **[FASE-2-Y-4-2026-12-22.md](FASE-2-Y-4-2026-12-22.md)** — perfil de pruebas lite, medición de cachegen y activos pendientes de revisión visual.
- **[FASE-3-ACTIVOS-2026-12-26.md](FASE-3-ACTIVOS-2026-12-26.md)** — auditoría de la Fase 3: pesos de fuente, iconos, wallpapers y cursores (decisión: mantenerlos).
- **[BLUR-KWIN-6.8-2026-12-22.md](BLUR-KWIN-6.8-2026-12-22.md)** — diagnóstico del blur ausente en KWin 6.8 y arreglo del plugin de estilo.
- **[PORT-UPSTREAM-2026-12-23.md](PORT-UPSTREAM-2026-12-23.md)** — port selectivo de upstream v0.113.3–v0.116.2 a lite.
- **[OOM-OPENCODE-2026-12-23.md](OOM-OPENCODE-2026-12-23.md)** — causa de los cierres de OpenCode por RAM y protección OOM aplicada.
- **[src/tray/README.md](../../src/tray/README.md)** — icono de bandeja de OpenCode y tarjeta glass de cuotas de suscripciones.

Regla de trabajo: las pruebas de iteración se hacen en Xvfb o en una VM desechable; el escritorio real solo se toca para una comprobación final.
