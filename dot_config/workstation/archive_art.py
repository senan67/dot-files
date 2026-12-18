"""ASCII Art Archive selections. Whitespace reconstructed from the gallery text.
Each motif keeps its artist's signature. Positions are in the 144 by 46 character grid.
"""

from math import sin

ART = {
    "cottage": (
        "buildings-and-places/houses",
        "Hayley Jane Wakenshaw (hjw)",
        r"""
   (')) ^v^  _    (`)_
  (__)_) ,--j j-------, (__)_)
        /_.-.___.-.__/ \
      ,8| [_],-.[_] | oOo
,,,oO8|_o8_|_|_8o_|&888o,,,hjw""",
    ),
    "owl": (
        "animals/birds-land",
        "Unknown",
        r"""
 /\ /\
((ovo))
():::()
  VVV""",
    ),
    "bat": (
        "animals/bats",
        "Joan G. Stark (jgs)",
        r"""
   _   ,_,   _
  / `'=) (='` \
 /.-.-.\ /.-.-.\
jgs    ` " `""",
    ),
    "saturn": (
        "space/planets",
        "Joan G. Stark (jgs)",
        r"""
         ,MMM8&&&.
     _...MMMMM88&&&&..._
 .::'''MMMMM88&&&&&&'''::.
 ::    MMMMM88&&&&&&    ::
'::....MMMMM88&&&&&&....::'
   `''''MMMMM88&&&&''''`
jgs      'MMM8&&&'""",
    ),
    "moon": (
        "space/moons",
        "Hayley Jane Wakenshaw (hjw)",
        r"""
 ,-,
/.(
\ {
 `-` hjw""",
    ),
    "sun": (
        "nature/sun",
        "Joan G. Stark (jgs)",
        r"""
      .
   \  |  /
  '-.;;;.-'
 -==;;;;;==-
  .-';;;'-.
   /  |  \
jgs   '""",
    ),
    "cloud": (
        "nature/clouds",
        "Unknown",
        r"""
    __   _
  _(  )_( )_
 (_   _    _)
   (_) (__)""",
    ),
    "boat": (
        "vehicles",
        "Unknown",
        r"""
         /|\
       /__| )
     /____| ))
   /______| )))
 /________| )))
        _|____))
 \======| o o /
~~~~~~~~~~~~~~~~~~~""",
    ),
    "car": (
        "vehicles/cars",
        "Hayley Jane Wakenshaw (hjw)",
        r"""
     ______
   /|_||_\`.__
  (   _    _ _\
  =`-(_)--(_)-' hjw""",
    ),
    "flower": (
        "plants/flowers",
        "Matthew Thomas (MT)",
        r"""
    _
  .\ /.
MT< ~O~ >
  '/_\'
  \ | /
   \|/""",
    ),
    "bonsai": (
        "plants/bonsai-trees",
        "llizard (ejm)",
        r"""
        #o#
      ####o#
     #o# \#|_#,#
      ###\ |/ #o#
       #  {}{ #
    ejm   }{{
        ,'   `""",
    ),
    "mug": (
        "food-and-drinks/coffee-and-tea",
        "H P Barmario (mrf)",
        r"""
        ) ( (
       ( ) ) )
        ) ( (
    mrf_______)_
  .-'---------|
 ( C|/\/\/\/\/|
  '-./\/\/\/\/|
    '_________'
     '-------'""",
    ),
    "computer": (
        "computers/computers",
        "Joan G. Stark (jgs)",
        r"""
      ____
     ||""||
     ||__||
jgs [ -=.]`)
      ===""",
    ),
    "cactus": (
        "plants",
        "kra",
        r"""
     ,*-.
     |  |
 ,.  |  |
 | |_|  | ,.
 `---.  |_| |
     |  .--`
     |  | kra""",
    ),
    "whale": (
        "animals/fish",
        "Unknown",
        r"""
   __v_
(____\/{""",
    ),
}
# Anchor points mark the center of the bottom row.
LAYOUT = {
    "pines": ("cottage", 56, 31),
    "castle": ("bat", 70, 11),
    "orbit": ("saturn", 72, 26),
    "vortex": ("saturn", 72, 26),
    "mesa": ("cactus", 113, 32),
    "lake": ("boat", 72, 36),
    "beacon": ("boat", 85, 37),
    "waves": ("whale", 99, 36),
    "gate": ("bonsai", 108, 31),
    "code": ("computer", 72, 24),
    "graph": ("computer", 72, 24),
    "cafe": ("mug", 72, 31),
    "grid": ("car", 72, 39),
    "city": ("car", 72, 31),
    "dunes": ("moon", 48, 9),
    "peaks": ("owl", 34, 30),
    "hills": ("flower", 76, 36),
    "tea": ("bonsai", 46, 32),
    "contours": ("flower", 63, 25),
}
CUSTOM = {
    "Everforest Light": ("owl", 112, 30),
    "Nightfox": ("owl", 38, 31),
    "Rose Pine": ("cottage", 100, 31),
    "Copper Orbit": ("saturn", 89, 26),
    "Gruvbox Light": ("cactus", 26, 32),
    "Solarized Light": ("cloud", 102, 12),
    "Matte Black": ("owl", 106, 32),
    "Tokyo Night Day": ("cloud", 30, 9),
    "Flexoki Light": ("sun", 88, 12),
    "Jade Horse": ("bonsai", 94, 32),
    "One Dark": ("moon", 90, 10),
    "Ayu Dark": ("cactus", 45, 32),
}


def placement(name, kind):
    return CUSTOM.get(name, LAYOUT[kind])


def source(name, kind):
    key, _, _ = placement(name, kind)
    path, artist, _ = ART[key]
    return key, artist, "https://www.asciiart.eu/" + path


def draw(canvas, name, kind, t):
    key, x, y = placement(name, kind)
    lines = ART[key][2].strip("\n").splitlines()
    width = max(map(len, lines))
    if key == "boat":
        x += round(28 * sin(0.13 * t))
        y += round(0.7 * sin(t))
    elif key == "bat":
        x += round(37 * sin(0.33 * t))
        y += round(3 * sin(1.6 * t))
    elif key == "car":
        x += round(48 * sin(t * 0.22))
    elif key == "whale":
        x += round(32 * sin(t * 0.24))
    elif key == "cloud":
        x += round(15 * sin(t * 0.09))
    elif key == "moon":
        y += round(sin(t * 0.22))
    left = x - width // 2
    top = y - len(lines) + 1
    if key == "computer":
        for j in range(-1, len(lines) + 1):
            canvas.put(left - 2, top + j, " " * (width + 4))
    for j, line in enumerate(lines):
        start = len(line) - len(line.lstrip())
        text = line.strip()
        if key == "cottage":
            # Leave a little sky behind the smoke without cutting a square out of the trees.
            margin = (2, 1, 3, 2, 0)[j]
            canvas.put(left + start - margin, top + j, " " * (len(text) + 2 * margin))
        if key == "mug" and j < 3:
            canvas.put(left + 4, top + j, " " * 13)
        canvas.put(
            left + start - 1,
            top + j,
            " " + text + " ",
            3 if key in ("sun", "moon", "saturn") else 4,
        )
