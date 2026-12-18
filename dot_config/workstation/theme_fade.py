"""Blend an in-memory view of the old desktop into the live Sway outputs."""

import os
import subprocess as sp
import time


def opacity(elapsed):
    t = max(0.0, min(1.0, elapsed / 0.42))
    return 1 - t * t * (3 - 2 * t)


def begin():
    if not (os.getenv("SWAYSOCK") and os.getenv("WAYLAND_DISPLAY")):
        return
    import select

    child = None
    try:
        child = sp.Popen(["/usr/bin/python3", __file__], stdin=sp.PIPE, stdout=sp.PIPE)
        if (
            select.select([child.stdout], [], [], 1.25)[0]
            and child.stdout.readline() == b"ready\n"
        ):
            return child
    except OSError:
        pass
    if child:
        child.kill()
        child.wait()


def show():
    import cairo
    import gi

    gi.require_version("Gtk", "3.0")
    gi.require_version("GtkLayerShell", "0.1")
    from io import BytesIO

    from gi.repository import Gdk, GLib, Gtk
    from gi.repository import GtkLayerShell as Layer
    from PIL import Image

    display = Gdk.Display.get_default()
    if not display or not Layer.is_supported():
        return
    monitors = [display.get_monitor(i) for i in range(display.get_n_monitors())]
    if not monitors:
        return
    frames = []
    for monitor in monitors:
        r = monitor.get_geometry()
        scale = monitor.get_scale_factor()
        data = sp.check_output(
            [
                "grim",
                "-s",
                str(scale),
                "-g",
                f"{r.x},{r.y} {r.width}x{r.height}",
                "-t",
                "ppm",
                "-",
            ],
            timeout=0.65,
        )
        with Image.open(BytesIO(data)) as im:
            buf = bytearray(im.convert("RGB").tobytes("raw", "BGRX"))
            surface = cairo.ImageSurface.create_for_data(
                buf, cairo.FORMAT_RGB24, *im.size
            )
            surface.set_device_scale(scale, scale)
            frames.append(surface)
    windows = []
    painted = set()
    start = None

    def draw(win, c, surface):
        c.set_operator(cairo.OPERATOR_SOURCE)
        c.set_source_surface(surface)
        if start is None:
            c.paint()
            if win not in painted:
                painted.add(win)
                if len(painted) == len(monitors):
                    GLib.timeout_add(32, ready)
        else:
            c.set_operator(cairo.OPERATOR_CLEAR)
            c.paint()
            c.set_operator(cairo.OPERATOR_OVER)
            c.paint_with_alpha(opacity(time.monotonic() - start))
        return True

    def tick(win, clock):
        if time.monotonic() - start >= 0.42:
            Gtk.main_quit()
            return False
        win.queue_draw()
        return True

    def fade():
        nonlocal start
        start = time.monotonic()
        for win in windows:
            win.add_tick_callback(tick)
        return False

    def release(*args):
        # Allow the menu to recolor and swaybg to submit its first frame.
        GLib.timeout_add(140, fade)
        return False

    def ready():
        print("ready", flush=True)
        GLib.io_add_watch(0, GLib.PRIORITY_DEFAULT, GLib.IO_HUP | GLib.IO_IN, release)
        return False

    for monitor, surface in zip(monitors, frames):
        win = Gtk.Window()
        windows.append(win)
        win.set_accept_focus(False)
        win.set_app_paintable(True)
        win.set_visual(win.get_screen().get_rgba_visual())
        Layer.init_for_window(win)
        Layer.set_namespace(win, "ws-theme-fade")
        Layer.set_monitor(win, monitor)
        Layer.set_keyboard_mode(win, Layer.KeyboardMode.NONE)
        Layer.set_layer(win, Layer.Layer.OVERLAY)
        Layer.set_exclusive_zone(win, -1)
        for edge in (
            Layer.Edge.LEFT,
            Layer.Edge.TOP,
            Layer.Edge.RIGHT,
            Layer.Edge.BOTTOM,
        ):
            Layer.set_anchor(win, edge, True)
        win.connect(
            "realize",
            lambda w: w.get_window().input_shape_combine_region(cairo.Region(), 0, 0),
        )
        win.connect("draw", draw, surface)
        win.show_all()
    GLib.timeout_add(3500, Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    show()
