"""Procedural rendering; source sprites are never swapped between poses."""
import math
import pygame


def cubic(p0, p1, p2, p3, n=12):
    for i in range(n+1):
        t=i/n; u=1-t
        yield tuple(u**3*a + 3*u*u*t*b + 3*u*t*t*c + t**3*d
                    for a,b,c,d in zip(p0,p1,p2,p3))


def rounded_w_mouth(width, height):
    """Continuous feline W lip path (two rounded lower lobes), antialiased."""
    aa=4
    surface=pygame.Surface(((width+4)*aa,(height+4)*aa),pygame.SRCALPHA)
    # Top edge is subtle; the bottom dips twice and rises at the center.
    # Even at wide openings the distinctive rounded W remains in the silhouette.
    segments=[((-1,-.25),(-.7,-.44),(-.34,-.47),(0,-.28)),
              ((0,-.28),(.34,-.47),(.7,-.44),(1,-.25)),
              ((1,-.25),(1,.28),(.83,.82),(.55,.82)),
              ((.55,.82),(.30,.82),(.24,.30),(0,.30)),
              ((0,.30),(-.24,.30),(-.30,.82),(-.55,.82)),
              ((-.55,.82),(-.83,.82),(-1,.28),(-1,-.25))]
    def mapped(p):
        x,y=p;return (round((2+(x+1)*width/2)*aa),round((2+(y+.5)*height/1.5)*aa))
    points=[mapped(p) for seg in segments for p in cubic(*seg)]
    pygame.draw.polygon(surface,(81,21,70),points)
    stroke=max(aa,round(1.6*aa))
    pygame.draw.lines(surface,(196,22,111),True,points,stroke)
    return pygame.transform.smoothscale(surface,(width+4,height+4))


class Renderer:
    def __init__(self, avatar):
        self.avatar = avatar
        self.rig = avatar.rig
        self._font = pygame.font.Font(None, 22)
        self._small = pygame.font.Font(None, 19)
        self.backgrounds = [(34, 30, 50), (0, 255, 0), (0, 0, 0), (245, 245, 248)]

    def draw(self, screen, pose, features, *, background=0, show_hud=True, status="", gain=1, gate=0,
             muted=False, device_name="", calibrating=False):
        screen.fill(self.backgrounds[background % len(self.backgrounds)])
        w, h = screen.get_size()
        # The rig scene fits in the window; measurements remain on the common
        # original registration canvas instead of arranging PNGs by dimensions.
        scene_h = max(100, h - 94) if show_hud else h
        scale = min(w/960, scene_h/540)
        registration = (w/2 - 279*scale, scene_h/2 - 252*scale)
        px, py = self.rig["head_pivot"]
        head_dx, head_dy = pose.x, pose.y

        def world(x, y, dx=0, dy=0, sx=1, sy=1):
            return (registration[0] + (px+(x-px)*sx+head_dx+dx)*scale,
                    registration[1] + (py+(y-py)*sy+head_dy+dy)*scale)

        def sprite(name, *, offset=(0,0), sx=None, sy=None, crop_y=1, pivot=None):
            part = self.avatar.parts[name]
            ix, iy = part.origin
            iw, ih = part.image.get_size()
            sx = pose.head_sx if sx is None else sx
            sy = pose.head_sy if sy is None else sy
            if pivot is not None:
                iy = pivot + (iy-pivot)*crop_y
            size = (max(1, round(iw*sx*scale)), max(1, round(ih*sy*crop_y*scale)))
            pos = world(ix, iy, *offset, sx, sy)
            img = pygame.transform.smoothscale(part.image, size)
            screen.blit(img, (round(pos[0]), round(pos[1])))

        def anchored(name, center_top, sx, sy):
            part = self.avatar.parts[name]
            iw, ih = part.image.get_size()
            img = pygame.transform.smoothscale(part.image, (max(1, round(iw*sx*scale)),
                                                           max(1, round(ih*sy*scale))))
            x, y = center_top
            screen.blit(img, (round(x-img.get_width()/2), round(y)))

        body_x, body_y = self.rig["body_anchor"]
        body_scale = self.rig["body_scale"]
        # The head and body share the actual neck pivot. The scarf is a child
        # of the torso, positioned in its local coordinates, not by screen.
        neck = world(body_x, body_y, sx=pose.head_sx, sy=pose.head_sy)
        body_sx, body_sy = body_scale*pose.body_sx, body_scale*pose.body_sy
        sprite("back_layer", offset=(pose.hair_lag-pose.x, 1.5*pose.voice), sx=pose.head_sx, sy=pose.head_sy)
        anchored("body", neck, body_sx, body_sy)
        ax, ay = self.rig["accessory_anchor"]
        scarf_scale = self.rig.get("accessory_scale",1.18)
        scarf_anchor = (neck[0]+(ax-body_x)*scale*pose.body_sx,
                        neck[1]+(ay-body_y)*scale*pose.body_sy)
        anchored("body_accessory", scarf_anchor, scarf_scale*pose.body_sx, scarf_scale*pose.body_sy)
        sprite("face")
        for eye, lash in (("eye_left", "eyebrow_left"), ("eye_right", "eyebrow_right")):
            pivot_x, pivot_y = self.rig["eye_pivots"][eye]
            # The so-called eyebrows in the original are upper lashes with a
            # white highlight. They must meet the compressed iris, not hover
            # above it as a separate expression layer during a blink.
            if pose.eye_open < 0.15:
                center = world(pivot_x, pivot_y, sx=pose.head_sx, sy=pose.head_sy)
                half = max(3, round(26*scale))
                pts = [(round(center[0]+x*half), round(center[1]+4*scale*(1-x*x)))
                       for x in (-1,-.75,-.5,-.25,0,.25,.5,.75,1)]
                pygame.draw.lines(screen, (55,23,93), False, pts, max(2, round(4*scale)))
            else:
                sprite(eye, crop_y=pose.eye_open, pivot=pivot_y)
                lp = self.avatar.parts[lash]
                lash_center = lp.origin[1]+lp.image.get_height()/2
                closure = 1-pose.eye_open
                sprite(lash, offset=(0,(pivot_y-lash_center)*closure+pose.brows*pose.eye_open),
                       crop_y=max(0.12,pose.eye_open), pivot=lash_center)
        mouth_x, mouth_y = self.rig["mouth_center"]
        if pose.mouth_open < 0.075:
            sprite("mouth")
        else:
            # The reference mouth is a rounded W, never a generic oval.
            # Its dimensions vary continuously with amplitude and brightness.
            cx, cy = world(mouth_x, mouth_y, sx=pose.head_sx, sy=pose.head_sy)
            mw = max(6, round((19 + 14*pose.mouth_wide + 4*pose.mouth_open)*scale))
            mh = max(4, round((2 + 21*pose.mouth_open)*scale))
            lip = rounded_w_mouth(mw,mh)
            pos=lip.get_rect(center=(round(cx),round(cy+mh*.19)))
            screen.blit(lip,pos)
            # Front hair occludes the face as in the supplied artwork.
        sprite("front_layer", offset=((pose.hair_lag-pose.x)*0.45, -0.8*pose.voice))
        # Actual eyebrows are the black arcs on the fringe in Felim's
        # reference. The source "eyebrow" PNGs are upper lashes/highlights;
        # keep those over the irises, and render these separate curves here.
        for curve in self.rig.get("brow_curves", {}).values():
            points = [world(x, y, dy=pose.brows*0.5, sx=pose.head_sx, sy=pose.head_sy)
                      for x,y in curve]
            points = [(round(x),round(y)) for x,y in points]
            width = max(2, round(6*scale))
            pygame.draw.lines(screen,(23,15,13),False,points,width)
            for pt in (points[0],points[-1]):
                pygame.draw.circle(screen,(23,15,13),pt,max(1,width//2))
        if show_hud:
            self.hud(screen, features, status, gain, gate, device_name, calibrating)

    def hud(self, screen, f, status, gain, gate, device_name, calibrating):
        w,h=screen.get_size()
        pane=pygame.Surface((w,94), pygame.SRCALPHA)
        pane.fill((22,18,34,230))
        screen.blit(pane,(0,h-94))
        def label(line,x,y,color=(229,221,247), small=False):
            screen.blit((self._small if small else self._font).render(line,True,color),(x,y))
        label("PTuber  /  Suki",14,12)
        label(status + (" · " + device_name[:36] if device_name else ""),14,35, (111,231,178),True)
        label("F1 HUD    G fondo    M micrófono    D demo    C calibrar    +/- sensibilidad",14,h-23, small=True)
        rect=pygame.Rect(14,h-70,max(110,w//4),11)
        pygame.draw.rect(screen,(63,56,83),rect,border_radius=5)
        pygame.draw.rect(screen,(235,99,201),pygame.Rect(rect.x,rect.y,max(0,int(rect.w*f.energy)),rect.h),border_radius=5)
        hz=f"{f.pitch:.0f} Hz" if f.voiced else "— Hz"
        label(f"Voz {f.rms:.3f}  |  {hz}  |  Ganancia {gain:.1f}  |  Umbral {gate:.3f}",
              rect.right+16,h-73,small=True)
        if calibrating:
            label("Calibrando: guarda silencio 2 segundos",14,58,(250,206,97),True)
