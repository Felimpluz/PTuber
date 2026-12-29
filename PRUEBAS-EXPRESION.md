# PTuber — prueba 2: ojos y cabeza por la voz

La boca de la prueba 1 ya fue aprobada por Felim; se conserva su control y
su silueta. **No pruebes aún acciones por palabras, cuerpo expresivo, ni
reconocimiento exacto de fonemas.** Aquí validamos únicamente cinco estados
acústicos y la actuación independiente de ojos/cabeza.

| # | Acción | Resultado esperado |
|---|---|---|
| 1 | Abre Demo-Expresion.bat y mira un ciclo (12 s). | El HUD recorre SILENCIO, VOZ NORMAL, SUSURRO PROBABLE, VOZ FUERTE, NOTA SOSTENIDA, y vuelve a SILENCIO. Es una señal sintetizada, no usa micrófono. |
| 2 | Abre Prueba-Expresion.bat, pulsa C y guarda silencio 2 s. | Debe quedar SILENCIO, boca cerrada y ojos en reposo. El medidor de dBFS puede indicar ruido de fondo; eso no es un fallo por sí solo. |
| 3 | Pulsa V y habla a volumen normal durante 3 s. | Indicador CAL. Al conversar normalmente, debe aparecer VOZ NORMAL; movimientos pequeños, sin sacudidas. V estima un nivel relativo para tu micrófono; no mide nivel físico de decibelios SPL. |
| 4 | Pulsa W y susurra durante 3 s para calibrar; después susurra otra frase suave 1–2 s. | SUSURRO PROBABLE, incluso si la voz queda bajo el umbral normal; ojos más entrecerrados, boca suave y cabeza baja. Al volver a tu voz normal, se abren suavemente. |
| 5 | Di una frase a un volumen más fuerte de lo normal, sin gritar ni forzar la voz. | VOZ FUERTE: abre más los ojos, levanta cejas y cabeza. Vuelve a normal al bajar la intensidad. |
| 6 | Sostén cómodamente una vocal o tararea una nota estable por 1–2 s. | NOTA SOSTENIDA tras unos 0,7–0,9 s de tono estable. La mirada se desplaza a un lado y permanece allí, cabeza y expresión dejan de reajustarse mientras la nota se mantenga. Al terminar vuelve al centro. |
| 7 | Calla, espera un segundo y vuelve a hablar. | Vuelve a SILENCIO y después a VOZ NORMAL sin quedarse bloqueado. |

Si algún estado no coincide, reporta el número, el rótulo que apareció,
dBFS/relativo y una captura si es posible. Si no aparece CAL, repite V
con una frase normal. El susurro es una estimación acústica: un ventilador
o una respiración fuerte pueden confundirse y algunos micrófonos aplican
ganancia automática. Si W no reconoce suficientes muestras, C y W deben hacerse en un lugar tranquilo; no se puede distinguir una voz que esté totalmente enterrada en el ruido. Ese es el motivo de esta prueba humana.

Las palabras naturales («hola», «no sé») con diferentes reacciones
probabilísticas se implementarán después, no se encuentran en esta versión.
