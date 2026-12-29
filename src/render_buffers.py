"""Small bounded reusable scaling buffers and a bottom-pinned torso mesh."""
from collections import OrderedDict
import math
import pygame

def memory_error(exc):
    return isinstance(exc,MemoryError) or (isinstance(exc,pygame.error) and "memory" in str(exc).lower())

class ScaleBuffers:
    """Scratch surfaces only: callers blit immediately, never retain the result."""
    def __init__(self,max_bytes=6*1024*1024,max_items=48):
        self.max_bytes=max_bytes;self.max_items=max_items;self.bytes=0
        self.buffers=OrderedDict()
    def clear(self):
        self.buffers.clear();self.bytes=0
    def scale(self,source,size,smooth=True):
        size=tuple(size)
        if source.get_size()==size:return source
        key=(size,source.get_masks(),source.get_bitsize())
        out=self.buffers.get(key)
        if out is None:
            cost=size[0]*size[1]*4
            if cost>self.max_bytes:
                return (pygame.transform.smoothscale if smooth else pygame.transform.scale)(source,size)
            while self.buffers and (len(self.buffers)>=self.max_items or self.bytes+cost>self.max_bytes):
                _,old=self.buffers.popitem(last=False)
                self.bytes-=old.get_pitch()*old.get_height()
            out=pygame.Surface(size,pygame.SRCALPHA,32,source.get_masks())
            self.buffers[key]=out
            self.bytes+=out.get_pitch()*out.get_height()
        else:self.buffers.move_to_end(key)
        return (pygame.transform.smoothscale if smooth else pygame.transform.scale)(source,size,out)

def upper_weight(t):
    """The lowest 32% is rigid; blend to full neck displacement at the top."""
    u=max(0.,min(1.,1-t/.68))
    return u*u*(3-2*u)

def torso_point(t,neutral,neck,length,stretch,tilt):
    x,y=neutral;nx,ny=neck
    w=upper_weight(t)
    rad=math.radians(tilt)
    return (x+w*(nx-x-math.sin(rad)*t*length),
            y+t*length+w*(ny-y+(stretch*math.cos(rad)-1)*t*length))

class TorsoMesh:
    def __init__(self):
        self.base=None;self.key=None
        self.strip_buffers=ScaleBuffers(max_bytes=256*1024,max_items=96)
    def clear(self):
        self.base=None;self.key=None;self.strip_buffers.clear()
    def draw(self,screen,texture,neutral,neck,scale,sx,sy,tilt,buffers,light=False):
        width=max(1,round(texture.get_width()*scale));height=max(1,round(texture.get_height()*scale))
        key=(id(texture),width,height)
        if self.key!=key:
            self.base=pygame.transform.smoothscale(texture,(width,height));self.key=key
        base=self.base
        # A contiguous stationary lower third, not a rigid rotation about neck.
        split=max(1,min(height,math.ceil(height*.68)))
        if split<height:
            screen.blit(base.subsurface((0,split,width,height-split)),
                        (round(neutral[0]-width/2),round(neutral[1]+split)))
        # Make the upper mesh deform in narrow, adjacent bands. Round shared
        # boundaries, preventing gaps between the strips.
        step=5 if light else 3
        for y in range(0,split,step):
            end=min(split,y+step)
            a,b=y/height,end/height
            mid=(a+b)/2
            x,_=torso_point(mid,neutral,neck,height,sy,tilt)
            _,y0=torso_point(a,neutral,neck,height,sy,tilt)
            _,y1=torso_point(b,neutral,neck,height,sy,tilt)
            y0,y1=round(y0),round(y1)
            if y1<=y0:continue
            ww=max(1,round(width*(1+(sx-1)*upper_weight(mid))))
            strip=base.subsurface((0,y,width,end-y))
            strip=self.strip_buffers.scale(strip,(ww,y1-y0),smooth=not light)
            screen.blit(strip,(round(x-ww/2),y0))
