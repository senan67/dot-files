"""Preview output scaling and automatically undo an unconfirmed change."""

import json
import subprocess as sp


class ScalePreview:
    def __init__(self):
        self.pending = None
        self.generation = 0

    def preview(self, value):
        from gi.repository import GLib

        if value not in (1, 1.25, 1.5, 1.75, 2):
            raise ValueError("Unsupported scale")
        self.revert()
        outputs = json.loads(sp.check_output(["swaymsg", "-rt", "get_outputs"]))
        output = next(o for o in outputs if o.get("focused"))
        self.pending = (output["name"], output["scale"])
        self.generation += 1
        generation = self.generation
        sp.run(["swaymsg", "output", output["name"], "scale", str(value)], check=True)

        def expire():
            if self.generation == generation:
                self.revert()
            return False

        GLib.timeout_add_seconds(12, expire)

    def keep(self):
        self.pending = None
        self.generation += 1

    def revert(self):
        if self.pending:
            name, scale = self.pending
            sp.run(["swaymsg", "output", name, "scale", str(scale)], check=True)
            self.pending = None
        self.generation += 1
