# 0002 Reparto mitad y mitad con reescala

Estado: aceptado, 2026-11-25

Casi todos los que mandan anotan. Si el juego repartiera al ritmo real, mandar siempre ganaría. Se reparten carreras y outs 50/50 y la probabilidad del modelo se reescala con la regla de Bayes: odds reales por (1 - r) / r, con r la tasa real de éxito (`real_safe_rate` en `window.MODEL`).

El pool solo tiene jugadas donde lo mandaron. Las que lo aguantaron no tienen resultado conocido.
