"""Optional runtime material lighting and edge finish on original rig layers."""
import pygame
import numpy as np

def lit_variant(name,original):
    """Cache a shaded display surface without changing the source PNG."""
    base=original.copy()
    rgb=pygame.surfarray.array3d(base).astype(np.float32)
    alpha=pygame.surfarray.array_alpha(base).astype(np.float32)
    w,h=original.get_size()
    x=np.linspace(0,1,w)[:,None]; y=np.linspace(0,1,h)[None,:]
    top_light=np.exp(-((x-.30)/.34)**2-((y-.18)/.38)**2)
    side_shadow=(.15+.85*y)*(.35+.65*x)
    # Preserve the dark violet outlines and color markings.
    rr,gg,bb=rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
    if name in ("front_layer","back_layer"):
        gold=(rr>145)&(gg>128)&(rr-gg<65)&(gg-bb>22)
        highlight=top_light*(.16 if name=="front_layer" else .10)
        shade=side_shadow*(.34 if name=="back_layer" else .27)
        # A second warm shadow under the fringe, not over the gradients.
        shade+=.10*np.exp(-((x-.63)/.32)**2-((y-.49)/.26)**2)
        mask=gold.astype(np.float32)
        rgb=rgb*(1-(shade*mask)[:,:,None])+np.array([166,120,81],dtype=np.float32)*(shade*mask)[:,:,None]
        rgb=rgb*(1-(highlight*mask)[:,:,None])+np.array([255,249,208],dtype=np.float32)*(highlight*mask)[:,:,None]
    elif name=="face":
        fill=(rr>200)&(gg>190)&(bb>200)
        shadow=(.035+.075*y+.13*np.exp(-((y-.08)/.18)**2)) * fill
        rgb=rgb*(1-shadow[:,:,None])+np.array([188,160,213],dtype=np.float32)*shadow[:,:,None]
    elif name=="body":
        fill=(rr>80)&(bb>100)&(gg>60)&(gg<140)
        light=.17*top_light*fill; shadow=.22*side_shadow*fill
        rgb=rgb*(1-light[:,:,None])+np.array([197,175,235],dtype=np.float32)*light[:,:,None]
        rgb=rgb*(1-shadow[:,:,None])+np.array([75,49,132],dtype=np.float32)*shadow[:,:,None]
    elif name=="body_accessory":
        fill=(rr>150)&(bb>95)&(gg<175)
        light=.13*top_light*fill;shadow=.14*y*fill
        rgb=rgb*(1-light[:,:,None])+np.array([255,190,242],dtype=np.float32)*light[:,:,None]
        rgb=rgb*(1-shadow[:,:,None])+np.array([169,38,143],dtype=np.float32)*shadow[:,:,None]
    # Keep the characteristic purple line art; a small contrast adjustment
    # gives the outlines a cleaner edge against the shaded fills.
    purple=(rr<120)&(gg<65)&(bb>rr+15)&(alpha>200)
    rgb=rgb*(1-.055*purple[:,:,None])
    # Smooth high-contrast silhouette and line edges at subpixel scale. Use
    # premultiplied color, so transparent edges never produce black fringes.
    rgba=np.clip(rgb,0,255)*alpha[:,:,None]/255.
    a=alpha
    packed=np.concatenate([rgba,a[:,:,None]],axis=2)
    padded=np.pad(packed,((1,1),(1,1),(0,0)),mode="edge")
    blurred=(padded[:-2,1:-1]+padded[2:,1:-1]+padded[1:-1,:-2]+padded[1:-1,2:])/4
    # A light filter (12%) softens pixel stair steps without blurring the art.
    packed=.88*packed+.12*blurred
    aa=packed[:,:,3]
    color=np.clip(packed[:,:,:3]*255/np.maximum(aa[:,:,None],1e-6),0,255).astype(np.uint8)
    pygame.surfarray.blit_array(base,color)
    p=pygame.surfarray.pixels_alpha(base)
    p[:]=np.clip(aa,0,255).astype(np.uint8);del p
    return base
