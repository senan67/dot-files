"""Animated, theme-colored ASCII Pac-Man screensaver."""

import cairo
from datetime import datetime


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


def paint(ctx, w, h, palette, font, t):
    bg, accent, fg, ghost = map(
        rgb, (palette["bg"], palette["accent"], palette["fg"], palette["secondary"])
    )
    ctx.set_source_rgb(*bg)
    ctx.paint()

    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(100)
    cell_w = ctx.text_extents("M")[4]
    cell_h = 1.35 * 100
    scale = min((w * 0.82) / (MAZE_WIDTH * cell_w), (h * 0.72) / (len(MAZE) * cell_h))
    size = max(1, 100 * scale)
    ctx.set_font_size(size)
    cell_w = ctx.text_extents("M")[4]
    cell_h = 1.35 * size
    left = (w - MAZE_WIDTH * cell_w) / 2
    top = (h - len(MAZE) * cell_h) / 2 + size

    # Maze outline and pellets use separate theme roles for clear contrast.
    for row, line in enumerate(MAZE):
        for col, char in enumerate(line):
            if char == "#":
                color, glyph = accent, "#"
            elif char == ".":
                color, glyph = fg, "."
            elif char == "o":
                color, glyph = fg, "o"
            elif char == "G":
                color, glyph = ghost, "M"
            else:
                continue
            ctx.set_source_rgb(*color)
            ctx.move_to(left + col * cell_w, top + row * cell_h)
            ctx.show_text(glyph)

    # Pac-Man follows the lower corridor and chomps as he moves.
    lane_y = top + 24 * cell_h
    lane_start = left + 2 * cell_w
    lane_end = left + (MAZE_WIDTH - 3) * cell_w
    phase = (t * 2.8) % 2
    x = lane_start + (lane_end - lane_start) * (phase if phase < 1 else 2 - phase)
    mouth = "C" if int(t * 8) % 2 else "<"
    ctx.set_source_rgb(*fg)
    ctx.move_to(x, lane_y)
    ctx.show_text(mouth)

    # A clear clock makes this useful as an idle display as well as an animation.
    ctx.set_font_size(max(18, size * 0.62))
    ctx.set_source_rgb(*fg)
    clock = datetime.now().strftime("%a  %H:%M")
    clock_width = ctx.text_extents(clock)[4]
    ctx.move_to((w - clock_width) / 2, top + len(MAZE) * cell_h + size * 1.2)
    ctx.show_text(clock)

    # A small blinking game title keeps the saver recognizable at a glance.
    ctx.set_font_size(max(12, size * 0.8))
    ctx.set_source_rgb(*accent)
    title = "PAC-MAN"
    title_width = ctx.text_extents(title)[4]
    ctx.move_to((w - title_width) / 2, top - cell_h)
    ctx.show_text(title)
