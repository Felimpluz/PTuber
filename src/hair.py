"""Runtime secondary hair deformation. No source sprite is changed."""
import numpy as np
import pygame

PAD=32
def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3-2*t)

def hair_transform(y,top,height,sway,spread,lift,front=False):
    """Registration-space displacement. Roots stay stationary."""
    root=222 if front else 166
    tip=top+height
    weight=smooth((y-root)/max(1,tip-root))
    factor=.83 if front else 1.
    return sway*weight*factor,spread*weight*factor,-lift*weight*factor

class HairMesh:
    """Half-pixel stripe mesh: the upper scalp is rigid, lower strands
    use a smooth inverse y map and subpixel horizontal interpolation.
    Pygame's C scaler keeps CPU use modest on older streaming PCs.
    """
    def __init__(self,src,top,front=False):
        self.w,self.h=src.get_size();self.top=top;self.front=front
        self.cut=max(0,min(self.h,(222 if front else 166)-top))
        self.src=pygame.transform.smoothscale(src,(self.w*2,self.h*2))
        self.ys=np.arange(-1,self.h+1,dtype=np.float32)
        self.dest_y=np.arange(self.cut,self.h+PAD,dtype=np.float32)+.5
    def render(self,sway,spread,lift):
        w,h=self.w,self.h
        _,_,dy=hair_transform(self.ys+self.top,self.top,h,sway,spread,lift,self.front)
        sy=np.interp(self.dest_y,self.ys+dy,self.ys,left=-2,right=h+2)
        dx,ds,_=hair_transform(sy+self.top,self.top,h,sway,spread,lift,self.front)
        dst=pygame.Surface(((w+2*PAD)*2,(h+2*PAD)*2),pygame.SRCALPHA)
        if self.cut:
            dst.blit(self.src.subsurface((0,0,w*2,self.cut*2)),(PAD*2,PAD*2))
        for i,(y,shift,fan) in enumerate(zip(sy,dx,ds)):
            if not 0<=y<h:continue
            yy=min(h*2-2,max(0,round(y*2-1)))
            strip=self.src.subsurface((0,yy,w*2,2))
            ww=max(2,round((w+2*fan)*2))
            if ww!=w*2:strip=pygame.transform.smoothscale(strip,(ww,2))
            dst.blit(strip,(round((PAD+shift)*2+(w*2-ww)/2),(PAD+self.cut+i)*2))
        return pygame.transform.smoothscale(dst,(w+2*PAD,h+2*PAD))

def deform_hair(src,top,sway,spread,lift,front=False):
    return HairMesh(src,top,front).render(sway,spread,lift)
