"""❄️ Snow Day: the teacher's switch. Snow on every place, the Market next to the Park, no 🎅 workshop,
and a ❄️ Snowflake egg from the teacher under every tree in Tree Lane (every pet in it is Legendary)."""
import unittest

import pixel
import pixel_lane
import server
from test_pixel_lane import Lane
from test_pixel_xmas import source


def snow(on=True):
    return server.pixel_teacher({"action": "snow_day", "on": on})


class Places(Lane):
    def test_the_market_moves_next_to_the_park_and_the_lane_to_the_other_side(self):
        before = server.hang_places()
        self.assertEqual(before[before.index("park") - 1], pixel_lane.LANE)
        self.assertIn(pixel.WORKSHOP, before)
        self.assertTrue(snow()["ok"])
        places = server.hang_places()
        park = places.index("park")
        self.assertEqual(places[park - 2:park], [pixel.MARKET, pixel.STREET])          # 🛍️ right by where everyone starts
        self.assertEqual(places[park + 1:park + 3], ["field", pixel_lane.LANE])       # the games keep the Park and the Play field together
        self.assertNotIn(pixel.WORKSHOP, places)
        self.assertEqual(sorted(places), sorted(p for p in before if p != pixel.WORKSHOP))
        snow(False)
        self.assertEqual(server.hang_places(), before)

    def test_pals_stay_in_their_place_when_it_moves(self):
        server.room_do(self.mia, {"what": "go", "name": "market"})
        snow()
        spot = self.spot(self.mia)
        self.assertEqual(server.hang_places()[int(spot["x"] // pixel.PLACE_W)], pixel.MARKET)

    def test_only_in_winter(self):
        server.pixel_class["snow_day"] = True
        self.winter = False
        self.assertFalse(server.snow_day())
        self.assertNotIn(pixel.MARKET, server.hang_places()[:server.hang_places().index("park")])

    def test_the_pages_are_told(self):
        snow()
        self.assertTrue(server.room_view(self.mia, -1)["snow"])
        self.assertTrue(self.events("snow_day")[-1]["on"])
        self.assertTrue(server.pixel_entry(self.mia) and server.winter_view(server.pixel_entry(self.mia))["snow"])


class Gift(Lane):
    def setUp(self):
        super().setUp()
        self.plant(self.mia)

    def gifts(self, p):
        return self.tree_of(p).get("gifts", [])

    def test_everyone_with_a_tree_gets_one_and_only_one(self):
        snow()
        snow(False)
        snow()
        gifts = self.gifts(self.mia)
        self.assertEqual(len(gifts), 1)
        self.assertEqual((gifts[0]["egg"], gifts[0]["from"], gifts[0]["wrap"], gifts[0]["wait"]), ("frost", "Your teacher", "snow", True))
        self.assertEqual(server.winter_view(server.pixel_entry(self.mia))["gift"], "tree")
        self.assertIn("Snowflake egg", server.lane_teacher_list()["trees"][0]["gifts"][0]["what"])

    def test_a_tree_planted_later_gets_one_straight_away(self):
        snow()
        self.assertEqual(server.winter_view(server.pixel_entry(self.ben))["gift"], "plant")
        self.go_lane(self.ben)
        self.assertTrue(self.lane(self.ben, "view")["lane"]["gift_waiting"])
        self.plant(self.ben)
        self.assertEqual([g["egg"] for g in self.gifts(self.ben)], ["frost"])

    def test_it_opens_on_present_day_into_an_egg_that_hatches_a_legendary(self):
        server.pixel_class["present_day"] = None
        self.clock = 1797500000      # 2026-12-18: before 24 December
        for s in server.pixel_room["here"].values():
            s["seen"] = s["power_at"] = self.clock
        snow()
        gid = self.gifts(self.mia)[0]["id"]
        self.assertIn("Present day", self.lane(self.mia, "open", gift=gid)["error"])
        self.assertTrue(server.pixel_teacher({"action": "lane_day", "on": True})["ok"])
        out = self.lane(self.mia, "open", gift=gid)
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["got"]["egg"], "frost")
        entry = server.pixel_entry(self.mia)
        self.assertEqual(entry["eggs"][-1]["egg"], "frost")
        self.assertEqual(self.gifts(self.mia), [])
        self.assertIsNone(server.winter_view(entry)["gift"])
        snow(False)
        snow()
        self.assertEqual(self.gifts(self.mia), [])          # opened: no second one this year
        kind = server.pet_hatch(dict(entry, pets=[]), "frost")
        self.assertIn(pixel.PETS[kind]["rarity"], ("legendary", "mythic"))

    def test_the_egg_is_never_for_sale(self):
        server.pixel_entry(self.mia)["coins"] = 5000
        self.assertIn("present", server.room_do(self.mia, {"what": "pet", "do": "buy", "egg": "frost"})["error"])

    def test_taken_away_by_the_teacher_it_can_come_again(self):
        snow()
        tree = self.tree_of(self.mia)
        out = server.pixel_teacher({"action": "lane_del", "tree": tree["id"], "gift": self.gifts(self.mia)[0]["id"]})
        self.assertTrue(out["ok"])
        self.assertEqual(self.gifts(self.mia), [])
        snow()
        self.assertEqual(len(self.gifts(self.mia)), 1)

    def test_after_winter_it_comes_anyway(self):
        snow()
        self.winter = False
        self.assertEqual(server.lane_deliver(self.mia), 1)
        self.assertEqual(server.pixel_entry(self.mia)["eggs"][-1]["egg"], "frost")


class Moment(Lane):
    def setUp(self):
        super().setUp()
        self.plant(self.mia)
        server.pixel_class["present_day"] = None
        self.clock = 1797500000      # 2026-12-18: before 24 December
        for s in server.pixel_room["here"].values():
            s["seen"] = s["power_at"] = self.clock
        snow()

    def gift_id(self, p):
        return next(g["id"] for g in self.tree_of(p)["gifts"] if g.get("egg"))

    def test_go_straight_to_my_tree_or_the_spot_to_plant_one(self):
        server.room_do(self.mia, {"what": "go", "name": "park"})
        self.assertTrue(server.room_do(self.mia, {"what": "go", "name": "mytree"})["ok"])
        self.assertAlmostEqual(self.spot(self.mia)["x"], server.lane_x(0) + 22)
        self.assertTrue(server.lane_here(self.spot(self.mia)))
        self.assertTrue(server.room_do(self.ben, {"what": "go", "name": "mytree"})["ok"])
        self.assertAlmostEqual(self.spot(self.ben)["x"], server.lane_x(1) + 22)        # the free spot, to plant

    def test_the_snow_present_opens_from_anywhere(self):
        server.pixel_teacher({"action": "lane_day", "on": True})
        self.assertTrue(self.events("lane_day")[-1]["snow"])
        server.room_do(self.mia, {"what": "go", "name": "park"})
        out = self.lane(self.mia, "open", gift=self.gift_id(self.mia))
        self.assertTrue(out.get("ok"), out)

    def test_the_class_screen_counts_presents_and_new_pets(self):
        self.plant(self.ben)
        view = server.room_view(None, -1)["snow_gifts"]
        self.assertEqual((view["opened"], view["of"], view["pets"]), (0, 2, []))
        server.pixel_teacher({"action": "lane_day", "on": True})
        self.lane(self.mia, "open", gift=self.gift_id(self.mia))
        entry = server.pixel_entry(self.mia)
        i = len(entry["eggs"]) - 1
        for _ in range(pixel.PET_WARM):
            out = server.room_do(self.mia, {"what": "pet", "do": "warm", "egg": i})
        self.assertTrue(out.get("hatched"), out)
        view = server.room_view(None, -1)["snow_gifts"]
        self.assertEqual((view["opened"], view["of"], view["pets"]), (1, 2, [out["hatched"]["kind"]]))
        snow(False)
        self.assertIsNone(server.room_view(None, -1)["snow_gifts"])

    def test_after_winter_a_child_who_never_got_one_gets_the_egg(self):
        self.winter = False
        self.assertEqual(server.lane_deliver(self.zoe), 1)                 # no tree, never had it
        self.assertEqual(server.pixel_entry(self.zoe)["eggs"][-1]["egg"], "frost")
        self.assertEqual(server.lane_deliver(self.zoe), 0)                 # only once
        self.assertEqual(server.lane_deliver(self.mia), 1)                 # hers was still wrapped under her tree: it comes
        self.assertEqual([e["egg"] for e in server.pixel_entry(self.mia)["eggs"]].count("frost"), 1)


class Pets(unittest.TestCase):
    def test_five_new_legendary_pets_only_in_the_snowflake_egg(self):
        frost = [k for k, p in pixel.PETS.items() if p["egg"] == "frost"]
        self.assertEqual(len(frost), 5)
        self.assertTrue(all(pixel.PETS[k]["rarity"] == "legendary" for k in frost))
        self.assertTrue(pixel.EGGS["frost"]["gift"])
        stage = source("pixel_stage.js")
        for k in frost:
            self.assertIn(f'"{k}":{{"rows"', stage)

    def test_no_christmas_words_for_the_students(self):
        for name in ("pixel_lane.js", "pixel_page.js", "pixel.html"):
            text = "\n".join(line for line in source(name).split("\n") if not line.strip().startswith(("//", "/*")))
            self.assertNotIn("Christmas", text, name)
        self.assertNotIn("Christmas", str(pixel.XMAS_MISSIONS))


if __name__ == "__main__":
    unittest.main()
