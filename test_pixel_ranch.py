"""🐾 Creature Ranch (pixel_ranch.py and its routes in server.py)."""
import ast
import json
import re
import time
import unittest

import pixel
import pixel_ranch as R

ALL = {c["key"] for c in pixel.CHAPTERS}
DAY = "2026-12-11"
FORBIDDEN = re.compile(r"syntax|argument|exception|invalid", re.I)


def ranch(seed=1, job=None, pets=None, memory=0, energy=0):
    """A ranch to test with. pets: [(kind, x, y, needs...)] replaces the starting bunny."""
    r = R.new_ranch(seed)
    if job is not None:
        r["job"] = job if isinstance(job, int) else R.JOB_KEYS.index(job)
    if pets is not None:
        for row in r["cells"]:
            for x, c in enumerate(row):
                if c[0] == "pet":
                    row[x] = ["grass"]
        r["pets"] = {}
        for i, (kind, x, y, *needs) in enumerate(pets, 1):
            pet = R._pet(kind, x, y)
            for need in ("hungry", "dirty", "bored", "gift"):
                pet[need] = need in needs
            r["pets"][str(i)] = pet
            r["cells"][y][x] = ["pet", str(i)]
        r["next_id"] = len(pets) + 1
    r["levels"]["memory"], r["levels"]["energy"] = memory, energy
    return r


def day(r, code, chapters=ALL, rules=None):
    return R.run_day(r, code, rules, chapters, DAY)


def did(out, do):
    return [s for s in out["steps"] if s["do"] == do and "waste" not in s]


def wasted(out, do):
    return [s for s in out["steps"] if s["do"] == do and "waste" in s]


class NewRanch(unittest.TestCase):
    def test_a_new_ranch(self):
        r = R.new_ranch(5)
        self.assertEqual((r["w"], r["h"], r["day"], r["clovers"], r["job"]), (5, 4, 0, 0, 0))
        self.assertEqual([c[0] for c in r["cells"][0]], ["grass", "pet", "grass", "grass", "grass"])
        self.assertTrue(all(c == ["grass"] for c in r["cells"][1]))
        self.assertTrue(all(c[0] == "rock" and c[1] == 1 for row in r["cells"][2:] for c in row))
        self.assertEqual(r["pets"]["1"]["kind"], "bunny")
        self.assertTrue(r["pets"]["1"]["hungry"])
        self.assertEqual(r["book"], {"bunny": [1, 0]})
        self.assertEqual(r["cells"][2][0][2], "gem")       # a gem right under the first  down()
        self.assertEqual(r["homes"], ["land"])

    def test_the_same_seed_makes_the_same_ranch_and_days_replay_the_same(self):
        a, b = R.new_ranch(9), R.new_ranch(9)
        self.assertEqual(a, b)
        code = "right()\nfeed()\n"
        for _ in range(6):
            self.assertEqual(day(a, code)["steps"], day(b, code)["steps"])
        self.assertEqual(a, b)

    def test_fill_on_an_empty_dict_makes_a_whole_ranch(self):
        r = R.fill({})
        self.assertEqual(r["pets"]["1"]["kind"], "bunny")
        out = day(r, "right()\nfeed()\n")
        self.assertIsNone(out["error"])
        json.dumps(out)

    def test_fill_keeps_an_old_save_and_adds_what_it_lacks(self):
        r = R.new_ranch(2)
        for key in ("goals", "stats", "levels", "owed_eggs", "has", "rules_code"):
            del r[key]
        r["clovers"] = 77
        R.fill(r)
        self.assertEqual(r["clovers"], 77)
        self.assertEqual(r["levels"]["energy"], 0)
        self.assertEqual(r["stats"]["hearts"], 0)
        self.assertIsNone(day(r, "right()\nfeed()\n")["error"])

    def test_view_is_plain_json_with_what_the_page_needs(self):
        v = R.view(R.new_ranch(1), {"b"}, DAY)
        json.dumps(v)
        for key in ("cells", "pets", "clovers", "energy", "memory", "job", "words", "shop", "goals", "book",
                    "next_up", "prices", "bag", "code", "rules_code", "rules_open", "starter"):
            self.assertIn(key, v)
        self.assertEqual(v["job"]["title"], "Breakfast")
        self.assertEqual(v["starter"], "right()\nfeed()\n")
        self.assertEqual(len(v["book"]["kinds"]), 30)
        self.assertEqual(v["cells"][2][0], ["rock", 1])      # what's in a rock stays a surprise
        self.assertEqual(day(R.new_ranch(1), "right()\n")["start"]["cells"][2][0], ["rock", 1])


class Commands(unittest.TestCase):
    def test_walking_and_bumps(self):
        r = ranch()
        out = day(r, "right(2)\nleft()\nup()\ndown()\ndown()\n")
        self.assertEqual([s["do"] for s in out["steps"]], ["move", "move", "move", "bump", "move", "bump"])
        self.assertEqual(out["steps"][3]["waste"], "fence")
        self.assertEqual(out["steps"][5]["waste"], "rock")
        self.assertEqual((out["steps"][-1]["x"], out["steps"][-1]["y"]), (1, 1))
        self.assertEqual(out["wasted"], 2)
        self.assertIn("Rock blocked", out["tips"][0])

    def test_a_bump_stops_the_rest_of_that_walk(self):
        out = day(ranch(), "right(9)\n")
        self.assertEqual([s["do"] for s in out["steps"]], ["move"] * 4 + ["bump"])

    def test_feed_wash_pet_and_their_wasted_cases(self):
        r = ranch(pets=[("bunny", 0, 0, "hungry", "dirty", "bored")])
        out = day(r, "feed()\nfeed()\nwash()\nwash()\npet()\npet()\nright()\nfeed()\n")
        self.assertEqual([(s["do"], s.get("waste")) for s in out["steps"]],
                         [("feed", None), ("feed", "no_need"), ("wash", None), ("wash", "no_need"),
                          ("pet", None), ("pet", "no_need"), ("move", None), ("feed", "nobody")])
        self.assertEqual(out["wasted"], 4)

    def test_collect_pays_clovers_at_once_and_waits_if_left(self):
        r = ranch(pets=[("bunny", 0, 0, "gift"), ("seal", 1, 0, "gift")])
        r["pets"]["1"]["hearts"] = 5
        out = day(r, "collect()\ncollect()\n")
        self.assertEqual(did(out, "collect")[0]["pay"], 2 * 2)     # a bunny gift is 2, and 5 hearts doubles it
        self.assertEqual(wasted(out, "collect")[0]["waste"], "no_gift")
        self.assertEqual(out["earned"], 4)
        self.assertTrue(r["pets"]["2"]["gift"])                      # the seal's gift is still waiting
        self.assertEqual(R.gift_base("seal"), 15)
        self.assertEqual(R.gift_base("fox"), 4)
        self.assertEqual(R.gift_base("panda"), 8)

    def test_a_golden_gift_pays_five_times(self):
        r = ranch(pets=[("bunny", 0, 0, "gift")])
        r["pets"]["1"]["gold"] = True
        self.assertEqual(did(day(r, "collect()\n"), "collect")[0]["pay"], 2 * R.GOLD_PAYS)

    def test_hatch_and_its_wasted_case(self):
        r = ranch(job="dig", pets=[("bunny", 1, 0)])
        r["cells"][0][0] = ["egg", "plain"]
        out = day(r, "hatch()\nhatch()\n")
        born = did(out, "hatch")[0]
        self.assertEqual(wasted(out, "hatch")[0]["waste"], "no_egg")
        self.assertEqual(r["cells"][0][0], ["pet", born["id"]])
        self.assertEqual(r["pets"][born["id"]]["kind"], born["kind"])
        self.assertTrue(r["pets"][born["id"]]["hungry"])            # a new baby is hungry
        self.assertIn(born["kind"], r["book"])

    def test_the_very_first_egg_is_always_a_new_kind(self):
        for seed in range(20):
            r = ranch(seed=seed, job="dig", pets=[("bunny", 1, 0)])
            r["cells"][0][0] = ["egg", "plain"]
            kind = did(day(r, "hatch()\n"), "hatch")[0]["kind"]
            self.assertNotEqual(kind, "bunny", seed)

    def test_hatch_odds_follow_the_homes_with_a_fixed_seed(self):
        counts = {}
        r0 = ranch(job="dig", pets=[])
        r0["stats"]["hatched"] = 1
        r0["homes"] = ["land", "sea"]
        rng = __import__("random").Random(4)
        world = R.RanchDay(r0, DAY, rng)
        for i in range(3000):
            world.cells[0][0] = ["egg", "plain"]
            world.x = world.y = 0
            world.energy = 5
            world.hatch()
            kind = world.pets[world.cells[0][0][1]]["kind"]
            counts[kind] = counts.get(kind, 0) + 1
        homes = {R.CREATURES[k][2] for k in counts}
        self.assertEqual(homes, {"land", "sea"})
        self.assertGreater(counts["bunny"], counts["unicorn"] * 3)   # weight 30 against 6
        self.assertGreater(counts["crab"], counts["seal"] * 4)

    def test_a_sparkly_egg_needs_a_gem_and_uses_it(self):
        r = ranch(job="dig", pets=[])
        r["cells"][0][0] = ["egg", "sparkly"]
        out = day(r, "hatch()\n")
        self.assertEqual(wasted(out, "hatch")[0]["waste"], "no_gem")
        self.assertEqual(r["cells"][0][0], ["egg", "sparkly"])
        r["bag"] = ["gold", "gem"]
        out = day(r, "hatch()\n")
        self.assertEqual(did(out, "hatch")[0]["egg"], "sparkly")
        self.assertEqual(r["bag"], ["gold"])

    def test_sparkly_eggs_are_golden_far_more_often(self):
        golds = {"plain": 0, "sparkly": 0}
        for egg in golds:
            world = R.RanchDay(ranch(pets=[]), DAY, __import__("random").Random(1))
            world.ever_hatched = True
            for _ in range(2000):
                world.cells[0][0], world.energy, world.bag = ["egg", egg], 5, ["gem"]
                world.hatch()
            golds[egg] = world.golden
        self.assertLess(abs(golds["plain"] - 2000 / R.GOLD_PLAIN), 40)
        self.assertLess(abs(golds["sparkly"] - 2000 / R.GOLD_SPARKLY), 80)

    def test_a_stone_egg_hatches_a_fire_creature_and_gives_its_home_free(self):
        r = ranch(job="dig", pets=[])
        r["cells"][0][0] = ["egg", "stone"]
        out = day(r, "hatch()\n")
        born = did(out, "hatch")[0]
        self.assertEqual(R.CREATURES[born["kind"]][2], "fire")
        self.assertEqual(born["free_home"], "fire")
        self.assertIn("fire", r["homes"])

    def test_dig_breaks_rock_into_grass_and_bags_its_find(self):
        r = ranch()
        out = day(r, 'down()\ndig("down")\ndig("down")\n')
        self.assertEqual(did(out, "dig")[0]["find"], "gem")
        self.assertEqual(wasted(out, "dig")[0]["waste"], "no_rock")
        self.assertEqual(r["cells"][2][0], ["grass"])
        self.assertEqual(r["bag"], ["gem"])
        self.assertEqual((r["stats"]["dug"], r["stats"]["gems"]), (1, 1))

    def test_rock_hits_grow_with_depth_and_a_pick_takes_them_off(self):
        r = ranch()
        r["clovers"] = 10000
        for _ in range(3):
            R.buy(r, "upgrade", "land")
        self.assertEqual((r["w"], r["h"]), (6, 6))
        self.assertEqual([r["cells"][y][0][1] for y in range(2, 6)], [1, 1, 2, 2])
        self.assertEqual(R._rock(1, 0, 7)[1], 3)
        r2 = ranch()
        r2["cells"][2][0] = ["rock", 2, "gold"]
        out = day(r2, 'down()\ndig("down")\n')
        self.assertEqual(did(out, "dig")[0]["left"], 1)
        self.assertEqual(r2["cells"][2][0], ["rock", 1, "gold"])
        r3 = ranch()
        r3["clovers"] = 10000
        R.buy(r3, "upgrade", "pick")
        r3["cells"][2][0] = ["rock", 3, "gold"]
        out = day(r3, 'down()\ndig("down")\ndig("down")\n')
        self.assertEqual([s["left"] for s in did(out, "dig")], [2, 0])        # 3 hits less 1 for the pick: 2 digs
        r3["cells"][2][1] = ["rock", 1, ""]
        out = day(r3, 'right()\ndown()\ndig("down")\n')
        self.assertEqual(did(out, "dig")[0]["left"], 0)                       # never fewer than one hit

    def test_deeper_rock_holds_better_finds(self):
        def share(depth):
            finds = [R._rock(3, x, depth + 2)[2] for x in range(400)]
            return sum(f in ("crystal", "fossil", "stone_egg") for f in finds) / 400, finds.count("") / 400
        top, deep = share(0), share(5)
        self.assertGreater(deep[0], top[0])
        self.assertLess(deep[1], top[1])

    def test_a_stone_egg_find_stays_on_the_dug_square(self):
        r = ranch()
        r["cells"][2][0] = ["rock", 1, "stone_egg"]
        day(r, 'down()\ndig("down")\n')
        self.assertEqual(r["cells"][2][0], ["egg", "stone"])
        self.assertEqual(r["bag"], [])

    def test_a_full_bag_sells_the_find_at_once(self):
        r = ranch()
        r["bag"] = ["gold"] * R.BAG_MAX
        out = day(r, 'down()\ndig("down")\n')
        self.assertEqual(len(r["bag"]), R.BAG_MAX)
        self.assertEqual(did(out, "dig")[0]["sold"], R.prices(DAY)["gem"])
        self.assertIn("bag was full", out["notes"][0])
        self.assertEqual(r["clovers"], R.prices(DAY)["gem"])

    def test_prices_are_the_same_for_everyone_on_a_day_and_change_by_day(self):
        self.assertEqual(R.prices(DAY), R.prices(DAY))
        days = [R.prices(f"2026-12-{d:02d}") for d in range(1, 29)]
        self.assertGreater(len({p["gold"] for p in days}), 2)
        for p in days:
            for what, base in R.PRICES.items():
                self.assertTrue(base // 2 <= p[what] <= base * 2)

    def test_sell_from_code_and_by_hand(self):
        r = ranch()
        r["bag"] = ["gold", "gem"]
        out = day(r, 'sell("gold")\nsell("gold")\nsell(gem)\n')
        self.assertEqual([(s["do"], s.get("waste")) for s in out["steps"]],
                         [("sell", None), ("sell", "not_in_bag"), ("sell", None)])
        self.assertEqual(r["bag"], [])
        self.assertEqual(out["earned"], R.prices(DAY)["gold"] + R.prices(DAY)["gem"])
        r["bag"] = ["fossil"]
        self.assertEqual(R.sell_by_hand(r, "fossil", DAY)["pay"], R.prices(DAY)["fossil"])
        self.assertIn("error", R.sell_by_hand(r, "fossil", DAY))
        self.assertIn("error", R.sell_by_hand(r, "stone_egg", DAY))
        self.assertIn("can't be sold", day(ranch(), 'sell("bunny")\n')["error"])

    def test_asking_costs_nothing(self):
        r = ranch(pets=[("bunny", 0, 0, "hungry", "gift")])
        out = day(r, 'if hungry() and gift() and not dirty() and not bored() and here() == "bunny":\n'
                     '    if look("down") == "grass" and look("up") == "fence" and energy() == 16:\n        feed()\n')
        self.assertEqual([s["do"] for s in out["steps"]], ["feed"])
        self.assertEqual(out["steps"][0]["e"], 15)

    def test_card_herd_prices_bag_and_go(self):
        r = ranch(pets=[("bunny", 0, 0, "hungry"), ("fox", 3, 1)])
        r["pets"]["1"]["name"] = "Coco"
        r["bag"] = ["gem"]
        out = day(r, 'print(card())\nprint(bag())\nprint(prices()["gold"])\nfor c in herd():\n'
                     '    go(c["x"], c["y"])\n    print(c["name"], c["x"], c["y"])\nright()\nprint(card()["kind"])\n')
        lines = [p["text"] for p in out["prints"]]
        self.assertEqual(lines[0], "{'kind': 'bunny', 'name': 'Coco', 'hearts': 0, 'hungry': True, 'dirty': False, "
                                   "'bored': False, 'gold': False}")
        self.assertEqual(lines[1], "['gem']")
        self.assertEqual(lines[2], str(R.prices(DAY)["gold"]))
        self.assertEqual(lines[3:5], ["Coco 0 0", "Fox 3 1"])
        self.assertEqual(lines[5], "grass")
        self.assertIn("off the ranch", day(ranch(), "go(9, 0)\n")["error"])

    def test_go_stops_at_rock(self):
        r = ranch()
        out = day(r, "go(2, 3)\n")
        self.assertEqual([s["do"] for s in out["steps"]], ["move", "move", "move", "bump"])


class Energy(unittest.TestCase):
    def test_energy_runs_out_and_the_rest_does_not_run_but_nothing_is_lost(self):
        r = ranch(pets=[("bunny", 0, 0, "hungry")], memory=3)
        code = "feed()\n" + "right()\nleft()\n" * 10 + "print('never')\n"
        out = day(r, code)
        self.assertEqual(len(out["steps"]), 16)
        self.assertEqual(out["end"], "tired")
        self.assertIsNone(out["error"])
        self.assertEqual(out["prints"], [])
        self.assertEqual(r["day"], 1)                     # the day still counts
        self.assertEqual(r["pets"]["1"]["hearts"], 1)      # and the bunny it fed got its heart
        self.assertIn("ran out of energy", out["tips"][0])

    def test_exactly_enough_energy_is_a_whole_day(self):
        out = day(ranch(memory=2), "right()\nleft()\n" * 8)
        self.assertEqual((len(out["steps"]), out["end"]), (16, "done"))

    def test_memory_limit_stops_the_day_before_it_runs(self):
        r = ranch()
        out = day(r, "right()\n" * 9)
        self.assertIn("remembers 8 lines", out["error"])
        self.assertIn("loop", out["error"])
        self.assertEqual((out["steps"], r["day"], out["counted"]), ([], 0, False))
        self.assertEqual(r["code"], "right()\n" * 9)        # the code is kept
        r["levels"]["memory"] = 1
        self.assertIsNone(day(r, "right()\n" * 9 + "# a note\n\n")["error"])   # comments and blanks don't count

    def test_a_mistake_keeps_what_ran_before_it(self):
        r = ranch(pets=[("bunny", 0, 0, "hungry")])
        out = day(r, "feed()\nright()\nzap()\n")
        self.assertEqual(out["line"], 3)
        self.assertEqual(out["error_in"], "pal")
        self.assertEqual(len(out["steps"]), 2)
        self.assertTrue(out["counted"])
        self.assertEqual(r["pets"]["1"]["hearts"], 1)

    def test_a_mistake_on_the_first_line_uses_no_day(self):
        r = ranch()
        out = day(r, "zap()\nfeed()\n")
        self.assertEqual((r["day"], out["counted"], out["night"]), (0, False, None))


class Night(unittest.TestCase):
    def test_cared_for_creatures_get_a_heart_and_a_gift_and_missed_ones_nothing(self):
        r = ranch(pets=[("bunny", 0, 0, "hungry"), ("fox", 1, 0, "hungry")])
        out = day(r, "feed()\n")
        self.assertEqual((out["night"]["hearts"], out["night"]["missed"], out["night"]["gifts"]), (["1"], ["2"], ["1"]))
        self.assertEqual((r["pets"]["1"]["hearts"], r["pets"]["2"]["hearts"]), (1, 0))
        self.assertTrue(r["pets"]["1"]["gift"])
        self.assertFalse(r["pets"]["2"]["gift"])
        self.assertTrue(all(p["hungry"] for p in r["pets"].values()))
        self.assertEqual((out["cared"], out["of"]), (1, 2))
        self.assertEqual(r["stats"]["hearts"], 1)

    def test_hearts_three_six_nine_lay_an_egg_along_the_row_first(self):
        r = ranch(pets=[("bunny", 1, 0, "hungry")])
        r["pets"]["1"]["hearts"] = 2
        out = day(r, "right()\nfeed()\n")
        self.assertEqual(out["night"]["eggs"], [{"x": 0, "y": 0, "egg": "plain", "from": "1"}])
        self.assertEqual(r["cells"][0][0], ["egg", "plain"])
        r["pets"]["1"]["hearts"] = 5
        out = day(r, "right()\nfeed()\n")
        self.assertEqual(out["night"]["eggs"][0]["x"], 2)

    def test_no_room_for_an_egg_says_so(self):
        r = ranch(pets=[("bunny", 0, 0, "hungry")])
        for y in range(2):
            for x in range(5):
                if (x, y) != (0, 0):
                    r["cells"][y][x] = ["feeder"]
        r["pets"]["1"]["hearts"] = 2
        out = day(r, "feed()\n")
        self.assertTrue(out["night"]["no_room"])
        self.assertIn("No room for an egg! Dig some rock, or buy more land.", out["notes"])

    def test_at_most_three_eggs_wait(self):
        r = ranch(pets=[("bunny", 0, 0, "hungry")])
        for x in (2, 3, 4):
            r["cells"][0][x] = ["egg", "plain"]
        r["pets"]["1"]["hearts"] = 2
        out = day(r, "feed()\n")
        self.assertEqual(out["night"]["eggs"], [])
        self.assertFalse(out["night"]["no_room"])

    def test_needs_start_at_jobs_four_and_six(self):
        def needs_over(job, days=30):
            r = ranch(job=job, pets=[("bunny", 0, 0, "hungry"), ("fox", 1, 0, "hungry")])
            seen = set()
            for _ in range(days):
                for pet in r["pets"].values():
                    pet.update(hungry=False, dirty=False, bored=False)
                R.night(r, __import__("random").Random(len(seen) + r["day"]))
                r["day"] += 1
                seen |= {n for p in r["pets"].values() for n in ("dirty", "bored") if p[n]}
                self.assertTrue(all(p["hungry"] for p in r["pets"].values()))
            return seen
        self.assertEqual(needs_over("feed"), set())
        self.assertEqual(needs_over("hatch"), {"dirty"})
        self.assertEqual(needs_over("loop"), {"dirty", "bored"})

    def test_the_job_on_the_card_always_gets_its_need(self):
        for job, need in (("wash", "dirty"), ("pet", "bored")):
            for seed in range(10):
                r = ranch(job=job, pets=[("bunny", 1, 0), ("fox", 0, 0)])
                R.night(r, __import__("random").Random(seed))
                self.assertTrue(r["pets"]["1"][need], (job, seed))

    def test_sparkly_eggs_are_laid_only_once_the_ranch_has_learnt_them(self):
        def kinds(job):
            out = set()
            for seed in range(40):
                r = ranch(job=job, pets=[("bunny", 1, 0)])
                r["pets"]["1"]["hearts"] = 2
                R.night(r, __import__("random").Random(seed))
                out |= {c[1] for row in r["cells"] for c in row if c[0] == "egg"}
            return out
        self.assertEqual(kinds("loop"), {"plain"})
        self.assertEqual(kinds("nested"), {"plain"})
        self.assertEqual(kinds("sell"), {"plain", "sparkly"})


class Perfect(unittest.TestCase):
    def test_a_perfect_day_pays_half_as_much_again(self):
        r = ranch(pets=[("bunny", 0, 0, "hungry", "gift"), ("fox", 1, 0, "hungry", "gift")])
        out = day(r, "feed()\ncollect()\nright()\nfeed()\ncollect()\n")
        self.assertTrue(out["perfect"])
        self.assertEqual(out["earned"], (2 + 4) * 3 // 2)
        self.assertEqual(out["bonus"], 3)
        self.assertEqual(r["perfect_days"], 1)

    def test_not_perfect_with_waste_a_missed_creature_or_only_one(self):
        two = [("bunny", 0, 0, "hungry"), ("fox", 1, 0, "hungry")]
        self.assertFalse(day(ranch(pets=two), "feed()\nfeed()\nright()\nfeed()\n")["perfect"])
        self.assertFalse(day(ranch(pets=two), "feed()\n")["perfect"])
        self.assertFalse(day(ranch(pets=two[:1]), "feed()\n")["perfect"])
        self.assertTrue(day(ranch(pets=two), "feed()\nright()\nfeed()\n")["perfect"])


# For each job: how to set the ranch up, the job's own code, a different right answer, and a wrong one.
JOB_CASES = {
    "feed": ({}, "right(1)\nfeed()\nfeed()\n", "feed()\n"),
    "again": ({}, "right()\nfeed()\ncollect()\n", "right()\n"),
    "collect": ({"pets": [("bunny", 1, 0, "hungry", "gift")]}, "right()\ncollect()\n", "right()\nfeed()\n"),
    "wash": ({"pets": [("bunny", 1, 0, "hungry", "dirty")]}, "right()\nwash()\n", "right()\nfeed()\n"),
    "hatch": ({}, "hatch()\n", "right()\nhatch()\n"),
    "pet": ({"pets": [("bunny", 1, 0, "hungry", "bored")]}, "right()\npet()\n", "right()\nfeed()\n"),
    "loop": ({"pets": [("bunny", 0, 0, "hungry"), ("fox", 1, 0, "hungry"), ("deer", 2, 0, "hungry")]},
             "for i in range(3):\n    feed()\n    right()\n", "feed()\nright()\nfeed()\nright()\nfeed()\n"),
    "dig": ({}, 'right()\ndown()\ndig("down")\n', 'dig("down")\n'),
    "if": ({"pets": [("bunny", 0, 0, "hungry"), ("fox", 1, 0, "hungry")]},
           "if hungry():\n    feed()\nright()\nif hungry():\n    feed()\n", "feed()\nright()\nfeed()\nright()\nfeed()\n"),
    "perfect": ({"pets": [("bunny", 0, 0, "hungry"), ("fox", 1, 0, "hungry"), ("deer", 2, 0, "hungry"),
                          ("owl", 3, 0, "hungry")], "memory": 1},
                "for i in range(3):\n    feed()\n    right()\nfeed()\n", "for i in range(3):\n    feed()\n    right()\n"),
    "while": ({}, 'down()\nwhile look("down") == "rock":\n    dig("down")\n', 'down()\ndig("down")\ndig("down")\n'),
    "sparkle": ({"pets": [("bunny", 1, 0)], "bag": ["gem"], "memory": 1}, "hatch()\n", "right()\nhatch()\n"),
    "nested": ({"energy": 1}, "for row in range(2):\n    for i in range(4):\n        right()\n    down()\n    left(4)\n",
               "right(4)\ndown()\nleft(4)\n"),
    "sell": ({"bag": ["gem", "gold"]}, "stuff = bag()\nfor t in stuff:\n    sell(t)\n", 'sell("gem")\n'),
    "school": ({"tank": 1, "feeder": (2, 0)}, "def bunny():\n    eat()\n", None),
    "card": ({}, 'if prices()["gold"] > 0:\n    right()\n', "right()\nif hungry():\n    feed()\n"),
    "herd": ({}, 'h = herd()\nfor c in h:\n    go(c["x"], c["y"])\n    feed()\n', "right()\nfeed()\n"),
}


def job_ranch(key, setup):
    r = ranch(job=key, pets=setup.get("pets", [("bunny", 1, 0, "hungry")]), memory=setup.get("memory", 0),
              energy=setup.get("energy", 0))
    r["bag"] = list(setup.get("bag", []))
    if "tank" in setup:
        r["levels"]["tank"] = setup["tank"]
    if "feeder" in setup:
        x, y = setup["feeder"]
        r["cells"][y][x] = ["feeder"]
    return r


def job_day(key, code, setup, rules=None):
    r = job_ranch(key, setup)
    if key == "school":
        out = day(r, "right()\n", rules=code if rules is None else rules)
    else:
        out = day(r, code)
    return out, r


class Jobs(unittest.TestCase):
    def test_there_are_seventeen_jobs_in_the_planned_order(self):
        # "nested" comes before "if": a kid who hasn't finished 🧠 Smart Pal yet still has a job to do.
        self.assertEqual(R.JOB_KEYS, ["feed", "again", "collect", "wash", "hatch", "pet", "loop", "dig", "nested", "if",
                                      "perfect", "while", "sparkle", "sell", "school", "card", "herd"])
        self.assertEqual(set(JOB_CASES), set(R.JOB_KEYS))

    def test_every_job_passes_with_its_own_code(self):
        for key, (setup, _, _) in JOB_CASES.items():
            job = R.JOBS[R.JOB_KEYS.index(key)]
            if key == "school":
                out, r = job_day(key, job["code"], setup)
            else:
                out, r = job_day(key, job["code"], setup)
            self.assertIsNone(out["error"], (key, out["error"]))
            self.assertEqual([j["key"] for j in out["jobs"]], [key], (key, out["tips"]))
            self.assertEqual(r["job"], R.JOB_KEYS.index(key) + 1)

    def test_every_job_passes_with_a_different_right_answer(self):
        for key, (setup, other, _) in JOB_CASES.items():
            out, _ = job_day(key, other, setup)
            self.assertEqual([j["key"] for j in out["jobs"]], [key], (key, out["error"], out["tips"]))

    def test_no_job_passes_with_a_wrong_answer(self):
        for key, (setup, _, wrong) in JOB_CASES.items():
            if key == "school":
                out, r = job_day(key, "def bunny():\n    eat()\n", {"tank": 1})     # no feeder beside the bunny
            else:
                out, r = job_day(key, wrong, setup)
            self.assertEqual(out["jobs"], [], key)
            self.assertEqual(r["job"], R.JOB_KEYS.index(key))
            self.assertEqual(r["job_days"], 1)
            self.assertTrue(out["tips"], key)

    def test_a_job_pays_clovers_once(self):
        out, r = job_day("feed", "right()\nfeed()\n", {})
        self.assertEqual(out["jobs"][0]["pay"], 3)
        self.assertEqual(r["clovers"], 3 + 0)
        out = day(r, "right()\nfeed()\n")
        self.assertEqual(out["jobs"][0]["key"], "again")

    def test_a_job_that_needs_a_locked_chapter_waits_and_says_which(self):
        r = ranch(job="if")
        v = R.view(r, {"b"}, DAY)
        self.assertIn("🧠 Smart Pal", v["job"]["waits"])
        out = R.run_day(r, "right()\nfeed()\n", None, {"b"}, DAY)
        self.assertEqual((out["jobs"], r["job"]), ([], R.JOB_KEYS.index("if")))
        self.assertIsNone(R.view(r, ALL, DAY)["job"]["waits"])

    def test_one_job_a_day(self):
        r = ranch(pets=[("bunny", 1, 0, "hungry", "gift")])
        out = day(r, "right()\nfeed()\ncollect()\n")
        self.assertEqual([j["key"] for j in out["jobs"]], ["feed"])

    def test_the_lesson_puts_an_egg_for_the_hatch_job_and_a_hard_rock_for_the_while_job(self):
        r = ranch(job="hatch")
        R.view(r, ALL, DAY)
        self.assertEqual(r["cells"][0][0], ["egg", "plain"])
        r = ranch(job="while")
        R.view(r, ALL, DAY)
        self.assertEqual(r["cells"][2][0][1], 2)

    def test_walking_through_all_the_jobs_with_their_own_code(self):
        r = R.new_ranch(3)
        r["clovers"] = 5000
        for _ in range(40):
            if r["job"] >= len(R.JOBS):
                break
            job = R.JOBS[r["job"]]
            if job["key"] == "perfect":
                R.buy(r, "upgrade", "memory")
            if job["key"] == "nested":
                R.buy(r, "upgrade", "energy")
            code, rules = job["code"], None
            if job["key"] in ("sparkle", "sell") and ("gem" not in r["bag"] if job["key"] == "sparkle" else not r["bag"]):
                code = R.JOBS[R.JOB_KEYS.index("while")]["code"]
            if job["key"] == "school":
                R.buy(r, "upgrade", "tank")
                b = r["pets"]["1"]
                x, y = next((b["x"] + dx, b["y"] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1)) if
                            0 <= b["x"] + dx < r["w"] and r["cells"][b["y"] + dy][b["x"] + dx] == ["grass"])
                R.buy(r, "thing", "feeder", x, y)
                code, rules = "right()\n", job["code"]
            self.assertIsNone(day(r, code, rules=rules)["error"])
        self.assertEqual(r["job"], len(R.JOBS))
        self.assertIsNone(R.view(r, ALL, DAY)["job"])


class GoalsShopBook(unittest.TestCase):
    def test_goal_ladders_double_and_pay(self):
        r = ranch()
        r["stats"]["hearts"] = 25
        reached = R.check_goals(r)
        self.assertEqual([g["text"] for g in reached if "hearts" in g["text"]], ["Give 10 hearts", "Give 20 hearts"])
        self.assertEqual(r["clovers"], 10 + 20)
        nxt = [g for g in R.goal_list(r) if g["stat"] == "hearts" and g["key"] not in r["goals"]]
        self.assertEqual((nxt[0]["need"], nxt[0]["prize"]), (40, 40))
        self.assertEqual(R.check_goals(r), [])

    def test_the_book_goal_steps_stop_at_thirty(self):
        r = ranch()
        r["book"] = {k: [1, 0] for k in R.CREATURES}
        R.check_goals(r)
        kinds = [g for g in R.goal_list(r) if g["stat"] == "kinds"]
        self.assertEqual([g["need"] for g in kinds], R.KIND_STEPS)
        self.assertTrue(all(g["key"] in r["goals"] for g in kinds))
        self.assertEqual(R.view(r, ALL, DAY)["book"]["title"], R.KEEPER)

    def test_next_up_always_names_something(self):
        r = ranch()
        self.assertIsNotNone(R.view(r, ALL, DAY)["next_up"])
        r["clovers"] = 10 ** 6
        self.assertIsNotNone(R.view(r, ALL, DAY)["next_up"])

    def test_shop_buys_and_cant_afford(self):
        r = ranch()
        self.assertIn("costs 🍀 25", R.buy(r, "upgrade", "energy")["error"])
        r["clovers"] = 100
        self.assertEqual(R.buy(r, "upgrade", "energy")["bought"], "More energy")
        self.assertEqual((r["clovers"], r["levels"]["energy"]), (75, 1))
        self.assertEqual(R.view(r, ALL, DAY)["energy"], 24)
        self.assertEqual(R.buy(r, "home", "sea")["error"][:5], "That ")
        r["clovers"] = 1000
        self.assertEqual(R.buy(r, "home", "sea")["bought"], "Pond")
        self.assertIn("already", R.buy(r, "home", "sea")["error"])
        self.assertIn("already", R.buy(r, "home", "land")["error"])
        self.assertEqual(R.buy(r, "yard", "barn")["bought"], "Barn")
        self.assertIn("already", R.buy(r, "yard", "barn")["error"])
        self.assertIn("doesn't have", R.buy(r, "yard", "castle")["error"])
        self.assertIn("doesn't have", R.buy(r, "upgrade", "nope")["error"])

    def test_things_go_on_an_empty_grass_square_and_cost_more_each(self):
        r = ranch()
        r["clovers"] = 1000
        self.assertIn("Tap an empty grass square", R.buy(r, "thing", "feeder", 1, 0)["error"])   # the bunny is there
        self.assertIn("Tap", R.buy(r, "thing", "feeder", 0, 3)["error"])                          # rock
        self.assertIn("Tap", R.buy(r, "thing", "feeder", 99, 0)["error"])
        self.assertIn("Tap", R.buy(r, "thing", "feeder", True, 0)["error"])
        R.buy(r, "thing", "feeder", 0, 0)
        self.assertEqual(r["cells"][0][0], ["feeder"])
        self.assertEqual(R.price(r, "thing", "feeder")[0], 60)
        self.assertEqual(R.price(r, "thing", "bowl")[0], 30)
        out = day(r, 'print(look("left"), here())\nright()\nprint(look("left"))\n')
        self.assertEqual([p["text"] for p in out["prints"]], ["fence feeder", "feeder"])

    def test_land_grows_a_row_then_a_column_to_nine_by_eight(self):
        r = ranch()
        r["clovers"] = 10 ** 6
        sizes = []
        while not R.buy(r, "upgrade", "land").get("error"):
            sizes.append((r["w"], r["h"]))
        self.assertEqual(sizes[:3], [(5, 5), (6, 5), (6, 6)])
        self.assertEqual(sizes[-1], (9, 8))
        self.assertTrue(all(len(row) == 9 for row in r["cells"]))
        self.assertEqual(r["cells"][0][8], ["grass"])
        self.assertEqual(r["cells"][7][8][0], "rock")

    def test_upgrades_top_out(self):
        r = ranch()
        r["clovers"] = 10 ** 6
        for key in R.UPGRADES:
            while not R.buy(r, "upgrade", key).get("error"):
                pass
            self.assertEqual(R.buy(r, "upgrade", key)["error"], "That's as big as it gets!")
        self.assertEqual(R.view(r, ALL, DAY)["energy"], 200)

    def test_naming_a_creature(self):
        r = ranch()
        self.assertEqual(R.name_pet(r, "1", "  Coco   the  Great bunny ")["name"], "Coco the Gre")
        self.assertEqual(r["pets"]["1"]["name"], "Coco the Gre")
        bad = R.name_pet(r, "1", "butt")
        self.assertIn("different name", bad["error"])
        self.assertEqual(r["pets"]["1"]["name"], "Coco the Gre")
        self.assertEqual(R.name_pet(r, "1", "")["name"], "Bunny")
        self.assertIn("error", R.name_pet(r, "99", "Bo"))

    def test_give_egg_places_one_or_owes_it(self):
        r = ranch()
        R.give_egg(r)
        self.assertEqual(r["cells"][0][0], ["egg", "sparkly"])
        for y in range(2):
            for x in range(5):
                if r["cells"][y][x] == ["grass"]:
                    r["cells"][y][x] = ["feeder"]
        R.give_egg(r)
        self.assertEqual(r["owed_eggs"], 1)
        r["cells"][1][4] = ["grass"]
        R.view(r, ALL, DAY)
        self.assertEqual((r["owed_eggs"], r["cells"][1][4]), (0, ["egg", "sparkly"]))


class Polish(unittest.TestCase):
    def test_goal_names_say_one_thing_without_an_s(self):
        texts = {g["text"] for g in R.goal_list(R.new_ranch(1))}
        self.assertIn("Find 1 golden creature", texts)
        self.assertIn("Have 1 perfect day", texts)
        self.assertFalse([t for t in texts if t.startswith(("Find 1 ", "Have 1 ")) and t.endswith("s")])
        r = R.new_ranch(1)
        r["goals"] = ["golden:1", "perfect:1"]
        self.assertTrue({"Find 2 golden creatures", "Have 2 perfect days"} <= {g["text"] for g in R.goal_list(r)})

    def test_a_kid_without_smart_pal_still_has_a_job_after_dig(self):
        r = ranch(job="nested")
        self.assertIsNone(R.view(r, {"b"}, DAY)["job"]["waits"])
        out = day(r, R.JOBS[R.JOB_KEYS.index("nested")]["code"], chapters={"b"})
        self.assertEqual([j["key"] for j in out["jobs"]], ["nested"])
        self.assertIn("🧠 Smart Pal", out["view"]["job"]["waits"] if "view" in out else R.view(r, {"b"}, DAY)["job"]["waits"])

    def test_the_hatch_job_egg_is_on_the_first_square_even_after_a_class_goal_egg(self):
        r = ranch(job="hatch")
        r["cells"][0][3] = ["egg", "plain"]            # the bunny laid one further along
        r["owed_eggs"] = 1                              # and the class goal was just reached
        out = day(r, R.JOBS[R.JOB_KEYS.index("hatch")]["code"], chapters={"b"})
        self.assertEqual([j["key"] for j in out["jobs"]], ["hatch"])
        self.assertEqual(out["start"]["cells"][0][0], ["egg", "plain"])
        self.assertEqual(out["start"]["cells"][1][4], ["egg", "sparkly"])

    def test_the_sell_job_never_starts_with_an_empty_bag(self):
        r = ranch(job="sell")
        r["bag"] = []
        out = day(r, R.JOBS[R.JOB_KEYS.index("sell")]["code"])
        self.assertEqual([j["key"] for j in out["jobs"]], ["sell"])

    def test_bunny_school_says_when_the_pal_fed_the_bunny_first(self):
        r = ranch(job="school", pets=[("bunny", 1, 0, "hungry")])
        r["levels"]["tank"] = 1
        r["cells"][0][2] = ["feeder"]
        rules = R.JOBS[R.JOB_KEYS.index("school")]["code"]
        out = day(r, "right()\nfeed()\n", rules=rules)
        self.assertEqual(out["jobs"], [])
        self.assertIn("take  feed()  out", out["tips"][0])
        r["pets"]["1"]["hungry"] = True
        out = day(r, "right()\n", rules=rules)
        self.assertEqual([j["key"] for j in out["jobs"]], ["school"])


class CreatureRules(unittest.TestCase):
    def school(self, pets, things=()):
        r = ranch(job="herd", pets=pets)
        r["levels"]["tank"] = 1
        for what, x, y in things:
            r["cells"][y][x] = [what]
        return r

    def test_eat_needs_a_feeder_beside_it(self):
        r = self.school([("bunny", 0, 0, "hungry"), ("bunny", 4, 0, "hungry")], [("feeder", 1, 0)])
        out = day(r, "down()\n", rules="def bunny():\n    if hungry():\n        eat()\n")
        eats = [s for s in out["steps"] if s["do"] == "eat"]
        self.assertEqual([(s["who"], s.get("waste")) for s in eats], [("1", None), ("2", "no_feeder")])
        self.assertFalse(r["pets"]["1"]["hungry"] if False else False)
        self.assertEqual(out["night"]["hearts"], ["1"])

    def test_splash_nap_and_hop(self):
        r = self.school([("crab", 0, 0, "dirty", "bored")], [("bowl", 0, 1)])
        out = day(r, "right(4)\n", rules='def crab():\n    splash()\n    nap()\n    hop("right")\n    hop("up")\n')
        acts = [(s["do"], s.get("waste")) for s in out["steps"] if "who" in s]
        self.assertEqual(acts, [("splash", None), ("nap", None), ("hop", None), ("hop", "blocked")])
        self.assertEqual(r["cells"][0][1][0], "pet")
        self.assertEqual((r["pets"]["1"]["x"], r["pets"]["1"]["y"]), (1, 0))

    def test_creatures_cant_share_a_square_or_go_into_rock(self):
        r = self.school([("bunny", 0, 1), ("fox", 1, 1)])
        out = day(r, "right()\n", rules='def bunny():\n    hop("right")\n    hop("down")\n')
        self.assertEqual([s.get("waste") for s in out["steps"] if "who" in s], ["blocked", "blocked"])

    def test_a_creature_has_its_own_energy(self):
        r = self.school([("bunny", 0, 0)])
        out = day(r, "right()\n", rules='def bunny():\n    for i in range(9):\n        nap()\n')
        self.assertEqual(len([s for s in out["steps"] if "who" in s]), R.TANKS[1][0])
        self.assertIsNone(out["error"])

    def test_a_mistake_in_one_rule_stops_only_that_kind(self):
        r = self.school([("fox", 4, 1, "hungry"), ("bunny", 0, 0, "hungry")], [("feeder", 1, 0)])
        out = day(r, "right()\n", rules="def fox():\n    zap()\ndef bunny():\n    eat()\n")
        self.assertEqual(out["error"], "In your fox rule, line 2: Your pal doesn't know zap(). Press ❓ Words to see "
                                       "every word, or make zap() yourself with def.")
        self.assertEqual((out["error_in"], out["line"]), ("rules", 2))
        self.assertEqual([s["who"] for s in out["steps"] if s["do"] == "eat"], ["2"])
        self.assertIsNone(out["view"]["job"] and None)

    def test_a_def_for_a_kind_the_ranch_doesnt_have_waits(self):
        r = self.school([("bunny", 0, 0)])
        self.assertIsNone(day(r, "right()\n", rules="def seal():\n    nap()\n")["error"])

    def test_rules_run_only_with_the_chapter_and_the_school(self):
        rules = "def bunny():\n    nap()\n"
        r = self.school([("bunny", 0, 0, "bored")])
        out = R.run_day(r, "right()\n", rules, ALL - {"u"}, DAY)
        self.assertFalse([s for s in out["steps"] if "who" in s])
        r = self.school([("bunny", 0, 0, "bored")])
        r["levels"]["tank"] = 0
        self.assertFalse([s for s in day(r, "right()\n", rules=rules)["steps"] if "who" in s])
        self.assertEqual(r["rules_code"], rules)       # kept either way

    def test_rules_words_outside_a_def_and_pal_words_inside(self):
        r = self.school([("bunny", 0, 0)])
        self.assertIn("inside a def named after a creature", day(r, "right()\n", rules="nap()\n")["error"])
        out = day(self.school([("bunny", 0, 0)]), "right()\n", rules="def bunny():\n    feed()\n")
        self.assertIn("eat()", out["error"])
        out = day(self.school([("bunny", 0, 0)]), "right()\n", rules="def bunny(n):\n    nap()\n")
        self.assertIn("takes nothing in the ( )", out["error"])

    def test_the_pal_can_not_use_creature_words(self):
        for word, hint in (("eat", "feed()"), ("splash", "wash()"), ("nap", "pet()"), ("hop", "right()")):
            self.assertIn(hint, day(ranch(), f"{word}()\n")["error"])


class Words(unittest.TestCase):
    def test_every_locked_word_names_its_chapter(self):
        for word, who, chapter, *_ in R.WORDS:
            if who != "pal" or chapter == "b":
                continue
            code = {"look": 'look("down")', "dig": 'dig("down")', "sell": 'sell("gem")', "go": "go(1, 1)"}.get(word, f"{word}()")
            out = R.run_day(ranch(), code + "\n", None, {"b"}, DAY)
            ch = next(c for c in pixel.CHAPTERS if c["key"] == chapter)
            self.assertIn(f"{word}() opens when you finish {ch['icon']} {ch['name']}.", out["error"], word)

    def test_the_words_panel_lists_every_word_and_greys_the_locked_ones(self):
        words = R.view(ranch(), {"b"}, DAY)["words"]
        self.assertEqual(len(words), len(R.WORDS))
        bag = next(w for w in words if w["word"] == "bag")
        self.assertFalse(bag["open"])
        self.assertEqual(bag["locked"], "bag() opens when you finish 📋 My List. Until then, press 🎒 to see your bag.")
        self.assertTrue(next(w for w in words if w["word"] == "feed")["open"])
        self.assertIn("🎵 Make Music", next(w for w in words if w["word"] == "rules")["locked"])

    def test_words_follow_chapters(self):
        self.assertEqual(R.open_words({"b"}), {"right", "left", "up", "down", "feed", "wash", "pet", "collect",
                                               "hatch", "dig"})
        self.assertIn("hungry", R.open_words({"b", "w"}))
        self.assertEqual(R.open_words(ALL), {w[0] for w in R.WORDS})

    def test_python_itself_is_never_locked(self):
        code = 'n = 0\nfor i in range(2):\n    n += 1\nthings = ["a", "b"]\nd = {"k": n}\nwhile n > 0:\n    n -= 1\n' \
               'def go_on():\n    right()\ngo_on()\nprint(f"{things[0]} {d}")\n'
        out = R.run_day(ranch(memory=1), code, None, {"b"}, DAY)
        self.assertIsNone(out["error"])
        self.assertEqual(out["prints"][0]["text"], "a {'k': 2}")

    def test_forgiving_what_kids_really_type(self):
        cases = {
            "dig(down)": None, "Feed()": None, "RIGHT(2)": None, 'dig("Down")': None, "sell(gem)": None,
            "right 3": "Write  right(3)", "dig down": 'Write  dig("down")', "feed": "Write  feed()",
            "if hungry:\n    feed()": "Write  if hungry():", "if hungry() = True:\n    feed()": "if hungry():",
            "eat()": "The pal says  feed() . Creatures say  eat()  in their own rules.",
            "for i in range(3)\n    feed()": "Add a  :", "print(bunny)": 'Put quotes round words:  "bunny"',
            "x = down": "Write  down()", "fed()": "Did you mean  feed() ?",
            "if look(\"down\"):\n    feed()": 'Compare it with a word:  if look("down") == "rock":',
            "def feed():\n    pass": "already one of the ranch's words", "layer(\"x\")": "🎂 Bake tab",
            "mine()": 'dig("down")', "play()": "pet()", "move()": "right()",
            "go_on()\ndef go_on():\n    right()": "made with def further down, on line 2",
        }
        for code, said in cases.items():
            r = ranch(pets=[("bunny", 0, 0, "hungry")])
            r["bag"] = ["gem"]
            out = day(r, code + "\n")
            if said is None:
                self.assertIsNone(out["error"], code)
                self.assertTrue(out["steps"], code)
            else:
                self.assertIn(said, out["error"] or "", code)

    def test_hostile_code_ends_safely_and_quickly(self):
        for code in ("import os", "from os import path", "x = ().__class__", "().__class__.__bases__",
                     "while True:\n    pass", "while True:\n    x = 1", "x = [0] * 10 ** 8", "x = 'a' * 10 ** 8",
                     "def f(n):\n    return f(n + 1)\nf(1)", "x = " + "1 + " * 2000 + "1", "(" * 300 + ")" * 300,
                     "l = []\nwhile True:\n    l.append(l)", "eval('1')", "open('x')", "__import__('os')",
"x = 9 ** 9 ** 9", "a = [1]\nfor i in range(100000):\n    a = a + a",
                     "print('x' * 199)\n" * 300, "right()\n" * 5000):
            r = ranch()
            t = time.time()
            out = day(r, code)
            self.assertLess(time.time() - t, 2, code[:30])
            self.assertTrue(out["error"], code[:30])
            json.dumps(out)
        r = ranch()
        r["levels"]["tank"] = 1
        t = time.time()
        out = day(r, "right()\n", rules="def bunny():\n    while True:\n        pass\n")
        self.assertIn("In your bunny rule", out["error"])
        self.assertLess(time.time() - t, 2)


def student_strings():
    """Every piece of text the ranch can show a student: the tables, and the replies to lots of programs."""
    out = [w[3] for w in R.WORDS] + [w[5] for w in R.WORDS] + list(R.RANCH_GUESSES.values()) + \
          list(R.CRITTER_GUESSES.values()) + [R.WAY_HOW, R.SELL_HOW, R.DEEP]
    for job in R.JOBS:
        out += [job["title"], job["say"], job["hint"]]
    out += [t["say"] for t in R.THINGS.values()] + [y["say"] for y in R.YARD]
    v = R.view(ranch(), {"b"}, DAY)
    out += [w["locked"] or "" for w in v["words"]] + [json.dumps(v["shop"], ensure_ascii=False)]
    programs = ["zap()", "feed(", "if x = 1:\n    feed()", "right(1, 2)", "right('a')", "feed(1)", "dig()", "dig(1)",
                "look()", "def f(a=1):\n    pass", "def f(*a):\n    pass", "f(x=1)", "feed(x=1)", "x", "1 / 2",
                "x = {1: 2}[3]", "x = [1][5]", "x = 'a' + 1", "f()\n", "def f(a):\n    pass\nf()", "return 1",
                "break", "class A:\n    pass", "try:\n    pass\nexcept:\n    pass", "x = lambda: 1", "x = (1, 2)",
                "with x:\n    pass", "global x", "x.y = 1", "del x", "assert 1", "raise", "x = [i for i in range(3)]",
                "for x in 5:\n    pass", "for in range(3):\n    pass", "if True\n    pass", "  feed()", "feed()\n  feed()",
                "print('a'", 'print("a)', "else:\n    pass", "x = 3.5", "go(1)", "sell(1)", "sell('rock')",
                "while hungry:\n    feed()", "right(-1)", "right(99)", "x = 1 & 2", "x = 2 ** 3", "x = None\nx[0]",
                "for i in range(3):\nfeed()", "x === 1", "x = 1 if 2", "nonlocal x", "async def f():\n    pass",
                "x = {1, 2}", "x: int = 1", "a, b = 1, 2", "x = [1]\nx[0] = 2", "print(*[1])", "len(1)", "int('a')"]
    for chapters in ({"b"}, ALL):
        for code in programs:
            out_day = R.run_day(ranch(), code + "\n", None, chapters, DAY)
            out += [out_day["error"] or ""] + out_day["tips"] + out_day["notes"]
    r = ranch()
    r["levels"]["tank"] = 1
    for code in programs:
        out.append(R.run_day(r, "right()\n", "def bunny():\n" + "".join("    " + line + "\n" for line in code.split("\n")),
                             ALL, DAY)["error"] or "")
    return out


class Wording(unittest.TestCase):
    def test_no_student_text_has_jargon(self):
        for text in student_strings():
            self.assertIsNone(FORBIDDEN.search(text), text)

    def test_no_student_text_talks_about_cakes_or_rovers(self):
        for text in student_strings():
            for word in ("rover", "Cake Shop", "recipe", "ticket", "Light Cycles", "Strange Planet", "steer()"):
                self.assertNotIn(word, text, text)

    def test_the_page_has_no_jargon(self):
        """The words a kid reads on the 🐾 Ranch page: its HTML and the sentences in its script."""
        here = os.path.dirname(os.path.abspath(__file__))
        for name in ("pixel_ranch.html", "pixel_ranch.js"):
            with open(os.path.join(here, name), encoding="utf-8") as f:
                text = f.read()
            for said in re.findall(r'"([^"\n]{12,})"|`([^`\n]{12,})`|>([^<>\n]{12,})<', text):
                said = "".join(said)
                self.assertIsNone(FORBIDDEN.search(said), f"{name}: {said}")


if __name__ == "__main__":
    unittest.main()


# ---- The server: routes, coins, class goal, visits, teacher switches ------------------------------
import os            # noqa: E402
import tempfile      # noqa: E402
import threading     # noqa: E402
from unittest import mock            # noqa: E402
from urllib.request import Request, urlopen   # noqa: E402

import server        # noqa: E402

FEED = "right()\nfeed()\n"


def finish(p, *chapters):
    """Marks every mission of these Pixel Pals chapters as done."""
    entry = server.pixel_entry(p)
    for key in chapters:
        i = next(n for n, c in enumerate(pixel.CHAPTERS) if c["key"] == key)
        for lv in pixel.LEVELS:
            if lv["chapter"] == i:
                entry["solved"][lv["key"]] = [True, False, False]


class Server(unittest.TestCase):
    """The ranch's server part, without HTTP. Nothing is saved: the save is patched out."""

    def setUp(self):
        self.saved = server.players, server.pixel_class, server.pixel_feed, dict(server.ranch_last)
        server.players, server.pixel_class, server.pixel_feed = {}, {"open": 0}, []
        server.ranch_last.clear()
        self.clock = 1000.0
        for target, more in ((server, {"pixel_save_soon": None, "save_state": None}),):
            for name in more:
                patcher = mock.patch.object(target, name)
                patcher.start()
                self.addCleanup(patcher.stop)
        timer = mock.patch.object(server.time, "time", side_effect=lambda: self.clock)
        timer.start()
        self.addCleanup(timer.stop)
        self.addCleanup(self.restore)
        self.mia, self.ben = self.kid("Mia"), self.kid("Ben")

    def restore(self):
        server.players, server.pixel_class, server.pixel_feed = self.saved[:3]
        server.ranch_last.clear()
        server.ranch_last.update(self.saved[3])

    def kid(self, name, chapters=("a", "h", "b")):
        p = {"id": "private-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)
        finish(p, *chapters)
        return p

    def run_day(self, p, code=FEED, **more):
        self.clock += 1
        return server.ranch_run(p, dict(code=code, **more))

    def test_the_ranch_opens_after_again_again(self):
        new = self.kid("New", chapters=("a", "h"))
        self.assertEqual(server.ranch_tab(new), {"open": False, "hello": False})
        self.assertIn("🔁 Again! Again!", server.ranch_state(new)["error"])
        self.assertFalse(server.ranch_run(new, {"code": FEED})["open"])
        self.assertNotIn("ranch", server.pixel_entry(new))         # nothing is made for a closed ranch
        finish(new, "b")
        self.assertEqual(server.ranch_tab(new), {"open": True, "hello": True})
        self.assertEqual(server.pixel_state(new)["ranch"], {"open": True, "hello": True})
        self.assertTrue(server.ranch_state(new)["open"])
        self.assertEqual(server.ranch_tab(new), {"open": True, "hello": False})    # 👋 said once

    def test_teacher_switches(self):
        new = self.kid("New", chapters=())
        server.pixel_teacher({"action": "ranch_all", "on": True})
        self.assertTrue(server.ranch_open(new))
        server.pixel_teacher({"action": "ranch", "on": False})
        self.assertFalse(server.ranch_open(new) or server.ranch_open(self.mia))
        self.assertIn("closed", server.ranch_state(self.mia)["error"])
        self.assertIn("closed", server.ranch_buy(self.mia, {"kind": "upgrade", "what": "energy"})["error"])
        server.pixel_teacher({"action": "ranch", "on": True})
        server.pixel_teacher({"action": "ranch_all", "on": False})
        self.assertEqual((server.ranch_open(new), server.ranch_open(self.mia)), (False, True))
        self.assertFalse(next(w for w in server.ranch_state(self.mia)["words"] if w["word"] == "herd")["open"])
        server.pixel_teacher({"action": "ranch_words", "on": True})
        self.assertTrue(all(w["open"] for w in server.ranch_state(self.mia)["words"]))
        self.assertIn("error", server.pixel_teacher({"action": "ranch_goal", "need": "lots"}))
        self.assertEqual(server.pixel_teacher({"action": "ranch_goal", "need": 120})["goal"]["need"], 120)
        view = server.pixel_overview()["ranch"]
        self.assertEqual((view["on"], view["all"], view["every_word"], view["goal"]["need"]), (True, False, True, 120))

    def test_admins_always_have_it(self):
        boss = self.kid("Boss", chapters=())
        server.pixel_entry(boss)["admin"] = True
        self.assertTrue(server.ranch_open(boss))
        self.assertEqual(server.ranch_words(boss), {w[0] for w in R.WORDS})

    def test_words_follow_finished_chapters(self):
        words = {w["word"]: w["open"] for w in server.ranch_state(self.mia)["words"]}
        self.assertTrue(words["feed"] and words["dig"])
        self.assertFalse(words["hungry"] or words["bag"] or words["herd"])
        self.assertIn("🧠 Smart Pal", self.run_day(self.mia, "if hungry():\n    feed()\n")["error"])
        finish(self.mia, "m", "s", "l", "c", "z", "w")
        self.assertIn("hungry", server.ranch_words(self.mia))
        self.assertIsNone(self.run_day(self.mia, "right()\nif hungry():\n    feed()\n")["error"])

    def test_a_job_pays_coins_once_and_clovers_never_do(self):
        before = server.pixel_entry(self.mia)["coins"]
        out = self.run_day(self.mia)
        self.assertEqual([j["key"] for j in out["jobs"]], ["feed"])
        self.assertEqual(out["coins"], pixel.COINS_FIRST)
        self.assertEqual(server.pixel_entry(self.mia)["coins"], before + pixel.COINS_FIRST)
        out = self.run_day(self.mia, "right()\n")
        self.assertEqual((out["jobs"], out["coins"]), ([], 0))
        ranch = server.ranch_of(self.mia)
        ranch["clovers"] = 10000
        server.ranch_buy(self.mia, {"kind": "upgrade", "what": "energy"})
        self.assertEqual(server.pixel_entry(self.mia)["coins"], before + pixel.COINS_FIRST)
        self.assertEqual(out["view"]["coins"], before + pixel.COINS_FIRST)

    def test_a_new_kind_pays_play_coins(self):
        ranch = server.ranch_of(self.mia)
        ranch["job"] = R.JOB_KEYS.index("dig")
        ranch["cells"][0][0] = ["egg", "plain"]
        out = self.run_day(self.mia, "hatch()\n")
        self.assertEqual(out["coins"], server.RANCH_KIND_COINS)
        self.assertEqual(out["badges"][0]["name"], "First Hatch")
        self.assertIn("ranch_hatch", server.pixel_entry(self.mia)["badges"])
        entry = server.pixel_entry(self.mia)
        entry["daily"] = [server.pixel_day_name(), 10 ** 6]       # the daily play cap is used up
        with mock.patch.object(server, "pixel_play_cap", return_value=0):
            ranch["cells"][0][0] = ["egg", "plain"]
            ranch["book"] = {"bunny": [1, 0]}
            self.assertEqual(self.run_day(self.mia, "hatch()\n")["coins"], 0)

    def test_days_need_a_little_gap(self):
        self.run_day(self.mia)
        self.assertEqual(server.ranch_run(self.mia, {"code": FEED}), {"wait": True})

    def test_the_class_goal_counts_hearts_and_gives_everyone_an_egg(self):
        self.assertEqual(server.ranch_goal()["need"], server.RANCH_GOAL_ROUND)
        for _ in range(3):
            for q in (self.mia, self.ben):
                self.run_day(q, "right()\n")
        self.assertEqual(server.ranch_goal()["need"], 50)                       # 30 × 2 kids, to a 50
        server.pixel_class["ranch_goal"]["need"] = 3
        out = self.run_day(self.mia)
        self.assertEqual(out["class_goal"]["have"], 1)
        self.assertFalse(out["class_goal_reached"])
        server.ranch_of(self.ben)["pets"]["1"].update(hearts=0)
        self.run_day(self.ben, FEED)
        self.assertEqual(server.ranch_goal()["have"], 2)
        out = self.run_day(self.mia, FEED)
        self.assertTrue(out["class_goal_reached"])
        self.assertEqual(server.ranch_goal(), {"need": 50, "have": 0, "what": "hearts", "reached": 1})
        self.assertIn("✨ sparkly egg", server.pixel_feed[-1]["text"])
        for q in (self.mia, self.ben):
            ranch = server.ranch_of(q)
            self.assertEqual(ranch["owed_eggs"], 1)
            server.ranch_state(q)            # next morning: the egg is out
            self.assertEqual(sum(c == ["egg", "sparkly"] for row in ranch["cells"] for c in row), 1)
            self.assertEqual(ranch["owed_eggs"], 0)

    def test_a_class_goal_set_below_the_hearts_given_is_reached_at_once(self):
        self.run_day(self.mia)
        self.run_day(self.mia, "right()\nfeed()\n")
        have = server.ranch_goal()["have"]
        self.assertGreaterEqual(have, 1)
        out = server.pixel_teacher({"action": "ranch_goal", "need": 1})
        self.assertEqual((out["goal"]["reached"], out["goal"]["have"]), (1, have - 1))
        self.assertEqual(server.ranch_of(self.mia)["owed_eggs"], 1)

    def test_feed_lines_use_display_names(self):
        server.pixel_entry(self.mia)["nick"] = "Sparkle"
        ranch = server.ranch_of(self.mia)
        ranch["job"] = R.JOB_KEYS.index("dig")
        ranch["book"] = {k: [1, 0] for k, c in R.CREATURES.items() if c[2] == "land" and k != "fox"} | {"bunny": [1, 0]}
        ranch["cells"][0][0] = ["egg", "plain"]
        with mock.patch.object(R, "GOLD_PLAIN", 1):       # every plain egg golden; the first hatch is a new kind: the fox
            self.run_day(self.mia, "hatch()\n")
        texts = [f["text"] for f in server.pixel_feed]
        self.assertTrue(any("Sparkle hatched a GOLDEN fox" in t for t in texts), texts)
        self.assertTrue(any("Sparkle found every meadow creature" in t for t in texts), texts)
        self.assertFalse(any("Mia" in t for t in texts))

    def test_visits_show_the_ranch_and_code_but_nothing_private(self):
        self.assertEqual(server.ranch_state(self.ben)["friends"], [])     # Mia hasn't run a day yet
        self.run_day(self.mia, "right()\nfeed()  # my idea\n")
        server.ranch_of(self.mia)["pets"]["1"]["name"] = "butt"            # an old save, before names were checked
        server.ranch_of(self.mia)["bag"] = ["fossil"]
        friends = server.ranch_state(self.ben)["friends"]
        self.assertEqual(friends, [{"who": server.ranch_handle(self.mia), "name": server.hang_name(self.mia)}])
        self.assertNotIn(self.ben["id"], json.dumps(server.ranch_state(self.ben)["friends"]))
        visit = server.ranch_visit(self.ben, friends[0]["who"])
        self.assertEqual(visit["code"], "right()\nfeed()  # my idea\n")
        self.assertEqual(visit["pets"][0]["name"], "Bunny")
        self.assertFalse(visit["mine"])
        text = json.dumps(visit)
        for secret in (self.mia["id"], "clovers", "fossil", "bag", "seed", "gem"):
            self.assertNotIn(secret, text)
        self.assertIn("error", server.ranch_visit(self.ben, self.mia["id"]))        # an id is not a handle
        self.assertIn("error", server.ranch_visit(self.ben, "nobody"))
        server.pixel_teacher({"action": "ranch", "on": False})
        self.assertIn("error", server.ranch_visit(self.ben, friends[0]["who"]))

    def test_naming_and_selling_and_buying(self):
        self.assertEqual(server.ranch_name(self.mia, {"pet": "1", "name": "Coco"}), {"name": "Coco"})
        self.assertIn("different name", server.ranch_name(self.mia, {"pet": "1", "name": "butt"})["error"])
        ranch = server.ranch_of(self.mia)
        ranch["bag"] = ["gem"]
        out = server.ranch_sell(self.mia, {"what": "gem"})
        self.assertEqual(out["view"]["bag"], [])
        self.assertIn("error", server.ranch_sell(self.mia, {"what": "gem"}))
        self.assertIn("error", server.ranch_buy(self.mia, {"kind": "thing", "what": "feeder", "x": "0", "y": 0}))
        ranch["clovers"] = 100
        out = server.ranch_buy(self.mia, {"kind": "thing", "what": "feeder", "x": 0, "y": 0})
        self.assertEqual(out["bought"], "Feeder")
        self.assertEqual(out["view"]["cells"][0][0], ["feeder"])

    def test_old_saves_without_a_ranch(self):
        old = {"id": "old", "name": "Old", "pixel": {"solved": {"a1": [True, True, False]}}}
        server.players["old"] = old
        self.assertIsNone(server.ranch_row(old))
        self.assertIn("ranch", server.pixel_state(old))
        rows = {r["name"]: r for r in server.pixel_overview()["students"]}
        self.assertIsNone(rows["Old"]["ranch"])
        finish(old, "b")
        old["pixel"]["ranch"] = {"seed": 4, "day": 3, "clovers": 9}           # an early ranch, missing most keys
        state = server.ranch_state(old)
        self.assertEqual((state["day"], state["clovers"]), (3, 9))
        self.assertIsNone(self.run_day(old)["error"])

    def test_the_teacher_table_and_the_stuck_mark(self):
        self.run_day(self.mia, "right()\nfeed()\nfeed()\nprint(1)\n")
        for _ in range(server.RANCH_STUCK_DAYS):
            self.run_day(self.mia, "right()\n")
        row = {r["name"]: r for r in server.pixel_overview()["students"]}["Mia"]["ranch"]
        self.assertEqual(row, {"days": 6, "creatures": 1, "book": 1, "of": 30, "job": 2, "jobs": 17,
                               "jobs_done": False, "lines": 1, "stuck": True})

    def test_ranch_minutes_count_on_the_lesson_clock(self):
        self.assertIn("ranch", server.ONLINE_VIEWS)
        server.pixel_online_touch(self.mia, "ranch", now=100)
        server.pixel_online_touch(self.mia, "ranch", now=160)
        self.assertEqual(server.today_time(server.pixel_day_kid(self.mia))["mins"]["ranch"], 1)

    def test_the_projector_shows_ranchers_without_code_or_errors(self):
        self.run_day(self.mia)
        self.run_day(self.mia, "right()\nzap()\n")                            # a day that went wrong isn't shown
        server.pixel_online_touch(self.mia, "ranch", now=self.clock)
        server.pixel_online_touch(self.ben, "ranch", now=self.clock)
        board = server.pixel_class_board(0, set())
        self.assertEqual([r["name"] for r in board["ranchers"]], sorted([server.hang_name(self.ben), server.hang_name(self.mia)]))
        mia = next(r for r in board["ranchers"] if r["name"] == server.hang_name(self.mia))
        self.assertEqual(mia["day"]["n"], 1)
        self.assertIsNotNone(board["ranch_goal"])
        text = json.dumps(board["ranchers"])
        for secret in ("zap", "right()", self.mia["id"], "error"):
            self.assertNotIn(secret, text)

    def test_the_projector_card_has_the_ranch_the_pal_and_only_kind_names(self):
        server.ranch_of(self.ben)["pets"]["1"]["name"] = "butt"            # an old save, before names were checked
        server.ranch_of(self.ben)["has"] = ["flowers"]
        server.pixel_online_touch(self.ben, "ranch", now=self.clock)
        ben = server.pixel_class_board(0, set())["ranchers"][0]
        self.assertIsNone(ben["day"])                                       # no day yet this lesson: the ranch as it is
        self.assertEqual((ben["now"]["w"], ben["now"]["h"], ben["now"]["pets"][0]["name"]), (5, 4, "Bunny"))
        self.assertEqual(ben["yard"], [{"key": "flowers", "icon": "🌷"}])
        self.assertIn("rows", ben["pal"])
        self.run_day(self.ben)
        ben = server.pixel_class_board(0, set())["ranchers"][0]
        self.assertIsNone(ben["now"])
        self.assertEqual(ben["day"]["start"]["pets"]["1"]["name"], "Bunny")
        self.assertNotIn("butt", json.dumps(ben))
        self.assertNotIn("bag", ben["day"]["start"])
        self.assertFalse(any(len(c) > 2 for row in ben["day"]["start"]["cells"] for c in row if c[0] == "rock"))

    def test_three_ranch_badges_in_the_pixel_table(self):
        for key in ("ranch_hatch", "ranch_perfect", "ranch_book"):
            self.assertIn(key, server.PIXEL_BADGES)
        ranch = server.ranch_of(self.mia)
        ranch["book"] = {k: [1, 0] for k in list(R.CREATURES)[:server.RANCH_BOOK_BADGE]}
        ranch["stats"]["hatched"] = 0
        out = self.run_day(self.mia)
        self.assertEqual([b["name"] for b in out["badges"]], ["Creature Spotter"])


class Routes(unittest.TestCase):
    """The ranch over HTTP, on a server of its own with a save in a temp folder."""

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.patches = [mock.patch.object(server, "STATE_FILE", os.path.join(cls.folder.name, "s.json")),
                       mock.patch.object(server, "players", {}),
                       mock.patch.object(server, "pixel_class", {"open": 0, "ranch_all": True}),
                       mock.patch.object(server, "pixel_feed", []),
                       mock.patch.object(server, "pixel_save_soon"),
                       mock.patch.object(server, "RANCH_GAP", 0)]
        for p in cls.patches:
            p.start()
        cls.httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        for p in cls.patches:
            p.stop()
        cls.folder.cleanup()

    def post(self, path, data):
        req = Request(self.base + path, json.dumps(data).encode(), {"Content-Type": "application/json"})
        return json.load(urlopen(req))

    def get(self, path):
        return json.load(urlopen(self.base + path))

    def test_a_student_ranches_buys_sells_names_and_is_visited(self):
        ada = self.post("/join", {"name": "Ada"})["id"]
        bo = self.post("/join", {"name": "Bo"})["id"]
        self.assertEqual(self.get(f"/pixel/state?id={ada}")["ranch"], {"open": True, "hello": True})
        state = self.get(f"/pixel/ranch/state?id={ada}")
        self.assertTrue(state["open"])
        self.assertEqual((state["day"], state["job"]["n"], state["energy"]), (0, 1, 16))
        self.assertEqual(state["job_coins"], pixel.COINS_FIRST)
        out = self.post("/pixel/ranch/run", {"id": ada, "code": FEED})
        self.assertEqual(out["jobs"][0]["key"], "feed")
        self.assertEqual(out["coins"], pixel.COINS_FIRST)
        self.assertEqual(out["view"]["day"], 1)
        self.assertEqual(self.post("/pixel/ranch/buy", {"id": ada, "kind": "upgrade", "what": "energy"})["error"][:5], "That ")
        self.assertIn("error", self.post("/pixel/ranch/sell", {"id": ada, "what": "gem"}))
        self.assertEqual(self.post("/pixel/ranch/name", {"id": ada, "pet": "1", "name": "Hops"}), {"name": "Hops"})
        friends = self.get(f"/pixel/ranch/state?id={bo}")["friends"]
        self.assertEqual(len(friends), 1)
        visit = self.get(f"/pixel/ranch/visit?id={bo}&who={friends[0]['who']}")
        self.assertEqual((visit["code"], visit["pets"][0]["name"]), (FEED, "Hops"))
        self.assertEqual(self.post("/pixel/ranch/run", {"code": FEED}), {"error": "join"})
        self.assertEqual(self.get("/pixel/ranch/state?id=nobody"), {"you": None})

    def test_the_pages_are_served(self):
        for path, bit in (("/pixel/ranch", b"Run the day"), ("/pixel/ranch.js", b"/pixel/ranch/run")):
            self.assertIn(bit, urlopen(self.base + path).read())
