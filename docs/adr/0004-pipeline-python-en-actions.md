# 0004 Pipeline en Python, corriendo en GitHub Actions

Estado: aceptado, 2026-11-25

Python encaja con el resto del trabajo de datos de CJ. El entorno de Claude no llega a Baseball Savant ni a la MLB Stats API, así que el pipeline corre en una acción semanal con caché y hace commit de `data/plays.js`. Las pruebas usan datos falsos y corren sin red.
