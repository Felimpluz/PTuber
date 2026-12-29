# PTuber — prueba 1: anclajes y boca

Extrae el ZIP completo. **Todavía no pruebes ni califiques el movimiento
corporal, la respiración, las cejas ni el parpadeo en respuesta a la voz**.
La etapa actual solo valida la conexión visual del rig y el control de la boca.

| # | Qué hacer | Resultado esperado |
|---|---|---|
| 1 | Abre Demo-Boca.bat | Suki aparece unida: cara y torso se tocan, el pañuelo rosa está en el cuello, y ninguna pieza flota. El estado indica BOCA · DEMO. |
| 2 | Observa la demo durante 10 segundos | Solo la boca cambia: cerrada cuando la señal simulada está en silencio y con apertura variable con W redondeada arriba y U redondeada abajo durante el habla. Todo lo demás permanece inmóvil. |
| 3 | Cierra demo y abre Prueba-Boca.bat | Estado BOCA · Micrófono activo con el nombre de tu dispositivo. No debe reproducirse tu voz por los altavoces. Si no detecta entrada, abre Dispositivos.bat y reporta el error. |
| 4 | Pulsa C y guarda silencio 2 s | Medidor al mínimo y boca cerrada cuando no hablas. |
| 5 | Habla suave, normal y fuerte; deja una pausa | El medidor y la apertura de boca siguen la intensidad; vuelve a cerrarse al callar. Ajusta + / - si es necesario. |
| 6 | Pulsa M y habla; pulsa M otra vez | Sin micrófono, boca cerrada y medidor en cero; al volver a conectar, reacciona. |
| 7 | Pulsa Esc | Cierra sin dejar el micrófono ocupado. |

Reporta el número que falle, qué pasó y una captura si hace falta. La
detección exacta de fonemas/visemas, colocación vocal y animación corporal
expresiva se probará en una etapa posterior. El modo general (Iniciar.bat)
está disponible pero **no forma parte de esta validación**.
