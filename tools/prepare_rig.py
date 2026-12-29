"""Generate tightly cropped parts and registration anchors from the original PNGs."""
from pathlib import Path
import json
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

ROOT = Path(__file__).resolve().parents[1]
AVATAR = ROOT / "assets" / "avatars" / "Suki"
NAMES = ("back_layer", "body", "body_accessory", "face", "eye_left", "eye_right",
         "eyebrow_left", "eyebrow_right", "mouth", "front_layer")

def prepare():
    pygame.display.init()
    pygame.display.set_mode((1, 1))
    target = AVATAR / "parts"
    target.mkdir(exist_ok=True)
    parts = {}
    for name in NAMES:
        surface = pygame.image.load(str(AVATAR / f"{name}.png")).convert_alpha()
        # Largest opaque island removes detached accidental brush marks. Keep a
        # one-pixel antialiasing fringe; never modify the original artwork.
        component = max(pygame.mask.from_surface(surface, 15).connected_components(),
                        key=lambda v: v.count())
        bounds = component.get_bounding_rects()[0].inflate(2, 2).clip(surface.get_rect())
        cropped = surface.subsurface(bounds).copy()
        # The two body sprites have independent coordinate spaces. The face
        # layers share the registration canvas; their origins remain intact.
        pygame.image.save(cropped, str(target / f"{name}.png"))
        parts[name] = {"file": f"parts/{name}.png",
                       "origin": [bounds.x, bounds.y],
                       "size": [bounds.w, bounds.h],
                       "original_size": list(surface.get_size())}
    rig = {
        "version": 1, "name": "Suki", "parts": parts,
        "head_pivot": [279, 312],
        "body_anchor": [279, 305],
        "body_scale": 1.55,
        "accessory_anchor": [279, 315],
        "accessory_scale": 1.18,
        "mouth_center": [264.5, 285],
        "brow_curves": {"left": [[178,157],[193,155],[210,154],[226,154]],
                        "right": [[316,159],[332,160],[350,162],[364,165]]},
        "eye_pivots": {"eye_left": [208.5, 246], "eye_right": [324.5, 253.5]},
        "notes": "Original PNGs untouched; cropped drawable pieces use source-canvas registration."
    }
    (AVATAR / "rig.json").write_text(json.dumps(rig, indent=2) + "\n", encoding="utf-8")
    pygame.display.quit()
    print(f"Created {len(parts)} cropped layers and rig.json")

if __name__ == "__main__":
    prepare()
