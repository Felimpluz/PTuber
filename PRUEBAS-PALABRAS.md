# PTuber — prueba 3: gestos por palabras naturales

La boca y los estados previos se conservan. Esta prueba usa palabras
reconocidas localmente por Vosk, sin cámara, sin API de pago y sin guardar
audio ni transcriptos. El modelo español pesa aproximadamente 39 MB. Los
tres términos «hola», «no sé» y «bonis» están en su vocabulario, aunque el
reconocimiento acústico puede fallar con pronunciaciones distintas. Para «bonis» hay una segunda pasada enfocada solo si la transcripción general fue de baja confianza y ambas regiones coinciden en tiempo. No se fuerza el resultado de palabras normales.

## Preparación

Si el reconocimiento aún no está instalado, abrir `Preparar-Palabras.bat`
una única vez (necesita internet para instalar Vosk y el modelo oficial
verificado por SHA-256). Para probar únicamente los gestos sin micrófono ni
modelo, abrir `Demo-Palabras.bat`.

## Validación concreta

1. Demo: aparecen «hola», «no sé» y «bonis» como eventos **simulados**. Mira
   que las reacciones sean breves, vuelvan al reposo y la boca siga funcionando.
2. Prueba real: abrir `Prueba-Palabras.bat`, esperar «Reconocimiento local listo».
   Hablar con voz normal. Decir «hola» y esperar la pausa del detector.
3. Repetir «hola» varias veces con tres segundos entre cada una. Deben alternar
   gestos distintos, a veces ninguno. El HUD indica exactamente la frase
   aceptada y su gesto, incluso si salió "sin gesto especial".
4. Decir «no sé» en una frase normal o aislada. Debe elegir mirada lateral,
   inclinación, ojos entrecerrados o nada. Decir «no se puede» no debe confundirse
   con una duda si el modelo lo transcribe correctamente.
5. Decir «bonis». Debe elegir una reacción tierna. Repetir algunas veces; el
   destello es raro (peso base 5%), por lo que no es un requisito que salga.
6. Repetir palabras muy rápido: no debe acumular gestos ni interrumpir el que
   ya está ejecutando. Cada frase necesita 2,5 s de separación; global 1,25 s.
7. M para apagar micrófono: no deben dispararse nuevos eventos con voz real.

**No se garantiza precisión de las tres palabras con todas las voces.** La
primera versión espera resultados finalizados (por lo general una pausa);
todavía no anticipa gestos antes de la confirmación de la palabra. Si no
aparece una palabra, informa exactamente cuál; no confundas la ausencia de
gesto deliberada con fallo de reconocimiento. Solo se visualizan las frases
configuradas reconocidas, nunca conversaciones completas.

Esta etapa no valida movimientos permanentes de torso/cabello. Próximo
paso: respiración continua en reposo y movimiento corporal, ritmo y elasticidad.

### Variante experimental de baja latencia
`Prueba-Palabras-Rapida.bat`: activa gestos desde hipótesis parciales de un
reconocedor limitado a las tres frases y palabras desconocidas. No espera
la confirmación final ni filtra la confianza. Puede equivocarse
(especialmente «no se puede» frente a «no sé»). No repite una detección al
finalizar la misma frase. La prueba original sigue en modo preciso.
