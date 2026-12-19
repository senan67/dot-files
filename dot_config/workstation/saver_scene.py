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
    art.set_font_size(max(15, size * 0.78))
    art.set_source_rgb(*accent)
    title = "PAC-MAN   /   ASCII ARCADE"
    art.move_to((w - art.text_extents(title)[4]) / 2, top - cell_h)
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

    # Clear the crumbs Pac-Man has eaten on the lower track until he loops back.
    lane_row = 24
    lane_low, lane_high = 1, len(MAZE[lane_row]) - 2
    pac_col, moving_right = lane_position(t, lane_low, lane_high, 4.2)
    eaten_edge = int(pac_col)
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ctx.set_source_rgb(*bg)
    for col in range(lane_low, lane_high + 1):
        if (moving_right and col < eaten_edge) or (not moving_right and col > eaten_edge):
            ctx.rectangle(
                left + col * cell_w,
                top + lane_row * cell_h - size,
                cell_w,
                cell_h,
            )
    ctx.set_source_rgb(*bg)
    ctx.fill()

    # Four ghosts roam separate corridors and change direction at the ends.
    ghost_lanes = ((4, 3.0, 0), (20, 2.4, 0), (4, 3.6, 13), (20, 2.8, 7))
    ghost_colors = (accent, ghost, fg, accent)
    for index, (row, speed, offset) in enumerate(ghost_lanes):
        lo, hi = (1, len(MAZE[row]) - 2) if row == 4 else (6, len(MAZE[row]) - 8)
        col, _ = lane_position(t, lo, hi, speed, offset)
        glyph = "M" if int(t * 3 + index) % 2 else "W"
        ctx.set_source_rgb(*ghost_colors[index])
        ctx.move_to(left + col * cell_w, top + row * cell_h)
        ctx.show_text(glyph)

    # Pac-Man chomps back and forth, visibly following the maze's long corridor.
    ctx.set_source_rgb(*fg)
    ctx.move_to(left + pac_col * cell_w, top + lane_row * cell_h)
    ctx.show_text("C" if int(t * 7) % 2 else (">" if moving_right else "<"))

    # A twinkling bonus fruit and power-up message give the idle scene an arcade beat.
    if int(t * 2) % 2:
        ctx.set_source_rgb(*accent)
        ctx.move_to(left + (MAZE_WIDTH // 2) * cell_w, top + 4 * cell_h)
        ctx.show_text("*")
    beat = t % 24
    if beat < 2.8:
        message = "POWER PELLET!   +500"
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
    hud_y = max(32, top - cell_h * 1.48)
    ctx.set_font_size(max(15, size * 0.43))
    ctx.set_source_rgb(*fg)
    score = int(t * 57) % 100000
    ctx.move_to(left, hud_y)
    ctx.show_text(f"SCORE {score:05d}    HIGH 08600    LIVES <3 <3 <3")
    clock = datetime.now().strftime("%a %d %b   %H:%M:%S")
    clock_width = ctx.text_extents(clock)[4]
    ctx.move_to(w - left - clock_width, hud_y)
    ctx.set_source_rgb(*accent)
    ctx.show_text(clock)

    footer = "INSERT COIN     /     PRESS ANY KEY TO RETURN"
    ctx.set_font_size(max(13, size * 0.36))
    footer_width = ctx.text_extents(footer)[4]
    ctx.set_source_rgb(*ghost)
    ctx.move_to((w - footer_width) / 2, min(h - 18, top + len(MAZE) * cell_h + size * 1.22))
    ctx.show_text(footer)
