"""Load cropped layers and keep their common registration coordinates."""
from dataclasses import dataclass
import json
from pathlib import Path
import pygame


@dataclass
class Part:
    image: pygame.Surface
    origin: tuple[int, int]


class Avatar:
    def __init__(self, directory):
        self.root = Path(directory)
        self.rig = json.loads((self.root/"rig.json").read_text(encoding="utf-8"))
        self.parts = {}
        for name, entry in self.rig["parts"].items():
            image = pygame.image.load(str(self.root/entry["file"])).convert_alpha()
            if list(image.get_size()) != entry["size"]:
                raise ValueError(f"Dimensiones inesperadas: {name}")
            self.parts[name] = Part(image, tuple(entry["origin"]))
