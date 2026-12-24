"""🎄 Tree Lane: every student's own Christmas tree, side by side in a winter place.

A student plants a tree once and decorates it with a little program (lights(), topper(),
tinsel(), snowy(), in pixel.py) that only they see. Everyone sees how it looks. Ornaments
drawn in ✏️ Make hang on your own tree or on anyone's. server.py keeps each tree on its
owner's pixel entry ("lane_tree"), the planting order in pixel_class["lane_order"], and
does the giving."""
import math

import pixel

LANE = "lane"
# Where the trees stand on one screen of the lane, filled from the left: back and front rows
# take turns, so a few trees are spread out. (x, how deep, how big)
SPOTS = ((40, .06, 1.3), (80, .32, 1.55), (120, .06, 1.3), (160, .32, 1.55), (200, .06, 1.3), (240, .32, 1.55), (280, .06, 1.3))
PER_PLACE = len(SPOTS)
ORN_MAX = 16               # ornaments on one tree
ORN_EACH = 2               # one student's ornaments on someone else's tree
ORN_SIZE = 12              # an ornament is shrunk to this many squares a side, to stay small to send
GIVE_DAY = 25              # ornaments (and presents) one student puts on other people's trees in a day
DECO_LINES = 10
DECO_CODE_MAX = 400
DECO_STARTER = 'for c in ["red", "gold", "green"]:\n    lights(c)\ntopper("star")\n'
DECO_PLAIN = {"lights": ["red", "gold", "green"], "topper": "star", "tinsel": None, "snowy": False}     # a new tree
# 🕎 What stands in a student's spot: a Christmas tree, or a Hanukkah menorah instead. Both are
# decorated, hung with ornaments and given presents in just the same way.
KINDS = ("tree", "menorah")
INKS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def pieces(trees):
    """Screens of lane for this many trees: always one free spot to plant in."""
    return max(1, math.ceil((trees + 1) / PER_PLACE))


def spot_of(n):
    """Where tree number n (from 0, in planting order) stands: (screen of the lane, x, deep, size)."""
    piece, k = divmod(n, PER_PLACE)
    return (piece,) + SPOTS[k]


def deco_check(code):
    """Is this tree code all right? {"error", "line"} or {"code": tidy code, "deco": how the tree looks}.
    Only its owner ever sees the code, so its words aren't checked."""
    if not isinstance(code, str) or not code.strip():
        return {"error": 'Write a line of code first, like  lights("red")', "line": None}
    code = "\n".join(line.rstrip() for line in code.strip("\n").split("\n"))
    lines = [line for line in code.split("\n") if line.strip()]
    if len(lines) > DECO_LINES or len(code) > DECO_CODE_MAX:
        return {"error": f"Tree code is short: {DECO_LINES} lines at most. Yours has {len(lines)}. Take some out.", "line": None}
    out = pixel.perform(code, commands=pixel.DECO_COMMANDS)
    error = out["error"]
    if error and "isn't open yet" in error:
        name = error.split("()")[0].split()[-1]
        error = f"Line {out['line']}: A tree can't {name}(). Trees can do: " + ", ".join(pixel.DECO_USAGE.values()) + "."
    if error:
        return {"error": "🐞 " + error, "line": out["line"]}
    if not out["steps"]:
        return {"error": 'Nothing happens yet. Add a command, like  lights("red")', "line": None}
    return {"code": code, "deco": deco_of(out["steps"])}


def deco_of(steps):
    """How a tree looks, from the steps its code made. The last topper and tinsel win."""
    deco = {"lights": [], "topper": None, "tinsel": None, "snowy": False}
    for s in steps:
        if s["do"] == "lights":
            deco["lights"].append(s["colour"])
        elif s["do"] == "topper":
            deco["topper"] = s["name"]
        elif s["do"] == "tinsel":
            deco["tinsel"] = s["colour"]
        elif s["do"] == "snowy":
            deco["snowy"] = True
    return deco


def shrink(art):
    """A ✏️ Make picture made small for a tree: at most ORN_SIZE squares a side, with only the
    colours it uses."""
    rows = art["rows"]
    h, w = len(rows), len(rows[0])
    side = max(h, w)
    step = max(1, math.ceil(side / ORN_SIZE))
    small = ["".join(rows[y][x] for x in range(0, w, step)) for y in range(0, h, step)]
    used = sorted({c for r in small for c in r if c != "."}, key=INKS.index)
    if not used:
        return None
    ink = {c: INKS[i] for i, c in enumerate(used)}
    return {"size": ORN_SIZE, "palette": [art["palette"][INKS.index(c)] for c in used],
            "rows": ["".join(ink.get(c, ".") for c in r) for r in small]}


def gave_today(entry, day):
    gave = entry.get("lane_gave") or ["", 0]
    return gave[1] if gave[0] == day else 0


def gave_one(entry, day):
    entry["lane_gave"] = [day, gave_today(entry, day) + 1]


# ---- 🎁 Presents under the tree --------------------------------------------------------------
# Anyone leaves one under anyone else's tree: a thing from their bag, or something from the Shop
# they pay for. It stays wrapped until the owner opens it, or, if the giver ticked 🤫, until
# Present day (the teacher's switch, or from 24 December on). Giving counts towards GIVE_DAY.
UNDER_MAX = 20             # presents under one tree
WRAPS = ("red", "green", "blue", "gold", "pink", "purple")       # wrapping paper (pixel_hangout.js has the colours)
PRESENT_DAY = (12, 24)     # from this day on, every present can be opened
# 🫨 What a shake tells the owner: a hint, never the thing itself.
HINTS = {"snack": "It smells yummy! 😋", "toy": "It rattles! 🧸", "home": "It's big and heavy! 🏠", "furniture": "It's big and heavy! 🏠",
         "hat": "It feels soft and squishy! 🧣", "face": "It's light as a feather! 🪶", "wear": "It feels soft and squishy! 🧣",
         "ornament": "It's tiny and shiny! ✨", "musicbox": "It jingles when you shake it! 🎶", "globe": "Something swishes inside! 🔮",
         "gingerbread": "It smells like spice and sugar! 🍪", "ej": "Something inside is wiggling... and it's really big! 🐾🏠"}


def shop_ok(item):
    """Can this Shop thing be a present? Things to wear and things for a home, bought straight off a shelf."""
    return item["kind"] in ("wear", "furniture") and not item.get("needs") and not item.get("legend")


def gifts_open(month, day, present_day, year):
    """Can a present with 🤫 on it be opened today? present_day is the year the teacher said so, or None."""
    return present_day == year or (month, day) >= PRESENT_DAY


# ---- ✨ New kinds of present, made for a friend ------------------------------------------------
# Each one is made straight into the wrapping (it never sits in the giver's bag) and comes out as
# a thing the friend keeps. CRAFTS: the price, and what a shake says (HINTS above).
CRAFTS = {"musicbox": {"name": "Music box", "icon": "🎶", "price": 15},
          "globe": {"name": "Snow globe", "icon": "🔮", "price": 20},
          "gingerbread": {"name": "Gingerbread", "icon": "🍪", "price": 10}}
BOX_COLOURS = {"red": ("#e8294f", "#b81d3c"), "green": ("#35b55a", "#24863f"), "blue": ("#2f6fe4", "#2050b0"),
               "gold": ("#ffc83d", "#d99a1c"), "pink": ("#ff8fc7", "#e0609f"), "purple": ("#a05ce8", "#7a3cc0")}

# 🎶 A music box: the giver codes a tune, and it plays when the friend taps the box in their home.
# The giver writes only the tune: it goes under  def on_click():  for them.
TUNE_LINES = 12
TUNE_CODE_MAX = 400
TUNE_STARTER = ('for i in range(2):\n    note("E")\n    note("E")\n    note("E", 2)\n'
                'note("E")\nnote("G")\nnote("C")\nnote("D")\nnote("E", 4)\n')       # 🔔 Jingle Bells
TUNE_USAGE = ('note("C")', 'note("E", 2)', 'note("rest")', 'wait(1)', 'for i in range(2):', 'say("Happy holidays!")')
MUSIC_BOX = ["................",
             ".......55.......",
             "......5445......",
             ".......44.......",
             "......4444......",
             ".....444444.....",
             ".......33.......",
             ".00000000000000.",
             ".03333333333330.",
             ".01111111111110.",
             ".01111133111110.",
             ".01111133111113.",
             ".01111111111110.",
             ".02222222222220.",
             ".00000000000000.",
             "..00........00.."]


def thing_pal(art):
    """A picture as a one-frame drawing, for pixel.run_thing (server.made_pal does the same)."""
    rows = art["rows"]
    size = max(len(rows), max(len(r) for r in rows))
    grid = ["." * size] * (size - len(rows)) + [r.ljust(size, ".") for r in rows]
    return {"size": size, "palette": art["palette"], "frames": ["".join(grid)]}


def music_box_art(colour):
    body, shade = BOX_COLOURS.get(colour, BOX_COLOURS["red"])
    return {"size": 16, "palette": ["#3a2a4a", body, shade, "#ffc83d", "#ffffff", "#ffb3d6"], "rows": list(MUSIC_BOX)}


def tune_code(tune):
    """The tune under  def on_click():  , as the music box keeps it."""
    lines = tune.strip("\n").split("\n")
    return "def on_click():\n" + "\n".join("    " + line.rstrip() for line in lines) + "\n"


def music_box(tune, colour, show_code, words_on):
    """Is this tune all right for a music box? {"error", "line"} or {"thing": what goes in the wrapping, "steps"}.
    show_code and words_on are as for pixel_postcards.postcard_check: other people hear and see it."""
    if not isinstance(tune, str) or not tune.strip():
        return {"error": 'Write a tune first, like  note("C")', "line": None}
    lines = [line for line in tune.split("\n") if line.strip()]
    if len(lines) > TUNE_LINES or len(tune) > TUNE_CODE_MAX:
        return {"error": f"A music box tune is short: {TUNE_LINES} lines at most. Yours has {len(lines)}. Take some out.", "line": None}
    if any(line.strip().startswith("def ") for line in lines):
        return {"error": "Just write the tune: the music box puts it under  def on_click():  for you.", "line": None}
    art = music_box_art(colour)
    code = tune_code(tune)
    out = pixel.run_thing(code, thing_pal(art), 1)
    if out["error"]:
        line = out["line"] - 1 if out["line"] else None
        return {"error": "🐞 " + out["error"].replace(f"Line {out['line']}:", f"Line {line}:").replace("Furniture can't", "A music box can't"),
                "line": line}
    if not any(s["do"] == "note" for s in out["steps"]):
        return {"error": 'A music box needs a tune! Add a note, like  note("C")', "line": None}
    shown = show_code(code)
    if shown is None or shown[1] and words_on:
        return {"error": "Please pick different words. Your friend will see them!", "line": None}
    if shown[1]:
        return {"error": 'Typing your own words is off today. Use words from 💬 Say in the quotes, or take the say() out.', "line": None}
    return {"thing": {"kind": "home", "name": "Music box", "art": art, "code": code, "present": "musicbox"}, "steps": out["steps"]}


# 🔮 A snow globe: one of the giver's ✏️ Make pictures, made small inside a glass globe on a base
# in the colour they pick. Tapping it shakes it and it snows, and says the giver's words if any.
GLOBE_INSIDE = 8           # the picture inside is at most this many squares a side
GLOBE = ["................",
         ".....gggggg.....",
         "...gg......gg...",
         "..g........w.g..",
         ".g..........w.g.",
         ".g............g.",
         "g..............g",
         "g..............g",
         "g..............g",
         "g..............g",
         ".g............g.",
         ".g............g.",
         "..gwwwwwwwwwwg..",
         "..bbbbbbbbbbbb..",
         ".bbbbbbbbbbbbbb.",
         ".ssssssssssssss."]


def fit(art, most):
    """The drawn part of a picture (blank edges cut off), made at most `most` squares a side."""
    rows = art["rows"]
    ys = [y for y, r in enumerate(rows) if r.strip(".")]
    if not ys:
        return None
    xs = [x for r in rows for x, c in enumerate(r) if c != "."]
    top, left = ys[0], min(xs)
    rows = [r[left:max(xs) + 1] for r in rows[top:ys[-1] + 1]]
    step = max(1, math.ceil(max(len(rows), len(rows[0])) / most))
    return [r[::step] for r in rows[::step]]


def globe_art(inside, colour):
    """The snow globe's picture, with `inside` (a ✏️ Make picture) in the glass."""
    small = fit(inside, GLOBE_INSIDE)
    if small is None:
        return None
    body, shade = BOX_COLOURS.get(colour, BOX_COLOURS["blue"])
    palette = ["#9cc7e8", "#ffffff", body, shade]                 # glass, snow, base, base's shadow
    used = sorted({c for r in small for c in r if c != "."}, key=INKS.index)[:len(INKS) - len(palette)]
    ink = {c: INKS[len(palette) + i] for i, c in enumerate(used)}
    palette += [inside["palette"][INKS.index(c)] for c in used]
    grid = [list(r.translate(str.maketrans("gwbs", "0123"))) for r in GLOBE]
    h, w = len(small), len(small[0])
    top, left = 12 - h, 8 - (w + 1) // 2                      # standing on the snow, in the middle
    for y, r in enumerate(small):
        for x, c in enumerate(r):
            if c in ink:
                grid[top + y][left + x] = ink[c]
    return {"size": 16, "palette": palette, "rows": ["".join(r) for r in grid]}


def snow_globe(inside, colour, words, show_code, words_on):
    """A snow globe with this picture inside (a ✏️ Make design, or None) and these words to say
    (or nothing): {"error"} or {"thing", "steps"}, like music_box."""
    if not inside:
        return {"error": "Pick a picture to go inside the globe.", "line": None}
    art = globe_art(inside["art"], colour)
    if art is None:
        return {"error": "That picture is empty. Pick another one!", "line": None}
    words = (words or "").strip() if isinstance(words, str) else ""
    if len(words) > pixel.MAX_SAY:
        return {"error": f"That's a lot of words! A snow globe says {pixel.MAX_SAY} letters at most.", "line": None}
    code = "def on_click():\n    shake()\n    snow()\n" + (f"    say({words!r})\n".replace("'", '"') if words and '"' not in words else "")
    if words and '"' in words:
        return {"error": 'Words can\'t have a " in them. Take it out.', "line": None}
    shown = show_code(code)
    if shown is None or shown[1] and words_on:
        return {"error": "Please pick different words. Your friend will see them!", "line": None}
    if shown[1]:
        return {"error": "Typing your own words is off today. Use words from 💬 Say, or leave the words empty.", "line": None}
    out = pixel.run_thing(code, thing_pal(art), 1)
    if out["error"]:
        return {"error": "🐞 " + out["error"], "line": None}
    return {"thing": {"kind": "home", "name": "Snow globe", "art": art, "code": code, "present": "globe"}, "steps": out["steps"]}


# 🍪 Gingerbread: a gingerbread person, already baked. The giver ices it, square by square, in
# icing colours; icing only sticks to the cookie. It's a snack the friend can eat in the Hang out.
GINGER = ["......cccc......",
          ".....cccccc.....",
          ".....cccccc.....",
          ".....cccccc.....",
          "......cccc......",
          "..cccccccccccc..",
          ".cccccccccccccc.",
          ".ccc.cccccc.ccc.",
          "..c..cccccc..c..",
          ".....cccccc.....",
          ".....cccccc.....",
          "....ccc..ccc....",
          "....ccc..ccc....",
          "...cccc..cccc...",
          "...ccc....ccc...",
          "................"]
GINGER_INK = ("#c8803e", "#9a5a24")              # the cookie, and its baked edge
ICING = ("#ffffff", "#ff8fc7", "#7ab8ff", "#5fd17a", "#e8294f", "#ffd93b")
ICING_LEAST = 3            # squares of icing before it can be wrapped


def ginger_base():
    """The plain cookie: "1" on the edge (a square next to nothing), "0" inside."""
    def edge(y, x):
        return any(not (0 <= y + dy < 16 and 0 <= x + dx < 16) or GINGER[y + dy][x + dx] == "."
                   for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
    return ["".join("." if c == "." else "1" if edge(y, x) else "0" for x, c in enumerate(r)) for y, r in enumerate(GINGER)]


def gingerbread(icing):
    """The giver's icing: 16 rows of 16, "." for none or "0".."5" for an ICING colour.
    {"error"} or {"thing", "steps"}, like music_box."""
    if not (isinstance(icing, list) and len(icing) == 16 and all(isinstance(r, str) and len(r) == 16 for r in icing)):
        return {"error": "bad", "line": None}
    base = ginger_base()
    rows, iced = [], 0
    for y in range(16):
        row = ""
        for x in range(16):
            c = icing[y][x]
            if base[y][x] != "." and c in "012345":
                row += INKS[2 + int(c)]
                iced += 1
            else:
                row += base[y][x]
        rows.append(row)
    if iced < ICING_LEAST:
        return {"error": "Ice your gingerbread first: pick a colour and tap the cookie!", "line": None}
    art = {"size": 16, "palette": list(GINGER_INK + ICING), "rows": rows}
    return {"thing": {"kind": "snack", "name": "Gingerbread", "art": art, "present": "gingerbread"}, "steps": []}
