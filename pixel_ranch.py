"""
🐾 Creature Ranch: an open-ended coding world inside Pixel Pals.

Every student has a ranch of their own: a small grid of squares, grass on top
and grey rock underneath, with one hungry bunny to start. Their program is one
ranch day: the pal walks the squares and does what the code says,

    right()   feed()   wash()   pet()   collect()   hatch()   dig("down")

and asks hungry(), here(), look("down") ... once the chapters that teach
asking are finished. Each command uses 1 ⚡ energy, and the day ends when the
code ends or the energy runs out. Nothing ever fails and nothing is ever lost:
a small program cares for one creature, a better one cares for all of them.

At night cared-for creatures get a ❤️ and a 🎁 gift, creatures with enough
hearts lay an 🥚 egg, and every creature gets new needs, so the same program
can run again in the morning. That is the point of writing a program.

Eggs hatch into the island's own creatures (pixel_island.CREATURES), the 📖
book has a space for every kind, rock hides 💎 finds, and the 🐾 Creature rules
tab lets every bunny run  def bunny():  by itself.

Everything a student can find, buy or be asked for is in the tables below.
Adding to the ranch is adding a row. Student code runs in cake.Baker (lists,
dictionaries, f-strings, for over lists), never in real Python.
The server side is in server.py (ranch_*), the page in pixel_ranch.html/js.
"""

import ast
import copy
import difflib
import random
import re
import zlib

import cake
import pixel
import pixel_island
import planet
import planet_farm
from cycles import BotError, Brain, _TooLong, syntax_message

# ---- The land -------------------------------------------------------------------
GRASS_ROWS = 2           # rows of grass on top: never rock, so the pal always has room
START_W, START_H = 5, 4  # a new ranch: 5 wide, 4 tall (2 grass rows, 2 rock rows)
MAX_W, MAX_H = 9, 8
BUNNY_AT = (1, 0)        # the first creature, hungry
EGGS_MAX = 3             # eggs waiting on a ranch at most (laid ones: lessons and gifts may add one more)
BAG_MAX = 30
NAME_MAX = 12

# ---- What the rock holds ------------------------------------------------------------
# (find, weight at the top rock row, extra weight for each row deeper). "" is nothing.
FINDS = [("", 55, -6), ("gem", 20, 0), ("gold", 10, 2), ("crystal", 8, 2), ("fossil", 5, 1),
         ("stone_egg", 2, 1)]
FIND_ICONS = {"gem": "💎", "gold": "🪙", "crystal": "🔮", "fossil": "🦴", "stone_egg": "🪨"}
FIND_NAMES = {"gem": "gem", "gold": "gold nugget", "crystal": "crystal", "fossil": "fossil",
              "stone_egg": "stone egg"}
PRICES = {"gem": 10, "gold": 25, "crystal": 60, "fossil": 150}   # 🍀 base price: today's is this × 0.5 to 2
PRICE_FACTORS = [50, 75, 100, 100, 125, 150, 200]                 # percent, picked by the date
FIRST_GEM_AT = (0, 2)    # a new ranch always has a 💎 right under where  down()  takes the pal

# ---- Creatures ------------------------------------------------------------------------
CREATURES = pixel_island.CREATURES      # kind -> (emoji, name, home, weight)
HOME_ORDER = ["land", "sea", "sky", "bug", "fire"]
GOLD_PLAIN = 20          # ⭐ golden: 1 in this many from a plain or stone egg
GOLD_SPARKLY = 4         # and 1 in this many from a ✨ sparkly one
GOLD_PAYS = 5            # a golden creature's gift pays this many times
SPARKLY_ODDS = 6         # 1 laid egg in this many is ✨ sparkly
HEARTS_EGG = 3           # a creature lays an egg the night its hearts reach 3, 6, 9...
DIRTY_ODDS = 2           # dirty 1 day in 2, once job 4 ("wash") has come
BORED_ODDS = 3           # bored 1 day in 3, once job 6 ("pet") has come
GIFT_RARITY = [(24, 2), (12, 4), (7, 8), (0, 15)]   # (weight at least, 🍀 a gift pays)
EGG_KINDS = ("plain", "sparkly", "stone")


def gift_base(kind):
    weight = CREATURES[kind][3]
    return next(pay for at_least, pay in GIFT_RARITY if weight >= at_least)


def gift_pay(pet):
    return gift_base(pet["kind"]) * (1 + pet["hearts"] // 5) * (GOLD_PAYS if pet["gold"] else 1)


# ---- What clovers buy ----------------------------------------------------------------
# Each list is the levels in order: the first is what a new ranch starts with.
ENERGY = [(16, 0), (24, 25), (36, 70), (50, 160), (70, 350), (100, 800), (140, 1800), (200, 4000)]
MEMORY = [(8, 0), (12, 30), (18, 90), (26, 250), (40, 700), (60, 2000)]
LAND = [(5, 4, 0), (5, 5, 60), (6, 5, 110), (6, 6, 200), (7, 6, 350), (7, 7, 550), (8, 7, 850), (8, 8, 1300),
        (9, 8, 2000)]                        # (wide, tall, 🍀): a rock row and a column, in turn
PICKS = [(0, 0), (1, 300), (2, 1200)]       # (hits taken off every rock, 🍀)
TANKS = [(0, 0), (4, 40), (6, 250), (8, 900)]   # (⚡ each creature's own rule gets, 🍀): level 1 is 🎓 Creature school
UPGRADES = {
    "energy": {"icon": "⚡", "name": "More energy", "levels": ENERGY, "say": "{} ⚡ a day"},
    "memory": {"icon": "🧠", "name": "More memory", "levels": MEMORY, "say": "remembers {} lines"},
    "land": {"icon": "🗺️", "name": "More land", "levels": LAND, "say": "{} by {}"},
    "pick": {"icon": "⛏️", "name": "Better pick", "levels": PICKS, "say": "rock takes {} fewer hits"},
    "tank": {"icon": "🎓", "name": "Creature school", "levels": TANKS, "say": "each creature's rule gets {} ⚡"},
}
# Homes for creatures: an egg hatches into a kind whose home the ranch has. "land" comes free.
HOMES = {
    "land": {"icon": "🌼", "name": "Meadow", "cost": 0},
    "sea": {"icon": "🌊", "name": "Pond", "cost": 80},
    "sky": {"icon": "🪺", "name": "Perch", "cost": 160},
    "bug": {"icon": "🌻", "name": "Flower garden", "cost": 260},
    "fire": {"icon": "🌋", "name": "Warm rocks", "cost": 420},
}
# Things placed on a grass square for the 🐾 creature rules. Each one more costs this much more.
THINGS = {
    "feeder": {"icon": "🥣", "name": "Feeder", "cost": 30, "max": 4,
               "say": "A creature beside it can  eat()  in its own rule."},
    "bowl": {"icon": "💧", "name": "Water bowl", "cost": 30, "max": 4,
             "say": "A creature beside it can  splash()  in its own rule."},
}
# Pretty things round the edge of the ranch. They do nothing but look good, and say something when tapped.
YARD = [
    {"key": "flowers", "icon": "🌷", "name": "Flower bed", "cost": 15, "say": "Smells lovely."},
    {"key": "fence_white", "icon": "🤍", "name": "White fence", "cost": 30, "say": "Neat and tidy."},
    {"key": "mailbox", "icon": "📫", "name": "Mailbox", "cost": 40, "say": "A letter for you!"},
    {"key": "hay", "icon": "🌾", "name": "Hay bales", "cost": 60, "say": "Soft and crunchy."},
    {"key": "fence_pink", "icon": "🩷", "name": "Pink fence", "cost": 80, "say": "So pretty."},
    {"key": "tree", "icon": "🌳", "name": "Big tree", "cost": 120, "say": "Rustle rustle."},
    {"key": "lanterns", "icon": "🏮", "name": "Lanterns", "cost": 180, "say": "A warm glow at night."},
    {"key": "fence_blue", "icon": "💙", "name": "Blue fence", "cost": 250, "say": "Like the sky."},
    {"key": "barn", "icon": "🛖", "name": "Barn", "cost": 400, "say": "Cosy inside."},
    {"key": "windmill", "icon": "🌬️", "name": "Windmill", "cost": 600, "say": "Whoosh whoosh."},
    {"key": "rainbow", "icon": "🌈", "name": "Rainbow", "cost": 1000, "say": "Ooooh."},
]
YARD_BY_KEY = {y["key"]: y for y in YARD}
KEEPER = "🏆 Creature Keeper"          # the title a full 📖 book gives

# ---- Words the pal knows ---------------------------------------------------------------
# (word, who says it, chapter that opens it, what it does, a tiny example, until then).
# "pal" words go in the 🧍 My pal program; "creature" words only in 🐾 Creature rules.
# "tab" is the 🐾 Creature rules tab itself.
WORDS = [
    ("right", "pal", "b", "Walk one square right. right(3) walks 3.", "right()", ""),
    ("left", "pal", "b", "Walk one square left.", "left()", ""),
    ("up", "pal", "b", "Walk one square up.", "up()", ""),
    ("down", "pal", "b", "Walk one square down.", "down()", ""),
    ("feed", "pal", "b", "Feed the creature on your square.", "feed()", ""),
    ("wash", "pal", "b", "Wash the creature on your square.", "wash()", ""),
    ("pet", "pal", "b", "Play with the creature on your square.", "pet()", ""),
    ("collect", "pal", "b", "Pick up the 🎁 gift of the creature on your square.", "collect()", ""),
    ("hatch", "pal", "b", "Hatch the 🥚 egg on your square.", "hatch()", ""),
    ("dig", "pal", "b", "Hit the rock next to your pal. Say which way.", 'dig("down")', ""),
    ("hungry", "pal", "w", "True if the creature on your square is hungry.", "if hungry():",
     "Until then, just write  feed()  without asking: it works anyway."),
    ("dirty", "pal", "w", "True if the creature on your square is dirty.", "if dirty():",
     "Until then, just write  wash()  without asking: it works anyway."),
    ("bored", "pal", "w", "True if the creature on your square is bored.", "if bored():",
     "Until then, just write  pet()  without asking: it works anyway."),
    ("gift", "pal", "w", "True if the creature on your square has a 🎁 gift.", "if gift():",
     "Until then, just write  collect()  without asking: it works anyway."),
    ("here", "pal", "w", 'What is on your square: "grass", "egg", or a creature like "bunny".',
     'if here() == "egg":', ""),
    ("look", "pal", "w", 'What is next to your pal that way: "grass", "rock", "egg", "fence" or a creature.',
     'if look("down") == "rock":', ""),
    ("energy", "pal", "l", "How much ⚡ energy your pal has left.", "if energy() > 5:", ""),
    ("bag", "pal", "j", "The list of things in your 🎒 bag.", "for thing in bag():",
     "Until then, press 🎒 to see your bag."),
    ("sell", "pal", "j", "Sell one thing from your bag at today's price.", 'sell("gold")',
     "Until then, press 🎒 and use its Sell buttons."),
    ("rules", "tab", "u", "The 🐾 Creature rules tab: write  def bunny():  and every bunny runs it.",
     "def bunny():", ""),
    ("eat", "creature", "u", "A creature eats from a 🥣 feeder next to it.", "eat()", ""),
    ("splash", "creature", "u", "A creature washes in a 💧 water bowl next to it.", "splash()", ""),
    ("nap", "creature", "u", "A bored creature has a nap.", "nap()", ""),
    ("hop", "creature", "u", "A creature hops one square that way.", 'hop("left")', ""),
    ("card", "pal", "f", "The fact card of the creature on your square.", 'card()["hearts"]', ""),
    ("prices", "pal", "f", "Today's prices, in a dictionary.", 'prices()["gold"]', ""),
    ("herd", "pal", "i", 'A list of every creature\'s card, with its "x" and "y".', "for c in herd():", ""),
    ("go", "pal", "i", "Walk straight to a square.", 'go(c["x"], c["y"])', ""),
]
WORD_CHAPTER = {w[0]: w[2] for w in WORDS}
WORD_UNTIL = {w[0]: w[5] for w in WORDS}
PAL_WORDS = tuple(w[0] for w in WORDS if w[1] == "pal")
MOVES = {"right": (1, 0), "left": (-1, 0), "up": (0, -1), "down": (0, 1)}
ASKS = ("hungry", "dirty", "bored", "gift")
# Words a creature's own rule may use (asks are about the creature itself).
CRITTER_WORDS = ("eat", "splash", "nap", "hop", "hungry", "dirty", "bored", "look", "here")
CRITTER_DO = ("eat", "splash", "nap", "hop")
LOOK_WORDS = {"grass", "rock", "egg", "fence", "feeder", "bowl"} | set(CREATURES)
MAX_WALK = 20            # right(n) walks at most this many squares
CRITTER_BUDGET = 5000    # interpreter steps for one creature's rule
MAX_STEPS = 3000

WAY_HOW = '{w}() needs a way in quotes: "up", "down", "left" or "right", like  {w}("down")'
DEEP = ("That's too much to work out at once: a very long line, or a def that uses itself again and "
        "again. Make it simpler.")
SELL_HOW = 'sell() needs what to sell, in quotes, like  sell("gold")'
PAL_FEED = "The pal says  feed() . Creatures say  eat()  in their own rules."
PAL_WALK = "Walk with  right()  left()  up()  or  down() , like  right(2)"
RANCH_GUESSES = {
    "eat": PAL_FEED, "food": PAL_FEED, "give_food": PAL_FEED, "feeds": PAL_FEED,
    "splash": "The pal says  wash() . Creatures say  splash()  in their own rules.",
    "clean": "To clean a creature, write  wash()", "bath": "To clean a creature, write  wash()",
    "nap": "The pal says  pet()  to cheer up a bored creature. Creatures say  nap()  in their own rules.",
    "play": "To play with a creature, write  pet()", "hug": "To play with a creature, write  pet()",
    "pat": "To play with a creature, write  pet()", "cuddle": "To play with a creature, write  pet()",
    "hop": PAL_WALK, "move": PAL_WALK, "walk": PAL_WALK, "forward": PAL_WALK, "step": PAL_WALK,
    "north": PAL_WALK, "south": PAL_WALK, "east": PAL_WALK, "west": PAL_WALK, "turn_left": PAL_WALK,
    "turn_right": PAL_WALK,
    "pick": "To pick up a 🎁 gift, write  collect()", "pickup": "To pick up a 🎁 gift, write  collect()",
    "pick_up": "To pick up a 🎁 gift, write  collect()", "grab": "To pick up a 🎁 gift, write  collect()",
    "take": "To pick up a 🎁 gift, write  collect()", "get": "To pick up a 🎁 gift, write  collect()",
    "harvest": "To pick up a 🎁 gift, write  collect()",
    "open": "To open an egg, write  hatch()", "crack": "To open an egg, write  hatch()",
    "egg": "To open an egg, write  hatch()",
    "mine": 'To break rock, write  dig("down")  with the way the rock is',
    "drill": 'To break rock, write  dig("down")  with the way the rock is',
    "smash": 'To break rock, write  dig("down")  with the way the rock is',
    "hit": 'To break rock, write  dig("down")  with the way the rock is',
    "harvest_gift": "To pick up a 🎁 gift, write  collect()",
}
CRITTER_GUESSES = {
    "feed": "In a creature rule the creature feeds itself: write  eat()  (it needs a 🥣 feeder next to it).",
    "wash": "In a creature rule the creature washes itself: write  splash()  (it needs a 💧 water bowl next to it).",
    "pet": "In a creature rule a bored creature cheers itself up: write  nap()",
    "right": 'A creature hops one square at a time:  hop("right")',
    "left": 'A creature hops one square at a time:  hop("left")',
    "up": 'A creature hops one square at a time:  hop("up")',
    "down": 'A creature hops one square at a time:  hop("down")',
}
# Interpreter words from the Cake Shop, said for the ranch instead.
PLAINER = [
    ("Cake Shop", "the ranch"), ("the Studio", "the ranch"), ("recipes", "defs"), ("recipe", "def"),
    ("Commands don't take name=value arguments here.",
     'Write only the value in the ( ), with no name and =, like  dig("down")'),
    ("with no defaults or * arguments.", "with nothing else in the ( )."),
    ("arguments", "values"), ("argument", "value"),
]

# ---- Jobs: one card at a time, each teaching one new idea ------------------------------------
# "code" is shown on the card, to type (never typed in for them). "needs" is the
# chapter whose words the job uses: the job waits for it. "done" looks at the
# day's summary (see day_summary) and never at exact text.


def _cares(d):
    return d["fed"] + d["washed"] + d["petted"]


JOBS = [
    {"key": "feed", "title": "Breakfast", "pay": 3,
     "say": "Your bunny is hungry! Walk to it, then feed it.",
     "code": "right()\nfeed()\n", "hint": "Walk onto the bunny first with  right() , then  feed()",
     "done": lambda d: d["fed"] >= 1},
    {"key": "again", "title": "Good morning", "pay": 3,
     "say": "A new day, and the bunny is hungry again. Your code is still there: press ▶ Run the day again!",
     "code": "right()\nfeed()\n", "hint": "Run the same code again: it feeds the bunny every morning.",
     "done": lambda d: d["fed"] >= 1},
    {"key": "collect", "title": "A present", "pay": 4,
     "say": "A happy creature leaves a 🎁 gift. Pick it up with  collect() . It pays 🍀.",
     "code": "right()\nfeed()\ncollect()\n", "hint": "Stand on a creature with a 🎁 and write  collect()",
     "done": lambda d: d["collected"] >= 1},
    {"key": "wash", "title": "Bath time", "pay": 5,
     "say": "Your bunny rolled in the mud! 💧 Wash it with  wash() .",
     "code": "right()\nfeed()\nwash()\ncollect()\n", "hint": "Stand on the dirty creature and write  wash()",
     "done": lambda d: d["washed"] >= 1},
    {"key": "hatch", "title": "Surprise!", "pay": 6,
     "say": "An 🥚 egg! It is on the first square. Hatch it with  hatch()  and see who comes out.",
     "code": "hatch()\nright()\nfeed()\ncollect()\n", "hint": "Stand on the egg and write  hatch()",
     "done": lambda d: d["hatched"] >= 1},
    {"key": "pet", "title": "Play time", "pay": 6,
     "say": "Your bunny is bored. 🎾 Play with it with  pet() .",
     "code": "right()\nfeed()\npet()\ncollect()\n", "hint": "Stand on the bored creature and write  pet()",
     "done": lambda d: d["petted"] >= 1},
    {"key": "loop", "title": "Again and again", "pay": 10,
     "say": "Your pal can do the same thing on every square. A for loop walks along the row, "
            "hatches any egg and feeds everyone.",
     "code": "for i in range(4):\n    hatch()\n    feed()\n    right()\n",
     "hint": "Feed 3 creatures (or all of them) in one day, with a  for  loop.",
     "done": lambda d: "for" in d["ideas"] and d["fed"] >= 2 and d["fed"] >= min(3, d["of"])},
    {"key": "dig", "title": "Dig", "pay": 8,
     "say": "Grey squares are rock. Rock hides treasure! Walk down, then dig the rock under your pal.",
     "code": 'down()\ndig("down")\n', "hint": 'Stand next to rock and write  dig("down")  with the way the rock is.',
     "done": lambda d: d["dug"] >= 1},
    {"key": "nested", "title": "Every square", "pay": 20,
     "say": "A loop inside a loop can visit every square. Walk across the two grass rows.",
     "code": "for row in range(2):\n    for i in range(4):\n        right()\n    left(4)\n    down()\n",
     "hint": "Use a loop inside a loop, and step on every square of the top two rows.",
     "done": lambda d: "nested" in d["ideas"] and d["top_rows_seen"]},
    {"key": "if", "title": "Only if", "pay": 12, "needs": "w",
     "say": "Feeding a creature that isn't hungry wastes ⚡. Ask first! Have a day with nothing wasted.",
     "code": "for i in range(4):\n    if hungry():\n        feed()\n    right()\nif hungry():\n    feed()\n",
     "hint": "Ask before you act, like  if hungry():  and waste no ⚡ at all.",
     "done": lambda d: "if" in d["ideas"] and d["asked"] and not d["wasted"] and _cares(d) >= 1},
    {"key": "perfect", "title": "A perfect day", "pay": 15, "needs": "w",
     "say": "Care for every creature with nothing wasted: a 💯 perfect day pays 50% more! "
            "You need 4 creatures. Buy 🧠 More memory if your pal can't remember it all.",
     "code": 'for i in range(5):\n    if here() == "egg":\n        hatch()\n    if hungry():\n        feed()\n'
             '    if dirty():\n        wash()\n    if bored():\n        pet()\n'
             '    if look("right") != "fence":\n        right()\n',
     "hint": "Every creature cared for, nothing wasted, and 4 creatures or more.",
     "done": lambda d: d["perfect"] and d["of"] >= 4},
    {"key": "while", "title": "Keep digging", "pay": 15,
     "say": "Some rock needs more than one hit. A while loop keeps going until the rock is gone.",
     "code": 'down()\nwhile look("down") != "rock":\n    right()\nwhile look("down") == "rock":\n    dig("down")\n',
     "hint": 'Break a hard rock with  while look("down") == "rock":  and  dig("down")  inside it.',
     "done": lambda d: "while" in d["ideas"] and d["broke_hard"] >= 1},
    {"key": "sparkle", "title": "Sparkle", "pay": 15,
     "say": "A ✨ sparkly egg! Hatching it uses a 💎 gem from your 🎒 bag, and the creature might be golden. "
            "No gem? Dig the rock first: the first rock has one.",
     "code": 'for i in range(5):\n    if here() == "egg":\n        hatch()\n    if look("right") != "fence":\n'
             '        right()\ndown()\nfor i in range(5):\n    if here() == "egg":\n        hatch()\n'
             '    if look("left") != "fence":\n        left()\n',
     "hint": "Stand on the ✨ sparkly egg and write  hatch() . You need a 💎 gem: dig for one.",
     "done": lambda d: d["sparkly"] >= 1},
    {"key": "sell", "title": "Sell high", "pay": 20, "needs": "j",
     "say": "Your 🎒 bag is a list. Go through it with a for loop and sell what's in it. "
            "Bag empty? Dig some rock first.",
     "code": "for thing in bag():\n    sell(thing)\n",
     "hint": "Use  for thing in bag():  and  sell(thing) . Bag empty? Dig some rock first.",
     "done": lambda d: "for" in d["ideas"] and "bag" in d["used"] and d["sold"] >= 1},
    {"key": "school", "title": "Bunny school", "pay": 25, "needs": "u",
     "say": "Buy 🎓 Creature school and a 🥣 feeder next to your bunny. Then open 🐾 Creature rules "
            "and teach every bunny to feed itself.",
     "code": "def bunny():\n    if hungry():\n        eat()\n",
     "hint": "In 🐾 Creature rules, a creature next to a 🥣 feeder can  eat() . Your pal goes first, "
             "so don't let it feed the bunny today.",
     "done": lambda d: d["rules_fed"] >= 1},
    {"key": "card", "title": "Fact card", "pay": 25, "needs": "f",
     "say": "card() is a dictionary about the creature on your square. Read one part of it in an if.",
     "code": 'right()\nif card()["hungry"]:\n    feed()\n',
     "hint": 'Use  card()["hearts"]  or  prices()["gold"]  in an  if',
     "done": lambda d: d["card_if"]},
    {"key": "herd", "title": "The whole herd", "pay": 30, "needs": "i",
     "say": "herd() is a list of every creature's card. Go to each one and care for it.",
     "code": 'for c in herd():\n    go(c["x"], c["y"])\n    if hungry():\n        feed()\n',
     "hint": 'Use  for c in herd():  and  go(c["x"], c["y"])',
     "done": lambda d: "for" in d["ideas"] and {"herd", "go"} <= d["used"] and _cares(d) >= 1},
]
JOB_KEYS = [j["key"] for j in JOBS]
DIRTY_JOB = JOB_KEYS.index("wash")      # dirt starts when this job comes up
BORED_JOB = JOB_KEYS.index("pet")
SPARKLE_JOB = JOB_KEYS.index("sparkle")

# ---- 🏅 Goals: doubling ladders, each pays 🍀 -----------------------------------------------
# (stat, icon, text with {n}, first need, first prize). "kinds" has fixed steps instead.
LADDERS = [
    ("hearts", "❤️", "Give {n} hearts", 10, 10),
    ("hatched", "🐣", "Hatch {n} eggs", 3, 15),
    ("kinds", "📖", "Find {n} kinds of creature", 5, 20),
    ("golden", "⭐", "Find {n} golden creature{s}", 1, 30),
    ("dug", "⛏️", "Break {n} rocks", 5, 10),
    ("gems", "💎", "Find {n} gems", 3, 15),
    ("perfect", "💯", "Have {n} perfect day{s}", 1, 20),
    ("days", "📅", "Run {n} ranch days", 5, 10),
]
KIND_STEPS = [5, 10, 15, 20, 25, 30]
PERFECT_PAYS = 50        # a 💯 perfect day pays this many percent more
PERFECT_MIN = 2          # and needs at least this many creatures


# ---- The ranch itself, kept in the student's save -------------------------------------------

def _find(rng, depth):
    weights = [max(1, w + more * depth) if key else max(25, w + more * depth) for key, w, more in FINDS]
    return rng.choices([key for key, _, _ in FINDS], weights)[0]


def _rock(seed, x, y):
    """A rock square, its find fixed by the seed and where it is. Deeper is harder and richer."""
    depth = y - GRASS_ROWS
    rng = random.Random(seed * 1000003 + 7919 * (x + 1) + 104729 * (y + 1))
    return ["rock", 1 + depth // 2, _find(rng, depth)]


def new_land(seed, w=START_W, h=START_H):
    cells = [[["grass"] if y < GRASS_ROWS else _rock(seed, x, y) for x in range(w)] for y in range(h)]
    gx, gy = FIRST_GEM_AT
    cells[gy][gx][2] = "gem"
    return cells


def new_ranch(seed):
    """A ranch on its first morning: one hungry bunny and the first job."""
    ranch = fill({"seed": seed})
    return ranch


def _pet(kind, x, y, gold=False):
    return {"kind": kind, "name": CREATURES[kind][1], "gold": bool(gold), "hearts": 0,
            "hungry": True, "dirty": False, "bored": False, "gift": False, "x": x, "y": y}


def fill(ranch):
    """Adds anything a ranch is missing (an old save, or an empty dict) with its default."""
    seed = ranch.setdefault("seed", 0)
    if not isinstance(ranch.get("cells"), list) or not ranch["cells"]:
        ranch["cells"] = new_land(seed)
        bx, by = BUNNY_AT
        ranch["cells"][by][bx] = ["pet", "1"]
        ranch["pets"] = {"1": _pet("bunny", bx, by)}
        ranch["next_id"] = 2
        ranch["book"] = {"bunny": [1, 0]}
    for key, value in (("day", 0), ("pets", {}), ("next_id", 1), ("clovers", 0), ("earned", 0), ("bag", []),
                       ("book", {}), ("homes", ["land"]), ("has", []), ("job", 0), ("goals", []),
                       ("stats", {}), ("best", 0), ("code", ""), ("rules_code", ""), ("last", 0),
                       ("perfect_days", 0), ("owed_eggs", 0), ("job_days", 0)):
        if key not in ranch:
            ranch[key] = copy.deepcopy(value)
    ranch["h"], ranch["w"] = len(ranch["cells"]), len(ranch["cells"][0])
    levels = ranch.setdefault("levels", {})
    for key in UPGRADES:
        levels.setdefault(key, 0)
    for key in ("hearts", "hatched", "golden", "dug", "gems", "sold", "fed"):
        ranch["stats"].setdefault(key, 0)
    if "land" not in ranch["homes"]:
        ranch["homes"].insert(0, "land")
    return ranch


def free_squares(cells, near=None):
    """Free grass squares (nothing on them). With `near`, nearest first: along its own row first, then
    the rows next to it (so creatures fill a row neatly), a tie going up and left. Without, in reading
    order: the top row from the left first."""
    spots = [(x, y) for y, row in enumerate(cells) for x, cell in enumerate(row) if cell == ["grass"]]
    if near is None:
        return sorted(spots, key=lambda s: (s[1], s[0]))
    nx, ny = near
    return sorted(spots, key=lambda s: (abs(s[1] - ny), abs(s[0] - nx), s[1], s[0]))


def eggs_on(cells, kind=None):
    return sum(1 for row in cells for c in row if c[0] == "egg" and (kind is None or c[1] == kind))


def put_egg(ranch, kind="plain", near=None):
    """An egg on the free grass square nearest `near` (see free_squares). Returns [x, y] or None when
    there's no room."""
    spots = free_squares(ranch["cells"], near)
    if not spots:
        return None
    x, y = spots[0]
    ranch["cells"][y][x] = ["egg", kind]
    return [x, y]


def morning(ranch):
    """What a ranch gets before a day: eggs it is owed (the class goal), and what the job on its card
    needs to be possible (an egg to hatch, a hard rock, a thing to sell), as planet_farm.lesson_rock does."""
    # A class-goal ✨ egg goes at the far end of the grass, so the first square stays free for job 5's egg.
    while ranch["owed_eggs"] > 0 and put_egg(ranch, "sparkly", (ranch["w"] - 1, GRASS_ROWS - 1)):
        ranch["owed_eggs"] -= 1
    job = JOB_KEYS[ranch["job"]] if ranch["job"] < len(JOBS) else None
    eggs, pets = eggs_on(ranch["cells"]), len(ranch["pets"])
    if job == "hatch" and ranch["cells"][0][0] == ["grass"]:     # the job's code hatches on the first square
        ranch["cells"][0][0] = ["egg", "plain"]
    elif job == "hatch" and not eggs_on(ranch["cells"], "plain"):
        put_egg(ranch)
    elif job == "loop" and pets + eggs < 3:
        put_egg(ranch)
    elif job == "perfect" and pets + eggs < 4:
        put_egg(ranch)
    elif job == "sparkle":
        if not eggs_on(ranch["cells"], "sparkly"):
            put_egg(ranch, "sparkly")
        rock = next((c for row in ranch["cells"] for c in row if c[0] == "rock"), None)
        if "gem" not in ranch["bag"] and rock:
            rock[2] = "gem"
    elif job == "sell" and not ranch["bag"]:     # something to sell, even when the bag was emptied by hand
        ranch["bag"].append("gold")
    elif job == "while":
        cells = ranch["cells"]
        for y in range(GRASS_ROWS, len(cells)):
            x = next((x for x, c in enumerate(cells[y]) if c[0] == "rock"), None)
            if x is not None:
                cells[y][x][1] = max(cells[y][x][1], 2 + PICKS[ranch["levels"]["pick"]][0])
                break


def prices(today):
    """Today's 🍀 price for each find: the same for the whole class all day."""
    return {what: max(1, base * PRICE_FACTORS[zlib.crc32(f"ranch:{today}:{what}".encode()) % len(PRICE_FACTORS)] // 100)
            for what, base in PRICES.items()}


def chapter_name(key):
    ch = next(c for c in pixel.CHAPTERS if c["key"] == key)
    return f"{ch['icon']} {ch['name']}"


def open_words(chapters):
    """The words open for a student who has finished these chapters (keys)."""
    return {w[0] for w in WORDS if w[2] in chapters}


def locked_text(word):
    until = WORD_UNTIL.get(word, "")
    return f"{word}() opens when you finish {chapter_name(WORD_CHAPTER[word])}." + (f" {until}" if until else "")


def rules_open(ranch, chapters):
    return "u" in chapters and ranch["levels"]["tank"] >= 1


# ---- One day: the world the program acts on -----------------------------------------------

class _End(Exception):
    """Out of energy: the day (or one creature's rule) stops here."""


class RanchDay:
    """One ranch day: the squares, the pal on them, and the replay. The program's
    words call the methods here; each acting one costs 1 ⚡ and adds a step."""

    def __init__(self, ranch, today, rng):
        self.cells = copy.deepcopy(ranch["cells"])
        self.pets = copy.deepcopy(ranch["pets"])
        self.bag = list(ranch["bag"])
        self.book = copy.deepcopy(ranch["book"])
        self.homes = list(ranch["homes"])
        self.next_id = ranch["next_id"]
        self.ever_hatched = bool(ranch["stats"]["hatched"])
        self.h, self.w = len(self.cells), len(self.cells[0])
        self.x = self.y = 0
        self.energy = ENERGY[ranch["levels"]["energy"]][0]
        self.pick = PICKS[ranch["levels"]["pick"]][0]
        self.prices = prices(today)
        self.rng = rng
        self.line = None
        self.who = None          # None: the pal acts. A pet id: that creature's rule acts
        self.c_energy = 0
        self.steps, self.prints, self.notes = [], [], []
        self.end = None
        self.earned = 0
        self.found = []          # kinds new to the book today
        self.hits = {}           # (x, y) -> hits a rock took today
        self.seen = {(0, 0)}
        self.fed = self.washed = self.petted = self.collected = self.hatched = self.sparkly = 0
        self.dug = self.broke = self.broke_hard = self.sold = self.gems = 0
        self.wasted = self.bumps = self.rock_bumps = 0
        self.waste = {}          # what was wasted -> how many
        self.rules_fed = self.rules_did = 0
        self.golden = 0

    # What the interpreter calls on its world.
    def note(self, text):
        self.prints.append({"step": len(self.steps), "text": text})
        del self.prints[:-cake.MAX_PRINTS]

    def inside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def pet_at(self, x, y):
        cell = self.cells[y][x]
        return self.pets.get(cell[1]) if cell[0] == "pet" else None

    def where(self):
        if self.who is None:
            return self.x, self.y
        pet = self.pets[self.who]
        return pet["x"], pet["y"]

    def spend(self):
        """1 ⚡ for one act, or the end of the day (of this creature's rule) when there's none left."""
        if self.who is None:
            if self.energy <= 0:
                self.end = "tired"
                raise _End()
            self.energy -= 1
        else:
            if self.c_energy <= 0:
                raise _End()
            self.c_energy -= 1
        if len(self.steps) >= MAX_STEPS:
            raise BotError("That's a LOT for one day! Is a loop going round too many times?")

    def step(self, do, **more):
        x, y = self.where()
        step = dict(more, do=do, x=x, y=y, e=self.energy if self.who is None else self.c_energy)
        if self.line:
            step["line"] = self.line
        if self.who is not None:
            step["who"] = self.who
        self.steps.append(step)

    def wasted_step(self, do, why, **more):
        if self.who is None:
            self.wasted += 1
            self.waste[why] = self.waste.get(why, 0) + 1
        self.step(do, waste=why, **more)

    # ---- the pal's acts ----
    def walk(self, way, n=1):
        dx, dy = MOVES[way]
        for _ in range(n):
            self.spend()
            x, y = self.x + dx, self.y + dy
            if not self.inside(x, y) or self.cells[y][x][0] == "rock":
                rock = self.inside(x, y)
                self.bumps += 1
                self.rock_bumps += rock
                self.wasted_step("bump", "rock" if rock else "fence", way=way)
                return False
            self.x, self.y = x, y
            self.seen.add((x, y))
            self.step("move", way=way)
        return True

    def go(self, tx, ty):
        """Walks straight there: across first, then up or down. Stops at rock."""
        while self.x != tx:
            if not self.walk("right" if tx > self.x else "left"):
                return
        while self.y != ty:
            if not self.walk("down" if ty > self.y else "up"):
                return

    def care(self, what):
        """feed(), wash() or pet() on the creature on the pal's square."""
        self.spend()
        pet = self.pet_at(self.x, self.y)
        need = {"feed": "hungry", "wash": "dirty", "pet": "bored"}[what]
        if not pet:
            self.wasted_step(what, "nobody")
        elif not pet[need]:
            self.wasted_step(what, "no_need", id=self.cells[self.y][self.x][1])
        else:
            pet[need] = False
            count = {"feed": "fed", "wash": "washed", "pet": "petted"}[what]
            setattr(self, count, getattr(self, count) + 1)
            self.step(what, id=self.cells[self.y][self.x][1])

    def collect(self):
        self.spend()
        pet = self.pet_at(self.x, self.y)
        if not pet or not pet["gift"]:
            self.wasted_step("collect", "nobody" if not pet else "no_gift")
            return
        pay = gift_pay(pet)
        pet["gift"] = False
        self.earned += pay
        self.collected += 1
        self.step("collect", id=self.cells[self.y][self.x][1], pay=pay)

    def hatch(self):
        self.spend()
        cell = self.cells[self.y][self.x]
        if cell[0] != "egg":
            self.wasted_step("hatch", "no_egg")
            return
        egg = cell[1]
        if egg == "sparkly":
            if "gem" not in self.bag:
                self.wasted_step("hatch", "no_gem", egg=egg)
                return
            self.bag.remove("gem")
        free_home = None
        if egg == "stone":
            homes = ["fire"]
            if "fire" not in self.homes:
                self.homes.append("fire")
                free_home = "fire"
        else:
            homes = self.homes
        kinds = [k for k, c in CREATURES.items() if c[2] in homes]
        if not self.ever_hatched:       # 🎉 a ranch's very first egg is always a kind it hasn't met
            kinds = [k for k in kinds if k not in self.book] or kinds
        kind = self.rng.choices(kinds, [CREATURES[k][3] for k in kinds])[0]
        self.ever_hatched = True
        gold = self.rng.random() < 1 / (GOLD_SPARKLY if egg == "sparkly" else GOLD_PLAIN)
        pid = str(self.next_id)
        self.next_id += 1
        self.pets[pid] = _pet(kind, self.x, self.y, gold)
        self.cells[self.y][self.x] = ["pet", pid]
        count, golds = self.book.get(kind, [0, 0])
        new = not count
        self.book[kind] = [count + 1, golds + bool(gold)]
        if new:
            self.found.append(kind)
        self.hatched += 1
        self.sparkly += egg == "sparkly"
        self.golden += bool(gold)
        self.step("hatch", id=pid, kind=kind, gold=bool(gold), egg=egg, new=new,
                  **({"free_home": free_home} if free_home else {}))

    def dig(self, way):
        self.spend()
        dx, dy = MOVES[way]
        x, y = self.x + dx, self.y + dy
        if not self.inside(x, y) or self.cells[y][x][0] != "rock":
            self.wasted_step("dig", "no_rock", way=way)
            return
        cell = self.cells[y][x]
        cell[1] -= 1
        if cell[1] <= self.pick:        # ⛏️ a better pick takes the last hits off every rock
            cell[1] = 0
        self.dug += 1
        self.hits[(x, y)] = self.hits.get((x, y), 0) + 1
        if cell[1] > 0:
            self.step("dig", way=way, at=[x, y], left=cell[1], find="")
            return
        find = cell[2]
        self.broke += 1
        self.broke_hard += self.hits[(x, y)] >= 2
        self.cells[y][x] = ["egg", "stone"] if find == "stone_egg" else ["grass"]
        more = {}
        if find and find != "stone_egg":
            self.gems += find == "gem"
            if len(self.bag) >= BAG_MAX:
                pay = self.prices[find]
                self.earned += pay
                more["sold"] = pay
                self.notes.append(f"🎒 Your bag was full, so the {FIND_NAMES[find]} sold at once for 🍀 {pay}.")
            else:
                self.bag.append(find)
        self.step("dig", way=way, at=[x, y], left=0, find=find, **more)

    def sell(self, what):
        self.spend()
        if what not in self.bag:
            self.wasted_step("sell", "not_in_bag", what=what)
            return
        self.bag.remove(what)
        pay = self.prices[what]
        self.earned += pay
        self.sold += 1
        self.step("sell", what=what, pay=pay)

    # ---- asking (free) ----
    def look(self, way):
        x0, y0 = self.where()
        dx, dy = MOVES[way]
        x, y = x0 + dx, y0 + dy
        if not self.inside(x, y):
            return "fence"
        return self.what(self.cells[y][x])

    def what(self, cell):
        if cell[0] == "pet":
            return self.pets[cell[1]]["kind"]
        return cell[0] if cell[0] in ("grass", "rock", "egg", "feeder", "bowl") else "grass"

    def here(self):
        if self.who is not None:
            return self.pets[self.who]["kind"]
        return self.what(self.cells[self.y][self.x])

    def ask(self, need):
        pet = self.pets[self.who] if self.who is not None else self.pet_at(self.x, self.y)
        return bool(pet and pet[need])

    def card(self, pid=None):
        """A creature's fact card. On a square with no creature: a card that says what's there."""
        if pid is None:
            cell = self.cells[self.y][self.x]
            pid = cell[1] if cell[0] == "pet" else None
        if pid is None:
            return {"kind": self.here(), "name": "", "hearts": 0, "hungry": False, "dirty": False,
                    "bored": False, "gold": False}
        pet = self.pets[pid]
        return {"kind": pet["kind"], "name": pet["name"], "hearts": pet["hearts"], "hungry": pet["hungry"],
                "dirty": pet["dirty"], "bored": pet["bored"], "gold": pet["gold"]}

    def herd(self):
        return [dict(self.card(pid), x=self.pets[pid]["x"], y=self.pets[pid]["y"])
                for pid in sorted(self.pets, key=int)]

    # ---- a creature's own acts ----
    def beside(self, x, y, thing):
        return any(self.inside(x + dx, y + dy) and self.cells[y + dy][x + dx][0] == thing
                   for dx, dy in MOVES.values())

    def critter(self, what, way=None):
        self.spend()
        pet = self.pets[self.who]
        x, y = pet["x"], pet["y"]
        if what == "hop":
            dx, dy = MOVES[way]
            nx, ny = x + dx, y + dy
            if not self.inside(nx, ny) or self.cells[ny][nx] != ["grass"]:
                self.step("hop", way=way, waste="blocked")
                return
            self.cells[ny][nx], self.cells[y][x] = self.cells[y][x], ["grass"]
            pet["x"], pet["y"] = nx, ny
            self.rules_did += 1
            self.step("hop", way=way)
            return
        need, thing = {"eat": ("hungry", "feeder"), "splash": ("dirty", "bowl"), "nap": ("bored", None)}[what]
        if not pet[need]:
            self.step(what, waste="no_need")
        elif thing and not self.beside(x, y, thing):
            self.step(what, waste="no_" + thing)
        else:
            pet[need] = False
            self.rules_did += 1
            self.rules_fed += what == "eat"
            self.step(what)


# ---- The interpreter: cake.Baker with the ranch's words ---------------------------------------

def _clean(code):
    return str(code).replace(" ", " ").replace("​", "").replace("﻿", "")


def read_fix(line, words):
    """What to type for the slips a beginner makes most, or None."""
    wrote = re.fullmatch(r"([A-Za-z_]+)\s+(\d+)", line)
    if wrote and wrote[1].lower() in MOVES:
        return f"The number goes inside brackets. Write  {wrote[1].lower()}({wrote[2]})"
    wrote = re.fullmatch(r"([A-Za-z_]+)\s+[\"']?([A-Za-z_]+)[\"']?", line)
    if wrote and wrote[1].lower() in ("dig", "look", "sell", "hop"):
        return f'What goes in goes inside brackets, in quotes. Write  {wrote[1].lower()}("{wrote[2].lower()}")'
    asked = re.match(r"(if|elif|while)\s+(not\s+)?([a-z_]+)\(\)\s*=\s*(True|False)\s*:?$", line)
    if asked:
        return f"To ask, write  if {asked[3]}():  with nothing after the ( ) . No  = True  needed"
    if re.match(r"for\b", line) and " in " not in line:
        return "To repeat lines, write it like this:  for i in range(3):"
    bare = re.fullmatch(r"([A-Za-z_]+)\s*\(?", line)
    if bare and bare[1].lower() in words and not line.endswith("("):
        return f"Words need brackets. Write  {bare[1].lower()}()"
    return None


def cant_read(e, code, words):
    """Why the pal can't read a line, and what to type, for a child who has never met Python's own wording."""
    lines = code.split("\n")
    n = e.lineno or 1
    line = lines[n - 1].strip() if n <= len(lines) else ""
    hint = read_fix(line, words)
    if not hint:
        hint = re.sub(r"^Syntax error on line \S+: ", "", syntax_message(e, "def bunny():")).rstrip(".")
        hint = planet.PLAINER.get(hint, hint).replace("the rover", "your pal").replace("rover", "pal")
        if hint.startswith("Python couldn't read it") or "wall_" in hint or "compass" in hint:
            shown = line if len(line) <= 40 else line[:40] + "…"
            hint = (f"Your pal doesn't know what  {shown}  means. Words look like  feed() : a word, "
                    f"with brackets straight after it. Check the spelling")
    return f"Line {n}: {hint}" + ("" if hint[-1] in ':)".' else ".")


def plainer(text):
    for old, new in PLAINER:
        text = text.replace(old, new)
    # right("2"): the number came in quotes. Say what to type instead.
    return re.sub(r"(\w+)\(\) needs a whole number, not '(\d+)'\.",
                  r'\1() needs a number with no quotes round it, like  \1(\2)', text)


class RanchPal(cake.Baker):
    """The 🧍 My pal program: runs once, top to bottom, and its words act on the RanchDay."""
    words = PAL_WORDS
    guesses = RANCH_GUESSES

    def __init__(self, code, world, opened, rng=None):
        code = _clean(code)
        try:
            ast.parse(code)
        except SyntaxError as e:
            err = BotError(cant_read(e, code, self.words))
            err.syntax_line = e.lineno
            raise err
        except (RecursionError, MemoryError):
            raise BotError(DEEP)
        super().__init__(code, world, (), rng=rng)
        self.world = world
        self.opened = set(opened)
        self.sensors.update(dict.fromkeys(self.words))
        self.defs = {n.name: n.lineno for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef)}
        self.used = {n.func.id.lower() for n in ast.walk(self.tree)
                     if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}

    def mine(self, name, frame):
        return name in frame.vars or name in self.globals.vars

    def lookup(self, name, frame):
        if not self.mine(name, frame) and name not in self.funcs:
            low = name.lower()
            if low in self.words:
                example = f"if {low}():" if low in ASKS else f"{low}()"
                raise BotError(f"{low} needs brackets to work. Write  {example}")
            if low in MOVES:
                raise BotError(f'Put quotes round the way:  "{low}"')
            if low in LOOK_WORDS or low in PRICES:
                raise BotError(f'Put quotes round words:  "{low}"')
        try:
            return Brain.lookup(self, name, frame)
        except BotError as err:
            if "Did you mean" in str(err) or name in self.named or name.lower() in ("true", "false", "none"):
                raise
            raise BotError(f'I don\'t know the word  {name} . If you meant a word, put quotes round it:  '
                           f'"{name}" . If you meant a number to remember, set it first, like  {name} = 0')

    def assign(self, name, value, frame):
        if name.lower() in self.words or name in CRITTER_WORDS:
            raise BotError(f"{name} is one of the ranch's words, so it can't be a variable too. "
                           f"Pick another name, like  n  or  thing")
        super().assign(name, value, frame)

    def call_user(self, fn, args):
        want = len(fn.args.args)
        if len(args) != want:
            raise BotError(f"{fn.name}() doesn't take anything in the ( ), because it was made with  "
                           f"def {fn.name}():" if not want else
                           f"{fn.name}() needs {want} value{'s' if want > 1 else ''} in the ( ), like  "
                           f"{fn.name}({', '.join(['3'] * want)})")
        return super().call_user(fn, args)

    def run_statement(self, node, frame):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            raise BotError("import isn't needed on the ranch: everything your pal needs is already here.")
        if isinstance(node, ast.FunctionDef) and (node.name.lower() in self.words or node.name in CRITTER_WORDS
                                                  and type(self) is RanchPal):
            raise BotError(f"{node.name}() is already one of the ranch's words. Pick another name, "
                           f"like  def my_{node.name.lower()}():")
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Name):
            low = node.value.id.lower()
            if low in self.words and not self.mine(node.value.id, frame):
                raise BotError(f"{low} needs brackets to work. Write  {low}()")
        if isinstance(node, (ast.If, ast.While)):
            test = node.test.operand if isinstance(node.test, ast.UnaryOp) else node.test
            if isinstance(test, ast.Call) and isinstance(test.func, ast.Name) and test.func.id.lower() == "look":
                raise BotError('look() gives back a word, not True or False. Compare it with a word:  '
                               'if look("down") == "rock":')
            if isinstance(test, ast.Call) and isinstance(test.func, ast.Name) and test.func.id.lower() == "here":
                raise BotError('here() gives back a word, not True or False. Compare it with a word:  '
                               'if here() == "egg":')
        super().run_statement(node, frame)

    def way(self, node, frame, word):
        """A way: "down" in quotes, a variable holding it, or (forgiven) the bare word down."""
        if isinstance(node, ast.Name) and node.id.lower() in MOVES and not self.mine(node.id, frame):
            return node.id.lower()
        way = self.eval(node, frame)
        if not isinstance(way, str) or way.strip().lower() not in MOVES:
            raise BotError(WAY_HOW.format(w=word))
        return way.strip().lower()

    def none(self, node, word):
        if node.args:
            raise BotError(f"{word}() doesn't take anything in the ( ). Write  {word}()")

    def call(self, node, frame):
        if isinstance(node.func, ast.Name) and node.func.id not in self.funcs:
            name, low = node.func.id, node.func.id.lower()
            if low in self.words:
                if node.keywords:
                    raise BotError(plainer("Commands don't take name=value arguments here."))
                self.world.line = node.lineno
                return self.word(low, node, frame)
            if low in self.guesses:
                raise BotError(self.guesses[low])
            if low in cake.COMMANDS:
                raise BotError(f"{low}() bakes cakes in the 🎂 Bake tab. Here your pal knows words like  feed()  and  right()")
            if name in self.defs:
                raise BotError(f"{name}() is made with def further down, on line {self.defs[name]}. The program "
                               f"runs from the top, so move the def above the first line that uses {name}().")
            if name not in cake.HELPERS and name != "range":
                near = difflib.get_close_matches(low, list(self.words) + list(self.funcs), 1, 0.7)
                raise BotError(f"I don't know the word {name}(). Did you mean  {near[0]}() ?" if near else
                               f"Your pal doesn't know {name}(). Press ❓ Words to see every word, "
                               f"or make {name}() yourself with def.")
        return super().call(node, frame)

    def word(self, name, node, frame):
        world = self.world
        if name not in self.opened:
            raise BotError(locked_text(name))
        if name in MOVES:
            if len(node.args) > 1:
                raise BotError(f"{name}() takes one number at most, like  {name}(3)")
            n = self.number(self.eval(node.args[0], frame), f"{name}()") if node.args else 1
            if n < 0 or n > MAX_WALK:
                raise BotError(f"{name}() walks 0 to {MAX_WALK} squares. Use a smaller number.")
            world.walk(name, n)
            return None
        if name in ("feed", "wash", "pet"):
            self.none(node, name)
            world.care(name)
            return None
        if name in ("collect", "hatch"):
            self.none(node, name)
            getattr(world, name)()
            return None
        if name == "dig":
            if len(node.args) != 1:
                raise BotError(WAY_HOW.format(w="dig"))
            world.dig(self.way(node.args[0], frame, "dig"))
            return None
        if name == "look":
            if len(node.args) != 1:
                raise BotError(WAY_HOW.format(w="look"))
            return world.look(self.way(node.args[0], frame, "look"))
        if name == "sell":
            if len(node.args) != 1:
                raise BotError(SELL_HOW)
            arg = node.args[0]
            what = arg.id.lower() if isinstance(arg, ast.Name) and arg.id.lower() in PRICES \
                and not self.mine(arg.id, frame) else self.eval(arg, frame)
            if not isinstance(what, str) or what.strip().lower() not in PRICES:
                said = f'"{what}"' if isinstance(what, str) else cake.show(what)
                raise BotError(f"{said} can't be sold. You can sell: " + ", ".join(f'"{k}"' for k in PRICES) + ".")
            world.sell(what.strip().lower())
            return None
        if name == "go":
            if len(node.args) != 2:
                raise BotError('go() needs two numbers: across, then down, like  go(2, 1)  or  go(c["x"], c["y"])')
            tx, ty = (self.number(self.eval(a, frame), "go()") for a in node.args)
            if not world.inside(tx, ty):
                raise BotError(f"go({tx}, {ty}) is off the ranch. It is {world.w} squares across (0 to "
                               f"{world.w - 1}) and {world.h} down (0 to {world.h - 1}).")
            world.go(tx, ty)
            return None
        self.none(node, name)
        if name in ASKS:
            return world.ask(name)
        if name == "here":
            return world.here()
        if name == "energy":
            return world.energy
        if name == "bag":
            return list(world.bag)
        if name == "prices":
            return dict(world.prices)
        if name == "card":
            return world.card()
        if name == "herd":
            return self.fits(world.herd())
        raise BotError(f"{name}() can't be used here.")


class RanchCritter(RanchPal):
    """The 🐾 Creature rules program: its defs, one per kind, run once a day for each creature of that kind."""
    words = CRITTER_WORDS
    guesses = CRITTER_GUESSES

    def __init__(self, code, world, rng=None):
        super().__init__(code, world, CRITTER_WORDS, rng)
        for node in self.tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.Assign, ast.Expr)) or \
                    isinstance(node, ast.Expr) and not (isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)):
                err = BotError("Everything here goes inside a def named after a creature, like  def bunny():  "
                               "Code for your pal goes in the 🧍 My pal tab.")
                err.line = node.lineno
                raise err
        for node in self.tree.body:
            if isinstance(node, ast.FunctionDef) and node.name in CREATURES and node.args.args:
                err = BotError(f"def {node.name}(): takes nothing in the ( ). Write  def {node.name}():")
                err.line = node.lineno
                raise err

    def word(self, name, node, frame):
        world = self.world
        if world.who is None:
            raise BotError(f"{name}() only works inside a creature's own def, like  def bunny():")
        if name in CRITTER_DO:
            if name == "hop":
                if len(node.args) != 1:
                    raise BotError(WAY_HOW.format(w="hop"))
                world.critter("hop", self.way(node.args[0], frame, "hop"))
            else:
                self.none(node, name)
                world.critter(name)
            return None
        if name == "look":
            if len(node.args) != 1:
                raise BotError(WAY_HOW.format(w="look"))
            return world.look(self.way(node.args[0], frame, "look"))
        self.none(node, name)
        return world.here() if name == "here" else world.ask(name)


def _attempt(run):
    """Run a program: (error, line), both None when it went fine (running out of ⚡ is fine)."""
    try:
        run()
    except _End:
        pass
    except _TooLong as e:
        if e.in_loop == "while":
            return ("Your program ran too long. A while loop needs something inside it that changes what "
                    "it asks, like  right()  or  dig(\"down\")"), e.line
        return plainer(str(e)), e.line
    except BotError as e:
        return plainer(str(e)), e.line or getattr(e, "syntax_line", None)
    except (RecursionError, MemoryError):
        return DEEP, None
    return None, None


def ideas(tree):
    return planet_farm.ideas(tree)


def run_rules(day, code, ranch):
    """Every creature whose kind has a def runs it once, with its own ⚡. A mistake in one
    kind's rule stops only that kind. Returns (error, line) for the first mistake."""
    try:
        critter = RanchCritter(code, day, day.rng)
        critter.budget = CRITTER_BUDGET
        critter.run()
    except BotError as e:
        line = e.line or getattr(e, "syntax_line", None)
        text = re.sub(r"^Line \d+: ", "", plainer(str(e)))
        return (f"In your 🐾 Creature rules, line {line}: {text}" if line else f"In your 🐾 Creature rules: {text}"), line
    except (RecursionError, MemoryError):
        return f"In your 🐾 Creature rules: {DEEP}", None
    tank = TANKS[ranch["levels"]["tank"]][0]
    broken = {}
    for pid in sorted(day.pets, key=int):
        kind = day.pets[pid]["kind"]
        if kind not in critter.funcs or kind in broken:
            continue
        day.who, day.c_energy = pid, tank
        critter.ops, critter.budget = 0, CRITTER_BUDGET
        error, line = _attempt(lambda: critter.call_user(critter.funcs[kind], []))
        if error:
            text = re.sub(r"^Line \d+: ", "", error)
            broken[kind] = (f"In your {kind} rule, line {line}: {text}" if line else f"In your {kind} rule: {text}", line)
    day.who = None
    return next(iter(broken.values()), (None, None))


def day_summary(day, tree, used, ranch, error):
    """What a day did, for the jobs: counts, the ideas the code used and how the herd ended up."""
    pets = day.pets
    cared = sum(1 for p in pets.values() if not (p["hungry"] or p["dirty"] or p["bored"]))
    top = all((x, y) in day.seen for y in range(GRASS_ROWS) for x in range(day.w))
    card_if = any(isinstance(n, (ast.If, ast.While)) and any(
        isinstance(m, ast.Call) and isinstance(m.func, ast.Name) and m.func.id in ("card", "prices")
        for m in ast.walk(n.test)) for n in ast.walk(tree)) if tree else False
    return {"fed": day.fed, "washed": day.washed, "petted": day.petted, "collected": day.collected,
            "hatched": day.hatched, "sparkly": day.sparkly, "dug": day.dug, "broke": day.broke,
            "broke_hard": day.broke_hard, "sold": day.sold, "wasted": day.wasted, "cared": cared,
            "of": len(pets), "perfect": not error and not day.wasted and len(pets) >= PERFECT_MIN and cared == len(pets),
            "ideas": set(ideas(tree)) if tree else set(), "used": used,
            "asked": bool(used & {"hungry", "dirty", "bored", "gift", "here", "look", "card"}),
            "rules_fed": day.rules_fed, "top_rows_seen": top, "card_if": card_if and not error}


def check_jobs(ranch, summary, chapters):
    """Pays the job on the card if this day did it. One job a day, so each idea gets a run of its own."""
    if ranch["job"] >= len(JOBS):
        return []
    job = JOBS[ranch["job"]]
    if job.get("needs") and job["needs"] not in chapters:
        return []
    if not job["done"](summary):
        ranch["job_days"] += 1
        return []
    ranch["job"] += 1
    ranch["job_days"] = 0
    ranch["clovers"] += job["pay"]
    ranch["earned"] += job["pay"]
    return [{"key": job["key"], "n": ranch["job"], "title": job["title"], "pay": job["pay"]}]


def night(ranch, rng):
    """Night falls: every creature with no needs left gets ❤️ and a 🎁, enough hearts lay an egg,
    and every creature wakes up with new needs."""
    out = {"hearts": [], "missed": [], "eggs": [], "gifts": [], "no_room": False}
    for pid in sorted(ranch["pets"], key=int):
        pet = ranch["pets"][pid]
        if pet["hungry"] or pet["dirty"] or pet["bored"]:
            out["missed"].append(pid)
            continue
        pet["hearts"] += 1
        pet["gift"] = True
        out["hearts"].append(pid)
        out["gifts"].append(pid)
        if pet["hearts"] % HEARTS_EGG == 0:
            if eggs_on(ranch["cells"]) >= EGGS_MAX:
                continue
            # ✨ Sparkly eggs come once the ranch has learnt about them: before, every egg can hatch.
            kind = "sparkly" if ranch["job"] >= SPARKLE_JOB and rng.randrange(SPARKLY_ODDS) == 0 else "plain"
            at = put_egg(ranch, kind, (pet["x"], pet["y"]))
            if at:
                out["eggs"].append({"x": at[0], "y": at[1], "egg": kind, "from": pid})
            else:
                out["no_room"] = True
    ranch["stats"]["hearts"] += len(out["hearts"])
    pets = [ranch["pets"][pid] for pid in sorted(ranch["pets"], key=int)]
    for pet in pets:
        pet["hungry"] = True
        pet["dirty"] = ranch["job"] >= DIRTY_JOB and rng.randrange(DIRTY_ODDS) == 0
        pet["bored"] = ranch["job"] >= BORED_JOB and rng.randrange(BORED_ODDS) == 0
    # The job on the card always gets a creature that needs it: the first one, the bunny, where
    # the job's own code walks to.
    if pets and ranch["job"] == DIRTY_JOB:
        pets[0]["dirty"] = True
    if pets and ranch["job"] == BORED_JOB:
        pets[0]["bored"] = True
    out["note"] = "No room for an egg! Dig some rock, or buy more land." if out["no_room"] else None
    return out


def stat(ranch, name):
    if name == "kinds":
        return len(ranch["book"])
    if name == "golden":
        return sum(g for _, g in ranch["book"].values())
    if name == "days":
        return ranch["day"]
    if name == "perfect":
        return ranch["perfect_days"]
    return ranch["stats"].get(name, 0)


def goal_list(ranch):
    """Every goal on the board: for each ladder, the ones reached and the next one."""
    out = []
    for name, icon, text, need, prize in LADDERS:
        steps = KIND_STEPS if name == "kinds" else None
        for k in range(60):
            n = steps[k] if steps else need * 2 ** k
            key = f"{name}:{n}"
            out.append({"key": key, "icon": icon, "text": text.format(n=f"{n:,}", s="" if n == 1 else "s"), "stat": name,
                        "need": n, "prize": prize * 2 ** k})
            if key not in ranch["goals"] or (steps and k == len(steps) - 1):
                break
    return out


def check_goals(ranch):
    reached = []
    while True:
        new = [g for g in goal_list(ranch) if g["key"] not in ranch["goals"] and stat(ranch, g["stat"]) >= g["need"]]
        if not new:
            return reached
        for goal in new:
            ranch["goals"].append(goal["key"])
            ranch["clovers"] += goal["prize"]
            ranch["earned"] += goal["prize"]
            reached.append({"icon": goal["icon"], "text": goal["text"], "prize": goal["prize"]})


def tips(day, error, chapters, ranch, summary, job_done):
    """The one line most worth reading after a day."""
    if error:
        return []
    asks = "w" in chapters
    job = JOBS[ranch["job"]] if ranch["job"] < len(JOBS) else None
    if job and job["key"] == "school" and not job_done and not summary["rules_fed"] and any(
            s["do"] == "feed" and "waste" not in s and "who" not in s
            and day.pets.get(s.get("id"), {}).get("kind") == "bunny" for s in day.steps):
        return ["🥣 Your pal fed the bunny first, so it wasn't hungry when its own rule ran. "
                "For this job, take  feed()  out of your 🧍 My pal code."]
    if day.rock_bumps:
        n = day.rock_bumps
        return [f"🪨 Rock blocked your pal {n} time{'s' if n > 1 else ''}. Dig it first, like  dig(\"down\") , "
                f"or walk round it."]
    if day.wasted:
        n = day.wasted
        if asks:
            ask = ("if hungry():" if day.waste.get("no_need") or day.waste.get("nobody")
                   else 'if look("down") == "rock":' if day.waste.get("no_rock")
                   else "if gift():" if day.waste.get("no_gift") else 'if here() == "egg":')
            return [f"{n} ⚡ went on nothing. Ask first:  {ask}"]
        why = max(day.waste, key=day.waste.get)
        plain = {"nobody": "there was no creature on that square", "no_need": "that creature didn't need it",
                 "no_gift": "there was no 🎁 gift there", "no_egg": "there was no egg there",
                 "no_gem": "a ✨ sparkly egg needs a 💎 gem in your bag first",
                 "no_rock": "there was no rock that way", "fence": "your pal walked into the fence",
                 "not_in_bag": "that wasn't in your bag", "rock": "rock was in the way"}[why]
        return [f"{n} ⚡ went on nothing: {plain}. Walk onto a creature before you feed() it."
                if why == "nobody" else f"{n} ⚡ went on nothing: {plain}."]
    if day.end == "tired":
        return [f"⚡ Your pal ran out of energy on line {day.line}. Everything done today still counts. "
                f"More ⚡ energy is in the 🛒 Shop."]
    if not job_done and job and (not job.get("needs") or job["needs"] in chapters):
        return ["📋 " + job["hint"]]
    if summary["of"] and summary["cared"] < summary["of"]:
        n = summary["of"] - summary["cared"]
        return [f"💭 {n} creature{'s were' if n > 1 else ' was'} missed today, so no ❤️ tonight. "
                f"Walk to every creature: a loop can do it."]
    if not day.steps and not day.prints:
        return ["Your pal didn't do anything today. Give it a job, like  feed()"]
    return []


def run_day(ranch, code, rules=None, chapters=(), today="2000-01-01"):
    """Run the pal's program (and the creature rules) as one ranch day, then the night. Changes ranch.

    chapters: the Pixel Pals chapter keys this student has finished (the server opens them all for
    the teacher's "open every word" and for admins). rules: the 🐾 Creature rules code (None keeps
    the saved one)."""
    fill(ranch)
    chapters = set(chapters)
    code = str(code)[:cake.MAX_CODE + 1]
    if rules is not None:
        ranch["rules_code"] = str(rules)[:cake.MAX_CODE]
    morning(ranch)
    rng = random.Random(ranch["seed"] * 1000003 + ranch["day"])
    day = RanchDay(ranch, today, rng)
    start = {"cells": seen_cells(ranch["cells"]), "pets": copy.deepcopy(ranch["pets"]), "bag": list(ranch["bag"])}
    memory = MEMORY[ranch["levels"]["memory"]][0]
    lines = planet.code_lines(code)
    error = line = pal = None
    where = None
    rules_go = rules_open(ranch, chapters) and ranch["rules_code"].strip()
    if lines > memory:
        error, where = (f"🧠 Your pal remembers {memory} lines, and your program is {lines}. Put the part "
                        f"that repeats in a loop, or buy 🧠 More memory in the 🛒 Shop."), "pal"
    elif rules_go and planet.code_lines(ranch["rules_code"]) > memory:
        error, where = (f"🧠 Your creatures remember {memory} lines too, and their rules are "
                        f"{planet.code_lines(ranch['rules_code'])}. Make them shorter, or buy 🧠 More memory."), "rules"
    else:
        try:
            pal = RanchPal(code, day, open_words(chapters), random.Random(rng.random()))
        except BotError as e:
            error, line, where = plainer(str(e)), e.line or getattr(e, "syntax_line", None), "pal"
        except (RecursionError, MemoryError):
            error, where = DEEP, "pal"
        if pal:
            error, line = _attempt(pal.run)
            where = "pal" if error else None
    rules_error = rules_line = None
    if pal and rules_go:
        rules_error, rules_line = run_rules(day, ranch["rules_code"], ranch)
        if rules_error and not error:
            error, line, where = rules_error, rules_line, "rules"
    pal_error = where == "pal"
    ranch["code"] = code[:cake.MAX_CODE]
    tree = pal.tree if pal else None
    used = pal.used if pal else set()
    out = {"steps": day.steps, "start": start, "error": error, "line": line, "error_in": where,
           "prints": day.prints, "end": "error" if pal_error else day.end or "done",
           "energy": ENERGY[ranch["levels"]["energy"]][0], "earned": 0, "bonus": 0, "wasted": day.wasted,
           "cared": 0, "of": len(ranch["pets"]), "perfect": False, "night": None, "jobs": [], "goals": [],
           "found": [], "hatched": [], "tips": [], "notes": list(day.notes), "counted": False, "dug": 0,
           "broke": 0, "sold": 0, "ideas": sorted(ideas(tree)) if tree else []}
    # A day the pal never did anything in (the code couldn't be read, or stopped on its first
    # line) isn't used up: nothing happened, so no night falls.
    if not day.steps and (error or not pal):
        out["view"] = view(ranch, chapters, today)
        return out
    summary = day_summary(day, tree, used, ranch, pal_error)
    perfect = summary["perfect"]
    bonus = day.earned * PERFECT_PAYS // 100 if perfect else 0
    ranch.update(cells=day.cells, pets=day.pets, bag=day.bag, book=day.book, homes=day.homes, next_id=day.next_id)
    ranch["clovers"] += day.earned + bonus
    ranch["earned"] += day.earned + bonus
    ranch["day"] += 1
    ranch["perfect_days"] += perfect
    st = ranch["stats"]
    st["hatched"] += day.hatched
    st["golden"] += day.golden
    st["dug"] += day.broke
    st["gems"] += day.gems
    st["sold"] += day.sold
    st["fed"] += day.fed
    ranch["best"] = max(ranch["best"], day.earned + bonus)
    out.update(counted=True, earned=day.earned + bonus, bonus=bonus, cared=summary["cared"], of=summary["of"],
               perfect=perfect, found=day.found, dug=day.dug, broke=day.broke, sold=day.sold,
               hatched=[{"id": s["id"], "kind": s["kind"], "gold": s["gold"], "new": s["new"]}
                        for s in day.steps if s["do"] == "hatch" and "waste" not in s])
    out["jobs"] = check_jobs(ranch, summary, chapters)
    out["night"] = night(ranch, rng)
    out["goals"] = check_goals(ranch)
    out["tips"] = tips(day, pal_error, chapters, ranch, summary, bool(out["jobs"]))
    if out["night"]["note"]:
        out["notes"].append(out["night"]["note"])
    out["view"] = view(ranch, chapters, today)
    return out


# ---- Things done between days: buying, selling by hand, naming ---------------------------------

def price(ranch, kind, what):
    """(🍀 it costs now, None) or (None, why it can't be bought)."""
    if kind == "upgrade" and what in UPGRADES:
        levels, at = UPGRADES[what]["levels"], ranch["levels"][what]
        return (levels[at + 1][-1], None) if at + 1 < len(levels) else (None, "That's as big as it gets!")
    if kind == "home" and what in HOMES:
        return (None, "You have that home already.") if what in ranch["homes"] else (HOMES[what]["cost"], None)
    if kind == "thing" and what in THINGS:
        n = sum(1 for row in ranch["cells"] for c in row if c[0] == what)
        if n >= THINGS[what]["max"]:
            return None, f"{THINGS[what]['max']} is the most a ranch can have."
        return THINGS[what]["cost"] * (n + 1), None
    if kind == "yard" and what in YARD_BY_KEY:
        return (None, "You have that already.") if what in ranch["has"] else (YARD_BY_KEY[what]["cost"], None)
    return None, "The shop doesn't have that."


def buy(ranch, kind, what, x=None, y=None):
    """Spend clovers. Returns {"error"} or {"bought": name}."""
    fill(ranch)
    cost, why = price(ranch, kind, what)
    if cost is None:
        return {"error": why}
    if kind == "thing":
        ok = isinstance(x, int) and isinstance(y, int) and not isinstance(x, bool) and not isinstance(y, bool) \
            and 0 <= y < ranch["h"] and 0 <= x < ranch["w"]
        if not ok or ranch["cells"][y][x] != ["grass"]:
            return {"error": f"Tap an empty grass square for the {THINGS[what]['icon']} {THINGS[what]['name'].lower()}."}
    if ranch["clovers"] < cost:
        return {"error": f"That costs 🍀 {cost}, and you have 🍀 {ranch['clovers']}. Run a few more days!"}
    ranch["clovers"] -= cost
    if kind == "upgrade":
        ranch["levels"][what] += 1
        if what == "land":
            grow_land(ranch)
        name = UPGRADES[what]["name"]
    elif kind == "home":
        ranch["homes"].append(what)
        name = HOMES[what]["name"]
    elif kind == "thing":
        ranch["cells"][y][x] = [what]
        name = THINGS[what]["name"]
    else:
        ranch["has"].append(what)
        name = YARD_BY_KEY[what]["name"]
    return {"bought": name, "kind": kind, "what": what}


def grow_land(ranch):
    """One more row of rock at the bottom, or one more column at the right, to the land level's size."""
    w, h = LAND[ranch["levels"]["land"]][:2]
    cells, seed = ranch["cells"], ranch["seed"]
    while len(cells) < h:
        y = len(cells)
        cells.append([_rock(seed, x, y) for x in range(len(cells[0]))])
    for y, row in enumerate(cells):
        while len(row) < w:
            row.append(["grass"] if y < GRASS_ROWS else _rock(seed, len(row), y))
    ranch["h"], ranch["w"] = len(cells), len(cells[0])


def sell_by_hand(ranch, what, today):
    """🎒 Sell one find from the bag panel. Selling by hand is trading, not the ranch's work."""
    fill(ranch)
    if what not in PRICES:
        return {"error": "That can't be sold."}
    if what not in ranch["bag"]:
        return {"error": f"There's no {FIND_NAMES[what]} in your bag."}
    pay = prices(today)[what]
    ranch["bag"].remove(what)
    ranch["clovers"] += pay
    ranch["earned"] += pay
    ranch["stats"]["sold"] += 1
    return {"sold": what, "pay": pay}


def name_pet(ranch, pid, name):
    """🏷️ The owner names a creature. A name the class shouldn't see keeps the kind's name."""
    fill(ranch)
    pet = ranch["pets"].get(str(pid))
    if not pet:
        return {"error": "That creature isn't there any more."}
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:NAME_MAX]
    if not name:
        pet["name"] = CREATURES[pet["kind"]][1]
        return {"name": pet["name"]}
    if not pixel.made_name_ok(name):
        return {"error": "Pick a different name.", "name": pet["name"]}
    pet["name"] = name
    return {"name": name}


def give_egg(ranch):
    """A free ✨ sparkly egg next morning (the class goal): placed now if there's room, else owed."""
    fill(ranch)
    if not put_egg(ranch, "sparkly"):
        ranch["owed_eggs"] += 1


# ---- What the page shows ---------------------------------------------------------------------

def shop(ranch):
    clovers = ranch["clovers"]
    ups = []
    for key, up in UPGRADES.items():
        levels, at = up["levels"], ranch["levels"][key]
        nxt = levels[at + 1] if at + 1 < len(levels) else None
        school = key == "tank" and not at      # the first level of the tank is 🎓 Creature school itself
        ups.append({"key": key, "icon": up["icon"], "name": "More creature ⚡" if key == "tank" and at else up["name"],
                    "now": "not yet" if school else up["say"].format(*levels[at][:-1]),
                    "next": nxt and up["say"].format(*nxt[:-1]), "cost": nxt and nxt[-1],
                    "can": bool(nxt) and clovers >= nxt[-1]})
    homes = [{"key": k, "icon": h["icon"], "name": h["name"], "cost": h["cost"], "have": k in ranch["homes"],
              "kinds": [CREATURES[c][0] for c in CREATURES if CREATURES[c][2] == k],
              "can": k not in ranch["homes"] and clovers >= h["cost"]} for k, h in HOMES.items() if k != "land"]
    things = []
    for k, t in THINGS.items():
        cost, why = price(ranch, "thing", k)
        things.append({"key": k, "icon": t["icon"], "name": t["name"], "say": t["say"], "cost": cost,
                       "why": why, "can": cost is not None and clovers >= cost})
    yard = [{"key": y["key"], "icon": y["icon"], "name": y["name"], "cost": y["cost"], "have": y["key"] in ranch["has"],
             "can": y["key"] not in ranch["has"] and clovers >= y["cost"]} for y in YARD]
    return {"upgrades": ups, "homes": homes, "things": things, "yard": yard}


def next_up(ranch, shop_now, goals):
    """The 🎯 chip under the ranch: the nearest goal, or the cheapest useful shop thing not yet affordable."""
    near = [g for g in goals if not g["done"]]
    goal = min(near, key=lambda g: (g["need"] - g["have"]) / max(1, g["need"]), default=None)
    things = [(u["cost"], u["icon"], f"{u['name']}: {u['next']}") for u in shop_now["upgrades"] if u["next"]] + \
             [(h["cost"], h["icon"], f"{h['name']} for {''.join(h['kinds'][:3])}") for h in shop_now["homes"] if not h["have"]]
    left = [t for t in things if t[0] > ranch["clovers"]]
    buy_next = min(left, default=None)
    if goal and (not buy_next or (goal["need"] - goal["have"]) / max(1, goal["need"]) <= .5):
        return {"kind": "goal", "icon": goal["icon"], "text": goal["text"], "have": goal["have"], "need": goal["need"]}
    if buy_next:
        return {"kind": "shop", "icon": buy_next[1], "text": buy_next[2], "cost": buy_next[0],
                "have": ranch["clovers"], "need": buy_next[0]}
    return None


def book_view(ranch):
    kinds = []
    for home in HOME_ORDER:
        for key, (emoji, name, h, weight) in CREATURES.items():
            if h == home:
                count, golds = ranch["book"].get(key, [0, 0])
                kinds.append({"key": key, "emoji": emoji, "name": name, "home": home, "count": count,
                              "gold": golds, "have": bool(count)})
    found = sum(1 for k in kinds if k["have"])
    return {"kinds": kinds, "found": found, "of": len(CREATURES), "title": KEEPER if found == len(CREATURES) else None,
            "homes": {k: {"icon": h["icon"], "name": h["name"]} for k, h in HOMES.items()}}


def pet_cards(ranch):
    return [dict(pet, id=pid, emoji=CREATURES[pet["kind"]][0], kind_name=CREATURES[pet["kind"]][1],
                 gift_pay=gift_pay(pet))
            for pid, pet in sorted(ranch["pets"].items(), key=lambda kv: int(kv[0]))]


def words_view(chapters):
    opened = open_words(chapters)
    return [{"word": w, "who": who, "say": say, "example": example, "chapter": ch,
             "chapter_name": chapter_name(ch), "open": w in opened,
             "locked": None if w in opened else locked_text(w) if who != "tab" else
             f"🐾 Creature rules open when you finish {chapter_name(ch)}."}
            for w, who, ch, say, example, until in WORDS]


def seen_cells(cells):
    """The land as a page shows it: what is inside each rock stays a surprise until it is dug."""
    return [[c[:2] if c[0] == "rock" else list(c) for c in row] for row in cells]


def yard(ranch):
    """What anyone may see of a ranch: the land, the creatures and the things round it."""
    return {"day": ranch["day"], "w": ranch["w"], "h": ranch["h"], "cells": seen_cells(ranch["cells"]), "pets": pet_cards(ranch),
            "homes": list(ranch["homes"]), "yard": [dict(YARD_BY_KEY[k]) for k in ranch["has"] if k in YARD_BY_KEY],
            "found": len(ranch["book"]), "of": len(CREATURES),
            "title": KEEPER if len(ranch["book"]) == len(CREATURES) else None}


def view(ranch, chapters=(), today="2000-01-01"):
    """Everything the student's page shows."""
    fill(ranch)
    chapters = set(chapters)
    morning(ranch)
    job = JOBS[ranch["job"]] if ranch["job"] < len(JOBS) else None
    goals = [dict(g, have=min(g["need"], stat(ranch, g["stat"])), done=g["key"] in ranch["goals"])
             for g in goal_list(ranch)]
    shop_now = shop(ranch)
    out = dict(yard(ranch), clovers=ranch["clovers"], earned=ranch["earned"], best=ranch["best"],
               energy=ENERGY[ranch["levels"]["energy"]][0], memory=MEMORY[ranch["levels"]["memory"]][0],
               rules_energy=TANKS[ranch["levels"]["tank"]][0], levels=dict(ranch["levels"]),
               bag=list(ranch["bag"]), bag_max=BAG_MAX, prices=prices(today),
               finds={k: {"icon": FIND_ICONS[k], "name": FIND_NAMES[k]} for k in PRICES},
               book=book_view(ranch), code=ranch["code"], rules_code=ranch["rules_code"],
               rules_open=rules_open(ranch, chapters), rules_chapter="u" in chapters,
               starter=JOBS[0]["code"], perfect_days=ranch["perfect_days"], stats=dict(ranch["stats"]),
               eggs_max=EGGS_MAX, owed_eggs=ranch["owed_eggs"], name_max=NAME_MAX, pal_start=[0, 0],
               words=words_view(chapters), shop=shop_now, goals=goals)
    out["job"] = job and {"n": ranch["job"] + 1, "of": len(JOBS), "key": job["key"], "title": job["title"],
                          "say": job["say"], "code": job["code"], "pay": job["pay"], "days": ranch["job_days"],
                          "waits": None if not job.get("needs") or job["needs"] in chapters else
                          f"This job opens when you finish {chapter_name(job['needs'])}. "
                          f"Until then, keep ranching: hatch eggs, fill your 📖 Book and look in the 🛒 Shop."}
    out["next_up"] = next_up(ranch, shop_now, goals)
    return out
