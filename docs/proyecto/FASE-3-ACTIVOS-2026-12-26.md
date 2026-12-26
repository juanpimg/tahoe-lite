# Fase 3 — auditoría de activos (2026-12-26)

Decisión: **no recortar activos**. La revisión de uso y tamaños no encuentra
un peso de fuente sin usar de forma demostrable ni un recorte de iconos con
ahorro y riesgo aceptables. Se mantiene el empaquetado actual.

## Fuentes (`src/offline/fonts`, 7,6 MB en repo)

`SF-Pro-Display-Regular.otf` (2,2 MB) está suelto en el repositorio y lo usa
`build_control_symbols.py` para generar los símbolos del Centro de Control; no
se puede retirar. El archivo `fonts.tar.xz` (5,4 MB) contiene siete pesos:

| Archivo | Tamaño |
| --- | ---: |
| `SF-Pro-Display-Bold.otf` | 2 298 456 B |
| `SF-Pro-Display-Medium.otf` | 2 320 104 B |
| `SF-Pro-Display-Semibold.otf` | 2 325 324 B |
| `SF-Pro-Text-Bold.otf` | 2 275 752 B |
| `SF-Pro-Text-Medium.otf` | 2 300 344 B |
| `SF-Pro-Text-Regular.otf` | 2 230 172 B |
| `SF-Pro-Text-Semibold.otf` | 2 300 840 B |

Uso en QML/plasmoides: `SF Pro Text` (21 referencias), `SF Pro Display`
(18) y `SF Pro` (34). Pesos solicitados: `Font.DemiBold` (27), `Font.Normal`
(4), `Font.Medium` (2) y `Font.Bold` (2). Qt resuelve pesos concretos
(Regular/Medium/Semibold/Bold) tanto en Text como en Display; no hay una
combinación claramente huérfana y quitar un peso cambiaría el aspecto de
etiquetas, títulos o notificaciones. Ahorro potencial pequeño frente al
riesgo visual; se mantienen los siete.

## Iconos (`src/offline/icons`, 33 MB en repo; archivo prebuilt de 6,5 MB)

El tema instalado ocupa ~35 MB aparentes; los tamaños pequeños duplicados
(16/22/24 px) medidos en la auditoría anterior suman unos pocos MB y están
compartidos entre claro y oscuro. Regenerar el ZIP prebuilt troceado y su
SHA-256 para un ahorro marginal introduce riesgo de iconos sin resolver en
bandeja/aplicaciones. Se mantienen.

## Wallpapers y cursores

Wallpaper claro (`7,1 MB` con claro+oscuro) y cursor claro (`928 KB`
comprimido) ya se decidió mantenerlos en la auditoría anterior: son parte del
aspecto y el ahorro no compensa perder variantes.

## Resultado

No se modifica ningún activo ni `component-hashes.json` por esta fase.
