# PTuber — prueba final de actuación

**Brief:** Suki debe sentirse como un personaje que conversa, no como una figura elástica. Mantener su diseño y la boca aprobada. El torso conserva volumen y se balancea; el pañuelo absorbe la elasticidad. Cabello con inercia, raíces fijas. Ojos vivos, mirada espontánea, parpadeo completo y gestos de tono o palabra, con pausas naturales.

Abre **Prueba-Completa.bat**. Habla 60 segundos sin observar el panel técnico.
1. Silencio: mirada espontánea y parpadeos; el cuerpo respira sin deformarse exageradamente.
2. Habla suave, normal, fuerte. Deben variar los ojos y cejas; el cuello y sus capas siguen unidos.
3. Sostén una nota hasta ver la mirada lateral, luego vuelve a conversar.
4. Di «hola», «bonis», «qué lindo», «perdón», «en serio». Comprueba que los gestos son breves y que los ojos no compiten con la boca. Puede aparecer un guiño.
5. Compara el movimiento con **B** (Suave / Vivo / Expresivo); **H** acabado, **J** cabello, **P** palabras.
6. Comprueba que el pañuelo rebota y se estira sin soltarse del cuello.

**Modo OBS:** abre **PTuber-OBS.bat** (fondo verde, panel oculto).
En OBS añade Captura de ventana de PTuber, aplica filtro Fondo croma verde y ajusta tamaño. No captes el audio de PTuber como fuente nueva (el programa no reproduce voz); mantén tu micrófono de OBS normal. Usa F1 si necesitas el panel de configuración. Si baja el rendimiento, J desactiva solo flexión de pelo; P pausa solo reconocimiento.

## Dibujo limpio
El modo completo ahora usa una segunda versión vectorial de Suki, redibujada sobre la ilustración aprobada. Tiene diez capas independientes, anclajes recalculados, degradados, líneas limpias y los cuatro puntitos morados del flequillo. El dibujo original continúa en **Prueba-Original.bat**. No se reemplaza ningún PNG original.

Se amortiguó la posición, giro y envolvente de voz por separado: el movimiento ya no responde a cada pequeña variación acústica. La boca conserva la respuesta rápida. Si el equipo pierde cuadros, la malla de las puntas se actualiza con menor frecuencia automáticamente; el cuerpo y los ojos mantienen su actualización. También se puede fijar con `--low-cpu`.

**Ganancia del micrófono:** pulsa C mientras guardas silencio y luego V mientras hablas normalmente durante tres segundos. V ajusta el valor de ganancia para que la voz habitual no sature la animación; +/- todavía permite corregir a mano. Esto no cambia el volumen real del micrófono ni el audio enviado a OBS.
