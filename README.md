# Pisa y Corre

Simulador de coach de tercera en español. Corredor en tercera, menos de dos outs, elevado al outfield. Lo atrapan. ¿Pisa y corre?

Cada jugada es real, de MLB 2024 a 2026: un corredor que salió de tercera tras un elevado atrapado por un jardinero. Ves la situación primero (marcador, outs, corredor, jardinero), la jugada desde el cajón de tercera, decides con el reloj corriendo y después ves el video.

## Cómo se califica

| Tu decisión | Lo que pasó | Racha |
|---|---|---|
| Mándalo | Anotó | Sigue |
| Aguántalo | Out en el plato | Sigue |
| Mándalo | Out en el plato | Se acaba |
| Aguántalo | Anotó | Se acaba |
| Se acaba el reloj | Cualquiera | Se acaba |

Casi todos los que mandan anotan, así que el juego reparte mitad carreras y mitad outs.

Un modelo de tiempos da una segunda nota. El corredor necesita reacción + arranque + 90 pies a su velocidad de Statcast. La bola necesita transferencia + tiro desde donde la atraparon al brazo del jardinero + toque. La diferencia pasa por una regresión logística calibrada con pisa y corre reales y se reescala al reparto mitad y mitad.

El modo **Quisqueya** juega solo jugadas donde el corredor o el jardinero nació en República Dominicana.

## Qué es real y qué es estimado

Real: dónde atraparon la bola, velocidad de salida, ángulo, velocidad del corredor, brazo del jardinero, situación del juego y resultado.

Estimado: dónde empezó el jardinero, cuánto estuvo la bola en el aire, y el tiempo de transferencia (un valor fijo para toda la liga). Los datos públicos no traen posiciones de jugadores por jugada ni el tiempo de transferencia de cada jardinero.

La carrera empieza en la atrapada, que es un dato real. Por eso lo que ves antes de decidir no depende de estimados de velocidad.

## Correrlo

Sitio estático sin build. Abre `index.html` o sírvelo con cualquier servidor. GitHub Pages lo sirve desde `main`.

## Datos

```bash
pip install -r pipeline/requirements.txt
python pipeline/run.py          # datos reales, unos 45 minutos la primera vez
python pipeline/run.py --demo   # datos inventados, sin red
python -m pytest -q pipeline/tests
```

La acción `Datos` (`.github/workflows/data.yml`) corre el pipeline cada lunes y cuando la lances a mano, y hace commit de `data/plays.js` y `pipeline/out/`.

| Paso | Archivo | Qué hace |
|---|---|---|
| 1 | `statcast.py` | Baja los turnos de Baseball Savant en bloques de 4 días, calcula RE24 y busca elevados al outfield con corredor en tercera y menos de dos outs |
| 2 | `feeds.py` | Lee el feed de cada juego en la MLB Stats API para saber qué hizo el corredor: anotó, out en el plato con asistencia del jardinero, o se quedó |
| 3 | `players.py` | Velocidad (sprint speed), brazo (arm strength) y país de nacimiento |
| 4 | `fit.py` | Calibra el modelo, validación cruzada, regresión por piezas y coaches contra el punto de equilibrio |
| 5 | `clips.py` | Busca el video de cada jugada en Baseball Savant |
| 6 | `write.py` | Escribe `data/plays.js` y las tablas de `pipeline/out/` |

Los videos se reproducen desde los servidores de MLB en el navegador del visitante. No se guardan en el repo.

Datos de MLB Statcast vía Baseball Savant y la MLB Stats API. Sin afiliación con MLB. Inspirado en [Windmill](https://github.com/gearity/windmill) de Jacob Gearity; el código es propio.
