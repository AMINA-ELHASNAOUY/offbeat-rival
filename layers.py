"""Bring the beat back: the song is split into stems that fade in with your combo.

Neon City lost its music. At combo 0 you only hear the drums; the bass returns
at combo 10 and the lead melody at 25. Miss, and the city goes quiet again.
All stems start in the same frame, so they stay locked together.
"""
from pgzero.loaders import sounds

import settings


class Layers:
    def __init__(self):
        self.names = [name for name, _, _ in settings.LAYERS]
        self.need = {name: combo for name, _, combo in settings.LAYERS}
        self.sounds = {name: getattr(sounds, file) for name, file, _ in settings.LAYERS}
        self.volume = {}
        self.target = {}

    def start(self):
        for name in self.names:
            self.volume[name] = self.target[name] = 1.0 if self.need[name] == 0 else 0.0
            self.sounds[name].stop()
            self.sounds[name].set_volume(self.volume[name])
        for name in self.names:          # start together, after volumes are set; loop for long matches
            self.sounds[name].play(loops=-1)

    def stop(self):
        for snd in self.sounds.values():
            snd.stop()

    def set_combo(self, combo, flex=False):
        for name in self.names:
            self.target[name] = 1.0 if flex or combo >= self.need[name] else 0.0

    def is_on(self, name):
        return self.target.get(name, 0) > 0

    def update(self, dt):
        step = settings.LAYER_FADE * dt
        for name in self.names:
            v, goal = self.volume[name], self.target[name]
            if v != goal:
                v = min(goal, v + step) if goal > v else max(goal, v - step)
                self.volume[name] = v
                self.sounds[name].set_volume(v)
