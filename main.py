"""PTuber entry point. Run normally for microphone or --demo for a silent test."""
import argparse
import os
import sys
import time

from src.config import WIDTH, HEIGHT, FPS, SUKI, DEFAULT_GAIN, DEFAULT_GATE


def parse_args():
    p = argparse.ArgumentParser(description="PTuber — avatar procedural 2D")
    p.add_argument("--demo", action="store_true", help="simulación de voz sin micrófono")
    p.add_argument("--mouth-only", action="store_true", help="prueba aislada: inmoviliza el cuerpo y la cabeza")
    p.add_argument("--device", type=int, help="índice de micrófono (ver --list-devices)")
    p.add_argument("--list-devices", action="store_true")
    p.add_argument("--gate", type=float, default=DEFAULT_GATE)
    p.add_argument("--gain", type=float, default=DEFAULT_GAIN)
    p.add_argument("--fps", type=int, choices=(30,60), default=FPS)
    p.add_argument("--background", choices=("purple","green","black","white"), default="purple")
    p.add_argument("--hide-hud", action="store_true")
    p.add_argument("--frames", type=int, default=0, help="salir tras n cuadros (pruebas)")
    p.add_argument("--snapshot", help="guardar última imagen antes de salir")
    p.add_argument("--headless", action="store_true", help="prueba sin ventana física")
    return p.parse_args()


def main():
    args = parse_args()
    if args.headless:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT","1")
    import pygame
    from src.audio import Analyzer, Microphone, Voice, demo_samples, input_devices
    from src.avatar import Avatar
    from src.physics import Motion, mouth_only_pose
    from src.renderer import Renderer
    if args.list_devices:
        try:
            devices = input_devices()
            for i, name, rate in devices:
                print(f"{i}: {name} ({rate} Hz)")
            if not devices:
                print("No hay dispositivos de entrada disponibles.")
            return 0
        except Exception as e:
            print("No se pudo consultar el micrófono:", e)
            return 1
    if not 0.001 <= args.gate <= 0.4 or not 0.5 <= args.gain <= 20:
        print("Usa --gate entre 0.001 y 0.4 y --gain entre 0.5 y 20.")
        return 2
    pygame.display.init()
    pygame.font.init()
    screen = pygame.display.set_mode((WIDTH,HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption("PTuber | Suki")
    clock = pygame.time.Clock()
    renderer = Renderer(Avatar(SUKI))
    analysis = Analyzer(args.gate,args.gain)
    motion = Motion()
    mic = Microphone(args.device)
    demo=args.demo
    hud=not args.hide_hud
    bg=("purple","green","black","white").index(args.background)
    if not demo:
        mic.start()
        if mic.error:
            print(f"Micrófono no disponible: {mic.error}. Usa D para probar la animación.")
    calibration=None
    frame=0
    running=True
    features=Voice()
    try:
        while running:
            dt=clock.tick(args.fps)/1000
            if args.headless and args.frames:
                dt=1/args.fps
            for event in pygame.event.get():
                if event.type==pygame.QUIT:
                    running=False
                elif event.type==pygame.KEYDOWN:
                    k=event.key
                    if k==pygame.K_ESCAPE: running=False
                    elif k==pygame.K_F1: hud=not hud
                    elif k==pygame.K_g: bg=(bg+1)%len(renderer.backgrounds)
                    elif k==pygame.K_d:
                        demo=not demo
                        calibration=None
                        if demo: mic.stop()
                        else: mic.start()
                    elif k==pygame.K_m:
                        demo=False
                        calibration=None
                        if mic.active: mic.stop()
                        else: mic.start()
                    elif k==pygame.K_c and mic.active and not demo:
                        calibration=(motion.t+2.0,[])
                    elif k in (pygame.K_PLUS,pygame.K_EQUALS,pygame.K_KP_PLUS):
                        analysis.gain=min(20,analysis.gain+0.5)
                    elif k in (pygame.K_MINUS,pygame.K_KP_MINUS):
                        analysis.gain=max(0.5,analysis.gain-0.5)
            if not running: break
            samples, rate = demo_samples(motion.t) if demo else mic.read()
            features=analysis.analyze(samples,rate)
            if calibration is not None:
                end, readings=calibration
                if len(samples): readings.append(features.rms)
                if motion.t>=end:
                    analysis.calibrate(readings)
                    calibration=None
            pose=motion.update(features,dt)
            if args.mouth_only:
                pose=mouth_only_pose(pose)
            renderer.draw(screen,pose,features,background=bg,show_hud=hud,
                          status=("BOCA · " if args.mouth_only else "")+("DEMO: señal simulada" if demo else mic.status),
                          gain=analysis.gain,gate=analysis.gate,
                          device_name="" if demo else mic.name,
                          calibrating=calibration is not None)
            pygame.display.flip()
            frame+=1
            if args.frames and frame>=args.frames:
                break
        if args.snapshot:
            pygame.image.save(screen,args.snapshot)
    finally:
        mic.stop()
        pygame.quit()
    print(f"PTuber cerrado correctamente; {frame} cuadros.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
