"""Controllers turn input into an Intent. Humans and the AI use the same interface."""
import pygame

from fighter import Intent

# (left, right, down, up, punch, kick, throw, special) as pygame key codes
SCHEMES = {
    "solo": dict(left=(pygame.K_a, pygame.K_LEFT), right=(pygame.K_d, pygame.K_RIGHT),
                 down=(pygame.K_s, pygame.K_DOWN), up=(pygame.K_w, pygame.K_UP, pygame.K_SPACE),
                 punch=(pygame.K_j,), kick=(pygame.K_k,), throw=(pygame.K_l,), special=(pygame.K_i,)),
    "p1": dict(left=(pygame.K_a,), right=(pygame.K_d,), down=(pygame.K_s,), up=(pygame.K_w,),
               punch=(pygame.K_j,), kick=(pygame.K_k,), throw=(pygame.K_l,), special=(pygame.K_i,)),
    "p2": dict(left=(pygame.K_LEFT,), right=(pygame.K_RIGHT,), down=(pygame.K_DOWN,), up=(pygame.K_UP,),
               punch=(pygame.K_COMMA,), kick=(pygame.K_PERIOD,), throw=(pygame.K_SLASH,),
               special=(pygame.K_SEMICOLON,)),
}


class KeyboardController:
    human = True

    def __init__(self, scheme="solo"):
        self.keys = SCHEMES[scheme]
        self.held = set()
        self.pending = []
        self.jump = False

    def key_down(self, key, press_time):
        """Returns True if this controller uses the key."""
        for button in ("punch", "kick", "throw", "special"):
            if key in self.keys[button]:
                self.pending.append((button, press_time))
                return True
        if key in self.keys["up"]:
            self.jump = True
        if any(key in self.keys[d] for d in ("left", "right", "down", "up")):
            self.held.add(key)
            return True
        return False

    def key_up(self, key):
        self.held.discard(key)

    def read(self, fighter, opponent, match):
        right = any(k in self.held for k in self.keys["right"])
        left = any(k in self.held for k in self.keys["left"])
        intent = Intent(dx=(1 if right else 0) - (1 if left else 0),
                        down=any(k in self.held for k in self.keys["down"]),
                        jump=self.jump, buttons=self.pending)
        self.pending, self.jump = [], False
        return intent
