"""Offline instrumental sequencer with a bounded, two-tune lookahead."""

import math
import os
import socket
import tempfile
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

styles = {"Lo-fi": (74, 88), "Ambient": (58, 70), "Synthwave": (98, 116)}
rate = 24000


def render(folder, style, number, seed):
    rng = np.random.default_rng(seed)
    bpm = int(rng.integers(*styles[style]))
    beat = 60 / bpm
    root = int(rng.choice([45, 47, 48, 50, 52, 53, 55]))
    key = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"][root % 12]
    chords = [
        (0, 3, 7, 10, 14),
        (-4, 0, 3, 7, 10),
        (-2, 2, 5, 9, 12),
        (-5, -2, 2, 5, 9),
        (3, 7, 10, 14, 17),
    ]
    prog = rng.choice([[0, 1, 4, 2], [0, 3, 1, 2], [1, 2, 0, 3], [0, 4, 3, 1]])
    bars = 56
    track = np.zeros(round(rate * beat * 4 * bars), np.float32)
    ambient = style == "Ambient"
    synth = style == "Synthwave"
    cache = {}

    def note(at, midi, duration, gain, voice):
        idx = (midi, duration, voice)
        if idx not in cache:
            t = np.arange(int(rate * duration * beat), dtype=np.float32) / rate
            p = t * (math.tau * 440 * 2 ** ((midi - 69) / 12))
            env = np.minimum(1, t / (0.28 if ambient else 0.012)) * np.minimum(
                1, (t[-1] - t) / 0.08
            )
            tone = np.sin(p) + 0.25 * np.sin(p * 2.002) + 0.12 * np.sin(p * 3.001)
            if voice == "keys":
                tone += 0.36 * np.sin(p * 1.004 + 0.9 * np.sin(2 * p) * np.exp(-4 * t))
                if synth:
                    tone += 0.22 * np.sin(4 * p) + 0.16 * np.sin(5 * p)
            cache[idx] = (
                tone
                * env
                * np.exp(-t * (0.45 if ambient else 1.35 if voice == "keys" else 0.7))
            )
        add(at, cache[idx], gain)

    def add(at, sound, gain):
        i = int(at * beat * rate)
        y = track[i : i + len(sound)]
        y += gain * sound[: len(y)]

    t = np.arange(rate // 2) / rate
    noise = rng.standard_normal(len(t))
    kick = np.sin(math.tau * (50 * t + 3.8 * (1 - np.exp(-39 * t)))) * np.exp(-10 * t)
    hat = np.diff(noise, prepend=0) * np.exp(-50 * t)
    snare = (0.45 * noise + np.sin(1170 * t)) * np.exp(-18 * t)
    motif = rng.integers(1, 5, 8)
    for bar in range(bars):
        a = 4 * bar
        chord = chords[prog[bar % 4]]
        for j, n in enumerate(chord):
            note(a + j * 0.018, root + n + 12, 5, 0.085, "keys")
        if 4 <= bar < 52:
            for off in [0, 1, 2, 3] if synth else [0, 2.55]:
                note(a + off, root + chord[0] - 12, 1 if synth else 1.6, 0.22, "bass")
            if not ambient and bar not in range(24, 28):
                for off in (
                    [0, 1, 2, 3] if synth else [0, 2.55] if bar % 2 else [0, 1.6, 2]
                ):
                    add(a + off, kick, 0.4)
                for off in [1.02, 3.02]:
                    add(a + off, snare, 0.12)
                for j in range(8):
                    add(
                        a + j * 0.5 + (0.06 if j % 2 and not synth else 0),
                        hat,
                        0.024 if j % 2 else 0.012,
                    )
        if bar % 8 < 6 and bar >= 2:
            for j in range(8):
                if not synth and rng.random() < 0.58:
                    continue
                pitch = root + 24 + chord[motif[(j + bar % 2) % 8]]
                at = a + j * 0.5 + (0.05 if j % 2 else 0)
                note(at, pitch, 1.6, 0.067, "keys")
                note(at + 0.75, pitch, 1.6, 0.023, "keys")
        if bar % 8 == 7:
            rng.shuffle(motif)
    fade = rate * 2
    track[:fade] *= np.linspace(0, 1, fade)
    track[-fade:] *= np.linspace(1, 0, fade)
    audio = np.tanh(track * 1.24)
    peaks = np.array([np.mean(x * x) ** 0.5 for x in np.array_split(audio, 95)])
    path = folder / f"{number}.wav"
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes((audio * 28500).astype("<i2").tobytes())
    return (
        path,
        f"Tune {number}   ·   {bpm} BPM   ·   {key} minor",
        peaks / peaks.max(),
        len(track) / rate,
    )


class Player:
    def __init__(self, view, win):
        import gi

        gi.require_version("Gst", "1.0")
        from gi.repository import GLib, Gst

        Gst.init(None)
        self.g = Gst
        self.view = view
        self.win = win
        self.audio = Gst.ElementFactory.make("playbin")
        self.audio.set_property("volume", 0.65)
        self.pool = ThreadPoolExecutor(1)
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ["XDG_RUNTIME_DIR"])
        self.queue = []
        self.current = None
        self.previous = None
        self.number = 0
        self.playing = True
        self.channel = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.channel.bind("\0ws-tunes-" + str(os.getuid()))
        self.channel.setblocking(False)
        self.genre("Lo-fi")
        GLib.timeout_add(150, self.poll)

    def fill(self):
        while len(self.queue) < 2:
            self.number += 1
            self.queue.append(
                self.pool.submit(
                    render, Path(self.tmp.name), self.view.style, self.number, None
                )
            )

    def genre(self, style):
        self.audio.set_state(self.g.State.NULL)
        for job in self.queue:
            job.cancel()
        self.queue.clear()
        self.current = self.previous = None
        self.view.style = style
        self.view.bars.fill(0)
        self.view.track = ("Composing…", "", 0, 0, False, time.monotonic())
        self.fill()

    def start(self, item):
        self.audio.set_state(self.g.State.NULL)
        self.current = item
        self.view.bars = item[2]
        self.audio.set_property("uri", item[0].as_uri())
        self.playing = True
        self.audio.set_state(self.g.State.PLAYING)

    def send(self, action, value=None):
        if action == "stop":
            return self.win.close()
        if action == "genre":
            choices = list(styles)
            return self.genre(
                choices[(choices.index(self.view.style) + 1) % len(choices)]
            )
        if action == "next" and self.queue[0].done():
            self.previous = self.current
            self.start(self.queue.pop(0).result())
            self.fill()
        elif action == "previous" and self.previous:
            self.previous, self.current = self.current, self.previous
            self.start(self.current)
        elif action in ("play-pause", "toggle", "pause"):
            self.playing = not self.playing and action != "pause"
            self.audio.set_state(
                self.g.State.PLAYING if self.playing else self.g.State.PAUSED
            )
        elif action in ("position", "previous"):
            self.audio.seek_simple(
                self.g.Format.TIME,
                self.g.SeekFlags.FLUSH,
                int(float(value or 0) * self.g.SECOND),
            )

    def poll(self):
        try:
            self.send(self.channel.recv(64).decode())
        except BlockingIOError:
            pass
        if not self.view.running:
            return False
        bus = self.audio.get_bus()
        msg = bus.pop_filtered(self.g.MessageType.EOS | self.g.MessageType.ERROR)
        if msg and msg.type == self.g.MessageType.ERROR:
            self.view.track = (
                "Audio unavailable",
                "Check your output device",
                0,
                0,
                False,
                time.monotonic(),
            )
            self.audio.set_state(self.g.State.NULL)
            return True
        if msg or not self.current:
            self.send("next")
        if self.current:
            ok, pos = self.audio.query_position(self.g.Format.TIME)
            if ok:
                self.view.track = (
                    self.current[1],
                    "",
                    pos / self.g.SECOND,
                    self.current[3],
                    self.playing,
                    time.monotonic(),
                )
        if all(job.done() for job in self.queue):
            keep = {job.result()[0] for job in self.queue}
            for item in (self.current, self.previous):
                if item:
                    keep.add(item[0])
            for path in Path(self.tmp.name).glob("*.wav"):
                if path not in keep:
                    path.unlink()
        return True

    def close(self):
        self.channel.close()
        self.audio.set_state(self.g.State.NULL)
        self.pool.shutdown(cancel_futures=True)
        self.tmp.cleanup()
