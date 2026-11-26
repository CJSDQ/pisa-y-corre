# CLAUDE.md: Pisa y Corre

Notas de traspaso. Léelas antes de tocar algo.

## Qué es

Simulador de coach de tercera en español, de CJ (Jesús Negrette). Modo actual: pisa y corre desde tercera. Repo propio, separado de `baseball-analytics-portfolio`. Inspirado en Windmill de Jacob Gearity, que no tiene licencia: no copiar su código, su diseño ni sus textos.

## Reglas

- Sitio estático, sin build. Scripts clásicos en IIFE que exponen `window.WM`, `window.Store`, `window.Scene`, `window.Game`. Funciona desde `file://`.
- Todo texto que ponen los scripts va en `js/copy.js` y se lee con `say(key, slots)`.
- Las constantes del modelo solo existen en `pipeline/pisa_y_corre/model.py` (ADR 0003).
- Sin comentarios en el código; las decisiones van en `docs/adr/` (ADR 0006).
- `localStorage` solo a través de `Store`, con prefijo `plg.`.
- Diseño: reglas de Alena Song. Un solo color fuerte (`--accent`), solo en Mándalo y en la racha. Una familia tipográfica (Archivo). Un radio (`--radius`). Fondo oscuro, superficie media, texto claro.

## Fases del juego (`js/game.js`)

`brief` (situación antes de la jugada) → `flight` (la bola en el aire) → `decide` (atrapada, reloj) → `race` (carrera; en Aguántalo el corredor amaga y vuelve) → `reveal` (veredicto, modelo, video). La barra de abajo cambia según la fase: un botón en `brief` y `reveal`, dos en `flight` y `decide`. Encima de los botones va la línea de tiempo (`timeline()`): segundos en el aire, segundos que quedan para decidir y la carrera. No hay otro reloj en pantalla.

La animación después de decidir muestra siempre el resultado real (`arriveShown` en `model.js`). Antes de decidir, nada se ajusta.

## Esquema de `data/plays.js`

`window.PLAYS_META`, `window.MODEL` (`K`, `n`, `n_out`, `real_safe_rate`, `metrics`, `coefs`), `window.PLAYS`. Cada jugada: `id, date, game_type, bat_team, fld_team, inning, half, outs, score{bat,fld}, bases{first,second}, runner{name,sprint_speed,imputed,country}, batter{name,country}, fielder{name,pos,arm_mph,imputed,country}, ball{type,x,y,ev,la,alignment}, result, description, clip, p_model`. Coordenadas en pies, home en (0, 0), +y hacia el center.

## Pendiente

1. Auditoría post-juego para coaches: página por equipo y juego con cada decisión contra el punto de equilibrio (`pipeline/out/team_decisions.csv` ya sale).
2. Modo primera a tercera.
3. Leaderboard compartido.
