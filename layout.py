import pygame

def measure_layout(font, words, max_width, word_spacing=10):
    """Calcula posiciones relativas (origen 0,0) y la altura total ocupada."""
    line_height = font.get_height() + 16
    x, y = 0, 0
    layout = []
    for word in words:
        w, h = font.size(word)
        if x > 0 and x + w > max_width:
            x = 0
            y += line_height
        layout.append({"word": word, "rect": pygame.Rect(x, y, w, h)})
        x += w + word_spacing
    total_height = y + line_height
    return layout, total_height


def fit_paragraph_font(paragraph, max_width, max_height, font_name, word_min_size, word_max_size):
    """Encuentra automaticamente el tamano de letra mas grande que cabe en el panel."""
    words = paragraph.split()
    for size in range(word_max_size, word_min_size - 1, -1):
        font = pygame.font.SysFont(font_name, size)
        layout, total_height = measure_layout(font, words, max_width)
        if total_height <= max_height:
            return font, layout
    font = pygame.font.SysFont(font_name, word_min_size)
    layout, _ = measure_layout(font, words, max_width)
    return font, layout


def offset_layout(layout, dx, dy):
    for item in layout:
        item["rect"].move_ip(dx, dy)
    return layout