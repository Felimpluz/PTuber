"""Author the optional clean Suki rig as vector layers and export its sprites.
Coordinates are traced/redrawn in the approved clean illustration's 1280px
design space. Original Suki PNGs are never opened or modified.
"""
import json,os
from io import BytesIO
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/avatars/SukiClean'
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'parts').mkdir(exist_ok=True)
(OUT/'vectors').mkdir(exist_ok=True)
purple="#4a126e"; black="#171014"
defs='''
<defs>
 <linearGradient id="hair" x1="0%" y1="0%" x2="45%" y2="100%"><stop offset="0" stop-color="#ffeb9a"/><stop offset=".64" stop-color="#f6da78"/><stop offset="1" stop-color="#ecd06b"/></linearGradient>
 <linearGradient id="left" x1="40%" y1="0%" x2="65%" y2="100%"><stop offset="0" stop-color="#f9e184" stop-opacity="0"/><stop offset=".30" stop-color="#f9e184" stop-opacity="0"/><stop offset=".58" stop-color="#f8dc7c" stop-opacity=".8"/><stop offset=".86" stop-color="#ff975a"/><stop offset="1" stop-color="#ff482e"/></linearGradient>
 <linearGradient id="right" x1="40%" y1="0%" x2="30%" y2="100%"><stop offset="0" stop-color="#f9df82" stop-opacity="0"/><stop offset=".30" stop-color="#f9df82" stop-opacity="0"/><stop offset=".58" stop-color="#f7dc7b" stop-opacity=".8"/><stop offset=".84" stop-color="#7ed3f3"/><stop offset="1" stop-color="#49afea"/></linearGradient>
 <linearGradient id="face" x1="0%" y1="0%" x2="0%" y2="100%"><stop offset="0" stop-color="#f2eaf8"/><stop offset=".30" stop-color="#fffdfd"/><stop offset="1" stop-color="#fcf8fb"/></linearGradient>
 <linearGradient id="dress" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0" stop-color="#a17ace"/><stop offset="1" stop-color="#7750a8"/></linearGradient>
 <linearGradient id="pink" x1="0%" y1="0%" x2="0%" y2="100%"><stop offset="0" stop-color="#ff6bd0"/><stop offset="1" stop-color="#ff3dbd"/></linearGradient>
</defs>'''
def path(d,fill,stroke=purple,sw=22):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"/>'
def circle(x,y,r,fill,stroke="none",sw=0):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
parts={}
# Full back hair: the unseen center is filled to prevent gaps on tilt.
parts['back_layer']=path("M205 350 C246 186 397 89 552 88 C602 87 639 99 661 116 C738 80 824 88 895 128 C1043 208 1093 376 1068 550 C1057 632 1026 689 1040 733 C1058 779 1116 832 1117 885 C1118 933 1082 980 1039 994 Q1020 999 1029 958 C1005 993 950 1013 896 1006 C823 1000 793 973 779 951 C738 986 670 993 614 981 C565 987 501 991 446 970 C397 1000 346 1014 286 1003 C246 995 225 976 221 950 Q221 993 195 981 C151 967 134 917 135 876 C140 812 193 749 208 706 C224 661 197 587 192 532 C184 469 188 400 205 350 Z","url(#hair)")
parts['back_layer']+=path("M149 872 C164 927 196 951 218 947 Q221 977 245 978 C303 1006 381 982 427 954 L442 969 C376 1008 297 1007 256 993 Q230 982 222 960 Q212 990 192 979 C161 962 144 925 149 872 Z","#e2b94b","none",0)
parts['back_layer']+=path("M792 953 C840 977 944 1009 1009 968 Q1016 959 1027 943 C1025 966 1021 979 1039 973 C1072 956 1095 925 1108 885 C1110 938 1079 977 1037 990 Q1020 1000 1029 958 C973 1020 860 1005 792 962 Z","#e2b94b","none",0)
parts['back_layer']+=path("M465 749 C442 801 423 875 438 967 M818 744 C825 819 813 891 817 964","none",purple,18)
# Face under the fringe with extra forehead coverage.
parts['face']=path("M347 437 C425 392 507 379 610 384 C737 388 816 402 869 466 L877 602 C879 727 841 771 742 792 C657 811 569 815 490 797 C387 775 344 735 341 647 Z","url(#face)")
# Eye iris and black lash are separate for eyelid animation.
for name,cx in (('eye_left',470),('eye_right',753)):
    parts[name]=f'<ellipse cx="{cx}" cy="651" rx="77" ry="90" fill="#d4057c"/><ellipse cx="{cx+2}" cy="674" rx="63" ry="61" fill="#ff42cb"/>'
def lashes(cx):
    return path(f"M{cx-99} 584 C{cx-83} 548 {cx-48} 531 {cx-4} 531 C{cx+47} 530 {cx+84} 553 {cx+91} 575 Q{cx+101} 598 {cx+82} 602 Q{cx+70} 605 {cx+54} 591 C{cx+26} 568 {cx-26} 565 {cx-62} 591 Q{cx-92} 617 {cx-99} 595 Z","#120d13","none",0)+circle(cx-24,548,28,"#7312a5")+circle(cx+20,547,28,"#7312a5")+circle(cx+0,525,30,"#7312a5")+circle(cx,562,17,"#fffdfd")
parts['eyebrow_left']=lashes(470)
parts['eyebrow_right']=lashes(753)
parts['mouth']=path("M592 722 Q604 734 614 726 Q626 736 640 722","none","#d31279",10)
# Triangular tunic with collar attachment and individually animated scarf.
parts['body']=path("M575 797 Q625 786 672 805 C710 825 738 880 765 939 Q800 1015 828 1091 Q844 1130 813 1136 Q625 1146 435 1136 Q403 1133 421 1090 C450 1032 483 966 514 899 C544 836 558 813 575 797 Z","url(#dress)",purple,25)
parts['body']+=path("M576 824 Q625 810 658 829 C678 853 696 891 708 929 Q665 908 647 868 Q615 835 581 869 L551 918 Z","#9365bd","none",0)
parts['body_accessory']=path("M609 815 Q625 806 643 822 C666 847 696 891 708 922 C723 956 689 970 669 950 C657 988 592 988 582 950 C559 972 530 953 543 924 C555 897 587 840 609 815 Z","url(#pink)",purple,20)
parts['body_accessory']+=circle(589,934,10,purple)+circle(666,934,10,purple)
# Scalp and front strands. The rooted portions cover the face edge.
parts['front_layer']=path("M209 350 C251 192 399 91 550 88 C604 88 643 101 661 116 C739 82 823 89 892 130 C1008 194 1062 341 1058 501 Q1059 582 1041 652 C1020 729 995 793 939 852 C902 890 852 917 795 923 Q758 931 770 905 C809 847 861 742 870 654 Q880 580 871 514 Q790 494 744 455 Q707 529 618 583 Q537 539 487 441 Q424 489 347 506 C338 599 341 667 365 743 Q386 815 425 898 Q434 921 409 914 C347 903 282 855 239 786 C190 706 179 612 186 529 C186 461 191 403 209 350 Z","url(#hair)")
# Independent colored tips fit the front strand boundaries.
parts['front_layer']+=path("M199 519 C194 613 216 714 254 785 C297 857 356 902 409 909 Q420 910 414 897 C371 802 345 729 339 660 Q332 584 342 513 C281 533 240 535 199 519 Z","url(#left)","none",0)
parts['front_layer']+=path("M746 452 Q797 492 872 514 C890 636 849 771 797 872 Q779 903 779 911 Q797 916 815 906 C860 883 894 858 915 829 C988 738 1017 599 987 474 Q972 414 942 367 Q920 394 887 420 Q809 468 746 452 Z","url(#right)","none",0)
# Deep-purple strand path restores the crisp boundary over color fill.
parts['front_layer']+=path("M812 199 C893 265 957 353 987 474 C1017 599 988 738 915 829 C875 880 824 917 789 922","none",purple,20)
parts['front_layer']+=path("M698 203 C752 255 761 348 738 435 Q711 512 617 582 Q537 532 488 441 Q422 491 348 508 C328 667 366 771 421 900 Q430 916 409 914 C347 899 289 852 242 783","none",purple,20)
# Restrained shadow on the central fringe and bubblegum marks.
parts['front_layer']+=path("M488 442 Q540 536 617 582 Q663 544 690 511 Q639 548 617 553 Q549 512 488 442 Z","#e6bd53","none",0)
parts['front_layer']+=path("M356 276 C365 222 414 215 453 238 Q532 269 646 265 C691 264 712 290 714 319 C717 351 694 373 650 373 C551 372 484 363 425 342 C379 329 353 307 356 276 Z","url(#pink)","none",0)
parts['front_layer']+=path("M763 303 C759 266 789 238 818 241 C851 245 873 270 873 309 C873 341 852 364 820 364 C790 362 767 340 763 303 Z","url(#pink)","none",0)
# The little dark dots are characteristic details from Felim's original.
for xy in [(333,217,8),(356,197,8),(681,179,9),(816,178,9)]:
    parts['front_layer']+=circle(*xy,purple)
# Flower (one attached accessory, not detached).
parts['front_layer']+=path("M233 361 C236 327 260 309 284 316 Q324 324 326 364 C365 357 388 381 384 411 Q379 447 346 450 Q370 482 348 510 C331 532 294 524 274 497 Q253 533 221 521 C191 510 190 477 208 452 Q173 454 163 425 C153 393 179 365 208 365 Z","#fffdfd",purple,21)

def mapxy(x,y): return [round(26.6+.405*x,2),round(5.6+.405*y,2)]
rig={"version":2,"name":"Suki (limpia)","parts":{},"head_pivot":mapxy(625,800),
     "body_anchor":mapxy(625,781),"body_scale":1.0,"accessory_anchor":mapxy(625,804),
     "accessory_scale":1.0,"mouth_center":mapxy(616,727),
     "blush_centers":[mapxy(409,742),mapxy(823,742)],
     "mouth_safe":[*mapxy(550,677),*mapxy(681,797)],
     "eye_pivots":{"eye_left":mapxy(470,651),"eye_right":mapxy(753,651)},
     "brow_curves":{"left":[mapxy(402,410),mapxy(437,404),mapxy(480,405),mapxy(514,407)],
                    "right":[mapxy(720,407),mapxy(758,405),mapxy(802,407),mapxy(845,413)]},
     "notes":"Clean version traced as vector layers from approved image; original Suki preserved."}
pygame.display.init();pygame.display.set_mode((1,1))
for name,content in parts.items():
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="1140" viewBox="0 0 570 570">{defs}<g transform="translate(26.6 5.6) scale(.405)">{content}</g></svg>'
    (OUT/'vectors'/f'{name}.svg').write_text(svg,encoding='utf8')
    surf=pygame.image.load(BytesIO(svg.encode()),name+'.svg').convert_alpha()
    surf=pygame.transform.smoothscale(surf,(570,570))
    bounds=surf.get_bounding_rect(min_alpha=1)
    crop=surf.subsurface(bounds).copy()
    pygame.image.save(crop,OUT/'parts'/f'{name}.png')
    rig["parts"][name]={"file":f"parts/{name}.png","origin":[0,0] if name in ('body','body_accessory') else [bounds.x,bounds.y],
                      "size":[bounds.width,bounds.height],"original_size":[570,570]}
(OUT/'rig.json').write_text(json.dumps(rig,indent=2,ensure_ascii=False)+"\n",encoding='utf8')
print("Exported",len(parts),"registered vector layers.")
