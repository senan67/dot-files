"""A lively, theme-colored ASCII Pac-Man arcade screensaver."""

from datetime import datetime
from functools import lru_cache

import cairo


MAZE = (
    "#############################",
    "#............##.............#",
    "#.####.#####.##.#####.####..#",
    "#o####.#####.##.#####.####.o#",
    "#...........................#",
    "#.####.##.########.##.####..#",
    "#......##....##....##.......#",
    "######.##### ## #####.########",
    "     #.##### ## #####.#        ",
    "     #.##          ##.#        ",
    "     #.## ###GG### ##.#        ",
    "######.## #      # ##.########",
    "      .   #      #   .         ",
    "######.## #      # ##.########",
    "     #.## ######## ##.#        ",
    "     #.##          ##.#        ",
    "     #.## ######## ##.#        ",
    "######.## ######## ##.########",
    "#............##.............#",
    "#.####.#####.##.#####.####..#",
    "#o..##................##..o.#",
    "###.##.##.########.##.##.####",
    "#......##....##....##.......#",
    "#.##########.##.##########...#",
    "#...........................#",
    "#############################",
)
MAZE_WIDTH = max(map(len, MAZE))


def arcade_route():
    """Precompute a connected arcade walk through every pellet corridor."""
    open_cells = {
        (row, col)
        for row, line in enumerate(MAZE)
        for col, char in enumerate(line)
        if char in ".o"
    }
    route = []

    def visit(cell, seen):
        seen.add(cell)
        route.append(cell)
        row, col = cell
        for neighbor in ((row, col + 1), (row + 1, col), (row, col - 1), (row - 1, col)):
            if neighbor in open_cells and neighbor not in seen:
                visit(neighbor, seen)
                route.append(cell)

    visit(min(open_cells), set())
    return tuple(route)


ROUTE = arcade_route()


def rgb(value):
    return tuple(channel / 255 for channel in bytes.fromhex(value.lstrip("#")))


@lru_cache(maxsize=6)
def backdrop(w, h, bg_hex, accent_hex, fg_hex, ghost_hex, font):
    """Rasterize the still maze once; animate only actors and the arcade HUD."""
    bg, accent, fg, ghost = map(rgb, (bg_hex, accent_hex, fg_hex, ghost_hex))
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    art = cairo.Context(surface)
    art.set_source_rgb(*bg)
    art.paint()
    art.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    art.set_font_size(100)
    cell_w = art.text_extents("M")[4]
    size = max(1, 100 * min((w * 0.84) / (MAZE_WIDTH * cell_w), (h * 0.67) / (len(MAZE) * 135)))
    art.set_font_size(size)
    cell_w = art.text_extents("M")[4]
    cell_h = 1.35 * size
    left = (w - MAZE_WIDTH * cell_w) / 2
    top = (h - len(MAZE) * cell_h) / 2 + size

    for row, line in enumerate(MAZE):
        for col, char in enumerate(line):
            if char == "#":
                color, glyph = accent, "#"
            elif char == ".":
                color, glyph = fg, "."
            elif char == "o":
                color, glyph = fg, "O"
            elif char == "G":
                color, glyph = ghost, "M"
            else:
                continue
            art.set_source_rgb(*color)
            art.move_to(left + col * cell_w, top + row * cell_h)
            art.show_text(glyph)

    # The title is part of the cached backdrop. The changing game HUD is drawn
    # separately so the clock and score stay crisp without repainting the maze.
    art.set_font_size(max(18, size * 0.9))
    art.set_source_rgb(*accent)
    title = "PAC-MAN   /   ASCII ARCADE"
    art.move_to((w - art.text_extents(title)[4]) / 2, size * 1.45)
    art.show_text(title)
    return surface, (left, top, cell_w, cell_h, size), (bg, accent, fg, ghost)


def lane_position(t, low, high, speed, phase=0):
    span = high - low
    distance = (t * speed + phase) % (span * 2)
    return (low + distance if distance <= span else high - (distance - span)), distance <= span


def paint(ctx, w, h, palette, font, t):
    bg_hex, accent_hex, fg_hex, ghost_hex = (
        palette["bg"], palette["accent"], palette["fg"], palette["secondary"]
    )
    surface, (left, top, cell_w, cell_h, size), (bg, accent, fg, ghost) = backdrop(
        w, h, bg_hex, accent_hex, fg_hex, ghost_hex, font
    )
    ctx.set_source_surface(surface, 0, 0)
    ctx.paint()

    # Pac-Man walks the connected corridors, clearing pellets as he goes.
    pace = t * 5.0
    step = int(pace) % len(ROUTE)
    fraction = pace - int(pace)
    row0, col0 = ROUTE[step]
    row1, col1 = ROUTE[(step + 1) % len(ROUTE)]
    pac_row = row0 + (row1 - row0) * fraction
    pac_col = col0 + (col1 - col0) * fraction
    eaten = set(ROUTE[: step + 1])
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ctx.set_source_rgb(*bg)
    for row, col in eaten:
        if MAZE[row][col] in ".o":
            ctx.rectangle(
                left + col * cell_w,
                top + row * cell_h - size,
                cell_w,
                cell_h,
            )
    ctx.set_source_rgb(*bg)
    ctx.fill()

    # Four ghosts pursue Pac-Man along the maze's valid connected paths.
    ghost_colors = (accent, ghost, fg, accent)
    ghost_offsets = (22, 53, 91, 137)
    for index, offset in enumerate(ghost_offsets):
        ghost_progress = (pace - offset) % len(ROUTE)
        ghost_step = int(ghost_progress)
        ghost_fraction = ghost_progress - ghost_step
        gr0, gc0 = ROUTE[ghost_step]
        gr1, gc1 = ROUTE[(ghost_step + 1) % len(ROUTE)]
        row = gr0 + (gr1 - gr0) * ghost_fraction
        col = gc0 + (gc1 - gc0) * ghost_fraction
        glyph = "M" if int(t * 3 + index) % 2 else "W"
        ctx.set_source_rgb(*ghost_colors[index])
        ctx.move_to(left + col * cell_w, top + row * cell_h)
        ctx.show_text(glyph)

    # Chomp orientation follows Pac-Man's current path segment.
    ctx.set_source_rgb(*fg)
    if int(t * 7) % 2:
        mouth = ">" if col1 > col0 else "<" if col1 < col0 else "v" if row1 > row0 else "^"
    else:
        mouth = "C"
    ctx.move_to(left + pac_col * cell_w, top + pac_row * cell_h)
    ctx.show_text(mouth)

    # A twinkling bonus fruit and power-up message give the idle scene an arcade beat.
    if int(t * 2) % 2:
        ctx.set_source_rgb(*accent)
        ctx.move_to(left + (MAZE_WIDTH - 3) * cell_w, top + 4 * cell_h)
        ctx.show_text("CH")
    beat = t % 24
    if t < 3 or beat < 2.8:
        message = "READY!" if t < 3 else "POWER PELLET!   +500"
        ctx.set_font_size(max(18, size * 0.62))
        text_width = ctx.text_extents(message)[4]
        box_w, box_h = text_width + 44, size * 1.8
        x, y = (w - box_w) / 2, h * 0.43
        ctx.set_source_rgba(*bg, 0.94)
        ctx.rectangle(x, y, box_w, box_h)
        ctx.fill_preserve()
        ctx.set_source_rgb(*accent)
        ctx.set_line_width(2)
        ctx.stroke()
        ctx.move_to(x + 22, y + box_h * 0.68)
        ctx.show_text(message)

    # Persistent scoreboard and live local clock.
    hud_y = size * 2.65
    ctx.set_font_size(max(16, size * 0.58))
    ctx.set_source_rgb(*fg)
    score = (step * 10 + int(t // 24) * 500) % 100000
    score_label = f"1UP {score:05d}"
    high_label = "HIGH 08600"
    lives_label = "LIVES <3 <3 <3"
    ctx.move_to(left, hud_y)
    ctx.show_text(score_label)
    ctx.move_to(w - left - ctx.text_extents(lives_label)[4], hud_y)
    ctx.show_text(lives_label)
    ctx.move_to((w - ctx.text_extents(high_label)[4]) / 2, hud_y + size * 0.95)
    ctx.show_text(high_label)
    clock = datetime.now().strftime("%a %d %b   %H:%M:%S")
    clock_width = ctx.text_extents(clock)[4]
    ctx.move_to(w - left - clock_width, h - 14)
    ctx.set_source_rgb(*accent)
    ctx.show_text(clock)

    footer = "INSERT COIN"
    ctx.set_font_size(max(13, size * 0.36))
    footer_width = ctx.text_extents(footer)[4]
    ctx.set_source_rgb(*ghost)
    ctx.move_to(left, h - 14)
    ctx.show_text(footer)
