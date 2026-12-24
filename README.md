# Pixel Pals and Strange Planet

Two classroom games where the way to play is to write Python. One computer runs the server, and everyone else joins from a browser on the same Wi-Fi.

**🎨 Pixel Pals.** Draw a character in the pixel art studio, bring it to life with code, then meet everyone else's in the Hang out. There are homes to furnish, pets, a creature ranch, a bakery and an arcade, and coding is what opens them.

![Pixel Pals](docs/pixel-pals.png)

**🪐 Strange Planet.** Drive a rover through zones that each hide one physics rule: ice, wind, crumbling ground, sunlight, portals. Nobody explains the rule. You find it by running code and watching what happens.

![Strange Planet](docs/strange-planet.png)

## Start it

1. **Get Python 3.9 or newer**, if you don't have it: [python.org/downloads](https://www.python.org/downloads/). It's free, and there's nothing else to install.
2. **[Download the games](https://github.com/elijahcroft/pixel-pals-strange-planet/archive/refs/heads/main.zip)** and unzip the folder.
3. **Open the start file** in the folder:

   | Your computer | Double-click |
   |---|---|
   | Windows | `Start on Windows.bat` |
   | Mac | `Start on Mac.command` |
   | Linux | `start-linux.sh`, or run it in a terminal |

A teacher page opens in your browser. It shows the address your students type in, and has buttons for your teacher pages and the projector.

**If your computer warns you:** the start files aren't signed, so the first time you may have to say they're OK.

- **Windows:** press *More info*, then *Run anyway*. If a firewall message comes up, choose *Allow*.
- **Mac:** open *System Settings → Privacy & Security*, scroll down and press *Open Anyway*.

Or skip the start file: open a terminal in the folder and run `python3 server.py --open` (on Windows, `py server.py --open`).

## In class

- **Students** join from any browser on the same Wi-Fi with just a name. The same name brings them back to their work next time, so everyone needs a different one.
- **You** can join with the name `teacher` to see everything unlocked. It only works on the computer running the game.
- **To stop,** close the window the game started in. Progress is saved in the folder, so keep it for the next lesson.
- **To update,** download the new version and copy `scores.json`, `teacher_key.txt` and the `pixel_photos` folder into it.

New to this? [Pixel Pals has a plan for a first lesson](PIXEL_PALS_GUIDE.md#a-first-lesson).

## Good to know

- **Student code** in the missions runs in a small interpreter with no imports, attribute access or builtins, so it never runs as real Python on your computer. The Arcade does run real Python, inside a sandboxed frame in the student's own browser.
- **Student data** stays in `scores.json` and `pixel_photos/` on your computer. They hold names and work, so don't share them. Git ignores both.
- **It's made for a classroom network.** Students join with no password, so don't put it on the open internet.
- **The Arcade loads Python from a CDN.** If your school blocks that, run `python3 tools/get_pyodide.py` once to keep a copy.
- **The Arcade's idea helper is off unless you set it up.** It uses DeepSeek and needs a `DEEPSEEK_API_KEY`. It sends the game idea and the code, with no names.

## Settings

| Setting | What it changes |
|---|---|
| `teacher_key.txt` | The key for the teacher pages, made the first time you start. Edit it and restart to change it |
| `TEACHER_KEY` | Sets the key without the file |
| `MAZE_PORT` | The number at the end of the address (8000) |
| `MAZE_STATE_FILE` | Where progress is saved |

The last three are environment variables.

## Guides

[Pixel Pals](PIXEL_PALS_GUIDE.md), [Strange Planet](STRANGE_PLANET_GUIDE.md) and [the bakery](CAKE_SHOP_GUIDE.md), with lesson plans.

## Tests

```
python3 -m unittest discover -p "test_*.py"
```

Some of them also need Node.

## License

[MIT](LICENSE). Use it, change it and share it.
