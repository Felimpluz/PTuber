# PTuber V1 — pruebas para Felim

Primero extrae el ZIP completo. No hagas cambios en los dibujos originales.
Prueba en orden; si falla un punto, indica el número, qué pasó, y un pantallazo
si hace falta. No pruebes otras funciones que no estén en esta lista.

| # | Qué hacer | Resultado que debe funcionar |
|---|---|---|
| 1 | Abrir Demo.bat | Aparece Suki completa y unida, sin separación entre cara y cuerpo ni piezas desalineadas. LED/estado indica DEMO. No usa micrófono. |
| 2 | Dejar demo 12 segundos | Se ve respiración, parpadeo, cambios de boca y movimiento corporal; la boca permanece cerrada en tramos de silencio. La piel/pelo no se separan del rostro. |
| 3 | Cerrar demo y abrir Iniciar.bat | Indica micrófono activo y muestra nombre del dispositivo. La app no debe reproducir tu voz por los altavoces. Si no indica activo, no sigas al punto 4: ejecuta `Iniciar.bat --list-devices` desde CMD o copia el error. |
| 4 | Pulsar C y guardar silencio 2 s | Calibración termina; medidor al mínimo y boca cerrada en silencio normal (respiración/parpadeo continúan). |
| 5 | Hablar suave, normal y fuerte | Medidor crece y decrece; boca y cuerpo responden progresivamente, no saltan entre dos imágenes. Ajustar + / - si voz suave no se detecta o satura. |
| 6 | Sostener «aaa», luego hacer un tono más agudo y más grave | Medidor y estimación de Hz cambian, cejas/cabeza muestran una reacción sutil. No se exige coincidencia exacta con una vocal o nota musical. |
| 7 | Hacer una pausa y pulsar M | Micrófono apagado, medidor vuelve a cero; animación de reposo sigue. Pulsa M otra vez y vuelve a responder. |
| 8 | G hasta verde y F1 | Fondo verde limpio, sin indicadores. En OBS, captura de ventana y filtro de clave cromática eliminan el fondo. Se conserva el tamaño del avatar durante la reacción. |
| 9 | Redimensionar y usar 5 minutos | Debe seguir respondiendo sin que se descuadre el rig ni crezca el retraso. Si consume demasiado, reporta CPU/RAM y FPS aproximados. |
| 10 | Esc | Ventana cierra sin dejar un proceso que ocupe el micrófono. |

**No implementado y no debes testear aún:** identificación lingüística
exacta de fonemas, colocación vocal validada, tracking de cámara, editor
visual de rig ni exportación universal de avatares. El hardware de tu
micrófono tampoco está probado desde la nube; esa es la razón de 3–7.
