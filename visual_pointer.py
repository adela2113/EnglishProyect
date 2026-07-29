# visual_pointer.py
"""Puntero visual que sigue el dedo (o el mouse como respaldo)."""

import pygame

import config


class VisualPointer:
    def __init__(self, initial_x, initial_y, smoothing=0.35, fallback_to_mouse=True):
        self.smooth_pos = [initial_x, initial_y]
        self.smoothing = smoothing
        self.fallback_to_mouse = fallback_to_mouse

    def update_position(self, raw_pointer_pos):
        if raw_pointer_pos:
            self.smooth_pos[0] += (raw_pointer_pos[0] - self.smooth_pos[0]) * self.smoothing
            self.smooth_pos[1] += (raw_pointer_pos[1] - self.smooth_pos[1]) * self.smoothing
            return tuple(self.smooth_pos)

        if self.fallback_to_mouse:
            return pygame.mouse.get_pos()

        return None

    def draw(self, surface, pos):
        """Dibuja el puntero con un halo translucido vibrante (sin llegar
        a neon puro, para que combine con el resto de la paleta)."""
        if not pos:
            return
        x, y = int(pos[0]), int(pos[1])

        glow_surf = pygame.Surface((80, 80), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*config.COLOR_POINTER_GLOW, 45), (40, 40), 35)
        pygame.draw.circle(glow_surf, (*config.COLOR_POINTER_CORE, 90), (40, 40), 20)
        surface.blit(glow_surf, (x - 40, y - 40))

        pygame.draw.circle(surface, (255, 255, 255), (x, y), 10)
        pygame.draw.circle(surface, config.COLOR_POINTER_CORE, (x, y), 10, width=3)
