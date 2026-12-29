# PTuber · Suki

## Cómo abrirlo

1. Extrae **todo** el ZIP en una carpeta, no ejecutes desde el ZIP.
2. Abre **PTuber.bat**. Elige el micrófono predeterminado de Windows.
3. Pulsa C y guarda silencio 2 segundos; luego V y habla normalmente 3 segundos. PTuber ajustará sus umbrales y ganancia.
4. Si quieres verlo sin micrófono, abre **Demo.bat**.

No necesitas instalar Python si usas la edición portable Windows x64. El reconocimiento español incluido funciona sin internet; no se guardan grabaciones ni transcripciones. Los visemas son aproximados y algunas palabras pueden disparar una reacción equivocada.

## OBS Studio

Abre **PTuber-OBS.bat** (fondo verde uniforme y sin panel). En OBS:
- Agrega una fuente **Captura de ventana** y elige PTuber | Suki.
- Si la ventana aparece en negro, cambia el método de captura de la fuente.
- Clic derecho sobre la fuente → Filtros → Filtro de efecto → Fondo croma. Selecciona verde; ajusta la similitud/derrame solo si queda borde verde.
- Ajusta tamaño y posición en la escena. Usa tu fuente habitual de micrófono; PTuber no reproduce audio ni necesita transmitirlo.

Si el PC se ralentiza al combinar OBS y el juego, pulsa J para desactivar solamente la flexión de puntas de cabello, o P para pausar reconocimiento de palabras. También existe **PTuber-Ligero.bat**.

## Controles
- F1: muestra/oculta panel; G: cambia fondo.
- M: micrófono; D: demo; P: reconocimiento de palabras.
- C: silencio; V: voz normal y ganancia; +/-: ajuste manual.
- 1–5: calibran A/E/I/O/U de forma opcional.
- B: expresividad Suave, Vivo, Expresivo, Caricatura. H: acabado. J: movimiento secundario de cabello. R: rubor.
- Esc: cerrar.

El dibujo original también está disponible con **PTuber-Original.bat**. Las dos versiones y sus diez capas son independientes.

## Créditos técnicos
PTuber es un proyecto de Felimpluz. Incluye Python (Python Software Foundation), Pygame, NumPy, sounddevice y Vosk, junto con dependencias y sus avisos de licencia. El modelo de voz español pequeño es vosk-model-small-es-0.42, de AC Technologies LLC, bajo Apache 2.0; fuente oficial https://alphacephei.com/vosk/models. Los componentes de terceros conservan sus respectivas licencias. El programa no interpreta emociones reales, sino características acústicas para animar el dibujo.

Ideas para una futura versión (no implementadas): eventos reales de Twitch como bits y suscripciones, animaciones opcionales y conexión únicamente con autorización de la streamer.

### Alternativa a captura de ventana
Con el lanzador **PTuber-OBS-Navegador.bat**, puedes usar una fuente Navegador de OBS con `http://127.0.0.1:8765/` (480 × 270). La animación tiene transparencia y continúa con la ventana minimizada. No cierres PTuber. La dirección es local a cada PC, no un sitio web público.

### Si Windows agota la memoria
PTuber pausa el reconocimiento de palabras si hay poco margen de memoria virtual y protege el renderizado con un modo ligero. La boca y las expresiones acústicas no dependen del reconocimiento de palabras. Una reserva insuficiente de Windows puede impedir incluso la ejecución de aplicaciones ligeras; libera memoria o usa un archivo de paginación administrado por el sistema, y vuelve a abrir PTuber. Todos los modos tienen resolución fija de 480 × 270 y un máximo de 30 FPS. El modo **PTuber-Ligero.bat** actualiza el movimiento secundario del cabello con menor frecuencia.
