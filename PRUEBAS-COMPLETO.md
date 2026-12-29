# Etapa 6: integración

Abre **Prueba-Completa.bat**. El motor combina cuerpo, ojos, voz, visemas y gestos por palabras.
Pulsa **P** para pausar solo las palabras y comparar la animación acústica; **M** pausa todo el micrófono.
**F1** oculta el panel; **D** alterna demo y micrófono. **C** calibra silencio, **V** voz normal y 1–5 las vocales A/E/I/O/U.

1. Habla durante 30 segundos, alternando silencios y voz enérgica. El cuerpo debe seguir vivo y la boca cambiar de forma. La F ya no dibuja dientes.
2. Prueba «hola», «no sé», «bonis».
3. Prueba «qué lindo», «me encanta», «muchas gracias», «en serio», «qué miedo», «perdón», «hasta luego», «chao», «vamos».
4. Pronuncia una frase normal larga. Busca gestos accidentales que molesten. El modo rápido es provisional y puede confundir palabras; los descansos y pesos limitan gestos excesivos.
5. Comprueba que la cara, cabello y pañuelo sigan unidos mientras cambia la expresión, y que el gesto no interrumpa la boca.

La variante original de palabras queda intacta. Si quieres reconocimiento más seguro (y más lento), ejecuta `Iniciar.bat --full --precise-words`.
`Demo-Completo.bat` recorre todas las frases con eventos simulados y sonidos sintéticos, sin encender el micro.

## Pulido visual
En modo completo el cabello tiene deformación continua: la raíz queda fija y las puntas se balancean, se abren y se levantan detrás de los acentos. El dibujo original se conserva intacto; los materiales, las sombras y el borde suave son efectos del renderizador en memoria.
- **H** alterna acabado original/pulido.
- **J** alterna la flexión secundaria de pelo, sin detener la animación corporal.
- **`--classic-art`** inicia el modo de color original.

## Cuerpo más expresivo
El modo completo comienza en **Vivo**. Pulsa **B** para alternar **Expresivo**, **Suave** y **Vivo**. Los acentos activan rebotes y el cuerpo se inclina y se estira; al callar vuelve a su respiración. La boca y la dirección de mirada se conservan.
