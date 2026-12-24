"""🎄 Christmas levels: open to everyone, every answer wins every star, and the
badges that open the Christmas garage items."""

import os
import unittest

import planet
import server
import test_planet

HERE = os.path.dirname(os.path.abspath(__file__))


def xmas_sites():
    for zone in planet.CHRISTMAS_ZONES:
        for s in zone["sites"]:
            yield zone, s


class ChristmasLevelTests(unittest.TestCase):
    def test_sixteen_levels_in_three_zones(self):
        self.assertEqual([z["key"] for z in planet.CHRISTMAS_ZONES], ["jingle", "elves", "northpole"])
        self.assertEqual(planet.CHRISTMAS_ORDER, [f"xm{n}" for n in range(1, 17)])
        # Christmas comes first, so the 🚀 New levels button goes there first.
        self.assertEqual(planet.VOYAGE_ORDER[:16], planet.CHRISTMAS_ORDER)
        self.assertEqual(planet.VOYAGE_ORDER[-1], planet.MYSTERY_MURALS["sites"][-1]["key"])

    def test_every_answer_wins_every_star_on_every_map(self):
        for zone, s in xmas_sites():
            for vi, v in enumerate(s["variants"]):
                with self.subTest(site=s["key"], variant=vi):
                    self.assertEqual(len({len(row) for row in v["map"]}), 1)
                    run = planet.drive(s["reference"], v, zone["rules"], zone.get("zi", 0))
                    self.assertEqual(run["end"], "goal", run["log"][-3:])
                    self.assertEqual(planet.stars(s, v, run, s["reference"]), [True, True, True])

    def test_every_level_has_star_tips_and_christmas_goals(self):
        for zone, s in xmas_sites():
            with self.subTest(site=s["key"]):
                v = s["variants"][0]
                self.assertEqual(len(planet.star_tips(s, v)), 3)
                mission = planet.goals(s, v)[0]
                self.assertNotIn("sample", mission)
                self.assertNotIn("beacon", mission)

    def test_the_rover_talks_about_presents_and_the_tree(self):
        zone, s = next(xmas_sites())
        run = planet.drive("east(3)", s["variants"][0], zone["rules"], 0)
        text = " ".join(run["log"])
        self.assertIn("present", text)
        self.assertNotIn("sample", text)
        # Code words keep their spelling.
        self.assertEqual(planet.festive("while not at_beacon(): samples_left()"),
                         "while not at_beacon(): samples_left()")
        self.assertEqual(planet.festive("🪨 the boulder won't move"), "⛄ the snowball won't move")

    def test_the_bell_is_a_detour(self):
        zone, s = next((z, t) for z, t in xmas_sites() if t["key"] == "xm6")
        v = s["variants"][0]
        run = planet.drive("east(6)\nsouth(2)\nwest(6)", v, zone["rules"], 0)
        self.assertEqual(planet.stars(s, v, run, "east(6)\nsouth(2)\nwest(6)"), [True, False, True])

    def test_the_snowball_has_to_fill_the_hole(self):
        zone, s = next((z, t) for z, t in xmas_sites() if t["key"] == "xm16")
        v = s["variants"][0]
        # Without the candy cane the gate stays shut.
        self.assertNotEqual(planet.drive("south()", v, zone["rules"], 1)["end"], "goal")

    def test_names_are_new(self):
        # planet.py is one flat module: a second top-level def would replace the first.
        with open(os.path.join(HERE, "planet.py"), encoding="utf-8") as f:
            src = f.read()
        for name in ("festive", "xmas_stairs", "rooftops", "elf_shelf"):
            self.assertEqual(src.count(f"\ndef {name}("), 1, name)

    def test_the_page_draws_christmas(self):
        with open(os.path.join(HERE, "planet_map.js"), encoding="utf-8") as f:
            js = f.read()
        for name in ("drawWrappedPresent", "drawXmasTree", "drawBell", "drawSnowball", "drawCandyCane", "drawCandyGate"):
            self.assertIn(f"function {name}(", js)
        self.assertIn("FESTIVE = xmas(zone);", js)
        for key in ("jingle", "elves", "northpole"):
            self.assertIn(f"  {key}: {{ground:", js)


    def test_no_drawing_is_defined_twice(self):
        # The page loads planet_render.js and planet_map.js together: a function in
        # both silently replaces the first (a 🎁 Present drop trail and the map's presents).
        import re
        names = []
        for name in ("planet_render.js", "planet_map.js"):
            with open(os.path.join(HERE, name), encoding="utf-8") as f:
                names += re.findall(r"^function (\w+)\(", f.read(), re.M)
        self.assertEqual(sorted({n for n in names if names.count(n) > 1}), [])


class ChristmasClassroomTests(unittest.TestCase):
    _c = test_planet.ClassroomTests
    setUp, tearDown, get, post, join = _c.setUp, _c.tearDown, _c.get, _c.post, _c.join

    def test_open_to_a_brand_new_student_and_listed_as_christmas(self):
        pid = self.join()
        state = self.get(f"/planet/state?id={pid}")
        xmas = [z for z in state["zones"] if z.get("xmas")]
        self.assertEqual([z["key"] for z in xmas], ["jingle", "elves", "northpole"])
        self.assertTrue(all(s["open"] for z in xmas for s in z["sites"]))
        self.assertTrue(xmas[0]["practice"])        # drive by hand first
        view = self.get(f"/planet/site?id={pid}&site=xm16")
        self.assertNotIn("error", view)

    def test_winning_gives_the_christmas_badges(self):
        pid = self.join()
        out = self.post("/planet/run", {"id": pid, "site": "xm1", "code": "east(6)\n"})
        self.assertTrue(out["result"]["reached"] if "result" in out else out.get("reached", True))
        entry = server.planet_entry(server.players[pid])
        self.assertIn("xm_first", entry["badges"])
        self.assertNotIn("xm_village", entry["badges"])
        for zone, s in xmas_sites():
            if zone is planet.JINGLE_VILLAGE:
                self.post("/planet/run", {"id": pid, "site": s["key"], "code": s["reference"]})
        self.assertIn("xm_village", entry["badges"])
        for zone, s in xmas_sites():
            self.post("/planet/run", {"id": pid, "site": s["key"], "code": s["reference"]})
        for key in server.CHRISTMAS_BADGES:
            self.assertIn(key, entry["badges"])


if __name__ == "__main__":
    unittest.main()
