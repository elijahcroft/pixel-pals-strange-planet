# Pixel Pals and Strange Planet

Two classroom games where the way to play is to write Python. One computer runs the server, and everyone else joins from a browser on the same Wi-Fi.

**🎨 Pixel Pals.** Draw a character in the pixel art studio, bring it to life with code, then meet everyone else's in the Hang out. There are homes to furnish, pets, a creature ranch, a bakery and an arcade, and coding is what opens them.

![Pixel Pals](docs/pixel-pals.png)

**🪐 Strange Planet.** Drive a rover through zones that each hide one physics rule: ice, wind, crumbling ground, sunlight, portals. Nobody explains the rule. You find it by running code and watching what happens.

![Strange Planet](docs/strange-planet.png)

## Run it

You need Python 3 and nothing else.

```
git clone https://github.com/elijahcroft/pixel-pals-strange-planet.git
cd pixel-pals-strange-planet
python3 server.py
```

It prints the address students open, and a teacher key for the teacher pages.

| Page | What it's for |
|---|---|
| `/` | Students pick a game |
| `/pixel/teacher`, `/planet/teacher` | See who's stuck, and open or close parts of each game |
| `/pixel/show`, `/planet/show` | For the projector |

The key is new each time the server starts. To choose your own, set `TEACHER_KEY`:

```
TEACHER_KEY=something-only-you-know python3 server.py
```

`MAZE_PORT` changes the port from 8000, and `MAZE_STATE_FILE` changes where progress is saved.

## Good to know

- **Student code** in the missions runs in a small interpreter with no imports, attribute access or builtins, so it never runs as real Python on your computer. The Arcade does run real Python, inside a sandboxed frame in the student's own browser.
- **Student data** stays in `scores.json` and `pixel_photos/` next to the server. Git ignores both. Keep it that way: they hold names and work.
- **It's made for a classroom network.** Students join with a name and no password, so don't put it on the open internet.
- **The Arcade loads Python from a CDN.** If your school blocks that, run `python3 tools/get_pyodide.py` once to keep a copy.
- **The Arcade's idea helper is optional.** It uses DeepSeek, and only works if you set `DEEPSEEK_API_KEY`. It sends the game idea and the code, with no names.
- **The name `ej`** is a test account with everything open. Only the computer running the server can use it.

## Guides

[Pixel Pals](PIXEL_PALS_GUIDE.md), [Strange Planet](STRANGE_PLANET_GUIDE.md) and [the bakery](CAKE_SHOP_GUIDE.md), with lesson plans.

## Tests

```
python3 -m unittest discover -p "test_*.py"
```

Some of them also need Node.
