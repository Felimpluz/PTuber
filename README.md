# PTuber · ProceduralTuber

Motor ligero de avatares 2D procedurales de Felimpluz, en Python. Suki usa sus
diez piezas originales, recortadas a sus límites visibles, con un rig que
conserva los anclajes del lienzo fuente. Los PNG originales se conservan.

## V1 funcional

- Micrófono real vía SoundDevice: volumen RMS, umbral de silencio, energía,
  afinación aproximada en voz sonora y brillo espectral de la voz.
- Boca de apertura y anchura continuas, con labio superior W redondeado y labio inferior U de Suki, ojos que parpadean, cejas, respiración,
  respuesta corporal, squash & stretch y paralaje suave. No se alternan PNG de
  poses completas; se deforman y posicionan piezas independientes en tiempo real.
- Calibración del silencio y sensibilidad, selección de dispositivo, modo demo
  silencioso, fondos para croma y modo limpio para OBS.
- 960×540 y 30 FPS predeterminados; opción de 60 FPS.
- El audio se analiza localmente, en memoria. No se guarda ni se transmite.
- Si no hay micrófono o PortAudio, la ventana sigue funcionando y permite demo.

**Límite de V1:** tono y brillo son estimaciones acústicas, no reconocimiento
fiable de fonemas/visemas o colocación vocal. No hay cámara, IA externa ni
seguimiento facial. El soporte real del micrófono Windows aún requiere prueba
en el PC objetivo; la ruta del callback y la animación sí están probadas.

## Dirección del proyecto

PTuber debe generar una actuación comparable a la expresividad de un VTuber
sin cámara. La voz no permite conocer la posición real de la cabeza ni del
cuerpo: el motor generará una actuación plausible basada en la prosodia
(energía, cambios de tono relativos, ritmo, acentos, silencios y articulación).
Después de validar la boca, se probarán por separado gestos de cabeza, mirada,
cejas, cuerpo y transiciones elásticas, con control de intensidad para evitar
vibración y movimientos aleatorios exagerados.

### Reacciones deseadas (etapas futuras, todavía no implementadas)

- Susurro: entrecerrar los ojos y reducir la amplitud del cuerpo. Distinguir
  voz susurrada de ruido por voicing, duración y energía (no solo volumen).
- Acento/grito: abrir ojos y ensanchar la postura con intensidad limitada;
  una reacción con ataque y recuperación, no vibración continua.
- Nota sostenida: si el tono se mantiene estable durante el tiempo suficiente,
  sostener la pose y la apertura hasta que cambie; no reiniciar gesto cada cuadro.
- Duda: pausas y expresiones como «eh», «mmm», «no sé» pueden activar una
  mirada lateral temporal. Son señales para la actuación, no inferencias de
  las emociones reales de la persona.
- Palabras configurables: activar gestos definidos por el usuario mediante
  reconocimiento local, con nivel de confianza, periodo de enfriamiento y
  sin enviar grabaciones a un tercero.
- Señales acústicas separadas: nivel en dBFS relativo al micrófono (no dB SPL
  físico sin calibración específica), tono relativo, resonancia/espectro,
  proporción de ruido/voz y duración. Capa de decisión expresiva sobre las
  señales, no un vínculo directo de un solo parámetro a todos los huesos.

## Inicio en Windows

Requiere Python 3.13 x64 (también funciona con una instalación compatible de
Python 3.12; el paquete offline incluido es para 3.13 x64).
Extrae la carpeta completa y abre `Iniciar.bat`. Se crea un entorno virtual en
la carpeta, sin tocar la instalación global. El paquete offline incluye ruedas
verificadas para Python 3.13; otras versiones usan pip.
**Prueba actual: boca al sonido.** Ejecuta `Demo-Boca.bat` para una señal simulada y
`Prueba-Boca.bat` para tu micrófono. Este modo inmoviliza cabeza, cuerpo, ojos y
pañuelo; solo deforma la boca. El resto del movimiento es experimental.
Para una demo general sin micrófono, ejecuta `Demo.bat`.

Si prefieres terminal:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Para elegir un micrófono distinto:

```powershell
.\.venv\Scripts\python.exe main.py --list-devices
.\.venv\Scripts\python.exe main.py --device 2
```

Cambia `2` por el número que corresponda en la lista real.

## Controles

| Tecla | Acción |
|---|---|
| F1 | Ocultar/mostrar información de voz |
| G | Fondo violeta, verde, negro o blanco |
| M | Apagar/encender entrada del micrófono |
| D | Alternar demo silenciosa y micrófono |
| C | Calibrar ruido de ambiente (guardar silencio 2 s) |
| + / - | Ajustar sensibilidad |
| Esc | Cerrar |

En OBS, añade captura de ventana PTuber, elige fondo verde (G) y oculta la
información (F1). Aplica filtro clave cromática a la captura. PTuber no envía
audio del micrófono a OBS: conserva la entrada de micrófono de OBS como fuente
separada.

## Desarrollo y pruebas

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py --demo
python main.py --headless --demo --frames 120 --snapshot prueba.png
```

En Linux, SoundDevice requiere PortAudio del sistema para entrada real; el
modo demo y las pruebas simuladas no lo necesitan. El generador de rig es
`python tools/prepare_rig.py`, que deriva piezas y anclajes de los PNG
originales. No modifica originales. `PRUEBAS.md` contiene la lista de
validación humana ordenada.
