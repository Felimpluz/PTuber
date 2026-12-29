"""Procedural rendering; source sprites are never swapped between poses."""
import math
import pygame
from src.hair import HairMesh,PAD
from src.art import lit_variant
from src.render_buffers import ScaleBuffers,TorsoMesh,memory_error


def cubic(p0, p1, p2, p3, n=12):
    for i in range(n+1):
        t=i/n; u=1-t
        yield tuple(u**3*a + 3*u*u*t*b + 3*u*t*t*c + t**3*d
                    for a,b,c,d in zip(p0,p1,p2,p3))


def rounded_w_mouth(width, height):
    """Catlike W on the upper lip and one soft U on the lower lip."""
    aa=4
    surface=pygame.Surface(((width+4)*aa,(height+4)*aa),pygame.SRCALPHA)
    # Keep the curvature of the upper lip nearly constant in pixels instead
    # of stretching it vertically with the mouth. The lower lip alone opens
    # down. This avoids the frightening pointed shape at a loud syllable.
    top = 2.0
    depth = min(3.0, max(0.9, height * .19))
    lo = height + 1.0
    valley = top + depth
    segments=[((-1,top),(-.91,valley),(-.72,valley),(-.49,valley)),
              ((-.49,valley),(-.27,valley),(-.23,top),(0,top)),
              ((0,top),(.23,top),(.27,valley),(.49,valley)),
              ((.49,valley),(.72,valley),(.91,valley),(1,top)),
              ((1,top),(1,lo*.68),(.68,lo),(0,lo)),
              ((0,lo),(-.68,lo),(-1,lo*.68),(-1,top))]
    def mapped(p):
        x,y=p;return (round((2+(x+1)*width/2)*aa),round(y*aa))
    points=[mapped(p) for seg in segments for p in cubic(*seg)]
    pygame.draw.polygon(surface,(102,26,82),points)
    stroke=max(aa,round(1.25*aa))
    pygame.draw.lines(surface,(196,22,111),True,points,stroke)
    return pygame.transform.smoothscale(surface,(width+4,height+4))


class Renderer:
    def __init__(self, avatar, polished=False):
        self.avatar = avatar
        self.rig = avatar.rig
        self.clean_rig=self.rig.get('version',1)>=2
        self.polished=polished
        self.lit_parts={}
        self.hair_meshes={}
        self.hair_frames={}
        self.hair_motion=True
        self.hair_memory_fallback=False
        self.hair_stride=1
        self.blush_enabled=True
        self.blush_cache={}
        self.frame_index=0
        self.scale_buffers=ScaleBuffers()
        self.torso=TorsoMesh()
        self.low_memory=False
        self.mouth_cache={}
        self.hud_surface=None
        self._font = pygame.font.Font(None, 22)
        self._small = pygame.font.Font(None, 19)
        self.backgrounds = [(34, 30, 50), (0, 255, 0), (0, 0, 0), (245, 245, 248)]

    def reduce_memory(self):
        self.low_memory=True
        self.hair_motion=False
        self.hair_frames.clear();self.hair_meshes.clear()
        self.scale_buffers.clear();self.torso.clear()
        self.scale_buffers.max_bytes=2*1024*1024;self.scale_buffers.max_items=16
        self.blush_cache.clear();self.mouth_cache.clear()
        self.lit_parts.clear();self.hud_surface=None

    def scale_image(self,source,size):
        return self.scale_buffers.scale(source,size,smooth=not self.low_memory)

    def material(self,name):
        original=self.avatar.parts[name].image
        if not self.polished:return original
        if name not in self.lit_parts:self.lit_parts[name]=lit_variant(name,original)
        return self.lit_parts[name]

    def draw(self, screen, pose, features, *, background=0, show_hud=True, status="", gain=1, gate=0,
             muted=False, device_name="", calibrating=False, voice_calibrating=False, whisper_calibrating=False, expression=None, word_status="", word_event="",transparent=False):
        self.frame_index+=1
        screen.fill((0,0,0,0) if transparent else self.backgrounds[background % len(self.backgrounds)])
        w, h = screen.get_size()
        # The rig scene fits in the window; measurements remain on the common
        # original registration canvas instead of arranging PNGs by dimensions.
        scene_h = max(100, h - 94) if show_hud else h
        scale = min(w/960, scene_h/540)
        registration = (w/2 - 279*scale, scene_h/2 - 252*scale)
        px, py = self.rig["head_pivot"]
        head_dx, head_dy = pose.x, pose.y

        def world_raw(x, y, dx=0, dy=0, sx=1, sy=1):
            return (registration[0] + (px+(x-px)*sx+head_dx+dx)*scale,
                    registration[1] + (py+(y-py)*sy+head_dy+dy)*scale)

        pivot_screen=world_raw(px,py)
        angle=math.radians(pose.tilt)
        cos,sin=math.cos(angle),math.sin(angle)
        def rotate_point(x,y):
            x-=pivot_screen[0];y-=pivot_screen[1]
            return (pivot_screen[0]+x*cos-y*sin,pivot_screen[1]+x*sin+y*cos)
        def world(x,y,dx=0,dy=0,sx=1,sy=1):
            return rotate_point(*world_raw(x,y,dx,dy,sx,sy)) if pose.tilt else world_raw(x,y,dx,dy,sx,sy)

        def blit_rotated(img,pos):
            if abs(pose.tilt)<1e-7:
                screen.blit(img,(round(pos[0]),round(pos[1])))
            else:
                center=rotate_point(pos[0]+img.get_width()/2,pos[1]+img.get_height()/2)
                img=pygame.transform.rotozoom(img,-pose.tilt,1) if (self.polished or self.clean_rig) and not self.low_memory else pygame.transform.rotate(img,-pose.tilt)
                screen.blit(img,img.get_rect(center=(round(center[0]),round(center[1]))))

        def sprite(name, *, offset=(0,0), sx=None, sy=None, crop_y=1, pivot=None):
            part = self.avatar.parts[name]
            ix, iy = part.origin
            texture=self.material(name)
            if name in ("front_layer","back_layer") and self.hair_motion and (
                abs(pose.hair_sway)+abs(pose.hair_spread)+abs(pose.hair_lift)>.1):
                key=(name,self.polished)
                try:
                    if key not in self.hair_meshes:
                        self.hair_meshes[key]=HairMesh(texture,iy,name=="front_layer")
                    amounts=tuple(round(v*2)/2 for v in (pose.hair_sway,pose.hair_spread,pose.hair_lift))
                    cached=self.hair_frames.get(key)
                    if cached is None or (cached[0]!=amounts and self.frame_index%self.hair_stride==0):
                        cached=(amounts,self.hair_meshes[key].render(*amounts))
                        self.hair_frames[key]=cached
                    texture=cached[1]
                    ix-=PAD;iy-=PAD
                except (MemoryError,pygame.error) as exc:
                    if not isinstance(exc,MemoryError) and "memory" not in str(exc).lower():
                        raise
                    # Keep the original layers and all voice/body animation.
                    # Release the heavy buffers, never retry on every frame.
                    self.hair_motion=False
                    self.hair_memory_fallback=True
                    self.hair_meshes.clear()
                    self.hair_frames.clear()
                    print("PTuber: memoria insuficiente para deformar cabello; modo ligero activado.",flush=True)
            iw, ih = texture.get_size()
            sx = pose.head_sx if sx is None else sx
            sy = pose.head_sy if sy is None else sy
            if pivot is not None:
                iy = pivot + (iy-pivot)*crop_y
            size = (max(1, round(iw*sx*scale)), max(1, round(ih*sy*crop_y*scale)))
            pos = world_raw(ix, iy, *offset, sx, sy)
            img = self.scale_image(texture, size)
            blit_rotated(img,pos)

        def anchored(name, center_top, sx, sy, angle=0):
            part = self.avatar.parts[name]
            texture=self.material(name)
            iw, ih = texture.get_size()
            img = self.scale_image(texture, (max(1, round(iw*sx*scale)),
                                                           max(1, round(ih*sy*scale))))
            x, y = center_top
            if abs(angle)<1e-7:
                screen.blit(img, (round(x-img.get_width()/2), round(y)))
            else:
                # Rotate a sprite about its top/neck anchor, not its center.
                half=img.get_height()/2
                rad=math.radians(angle)
                center=(x-half*math.sin(rad),y+half*math.cos(rad))
                rot=pygame.transform.rotozoom(img,-angle,1) if (self.polished or self.clean_rig) and not self.low_memory else pygame.transform.rotate(img,-angle)
                screen.blit(rot,rot.get_rect(center=(round(center[0]),round(center[1]))))

        body_x, body_y = self.rig["body_anchor"]
        body_scale = self.rig["body_scale"]
        # The head and body share the actual neck pivot. The scarf is a child
        # of the torso, positioned in its local coordinates, not by screen.
        neck = world(body_x, body_y, sx=pose.head_sx, sy=pose.head_sy)
        body_sx, body_sy = body_scale*pose.body_sx, body_scale*pose.body_sy
        sprite("back_layer", offset=(pose.hair_lag-pose.x, 1.5*pose.voice+pose.hair_bob), sx=pose.head_sx, sy=pose.head_sy)
        neutral=(registration[0]+body_x*scale,registration[1]+body_y*scale)
        self.torso.draw(screen,self.material("body"),neutral,neck,body_scale*scale,pose.body_sx,pose.body_sy,pose.body_tilt,self.scale_buffers,self.low_memory)
        ax, ay = self.rig["accessory_anchor"]
        scarf_scale = self.rig.get("accessory_scale",1.18)
        off_x=(ax-body_x)*scale*pose.body_sx
        off_y=(ay-body_y)*scale*pose.body_sy
        torso_rad=math.radians(pose.body_tilt)
        scarf_anchor = (neck[0]+off_x*math.cos(torso_rad)-off_y*math.sin(torso_rad),
                        neck[1]+off_x*math.sin(torso_rad)+off_y*math.cos(torso_rad))
        anchored("body_accessory", scarf_anchor, scarf_scale*pose.body_sx*pose.scarf_sx, scarf_scale*pose.body_sy*pose.scarf_sy,
                 pose.body_tilt+pose.scarf_tilt)
        sprite("face")
        if self.blush_enabled:
            centers=self.rig.get("blush_centers",[])
            intensity=max(0,min(1,(.12 if centers else 0)+pose.blush*.88))
            if intensity>.01:
                if not centers:centers=[(186,288),(354,292)]
                # A procedural soft pink blush behind the eyes, bound to face.
                ww=max(6,round(32*scale*pose.head_sx));hh=max(4,round(12*scale*pose.head_sy))
                level=round(intensity*12)
                key=(ww,hh,level)
                if key not in self.blush_cache:
                    sheet=pygame.Surface((ww*3,hh*3),pygame.SRCALPHA)
                    for i in range(8,0,-1):
                        sw=max(1,round(ww*3*i/8));sh=max(1,round(hh*3*i/8))
                        opacity=round((24+145*level/12)*(1.0-i/10))
                        pygame.draw.ellipse(sheet,(247,91,159,opacity),sheet.get_rect(center=(ww*3//2,hh*3//2)).inflate(sw-ww*3,sh-hh*3))
                    if len(self.blush_cache)>48:self.blush_cache.clear()
                    self.blush_cache[key]=pygame.transform.smoothscale(sheet,(ww,hh))
                blush=self.blush_cache[key]
                for x,y in centers:
                    center=world_raw(x,y,sx=pose.head_sx,sy=pose.head_sy)
                    blit_rotated(blush,(center[0]-ww/2,center[1]-hh/2))
        for eye, lash in (("eye_left", "eyebrow_left"), ("eye_right", "eyebrow_right")):
            pivot_x, pivot_y = self.rig["eye_pivots"][eye]
            # The so-called eyebrows in the original are upper lashes with a
            # white highlight. They must meet the compressed iris, not hover
            # above it as a separate expression layer during a blink.
            eye_factor=pose.eye_left_open if eye=="eye_left" else pose.eye_right_open
            open_eye=max(.03,min(1.20,pose.eye_open*eye_factor))
            if open_eye < 0.15:
                center = world_raw(pivot_x, pivot_y, sx=pose.head_sx, sy=pose.head_sy)
                half = max(3, round(26*scale))
                pts = [rotate_point(center[0]+x*half, center[1]+4*scale*(1-x*x))
                       if pose.tilt else (center[0]+x*half,center[1]+4*scale*(1-x*x))
                       for x in (-1,-.75,-.5,-.25,0,.25,.5,.75,1)]
                pts=[(round(x),round(y)) for x,y in pts]
                pygame.draw.lines(screen, (55,23,93), False, pts, max(2, round(4*scale)))
            else:
                sprite(eye, offset=(pose.gaze_x,pose.gaze_y), crop_y=open_eye, pivot=pivot_y)
                lp = self.avatar.parts[lash]
                lash_center = lp.origin[1]+lp.image.get_height()/2
                closure = 1-open_eye
                sprite(lash, offset=(pose.gaze_x*.18,(pivot_y-lash_center)*closure+pose.brows*open_eye+pose.gaze_y*.35),
                       crop_y=max(0.12,open_eye), pivot=lash_center)
        mouth_x, mouth_y = self.rig["mouth_center"]
        if pose.mouth_open*pose.mouth_height_scale < 0.075:
            if pose.smile > .12:
                segments=[((-12,0),(-10,4),(-5,5),(0,1)),
                          ((0,1),(5,5),(10,4),(12,0))]
                points=[world(mouth_x+x,mouth_y+y,sx=pose.head_sx,sy=pose.head_sy)
                        for seg in segments for x,y in cubic(*seg)]
                pts=[(round(x),round(y)) for x,y in points]
                pygame.draw.lines(screen,(196,22,111),False,pts,max(2,round(2.5*scale)))
            else:sprite("mouth")
        else:
            # The reference mouth is a rounded W, never a generic oval.
            # Its dimensions vary continuously with amplitude and brightness.
            cx, cy = world_raw(mouth_x, mouth_y, sx=pose.head_sx, sy=pose.head_sy)
            mw = max(6, round((19 + 8*pose.mouth_wide + 3*pose.mouth_open)*scale*pose.mouth_width_scale))
            mh = max(4, round((2 + 29*pose.mouth_open)*scale*pose.mouth_height_scale))
            key=(mw,mh)
            if key not in self.mouth_cache:
                if len(self.mouth_cache)>=48:self.mouth_cache.clear()
                self.mouth_cache[key]=rounded_w_mouth(mw,mh)
            lip=self.mouth_cache[key]
            # Source registration bounds are entirely inside the white face,
            # between the two eyes and above the chin. A loud input cannot
            # carry the mouth past the outline, even while the head stretches.
            xlo,ylo,xhi,yhi=self.rig.get('mouth_safe',[239,267,290,306])
            x0,y0 = world_raw(xlo,ylo,sx=pose.head_sx,sy=pose.head_sy)
            x1,y1 = world_raw(xhi,yhi,sx=pose.head_sx,sy=pose.head_sy)
            safe = pygame.Rect(math.ceil(x0),math.ceil(y0),max(1,math.floor(x1)-math.ceil(x0)),
                               max(1,math.floor(y1)-math.ceil(y0)))
            fit=min(1,safe.width/lip.get_width(),safe.height/lip.get_height())
            if fit<1:
                lip=pygame.transform.smoothscale(lip,(max(1,int(lip.get_width()*fit)),
                                                      max(1,int(lip.get_height()*fit))))
            pos=lip.get_rect(midtop=(round(cx),round(cy-2.5*scale-max(0,mh-10*scale)*.50)))
            pos.clamp_ip(safe)
            blit_rotated(lip,pos.topleft)
            # Front hair occludes the face as in the supplied artwork.
        sprite("front_layer", offset=((pose.hair_lag-pose.x)*0.45, -0.8*pose.voice+pose.hair_bob*.4))
        # Actual eyebrows are the black arcs on the fringe in Felim's
        # reference. The source "eyebrow" PNGs are upper lashes/highlights;
        # keep those over the irises, and render these separate curves here.
        for key,curve in self.rig.get("brow_curves", {}).items():
            bias=pose.brow_left if key=="left" else pose.brow_right
            line = list(cubic(*curve,n=18)) if len(curve)==4 else curve
            points = [world(x, y, dy=pose.brows*0.5+bias, sx=pose.head_sx, sy=pose.head_sy)
                      for x,y in line]
            width = max(2, round(6*scale))
            # Draw the short moving vector brows at 3x then antialias; no
            # source PNG or facial asset is changed.
            ox=math.floor(min(x for x,y in points))-width-2
            oy=math.floor(min(y for x,y in points))-width-2
            ww=max(1,math.ceil(max(x for x,y in points))-ox+width+2)
            hh=max(1,math.ceil(max(y for x,y in points))-oy+width+2)
            aa=3; brow=pygame.Surface((ww*aa,hh*aa),pygame.SRCALPHA)
            pts=[(round((x-ox)*aa),round((y-oy)*aa)) for x,y in points]
            pygame.draw.lines(brow,(23,15,13),False,pts,width*aa)
            for pt in (pts[0],pts[-1]):
                pygame.draw.circle(brow,(23,15,13),pt,max(1,width*aa//2))
            screen.blit(pygame.transform.smoothscale(brow,(ww,hh)),(ox,oy))
        if pose.sparkle>.08:
            for x,y,r in ((64,140,12),(489,117,10),(468,72,6)):
                cx,cy=world(x,y);radius=max(1,r*scale*pose.sparkle)
                pts=[(cx,cy-radius),(cx+radius*.26,cy-radius*.26),(cx+radius,cy),
                     (cx+radius*.26,cy+radius*.26),(cx,cy+radius),
                     (cx-radius*.26,cy+radius*.26),(cx-radius,cy),(cx-radius*.26,cy-radius*.26)]
                pygame.draw.polygon(screen,(244,215,111),[(round(x),round(y)) for x,y in pts])
        if show_hud:
            self.hud(screen, features, status, gain, gate, device_name, calibrating,
                     voice_calibrating, whisper_calibrating, expression,word_status,word_event)

    def hud(self, screen, f, status, gain, gate, device_name, calibrating, voice_calibrating=False, whisper_calibrating=False, expression=None, word_status="",word_event=""):
        w,h=screen.get_size()
        if self.hud_surface is None or self.hud_surface.get_width()!=w:
            self.hud_surface=pygame.Surface((w,94), pygame.SRCALPHA)
            self.hud_surface.fill((22,18,34,230))
        pane=self.hud_surface
        screen.blit(pane,(0,h-94))
        def label(line,x,y,color=(229,221,247), small=False):
            screen.blit((self._small if small else self._font).render(line,True,color),(x,y))
        label("PTuber  /  Suki",14,12)
        label(status + (" · " + device_name[:36] if device_name else ""),14,35, (111,231,178),True)
        label("F1 HUD    G fondo    M micrófono    D demo    C silencio    V voz normal    W susurro    +/- sensibilidad" if expression else "F1 HUD    G fondo    M micrófono    D demo    C calibrar    +/- sensibilidad",14,h-23, small=True)
        rect=pygame.Rect(14,h-70,max(110,w//4),11)
        pygame.draw.rect(screen,(63,56,83),rect,border_radius=5)
        pygame.draw.rect(screen,(235,99,201),pygame.Rect(rect.x,rect.y,max(0,int(rect.w*f.energy)),rect.h),border_radius=5)
        hz=f"{f.pitch:.0f} Hz" if f.voiced else "— Hz"
        label(f"Voz {f.rms:.3f}  |  {hz}  |  Ganancia {gain:.1f}  |  Umbral {gate:.3f}",
              rect.right+16,h-73,small=True)
        if expression is not None:
            colors={"silence":(175,173,197),"normal":(111,231,178),"whisper":(141,190,251),
                    "strong":(255,166,83),"sustained":(217,148,245)}
            label(expression.label,14,58,colors[expression.name])
            label(f"{expression.dbfs:.1f} dBFS | {expression.relative_db:+.1f} dB relativos | Graves {expression.low_fraction*100:.0f}% | {'CAL' if expression.calibrated else 'V: calibra'}",
                  14,h-47,small=True)
        if word_status:
            label(word_status,14,80,(180,210,252),True)
        if word_event:
            label(word_event,14,101,(245,188,225),True)
        if calibrating:
            label("Calibrando: guarda silencio 2 segundos",205,58,(250,206,97),True)
        elif voice_calibrating:
            label("Habla en tu tono normal durante 3 s",205,58,(250,206,97),True)
        elif whisper_calibrating:
            label("Susurra naturalmente durante 3 s",205,58,(250,206,97),True)
