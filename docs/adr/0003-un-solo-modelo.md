# 0003 Las constantes del modelo viven en Python

Estado: aceptado, 2026-11-25

`pipeline/pisa_y_corre/model.py` define todas las constantes y el pipeline escribe el diccionario completo en `window.MODEL.K`. `js/model.js` no tiene números propios, solo la fórmula. Cada jugada lleva el `p_model` de Python y el juego avisa en la consola si JS difiere en más de 0.002.

Solo se ajustan `calibIntercept` y `calibSlope`. Las constantes físicas mueven la animación y, con solo jugadas mandadas, los datos no alcanzan para fijarlas.
