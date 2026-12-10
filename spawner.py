"""Spawner: the music decides when Glitches spawn (slide 9, "the setlist")."""
import random

import settings
from glitches import KINDS


class Spawner:
    def __init__(self):
        self.index = -1

    def section_at(self, t):
        current = 0
        for i, sec in enumerate(settings.SECTIONS):
            if t >= sec[0]:
                current = i
        return current

    def on_beat(self, beat, game):
        t = beat * game.clock.spb
        i = self.section_at(t)
        start, name, subtitle, kinds, every, count = settings.SECTIONS[i]
        if i != self.index:                       # new part of the song
            self.index = i
            game.banner(name, subtitle)
            if name == "THE DROP":
                game.spawn_boss()
        if not kinds or not every or beat % every:
            return
        for _ in range(count):
            if len(game.glitches) >= settings.MAX_GLITCHES:
                return
            self.spawn(random.choice(kinds), game)

    def spawn(self, kind, game):
        # spawn on the side farther from the fighter, so it's never a cheap hit
        far_right = game.fighter.actor.x < settings.WIDTH / 2
        x = random.randint(settings.WIDTH - 90, settings.WIDTH - 30) if far_right else random.randint(30, 90)
        glitch = KINDS[kind](x)
        game.glitches.append(glitch)
        game.effects.burst(glitch.actor.center, glitch.colour, n=10, speed=160)
        game.play("spawn")
