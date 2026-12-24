"""🎄 Tree Lane: everyone's own Christmas tree, decorated with code, with ornaments and presents from friends."""
import time
import unittest

import pixel
import pixel_lane
import server
from test_pixel_made import Made, ROWS


class Lane(Made):
    winter = True

    def go_lane(self, *kids):
        for p in kids:
            self.spot(p)["x"] = server.lane_left() + 10

    def lane(self, p, do, **more):
        return server.room_do(p, dict(more, what="lane", do=do))

    def plant(self, *kids):
        self.go_lane(*kids)
        for p in kids:
            out = self.lane(p, "plant")
            self.assertTrue(out.get("ok"), out)

    def tree_of(self, p):
        return server.pixel_entry(p)["lane_tree"]

    def ornament(self, p, name="Bauble"):
        out = self.make(p, "ornament", name)
        self.assertTrue(out.get("ok"), out)
        return out["item"]["key"]

    def hang(self, p, key, owner):
        return self.lane(p, "hang", item=key, tree=self.tree_of(owner)["id"])


class Place(Lane):
    def test_only_in_winter_by_the_park_and_one_screen_to_start(self):
        places = server.hang_places()
        self.assertEqual(places[places.index("park") - 1], pixel_lane.LANE)      # 🎄 right by the 🌳 Park, on its left
        self.assertEqual(places.count(pixel_lane.LANE), 1)
        self.winter = False
        self.assertNotIn(pixel_lane.LANE, server.hang_places())
        self.assertEqual(self.lane(self.mia, "view")["error"], "Tree Lane is closed until next winter.")

    def test_a_new_screen_when_the_last_spot_is_taken(self):
        self.assertEqual([pixel_lane.pieces(n) for n in (0, 6, 7, 13, 14)], [1, 1, 2, 2, 3])
        old = server.hang_places()
        before = old[:old.index(pixel_lane.LANE) + 1]
        server.pixel_class["lane_order"] = []
        for i in range(pixel_lane.PER_PLACE):
            kid = self.kid(f"K{i}")
            self.plant(kid)
        self.assertEqual(server.hang_places().count(pixel_lane.LANE), 2)
        self.assertEqual(server.hang_places()[:len(before)], before)      # nothing before the lane moves
        self.assertEqual(server.hang_places()[len(before) + 1:], old[len(before):])      # and hang_world_sync moves pals after it along

    def test_spots_go_left_to_right_and_onto_the_next_screen(self):
        xs = [pixel_lane.spot_of(n)[1] for n in range(pixel_lane.PER_PLACE)]
        self.assertEqual(xs, sorted(xs))
        self.assertEqual(pixel_lane.spot_of(pixel_lane.PER_PLACE)[:2], (1, xs[0]))

    def test_going_there(self):
        self.assertTrue(server.room_do(self.mia, {"what": "go", "name": "lane"})["ok"])
        self.assertTrue(server.lane_here(self.spot(self.mia)))


class Planting(Lane):
    def test_plant_once_in_the_lane(self):
        self.assertIn("Walk to 🌲 Tree Lane", self.lane(self.mia, "plant")["error"])
        self.plant(self.mia, self.ben)
        self.assertIn("already", self.lane(self.mia, "plant")["error"])
        rows = server.lane_rows()
        self.assertEqual([r["by"] for r in rows], ["Mia", "Ben"])
        self.assertEqual(rows[0]["deco"], pixel_lane.DECO_PLAIN)
        self.assertNotIn("code", rows[0])
        self.assertEqual(self.events("lane")[-1]["lane"], rows)
        self.assertIn("planted a tree", str(server.pixel_feed[-1]))
        view = server.room_view(self.mia, -1)
        self.assertEqual((view["lane"], view["lane_me"]), (rows, self.tree_of(self.mia)["id"]))

    def test_a_menorah_instead_of_a_tree(self):
        self.go_lane(self.mia, self.ben)
        self.assertTrue(self.lane(self.mia, "plant", kind="menorah")["ok"])
        self.assertTrue(self.lane(self.ben, "plant", kind="castle")["ok"])               # anything else is a tree
        self.assertEqual([r["kind"] for r in server.lane_rows()], ["menorah", "tree"])
        self.assertEqual(self.lane(self.mia, "view")["lane"]["mine"]["kind"], "menorah")
        self.assertEqual(self.tree_of(self.mia)["deco"], pixel_lane.DECO_PLAIN)         # decorated just like a tree
        self.assertTrue(self.lane(self.mia, "deco", code='lights("blue")\nlights("white")')["ok"])
        self.assertTrue(self.hang(self.ben, self.ornament(self.ben), self.mia)["ok"])
        self.assertEqual(len(server.lane_rows()[0]["orn"]), 1)

    def test_switch_between_tree_and_menorah_keeps_everything(self):
        self.plant(self.mia, self.ben)
        self.assertTrue(self.hang(self.ben, self.ornament(self.ben), self.mia)["ok"])
        self.assertTrue(self.lane(self.mia, "kind", kind="menorah")["ok"])
        self.assertEqual(server.lane_rows()[0]["kind"], "menorah")
        self.assertEqual(len(server.lane_rows()[0]["orn"]), 1)
        self.assertTrue(self.lane(self.mia, "kind", kind="tree")["ok"])
        self.assertEqual(server.lane_rows()[0]["kind"], "tree")
        self.assertEqual(self.lane(self.mia, "kind", kind="castle")["error"], "bad")

    def test_old_trees_are_trees(self):
        self.plant(self.mia)
        self.tree_of(self.mia).pop("kind")
        self.assertEqual(server.lane_rows()[0]["kind"], "tree")

    def test_a_student_who_leaves_takes_their_tree_away(self):
        self.plant(self.mia, self.ben)
        del server.players[self.mia["id"]]
        self.assertEqual([r["by"] for r in server.lane_rows()], ["Ben"])


class Decorating(Lane):
    def test_try_then_save_the_tree_code(self):
        self.plant(self.mia)
        code = 'for c in ["blue", "white"]:\n    lights(c)\ntopper("angel")\ntinsel("silver")\nsnowy()\n'
        out = self.lane(self.mia, "try", code=code)
        self.assertEqual(out["deco"], {"lights": ["blue", "white"], "topper": "angel", "tinsel": "silver", "snowy": True})
        self.assertEqual(self.tree_of(self.mia)["deco"], pixel_lane.DECO_PLAIN)       # trying changes nothing
        self.assertTrue(self.lane(self.mia, "deco", code=code)["ok"])
        self.assertEqual(server.lane_rows()[0]["deco"]["topper"], "angel")
        self.assertEqual(self.lane(self.mia, "view")["lane"]["mine"]["code"], code.rstrip("\n"))

    def test_mistakes_are_said_plainly(self):
        self.plant(self.mia)
        self.assertIn('Did you mean  lights("red")', self.lane(self.mia, "try", code='lights("rde")')["error"])
        self.assertIn("A tree can't jump()", self.lane(self.mia, "try", code="jump()")["error"])
        self.assertIn("Write a line", self.lane(self.mia, "deco", code="  ")["error"])
        self.assertIn("lots of lights", self.lane(self.mia, "try", code='for i in range(20):\n    lights("red")')["error"])
        self.assertIn("10 lines at most", self.lane(self.mia, "try", code='snowy()\n' * 11)["error"])
        self.assertEqual(self.tree_of(self.mia)["deco"], pixel_lane.DECO_PLAIN)

    def test_tree_commands_are_never_in_a_mission(self):
        self.assertNotIn("lights", pixel.EVERYTHING + pixel.COMMANDS)
        self.assertIn("I don't know 'lights'", pixel.perform('lights("red")')["error"])
        self.assertIsNone(pixel.perform('lights = 3\nsay(lights)')["error"])          # a name of their own, anywhere else
        self.assertIsNone(pixel.perform('def topper():\n    jump()\ntopper()')["error"])

    def test_only_your_own_tree_and_only_once_planted(self):
        self.go_lane(self.mia)
        self.assertEqual(self.lane(self.mia, "deco", code="snowy()")["error"], "Plant your tree first!")


class Ornaments(Lane):
    def test_ornaments_are_made_only_in_winter(self):
        self.assertIn("ornament", server.pixel_state(self.mia)["hang"]["made_kinds"])
        self.winter = False
        self.assertNotIn("ornament", server.pixel_state(self.mia)["hang"]["made_kinds"])

    def test_hang_one_on_a_friends_tree_and_it_leaves_your_bag(self):
        self.plant(self.mia, self.ben)
        key = self.ornament(self.ben)
        out = self.hang(self.ben, key, self.mia)
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["to"], "Mia")
        self.assertFalse(any(m["key"] == key for m in server.pixel_entry(self.ben)["made"]))
        orn = server.lane_rows()[0]["orn"]
        self.assertEqual([o["by"] for o in orn], ["Ben"])
        self.assertNotIn("owner", orn[0])
        self.assertLessEqual(max(len(orn[0]["art"]["rows"]), len(orn[0]["art"]["rows"][0])), pixel_lane.ORN_SIZE)
        self.assertEqual(pixel_lane.gave_today(server.pixel_entry(self.ben), server.pixel_day_name()), 1)
        mine = self.lane(self.mia, "view")["lane"]["mine"]["orn"][0]
        self.assertEqual((mine["by"], mine["name"], mine["mine"]), ("Ben", "Bauble", False))

    def test_your_own_tree_doesnt_count_towards_the_day(self):
        self.plant(self.mia)
        self.assertTrue(self.hang(self.mia, self.ornament(self.mia), self.mia)["ok"])
        self.assertEqual(pixel_lane.gave_today(server.pixel_entry(self.mia), server.pixel_day_name()), 0)

    def test_only_ornaments_from_the_bag(self):
        self.plant(self.mia)
        snack = self.make(self.mia)["item"]["key"]
        self.assertEqual(self.hang(self.mia, snack, self.mia)["error"], "bad")
        self.assertEqual(self.lane(self.mia, "hang", item=self.ornament(self.mia), tree=999)["error"], "bad")

    def test_two_each_on_someone_elses_tree(self):
        self.plant(self.mia, self.ben)
        for _ in range(pixel_lane.ORN_EACH):
            self.assertTrue(self.hang(self.ben, self.ornament(self.ben), self.mia)["ok"])
        self.assertIn("Leave room", self.hang(self.ben, self.ornament(self.ben), self.mia)["error"])

    def test_give_day_a_day_then_tomorrow(self):
        kids = [self.kid(f"K{i}") for i in range(-(-pixel_lane.GIVE_DAY // pixel_lane.ORN_EACH) + 1)]
        self.plant(self.mia, *kids)
        server.pixel_entry(self.mia)["coins"] = 2000
        hung = 0
        for k in kids:
            for _ in range(pixel_lane.ORN_EACH):
                out = self.hang(self.mia, self.ornament(self.mia), k)
                hung += bool(out.get("ok"))
        self.assertEqual(hung, pixel_lane.GIVE_DAY)
        self.assertIn("today", out["error"])
        self.day = "2026-11-17"
        self.assertTrue(self.hang(self.mia, self.ornament(self.mia), kids[-1])["ok"])

    def test_a_full_tree(self):
        self.plant(self.mia)
        self.tree_of(self.mia)["orn"] = [{"art": {}, "by": "X", "owner": "x", "name": "B"}] * pixel_lane.ORN_MAX
        self.assertIn("Your tree is full", self.hang(self.mia, self.ornament(self.mia), self.mia)["error"])

    def test_the_owner_takes_any_one_down(self):
        self.plant(self.mia, self.ben)
        self.hang(self.ben, self.ornament(self.ben), self.mia)
        self.assertEqual(self.lane(self.ben, "down", i=0)["error"], "bad")       # Ben's own tree has none
        self.assertTrue(self.lane(self.mia, "down", i=0)["ok"])
        self.assertEqual(server.lane_rows()[0]["orn"], [])

    def test_shrinking_keeps_only_the_colours_used(self):
        art = server.made_art(ROWS)
        small = pixel_lane.shrink(art)
        self.assertEqual(len(small["palette"]), 1)
        self.assertEqual(small["rows"], ["0000"] * 2)
        big = server.made_art(["1" * pixel.MADE_GRID] * pixel.MADE_GRID)
        self.assertLessEqual(len(pixel_lane.shrink(big)["rows"]), pixel_lane.ORN_SIZE)



class TwoTrees(Lane):
    def setUp(self):
        super().setUp()
        self.plant(self.mia, self.ben)

    def give(self, p, owner, **what):
        return self.lane(p, "give", tree=self.tree_of(owner)["id"], **what)

    def gifts(self, p):
        return self.tree_of(p).get("gifts", [])


class Presents(TwoTrees):
    def test_a_thing_from_the_bag_leaves_it_and_waits_wrapped(self):
        key = self.make(self.ben)["item"]["key"]
        out = self.give(self.ben, self.mia, item=key, wrap="gold")
        self.assertTrue(out["ok"], out)
        self.assertFalse(any(m["key"] == key for m in server.pixel_entry(self.ben)["made"]))
        self.assertEqual(server.lane_rows()[0]["gifts"], ["gold"])
        self.assertNotIn("Cake", str(server.lane_rows()))         # nobody sees what's inside, or who it's from
        self.assertNotIn("Ben", str(server.lane_rows()[0]))
        self.assertIn("left a present under Mia's tree", str(server.pixel_feed[-1]))
        mine = self.lane(self.mia, "view")["lane"]["mine"]["gifts"]
        self.assertEqual([(g["from"], g["wrap"], g["wait"]) for g in mine], [("Ben", "gold", False)])

    def test_shake_gives_a_hint_and_open_gives_the_thing(self):
        self.give(self.ben, self.mia, item=self.make(self.ben)["item"]["key"])
        gid = self.gifts(self.mia)[0]["id"]
        shake = self.lane(self.mia, "shake", gift=gid)
        self.assertEqual(shake["hint"], pixel_lane.HINTS["snack"])
        self.assertNotIn("Cake", shake["hint"])
        out = self.lane(self.mia, "open", gift=gid)
        self.assertTrue(out["ok"], out)
        got = out["got"]["made"]
        self.assertEqual((got["name"], got["from"], got["by"]), ("Cake", "Ben", "Ben"))
        self.assertIn(got, server.pixel_entry(self.mia)["made"])
        self.assertEqual(self.gifts(self.mia), [])
        self.assertEqual(self.lane(self.mia, "open", gift=gid)["error"], "That present isn't under your tree any more.")

    def test_only_the_owner_opens_and_not_your_own_tree(self):
        self.give(self.ben, self.mia, item=self.make(self.ben)["item"]["key"])
        gid = self.gifts(self.mia)[0]["id"]
        self.assertIn("isn't under your tree", self.lane(self.ben, "open", gift=gid)["error"])
        self.assertIn("your own tree", self.give(self.mia, self.mia, item=self.make(self.mia)["item"]["key"])["error"])

    def test_buying_one_from_the_shop(self):
        key = next(k for k, i in pixel.SHOP.items() if i["kind"] == "wear" and i["price"] <= 60 and not i.get("goal"))
        before = server.pixel_entry(self.ben)["coins"]
        self.assertTrue(self.give(self.ben, self.mia, shop=key)["ok"])
        self.assertEqual(server.pixel_entry(self.ben)["coins"], before - pixel.SHOP[key]["price"])
        out = self.lane(self.mia, "open", gift=self.gifts(self.mia)[0]["id"])
        self.assertEqual(out["got"]["shop"], key)
        self.assertIn(key, server.pixel_owned(server.pixel_entry(self.mia)))
        self.assertIn("has the", self.give(self.ben, self.mia, shop=key)["error"])         # she has it now

    def test_a_shop_thing_she_got_meanwhile_turns_into_coins(self):
        key = next(k for k, i in pixel.SHOP.items() if i["kind"] == "wear" and i["price"] <= 60)
        self.give(self.ben, self.mia, shop=key)
        server.pixel_entry(self.mia)["gifts"].append(key)
        coins = server.pixel_entry(self.mia)["coins"]
        out = self.lane(self.mia, "open", gift=self.gifts(self.mia)[0]["id"])
        self.assertEqual(out["got"]["coins"], pixel.SHOP[key]["price"])
        self.assertEqual(server.pixel_entry(self.mia)["coins"], coins + pixel.SHOP[key]["price"])

    def test_furniture_and_not_rooms_or_legends(self):
        furn = next(k for k, i in pixel.SHOP.items() if i["kind"] == "furniture" and i["price"] <= 60 and pixel_lane.shop_ok(i))
        self.assertTrue(self.give(self.ben, self.mia, shop=furn)["ok"])
        room = next(k for k, i in pixel.SHOP.items() if i["kind"] == "room")
        self.assertEqual(self.give(self.ben, self.mia, shop=room)["error"], "bad")
        server.pixel_entry(self.ben)["coins"] = 0
        self.assertIn("more coins", self.give(self.ben, self.mia, shop=furn)["error"])

    def test_wait_for_present_day(self):
        self.clock = time.mktime((2026, 12, 11, 10, 0, 0, 0, 0, -1))      # (the tests' clock is 31 December 1969: after Christmas Eve)
        for spot in server.pixel_room["here"].values():
            spot["seen"] = spot["power_at"] = self.clock
        self.give(self.ben, self.mia, item=self.make(self.ben)["item"]["key"], wait=True)
        gid = self.gifts(self.mia)[0]["id"]
        self.assertIn("wait for Present day", self.lane(self.mia, "open", gift=gid)["error"])
        self.assertTrue(server.pixel_teacher({"action": "lane_day", "on": True})["ok"])
        self.assertTrue(self.events("lane_day"))
        self.assertTrue(self.lane(self.mia, "open", gift=gid)["ok"])

    def test_present_day_comes_by_itself_on_christmas_eve(self):
        self.assertFalse(pixel_lane.gifts_open(12, 23, None, 2026))
        self.assertTrue(pixel_lane.gifts_open(12, 24, None, 2026))
        self.assertTrue(pixel_lane.gifts_open(12, 11, 2026, 2026))
        self.assertFalse(pixel_lane.gifts_open(12, 11, 2025, 2026))      # last year's Present day doesn't count

    def test_a_full_bag_keeps_it_wrapped(self):
        self.give(self.ben, self.mia, item=self.make(self.ben)["item"]["key"])
        entry = server.pixel_entry(self.mia)
        entry["made"] = [{"key": f"mk:x{i}", "kind": "toy", "name": "T", "art": {}, "by": "M"} for i in range(server.pixel_cap(entry, "bag")[0])]
        self.assertIn("bag is full", self.lane(self.mia, "open", gift=self.gifts(self.mia)[0]["id"])["error"])
        self.assertEqual(len(self.gifts(self.mia)), 1)

    def test_presents_and_ornaments_share_the_day(self):
        server.pixel_entry(self.ben)["coins"] = 2000
        friends = [self.mia] + [self.kid(f"F{i}") for i in range(pixel_lane.GIVE_DAY // pixel_lane.UNDER_MAX + 1)]
        self.plant(*friends[1:])
        for n in range(pixel_lane.GIVE_DAY - 1):         # spread out: a tree holds UNDER_MAX
            self.assertTrue(self.give(self.ben, friends[n // pixel_lane.UNDER_MAX], item=self.make(self.ben)["item"]["key"])["ok"])
        self.assertTrue(self.hang(self.ben, self.ornament(self.ben), self.mia)["ok"])
        self.assertIn("today", self.give(self.ben, friends[-1], item=self.make(self.ben)["item"]["key"])["error"])

    def test_room_under_a_tree(self):
        self.tree_of(self.mia)["gifts"] = [{"id": i, "wrap": "red"} for i in range(pixel_lane.UNDER_MAX)]
        self.assertIn("no more room", self.give(self.ben, self.mia, item=self.make(self.ben)["item"]["key"])["error"])

    def test_the_teacher_sees_whats_inside_and_takes_one_back(self):
        key = self.make(self.ben)["item"]["key"]
        self.give(self.ben, self.mia, item=key)
        shop = next(k for k, i in pixel.SHOP.items() if i["kind"] == "furniture" and i["price"] <= 60 and pixel_lane.shop_ok(i))
        self.give(self.ben, self.mia, shop=shop)
        coins = server.pixel_entry(self.ben)["coins"]
        tree = server.pixel_teacher({"action": "lane_list"})["lane"]["trees"][0]
        self.assertEqual((tree["name"], [g["from"] for g in tree["gifts"]]), ("Mia", ["Ben", "Ben"]))
        self.assertEqual(tree["gifts"][0]["what"], "Cake")
        for g in tree["gifts"]:
            server.pixel_teacher({"action": "lane_del", "tree": tree["id"], "gift": g["id"]})
        self.assertEqual(self.gifts(self.mia), [])
        self.assertEqual(server.pixel_entry(self.ben)["coins"], coins + pixel.SHOP[shop]["price"])
        self.assertEqual(server.pixel_entry(self.ben)["made"][-1]["name"], "Cake")

    def test_the_teacher_takes_a_whole_tree_away(self):
        tree_id = self.tree_of(self.mia)["id"]
        server.pixel_teacher({"action": "lane_del", "tree": tree_id})
        self.assertEqual([r["by"] for r in server.lane_rows()], ["Ben"])
        self.assertIsNone(server.pixel_entry(self.mia).get("lane_tree"))

    def test_after_winter_they_come_anyway(self):
        self.give(self.ben, self.mia, item=self.make(self.ben)["item"]["key"], wait=True)
        self.assertEqual(server.pixel_state(self.mia)["hang"]["lane_news"], 0)        # still winter
        self.winter = False
        self.assertEqual(server.pixel_state(self.mia)["hang"]["lane_news"], 1)
        self.assertEqual(server.pixel_entry(self.mia)["made"][-1]["from"], "Ben")
        self.assertEqual(server.pixel_state(self.mia)["hang"]["lane_news"], 0)



class MusicBox(TwoTrees):
    def box(self, tune=pixel_lane.TUNE_STARTER, **more):
        return self.give(self.ben, self.mia, make="musicbox", tune=tune, colour="blue", **more)

    def test_ben_codes_a_tune_and_mia_gets_a_music_box_that_plays_it(self):
        coins = server.pixel_entry(self.ben)["coins"]
        out = self.box()
        self.assertTrue(out["ok"], out)
        self.assertEqual(server.pixel_entry(self.ben)["coins"], coins - pixel_lane.CRAFTS["musicbox"]["price"])
        gid = self.gifts(self.mia)[0]["id"]
        self.assertEqual(self.lane(self.mia, "shake", gift=gid)["hint"], pixel_lane.HINTS["musicbox"])
        got = self.lane(self.mia, "open", gift=gid)["got"]["made"]
        self.assertEqual((got["kind"], got["name"], got["from"], got["by"]), ("home", "Music box", "Ben", "Ben"))
        self.assertTrue(got["code"].startswith("def on_click():\n    for i in range(2):"))
        self.assertEqual(server.made_code(server.pixel_entry(self.mia), got["key"]), got["code"])
        steps = pixel.run_thing(got["code"], server.made_pal(got["art"]), 1)["steps"]
        self.assertEqual([s["name"] for s in steps if s["do"] == "note"][:3], ["E", "E", "E"])

    def test_try_it_plays_without_paying_or_giving(self):
        coins = server.pixel_entry(self.ben)["coins"]
        out = self.lane(self.ben, "craft", make="musicbox", tune='note("C")\nnote("G", 2)', colour="gold")
        self.assertEqual([(s["name"], s["beats"]) for s in out["steps"]], [("C", 1), ("G", 2)])
        self.assertEqual((server.pixel_entry(self.ben)["coins"], self.gifts(self.mia)), (coins, []))

    def test_tune_mistakes_count_lines_as_the_giver_wrote_them(self):
        out = self.box('note("C")\nnote("Q")')
        self.assertEqual(out["line"], 2)
        self.assertIn("Line 2:", out["error"])
        self.assertIn("needs a tune", self.box('wait(1)')["error"])
        self.assertIn("for you", self.box('def on_click():\n    note("C")')["error"])
        self.assertIn("12 lines", self.box('note("C")\n' * 13)["error"])
        self.assertEqual(self.gifts(self.mia), [])

    def test_words_follow_the_class_rule(self):
        self.assertIn("off today", self.box('note("C")\nsay("my own words")')["error"])

    def test_not_enough_coins(self):
        server.pixel_entry(self.ben)["coins"] = 3
        self.assertIn("more coins", self.box()["error"])



class SnowGlobe(TwoTrees):
    def globe(self, **more):
        inside = server.pixel_entry(self.ben)["designs"][-1]["key"]
        return self.give(self.ben, self.mia, **dict({"make": "globe", "inside": inside, "colour": "gold"}, **more))

    def setUp(self):
        super().setUp()
        self.make(self.ben)

    def test_ben_puts_his_drawing_in_a_globe_and_mia_shakes_it_snowing(self):
        coins, bag = server.pixel_entry(self.ben)["coins"], len(server.pixel_entry(self.ben)["made"])
        self.assertTrue(self.globe()["ok"])
        self.assertEqual(server.pixel_entry(self.ben)["coins"], coins - pixel_lane.CRAFTS["globe"]["price"])
        self.assertEqual(len(server.pixel_entry(self.ben)["made"]), bag)          # the drawing isn't used up
        gid = self.gifts(self.mia)[0]["id"]
        self.assertEqual(self.lane(self.mia, "shake", gift=gid)["hint"], pixel_lane.HINTS["globe"])
        got = self.lane(self.mia, "open", gift=gid)["got"]["made"]
        self.assertEqual((got["kind"], got["name"], got["from"]), ("home", "Snow globe", "Ben"))
        self.assertEqual(got["art"]["palette"][2], pixel_lane.BOX_COLOURS["gold"][0])
        steps = pixel.run_thing(got["code"], server.made_pal(got["art"]), 1)["steps"]
        self.assertEqual([s["do"] for s in steps], ["shake", "snow"])
        shown, _ = pixel.thing_steps(steps, 1, False)
        self.assertEqual([s["do"] for s in shown], ["shake", "snow"])

    def test_the_picture_sits_in_the_glass(self):
        art = pixel_lane.globe_art({"size": 32, "palette": ["#ff0000"], "rows": ["0" * 32] * 32}, "red")
        self.assertEqual(len(art["rows"]), 16)
        inside = [r[3:13] for r in art["rows"][4:12]]
        self.assertEqual(sum(r.count("4") for r in inside), 64)              # 8 x 8, all in the glass
        self.assertIsNone(pixel_lane.globe_art({"size": 16, "palette": ["#ff0000"], "rows": ["." * 16] * 16}, "red"))

    def test_words_follow_the_class_rule(self):
        self.assertIn("off today", self.globe(words="my own words")["error"])
        server.pixel_room["words"] = True
        self.assertTrue(self.globe(words="Merry Christmas Mia")["ok"])
        got = self.lane(self.mia, "open", gift=self.gifts(self.mia)[0]["id"])["got"]["made"]
        self.assertIn('say("Merry Christmas Mia")', got["code"])

    def test_it_needs_a_picture_of_theirs(self):
        self.assertIn("Pick a picture", self.globe(inside="ds:999")["error"])
        self.assertIn("Pick a picture", self.globe(inside=None)["error"])
        self.assertEqual(self.gifts(self.mia), [])

    def test_any_coded_thing_can_snow(self):
        out = pixel.run_thing('def on_click():\n    snow()\n', {"size": 16, "palette": ["#fff"], "frames": ["0" * 256]}, 1)
        self.assertEqual([s["do"] for s in out["steps"]], ["snow"])



class Gingerbread(TwoTrees):
    SMILE = ["." * 16] * 2 + ["......0..0......", ".....1....1.....", "......2222......"] + ["." * 16] * 11

    def test_ben_ices_one_and_mia_eats_it(self):
        coins = server.pixel_entry(self.ben)["coins"]
        self.assertTrue(self.give(self.ben, self.mia, make="gingerbread", icing=self.SMILE)["ok"])
        self.assertEqual(server.pixel_entry(self.ben)["coins"], coins - pixel_lane.CRAFTS["gingerbread"]["price"])
        gid = self.gifts(self.mia)[0]["id"]
        self.assertEqual(self.lane(self.mia, "shake", gift=gid)["hint"], pixel_lane.HINTS["gingerbread"])
        got = self.lane(self.mia, "open", gift=gid)["got"]["made"]
        self.assertEqual((got["kind"], got["name"], got["from"]), ("snack", "Gingerbread", "Ben"))
        rows = got["art"]["rows"]
        self.assertEqual((rows[2][6], rows[3][5], rows[4][6]), ("2", "3", "4"))        # icing colours 0, 1, 2
        self.assertEqual(rows[0][0], ".")
        self.assertEqual(rows[0][6], "1")                                            # the baked edge
        self.assertTrue(server.room_eat(self.mia, self.spot(self.mia), got["key"])["ok"])
        self.assertIn("Thank you, Ben!", self.events("eat")[-1]["word"])

    def test_icing_only_sticks_to_the_cookie(self):
        out = pixel_lane.gingerbread(["0" * 16] * 16)
        rows = out["thing"]["art"]["rows"]
        self.assertEqual(rows[0][0], ".")
        self.assertEqual(sum(c != "." for r in rows for c in r), sum(c != "." for r in pixel_lane.GINGER for c in r))

    def test_it_needs_icing(self):
        self.assertIn("Ice your gingerbread", self.give(self.ben, self.mia, make="gingerbread", icing=["." * 16] * 16)["error"])
        self.assertIn("Ice your gingerbread", pixel_lane.gingerbread(["5" + "." * 15] * 16)["error"])     # all off the cookie
        self.assertEqual(self.give(self.ben, self.mia, make="gingerbread", icing=["x"])["error"], "bad")
        self.assertEqual(self.gifts(self.mia), [])


if __name__ == "__main__":
    unittest.main()
