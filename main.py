"""PTuber entry point. Run normally for microphone or --demo for a silent test."""
import argparse
import os
import sys
import math

from src.config import WIDTH, HEIGHT, FPS, SUKI, SUKI_CLEAN, DEFAULT_GAIN, DEFAULT_GATE


def parse_args():
    p = argparse.ArgumentParser(description="PTuber — avatar procedural 2D")
    p.add_argument("--demo", action="store_true", help="simulación de voz sin micrófono")
    stages=p.add_mutually_exclusive_group()
    stages.add_argument("--full", action="store_true", help="etapa 6: motor completo de voz, cuerpo, visemas y palabras")
    stages.add_argument("--mouth-only", action="store_true", help="prueba aislada: inmoviliza el cuerpo y la cabeza")
    stages.add_argument("--expression", action="store_true", help="etapa 2: reacción acústica de ojos y cabeza")
    stages.add_argument("--visemes", action="store_true", help="etapa 5: prueba aislada de formas acústicas de boca")
    stages.add_argument("--body", action="store_true", help="etapa 4: respiración e inercia corporal controlada por voz")
    stages.add_argument("--words", action="store_true", help="etapa 3: gestos por palabras reconocidas localmente")
    p.add_argument("--fast-words", action="store_true", help="modo experimental: palabras provisionales sin filtro de confianza")
    p.add_argument("--precise-words",action="store_true",help="usar reconocimiento final más conservador en modo completo")
    p.add_argument("--device", type=int, help="índice de micrófono (ver --list-devices)")
    p.add_argument("--list-devices", action="store_true")
    p.add_argument("--gate", type=float, default=DEFAULT_GATE)
    p.add_argument("--gain", type=float, default=DEFAULT_GAIN)
    p.add_argument("--fps", type=int, choices=(FPS,), default=FPS)
    p.add_argument("--background", choices=("purple","green","black","white"), default="purple")
    p.add_argument("--browser-output",action="store_true",help="fuente OBS transparente local que no depende de la ventana")
    p.add_argument("--browser-port",type=int,default=8765)
    p.add_argument("--browser-fps",type=int,choices=(12,15,20,24,30),default=20)
    p.add_argument("--qa-minimize-after",type=float,default=0,help=argparse.SUPPRESS)
    p.add_argument("--body-style",choices=("suave","vivo","expresivo","caricatura"),default=None)
    p.add_argument("--low-cpu",action="store_true",help="actualizar malla de cabello con menor frecuencia")
    p.add_argument("--original-art",action="store_true",help="usar las piezas originales en modo completo")
    p.add_argument("--classic-art",action="store_true",help="conservar materiales planos originales")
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
    from src.physics import Motion, ExpressionMotion, BodyMotion, mouth_only_pose
    from src.prosody import Prosody, expression_demo
    from src.renderer import Renderer,HUD_HEIGHT
    from src.render_buffers import memory_error
    from src.memory import commit_headroom_mib,enough_for_words,critically_low
    from src.words import SpeechWorker,WordEvent
    from src.gestures import GesturePolicy,overlay,LABELS
    from src.visemes import VisemeMotion,demo_viseme
    from src.config import ROOT
    expression_enabled=args.expression or args.words or args.body or args.full
    visemes=VisemeMotion() if args.visemes or args.full else None
    fast_words=(args.fast_words or args.full) and not args.precise_words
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
    screen = pygame.display.set_mode((WIDTH,HEIGHT))
    pygame.display.set_caption("PTuber | Suki")
    clock = pygame.time.Clock()
    clean_art=args.full and not args.original_art
    renderer = Renderer(Avatar(SUKI_CLEAN if clean_art else SUKI),polished=args.full and not clean_art and not args.classic_art)
    browser_output=None
    output_surface=None
    minimized=False
    if args.browser_output:
        from src.obs_output import LocalBrowserOutput
        try:
            browser_output=LocalBrowserOutput(args.browser_port,args.browser_fps)
            browser_output.start()
            output_surface=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA)
            print(f"Fuente de navegador OBS: {browser_output.url} | {WIDTH} x {HEIGHT} | {args.browser_fps} FPS | transparente")
        except (OSError,OverflowError) as error:
            print(f"No se pudo abrir la salida local de OBS: {error}. Prueba otro --browser-port.")
            pygame.quit();return 2
    analysis = Analyzer(args.gate,args.gain)
    style=("suave","vivo","expresivo","caricatura").index(args.body_style) if args.body_style else (1 if args.full else 0)
    motion = BodyMotion(style=style,expressive_eyes=args.full,seed=17 if args.demo else None) if args.body or args.full else ExpressionMotion() if expression_enabled else Motion()
    prosody=Prosody() if expression_enabled else None
    state=None
    mic = Microphone(args.device)
    demo=args.demo
    hud=not args.hide_hud
    bg=("purple","green","black","white").index(args.background)
    policy=GesturePolicy(SUKI/("gestures-full.json" if args.full else "gestures.json"),seed=17 if demo else None) if args.words or args.full else None
    words_enabled=bool(policy)
    worker=SpeechWorker(ROOT/"models"/"vosk-model-small-es-0.42",policy.phrases,policy.confidence,fast=fast_words) if policy else None
    if worker:
        mic.word_sink=worker.submit
    memory_notice=""
    if not demo and worker and not enough_for_words(commit_headroom_mib()):
        words_enabled=False
        memory_notice="Palabras pausadas: poca memoria (P para reintentar)"
        print(memory_notice,flush=True)
    demo_events=[(1.2,"hola"),(4.0,"no sé"),(7.0,"bonis"),(10.5,"hola"),(13.5,"bonis"),(16.5,"no sé")]
    demo_period=20
    if args.full:
        demo_events=[(1.2+2.8*i,phrase) for i,phrase in enumerate(policy.phrases)]
        demo_period=2.8*len(demo_events)+2
    demo_cursor=-1
    recent_energy=0.0
    word_status=""
    if not demo:
        if worker and words_enabled:worker.start();worker.resume()
        mic.start()
        if mic.error:
            print(f"Micrófono no disponible: {mic.error}. Usa D para probar la animación.")
    calibration=None
    voice_cal=None
    whisper_cal=None
    viseme_cal=None
    viseme_note=""
    elapsed=0.0
    frame=0
    average_dt=1/args.fps
    running=True
    features=Voice()
    qa_minimized=False
    last_memory_check=-99.
    def reduce_memory():
        nonlocal words_enabled,memory_notice
        renderer.reduce_memory()
        if worker:worker.stop();words_enabled=False
        if policy:policy.active=None;policy.recent=None
        memory_notice="Modo ligero: memoria insuficiente; reinicia PTuber tras liberar memoria"
        print(memory_notice,flush=True)
    try:
        while running:
            dt=1/args.fps if args.headless and args.frames else clock.tick(args.fps)/1000
            elapsed+=dt
            if (args.qa_minimize_after>0 and args.demo and browser_output and
                elapsed>=args.qa_minimize_after and not qa_minimized):
                qa_minimized=True
                print("QA: iconify",pygame.display.iconify(),flush=True)
            if not demo and elapsed-last_memory_check>=2:
                last_memory_check=elapsed
                if critically_low(commit_headroom_mib()) and not renderer.low_memory:reduce_memory()
            average_dt=average_dt*.94+dt*.06
            if args.low_cpu or (frame>30 and average_dt>.060):renderer.hair_stride=3
            elif frame>30 and average_dt>.038:renderer.hair_stride=2
            elif average_dt<.035:renderer.hair_stride=1
            for event in pygame.event.get():
                if event.type==pygame.QUIT:
                    running=False
                elif event.type==getattr(pygame,"WINDOWMINIMIZED",-100):
                    minimized=True
                    if args.qa_minimize_after:print("QA: WINDOWMINIMIZED recibido",flush=True)
                elif event.type in (getattr(pygame,"WINDOWRESTORED",-101),getattr(pygame,"WINDOWMAXIMIZED",-102),getattr(pygame,"WINDOWSHOWN",-103)):
                    minimized=False
                elif event.type==pygame.KEYDOWN:
                    k=event.key
                    if k==pygame.K_ESCAPE: running=False
                    elif k==pygame.K_F1: hud=not hud
                    elif k==pygame.K_b and isinstance(motion,BodyMotion):motion.cycle_style()
                    elif k==pygame.K_h:renderer.polished=not renderer.polished
                    elif k==pygame.K_r:renderer.blush_enabled=not renderer.blush_enabled
                    elif k==pygame.K_j:
                        renderer.hair_motion=not renderer.hair_motion
                        renderer.hair_memory_fallback=False
                    elif k==pygame.K_g: bg=(bg+1)%len(renderer.backgrounds)
                    elif k==pygame.K_p and worker:
                        words_enabled=not words_enabled
                        if words_enabled and not demo and not enough_for_words(commit_headroom_mib()):
                            words_enabled=False;memory_notice="Palabras pausadas: poca memoria (P para reintentar)"
                        elif words_enabled:memory_notice=""
                        if words_enabled and mic.active and not demo:worker.start();worker.resume()
                        else:worker.pause()
                        if not words_enabled:policy.active=None;policy.recent=None
                    elif k==pygame.K_d:
                        demo=not demo
                        calibration=None
                        voice_cal=None
                        whisper_cal=None
                        viseme_cal=None
                        if demo:
                            mic.stop()
                            if worker:worker.pause()
                        else:
                            if worker and words_enabled:worker.start();worker.resume()
                            mic.start()
                    elif k==pygame.K_m:
                        demo=False
                        calibration=None
                        voice_cal=None
                        whisper_cal=None
                        viseme_cal=None
                        if mic.active:
                            mic.stop()
                            if worker:worker.pause()
                        else:
                            if worker and words_enabled:worker.start();worker.resume()
                            mic.start()
                    elif visemes and mic.active and not demo and k in (pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5):
                        label="AEIOU"[k-pygame.K_1]
                        viseme_cal=(label,elapsed+2.,[])
                        viseme_note=f"Mantén {label} durante dos segundos"
                    elif k==pygame.K_c and mic.active and not demo:
                        calibration=(elapsed+2.0,[])
                        voice_cal=None
                        whisper_cal=None
                    elif k==pygame.K_v and expression_enabled and mic.active and not demo:
                        voice_cal=(elapsed+3.0,[])
                        calibration=None
                        whisper_cal=None
                    elif k==pygame.K_w and expression_enabled and mic.active and not demo:
                        whisper_cal=(elapsed+3.0,[])
                        voice_cal=None
                        calibration=None
                    elif k in (pygame.K_PLUS,pygame.K_EQUALS,pygame.K_KP_PLUS):
                        analysis.gain=min(20,analysis.gain+0.5)
                    elif k in (pygame.K_MINUS,pygame.K_KP_MINUS):
                        analysis.gain=max(0.5,analysis.gain-0.5)
            if not running: break
            if demo:
                samples,rate=demo_viseme(elapsed) if visemes else expression_demo(elapsed) if args.expression or args.body else demo_samples(elapsed-dt)
            else:
                samples,rate=mic.read()
            features=analysis.analyze(samples,rate,weak_voice=expression_enabled)
            if calibration is not None:
                end, readings=calibration
                if len(samples): readings.append(features.rms)
                if elapsed>=end:
                    analysis.calibrate(readings)
                    calibration=None
            if voice_cal is not None:
                end, readings=voice_cal
                readings.append(features)
                if elapsed>=end:
                    ok=prosody.calibrate(readings,analysis.gate)
                    if ok and args.full:
                        analysis.calibrate_gain(prosody.normal_rms)
                        print(f"Voz normal calibrada. Ganancia recomendada: {analysis.gain:.1f}")
                    else:
                        print("Referencia de voz calibrada." if ok else "No se detectó suficiente voz sonora; repite V.")
                    voice_cal=None
            if whisper_cal is not None:
                end, readings=whisper_cal
                readings.append(features)
                if elapsed>=end:
                    ok=prosody.calibrate_whisper(readings,analysis.noise_floor)
                    print("Referencia de susurro calibrada." if ok else "Susurro no distinguible del ruido. Repite C y W en un lugar tranquilo.")
                    whisper_cal=None
            if expression_enabled:
                state=prosody.update(features,dt,analysis.gate,analysis.noise_floor)
                pose=motion.update(features,state,dt)
            else:
                pose=motion.update(features,dt)
            if args.mouth_only or args.visemes:
                pose=mouth_only_pose(pose)
            if visemes:
                pose=visemes.update(pose,features,samples,rate,dt,analysis.gate)
                if viseme_cal:
                    label,end,readings=viseme_cal
                    if elapsed>end-1.6 and visemes.f1f2:readings.append(visemes.f1f2)
                    if elapsed>=end:
                        viseme_note=(f"{label} calibrada" if visemes.calibrate(label,readings) else f"No detecté {label}. Repite.")
                        viseme_cal=None
            word_event=""
            if policy and words_enabled:
                recent_energy=max(features.energy,recent_energy*math.exp(-dt*.9))
                if demo:
                    cycle=int(elapsed/demo_period)
                    due=[(cycle*len(demo_events)+i, phrase) for i,(tm,phrase) in enumerate(demo_events)
                         if elapsed% demo_period>=tm and cycle*len(demo_events)+i>demo_cursor]
                    for cursor,phrase in due:
                        policy.react(WordEvent(phrase,1.0),elapsed,recent_energy)
                        demo_cursor=cursor
                    word_status="DEMO DE PALABRAS · eventos simulados"
                else:
                    for event in worker.poll():
                        if mic.active:policy.react(event,elapsed,recent_energy)
                    word_status=worker.status if mic.active else "Palabras pausadas"
                    if worker.error:word_status+=" · Preparar-Palabras.bat"
                if policy.recent is not None:
                    g=policy.recent
                    word_event=f"«{g.phrase}» → {LABELS[g.name]}" + (" (provisional)" if fast_words else f" ({g.confidence:.0%})")
                pose=overlay(pose,policy.current(elapsed),elapsed,motion.gesture_scale if isinstance(motion,BodyMotion) else 1.)
            if visemes and not args.full:
                word_status=f"Forma aproximada: {visemes.label}" + (" · 1–5 calibran A E I O U" if not demo else " · DEMO")
                word_event=viseme_note+(" | " if viseme_note else "")+("F1/F2: %d / %d Hz"%visemes.f1f2 if visemes.f1f2 else "")
            elif args.full:
                word_status=(word_status if words_enabled else "Palabras pausadas (P)") + f" | Boca: {visemes.label}"
                if viseme_note:word_event=viseme_note+(" | "+word_event if word_event else "")
            status=("COMPLETO · " if args.full else "FONEMAS · " if visemes else "BOCA · " if args.mouth_only else "PALABRAS · " if args.words else "CUERPO · " if args.body else "EXPRESIÓN · " if args.expression else "")
            status+=("DEMO: señal simulada" if demo else mic.status)
            if isinstance(motion,BodyMotion):status+=" · "+motion.style_name+" (B)"+(" · Ritmo rápido" if motion.rhythm>.45 else "")
            if renderer.hair_memory_fallback:status+=" · Cabello ligero (memoria)"
            if memory_notice:word_status=memory_notice
            try:
                if browser_output:
                    # Render to independent RGBA surface even if SDL/Windows has
                    # stopped showing the preview. No audio leaves this process.
                    renderer.draw(output_surface,pose,features,show_hud=False,transparent=True)
                    browser_output.submit(output_surface)
                    if not minimized:
                        screen.fill(renderer.backgrounds[bg])
                        if hud:
                            ph=HEIGHT-HUD_HEIGHT;pw=round(ph*WIDTH/HEIGHT)
                            screen.blit(renderer.scale_image(output_surface,(pw,ph)),((WIDTH-pw)//2,0))
                        else:screen.blit(output_surface,(0,0))
                        if hud:
                            renderer.hud(screen,features,status+" | OBS: "+browser_output.url,analysis.gain,analysis.gate,
                                         "" if demo else mic.name,calibration is not None,
                                         voice_cal is not None,whisper_cal is not None,state,word_status,word_event)
                        pygame.display.flip()
                else:
                    renderer.draw(screen,pose,features,background=bg,show_hud=hud,
                                  status=status,gain=analysis.gain,gate=analysis.gate,
                                  device_name="" if demo else mic.name,
                                  calibrating=calibration is not None,
                                  voice_calibrating=voice_cal is not None,
                                  whisper_calibrating=whisper_cal is not None,
                                  expression=state,word_status=word_status,word_event=word_event)
                    pygame.display.flip()
            except (MemoryError,pygame.error) as exc:
                if not memory_error(exc):raise
                if renderer.low_memory:
                    print("PTuber: Windows no dispone de memoria suficiente para renderizar. Cierra aplicaciones o habilita la paginación antes de reintentar.",flush=True)
                    return 3
                reduce_memory()
                continue
            frame+=1
            if args.frames and frame>=args.frames:
                break
        if args.snapshot:
            pygame.image.save(screen,args.snapshot)
    finally:
        mic.stop()
        if worker:worker.stop()
        if browser_output:browser_output.stop()
        pygame.quit()
    print(f"PTuber cerrado correctamente; {frame} cuadros.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
