"""🎁 Presents from ej: a tree (or a 🕎 menorah) and a present for every student logged on, a random pet and a
room, opened one by one on the class board (server.py ej_gifts_*)."""
import unittest
from unittest.mock import patch

import pixel
import pixel_lane
import server
from test_pixel_lane import Lane


class EjGifts(Lane):
    def setUp(self):
        super().setUp()
        online = patch.object(server, "pixel_online", {})
        online.start()
        self.addCleanup(online.stop)
        self.saved_show = dict(server.pixel_ej_gifts)
        self.addCleanup(lambda: server.pixel_ej_gifts.update(self.saved_show))
        server.pixel_class["days"] = {}          # nobody has played on a class day yet: only who's on now counts
        for p in (self.mia, self.ben):
            self.on(p)

    def on(self, p):
        server.pixel_online_touch(p, "hang", now=self.clock)

    def teach(self, action, **more):
        return server.pixel_teacher(dict(more, action=action))

    def give(self, p, owner, **what):
        return self.lane(p, "give", tree=self.tree_of(owner)["id"], **what)

    def ej_gifts(self, p):
        return [g for g in (server.pixel_entry(p).get("lane_tree") or {}).get("gifts", []) if "ej" in g]

    def test_everyone_logged_on_gets_a_tree_and_one_present(self):
        out = self.teach("ej_gifts_give")
        self.assertEqual(out["given"], 2, out)
        for p in (self.mia, self.ben):
            self.assertEqual(server.pixel_entry(p)["lane_tree"]["kind"], "tree")
            gift, = self.ej_gifts(p)
            self.assertEqual((gift["from"], gift["wrap"], gift["board"]), ("your teacher", "ej", True))
            self.assertIn(pixel.PETS[gift["ej"]["pet"]]["rarity"], ("rare", "epic", "legendary", "mythic"))
        self.assertNotIn("lane_tree", server.pixel_entry(self.zoe))       # 🙅 not on, and hasn't played lately
        self.assertEqual(self.teach("ej_gifts_give")["given"], 0)          # once a year each
        self.on(self.zoe)
        self.assertEqual(self.teach("ej_gifts_give")["given"], 1)          # someone who came later gets theirs

    def test_only_kids_on_now_are_listed_and_get_one(self):
        server.pixel_class["days"] = {"2026-12-15": {"players": [self.zoe["id"]], "kids": {}}}      # played last week, away today
        self.assertEqual(sorted(k["name"] for k in self.teach("ej_gifts")["kids"]), ["Ben", "Mia"])     # only who's on
        self.assertEqual(self.teach("ej_gifts_give")["given"], 2)            # but only the kids on now get a tree + present
        self.assertNotIn("lane_tree", server.pixel_entry(self.zoe))
        self.on(self.zoe)                                                    # Zoe comes in: Give again
        self.assertEqual(self.teach("ej_gifts_give")["given"], 1)
        self.assertEqual(len(self.ej_gifts(self.zoe)), 1)
        self.assertEqual(server.pixel_entry(self.zoe)["lane_tree"]["kind"], "tree")
        old = {"id": "private-Old", "name": "Old"}          # an account nobody has used lately: left out
        server.players[old["id"]] = old
        server.pixel_entry(old)
        self.assertNotIn("Old", [k["name"] for k in self.teach("ej_gifts")["kids"]])
        self.assertNotIn("lane_tree", server.pixel_entry(old))

    def test_only_the_kids_on_now_get_opened_the_rest_wait(self):
        self.on(self.zoe)
        self.teach("ej_gifts_give")
        server.pixel_online.pop(self.zoe["id"])                              # Zoe went home
        out = self.teach("ej_gifts")
        self.assertEqual((out["waiting"], out["waiting_on"]), (3, 2))
        out = self.teach("ej_gifts_open")
        self.assertEqual(out["opened"], 2, out)
        self.assertEqual(sorted(k["name"] for k in server.pixel_ej_gifts["show"]["kids"]), ["Ben", "Mia"])
        self.assertEqual(len(self.ej_gifts(self.zoe)), 1)                    # still under Zoe's tree
        self.assertEqual((out["waiting"], out["waiting_on"]), (1, 0))
        self.assertIn("Nobody who's on", self.teach("ej_gifts_open")["error"])
        self.on(self.zoe)                                                    # Zoe comes in: now hers opens
        self.assertEqual(self.teach("ej_gifts_open")["opened"], 1)
        self.assertEqual([k["name"] for k in server.pixel_ej_gifts["show"]["kids"]], ["Zoe"])

    def test_the_board_shows_only_the_trees_of_kids_on_now(self):
        server.lane_plant(self.zoe)                                          # Zoe planted one last week, away today
        self.teach("ej_gifts_give")
        trees = {q["name"]: t["id"] for q, t in server.lane_owners()}
        board = server.pixel_class_board(0, set())
        self.assertEqual(sorted(board["lane_on"]), sorted([trees["Mia"], trees["Ben"]]))
        self.on(self.zoe)
        self.assertIn(trees["Zoe"], server.pixel_class_board(0, set())["lane_on"])

    def test_the_admin_account_is_left_out(self):
        server.pixel_entry(self.ben)["admin"] = True
        self.assertEqual(self.teach("ej_gifts_give")["given"], 1)
        self.assertEqual([k["name"] for k in self.teach("ej_gifts")["kids"]], ["Mia"])

    def test_a_menorah_with_hanukkah_paper(self):
        out = self.teach("ej_gift_kind", id=self.mia["id"], kind="menorah")
        self.assertEqual({k["name"]: k["kind"] for k in out["kids"]}, {"Mia": "menorah", "Ben": "tree"})
        self.teach("ej_gifts_give")
        self.assertEqual(server.pixel_entry(self.mia)["lane_tree"]["kind"], "menorah")
        self.assertEqual(self.ej_gifts(self.mia)[0]["wrap"], "hanukkah")
        self.teach("ej_gift_kind", id=self.mia["id"], kind="tree")         # switched back: the paper follows
        self.assertEqual(self.ej_gifts(self.mia)[0]["wrap"], "ej")
        self.assertEqual(self.teach("ej_gift_kind", id=self.mia["id"], kind="palm")["error"], "bad")

    def test_a_tree_they_have_already_is_kept(self):
        self.plant(self.mia)
        tree = server.pixel_entry(self.mia)["lane_tree"]
        self.teach("ej_gifts_give")
        self.assertIs(server.pixel_entry(self.mia)["lane_tree"], tree)
        self.assertEqual(len(self.ej_gifts(self.mia)), 1)

    def test_kids_cannot_open_it_it_opens_on_the_board(self):
        self.teach("ej_gifts_give")
        self.go_lane(self.mia)
        gift = self.ej_gifts(self.mia)[0]
        self.assertIn("big screen", self.lane(self.mia, "open", gift=gift["id"])["error"])
        self.teach("lane_day", on=True)
        self.assertIn("big screen", self.lane(self.mia, "open", gift=gift["id"])["error"])
        self.assertTrue(self.lane(self.mia, "view")["lane"]["mine"]["gifts"][0]["board"])
        self.assertIn("wiggling", self.lane(self.mia, "shake", gift=gift["id"])["hint"])

    def test_opening_on_the_board_gives_the_pet_and_the_room(self):
        self.teach("ej_gift_kind", id=self.ben["id"], kind="menorah")
        self.teach("ej_gifts_give")
        inside = self.ej_gifts(self.mia)[0]["ej"]
        pets = len(server.pixel_entry(self.mia)["pets"])
        out = self.teach("ej_gifts_open")
        self.assertEqual(out["opened"], 2, out)
        self.assertEqual(out["waiting"], 0)
        entry = server.pixel_entry(self.mia)
        self.assertEqual(len(entry["pets"]), pets + 1)
        self.assertEqual(entry["pets"][-1]["kind"], inside["pet"])
        self.assertTrue(entry["pets"][-1]["id"])
        self.assertIn(inside["room"], entry["stuff"])
        self.assertIn(inside["room"], [r["key"] for r in server.home_of(entry)["rooms"]])
        self.assertEqual(self.ej_gifts(self.mia), [])
        self.assertEqual(self.events("ej_gifts")[-1]["count"], 2)
        show = server.pixel_ej_gifts["show"]
        self.assertEqual([k["name"] for k in show["kids"]], ["Ben", "Mia"])      # in planting order: they're planted by name
        ben, mia = show["kids"]
        self.assertEqual((mia["pet"], mia["room"], mia["menorah"], ben["menorah"]), (inside["pet"], inside["room"], False, True))
        self.assertNotIn("id", mia)          # a player id works as a login: never on the board
        self.assertEqual(self.teach("ej_gifts_open")["error"][:12], "There are no")
        again = self.teach("ej_gifts_again")
        self.assertTrue(again["ok"])
        self.assertGreater(server.pixel_ej_gifts["show"]["gifts_id"], show["gifts_id"])
        self.assertEqual(self.teach("ej_gifts")["kids"][0]["state"], "opened")

    def test_the_board_hears_of_it_by_polling(self):
        self.assertEqual(server.pixel_ej_gifts["show"], self.saved_show["show"])
        self.teach("ej_gifts_give")
        self.teach("ej_gifts_open")
        n = server.pixel_ej_gifts["n"]
        self.assertEqual(server.pixel_ej_gifts["show"]["gifts_id"], n)
        self.assertEqual(server.pixel_ej_gifts["show"]["from"], "your teacher")

    def test_a_full_house_or_every_pet_slot_gives_coins_instead(self):
        self.teach("ej_gifts_give")
        entry = server.pixel_entry(self.mia)
        entry["pets"] = [{"kind": "puppy", "name": "Puppy"} for _ in range(pixel.PET_MAX)]
        with patch.object(server, "ej_gift_room", return_value=None):
            coins = entry["coins"]
            self.teach("ej_gifts_open")
        kid = next(k for k in server.pixel_ej_gifts["show"]["kids"] if k["name"] == "Mia")
        self.assertEqual((kid.get("pet"), kid["pet_coins"], kid.get("room"), kid["coins"]),
                         (None, server.EJ_GIFT_PET_COINS, None, server.EJ_GIFT_ROOM_COINS))
        self.assertEqual(entry["coins"], coins + server.EJ_GIFT_PET_COINS + server.EJ_GIFT_ROOM_COINS)
        self.assertEqual(len(entry["pets"]), pixel.PET_MAX)

    def test_a_room_they_own_already_is_picked_again(self):
        self.teach("ej_gifts_give")
        gift = self.ej_gifts(self.mia)[0]
        entry = server.pixel_entry(self.mia)
        entry["stuff"].append(gift["ej"]["room"])           # they bought it themselves in the meantime
        self.teach("ej_gifts_open")
        kid = next(k for k in server.pixel_ej_gifts["show"]["kids"] if k["name"] == "Mia")
        self.assertNotEqual(kid["room"], gift["ej"]["room"])
        self.assertEqual(entry["stuff"].count(gift["ej"]["room"]), 1)

    def test_the_rooms_and_pets_it_picks(self):
        entry = server.pixel_entry(self.mia)
        for _ in range(40):
            room = server.ej_gift_room(entry)
            self.assertFalse(pixel.HOME_ROOMS[room].get("deep") or pixel.HOME_ROOMS[room].get("legend"))
            self.assertGreaterEqual(pixel.HOME_ROOMS[room]["price"], 100)
            pet = server.ej_gift_pet(entry)["pet"]
            self.assertNotEqual(pixel.PETS[pet]["egg"], "frost")         # ❄️ those stay the Snow Day gift
            self.assertIn(pixel.PETS[pet]["rarity"], ("rare", "epic", "legendary", "mythic"))

    def test_the_teacher_list_says_what_is_inside_and_taking_it_away_lets_it_be_given_again(self):
        self.teach("ej_gifts_give")
        tree = next(t for t in self.teach("lane_list")["lane"]["trees"] if t["name"] == "Mia")
        self.assertIn("(opens on the board)", tree["gifts"][0]["what"])
        self.teach("lane_del", tree=tree["id"], gift=tree["gifts"][0]["id"])
        self.assertEqual(self.ej_gifts(self.mia), [])
        self.assertEqual(self.teach("ej_gifts_give")["given"], 1)

    def test_after_winter_it_is_delivered(self):
        self.teach("ej_gifts_give")
        inside = self.ej_gifts(self.mia)[0]["ej"]
        self.winter = False
        server.lane_deliver(self.mia)
        self.assertEqual(server.pixel_entry(self.mia)["pets"][-1]["kind"], inside["pet"])

    def test_super_rare_pets_always_legendary_or_mythic(self):
        entry = server.pixel_entry(self.mia)
        for _ in range(60):
            self.assertIn(pixel.PETS[server.ej_gift_pet(entry)["pet"]]["rarity"], ("legendary", "mythic"))
        with patch.object(server.random, "randrange", return_value=0):        # every roll lucky
            inside = server.ej_gift_pet(entry)
        self.assertEqual(pixel.PETS[inside["pet"]]["rarity"], "mythic")
        self.assertEqual((inside["shiny"], inside["neon"], inside["size"]), (True, True, "titanic"))

    def test_the_lucky_extras_go_on_the_pet(self):
        self.teach("ej_gifts_give")
        self.ej_gifts(self.mia)[0]["ej"].update(pet="moonwolf", shiny=True, neon=True, size="huge")
        self.teach("ej_gifts_open")
        pet = server.pixel_entry(self.mia)["pets"][-1]
        self.assertEqual((pet["kind"], pet.get("shiny"), pet.get("glow"), pet.get("size")), ("moonwolf", True, 1, "huge"))
        kid = next(k for k in server.pixel_ej_gifts["show"]["kids"] if k["name"] == "Mia")
        self.assertEqual((kid["rarity"], kid["neon"], kid["size"]), ("mythic", True, "huge"))

    def test_a_rare_ride(self):
        self.teach("ej_gifts_give")
        ride = self.ej_gifts(self.mia)[0]["ej"]["ride"]
        self.assertIn(ride, server.EJ_GIFT_RIDES + server.EJ_GIFT_RIDES_LEGEND)
        self.assertEqual(pixel.GIFTS[ride]["slot"], "ride")
        self.teach("ej_gifts_open")
        self.assertIn(ride, server.pixel_owned(server.pixel_entry(self.mia)))
        kid = next(k for k in server.pixel_ej_gifts["show"]["kids"] if k["name"] == "Mia")
        self.assertEqual((kid["ride"], kid["ride_legend"]), (ride, bool(pixel.GIFTS[ride].get("legend"))))
        got = self.lane(self.mia, "ej_got")
        self.assertIn(ride, got["owned"])
        self.assertTrue(got["pets"])

    def test_no_sleighs_and_never_one_they_have(self):
        entry = server.pixel_entry(self.mia)
        entry["gifts"] += ["sharkride", "ufo", "unicornride", "trexride"]
        for _ in range(30):
            ride = server.ej_gift_ride(entry)
            self.assertIn(ride, ("dragonride",) + server.EJ_GIFT_RIDES_LEGEND)
            self.assertFalse(pixel.GIFTS[ride].get("xmas"))
        entry["gifts"] += ["dragonride"] + list(server.EJ_GIFT_RIDES_LEGEND)
        self.assertIsNone(server.ej_gift_ride(entry))

    def test_a_ride_they_got_meanwhile_is_picked_again_or_coins(self):
        self.teach("ej_gifts_give")
        entry = server.pixel_entry(self.mia)
        entry["gifts"] += list(server.EJ_GIFT_RIDES) + list(server.EJ_GIFT_RIDES_LEGEND)      # every one, meanwhile
        coins = entry["coins"]
        with patch.object(server, "ej_gift_room", return_value=None):
            self.teach("ej_gifts_open")
        kid = next(k for k in server.pixel_ej_gifts["show"]["kids"] if k["name"] == "Mia")
        self.assertEqual((kid.get("ride"), kid["ride_coins"]), (None, server.EJ_GIFT_RIDE_COINS))
        self.assertEqual(entry["coins"], coins + server.EJ_GIFT_RIDE_COINS + server.EJ_GIFT_ROOM_COINS)

    def test_giving_again_gives_a_fun_bundle_to_kids_who_opened_theirs(self):
        self.teach("ej_gifts_give")
        self.assertEqual(self.teach("ej_gifts_give")["given"], 0)          # still waiting: not two at once
        self.teach("ej_gifts_open")
        out = self.teach("ej_gifts_give")
        self.assertEqual(out["given"], 2, out)
        inside = self.ej_gifts(self.mia)[0]["ej"]
        self.assertEqual([t["what"] for t in inside["fun"]], ["back", "wear", "egg", "home"])
        self.assertIn("🎉", next(t for t in self.teach("lane_list")["lane"]["trees"] if t["name"] == "Mia")["gifts"][0]["what"])
        entry = server.pixel_entry(self.mia)
        eggs = len(entry["eggs"])
        self.teach("ej_gifts_open")
        kid = next(k for k in server.pixel_ej_gifts["show"]["kids"] if k["name"] == "Mia")
        got = {t["what"]: t for t in kid["fun"]}
        self.assertIn(got["back"]["key"], server.pixel_owned(entry))
        self.assertIn(got["wear"]["key"], server.pixel_owned(entry))
        self.assertTrue(server.pixel_has(entry, got["home"]["key"]))
        self.assertEqual(len(entry["eggs"]), eggs + 1)
        self.assertIn(entry["eggs"][-1]["egg"], ("golden", "legend"))
        self.assertEqual(self.teach("ej_gifts_give")["given"], 2)          # and again, as often as ej likes

    def test_fun_bundles_never_repeat_and_have_no_christmas_things(self):
        entry = server.pixel_entry(self.mia)
        for _ in range(60):
            for t in server.ej_fun_bundle(entry):
                if t["key"] and t["what"] != "egg":
                    self.assertFalse(server.ej_fun_item(t["key"]).get("xmas"), t)
        entry["gifts"] += list(server.EJ_FUN_BACKS + server.EJ_FUN_BACKS_LEGEND + server.EJ_FUN_WEARS + server.EJ_FUN_WEARS_LEGEND)
        entry["stuff"] += list(server.EJ_FUN_HOME + server.EJ_FUN_HOME_LEGEND)
        bundle = server.ej_fun_bundle(entry)                                # every one had: coins instead
        self.assertEqual([t["key"] for t in bundle if t["what"] != "egg"], [None, None, None])
        out = server.ej_fun_unwrap(self.mia, bundle)
        self.assertEqual([t.get("coins") for t in out["fun"] if t["what"] != "egg"], [server.EJ_FUN_COINS] * 3)

    def test_presents_kids_open_themselves_go_on_the_board(self):
        server.pixel_opens.update(n=0, list=[])
        self.plant(self.mia, self.ben)
        self.give(self.ben, self.mia, item=self.make(self.ben)["item"]["key"])
        gift = self.tree_of(self.mia)["gifts"][0]
        self.assertTrue(self.lane(self.mia, "open", gift=gift["id"]).get("ok"))
        o, = server.pixel_opens["list"]
        self.assertEqual((o["name"], o["from"], o["thing"]["kind"], o["menorah"]), ("Mia", "Ben", "made", False))
        self.assertTrue(o["thing"]["art"])
        self.assertNotIn("id", o)

    def test_kids_can_give_more_than_five_a_day(self):
        self.assertGreater(pixel_lane.GIVE_DAY, 5)

    def test_only_in_winter(self):
        self.winter = False
        self.assertIn("winter", self.teach("ej_gifts_give")["error"])


if __name__ == "__main__":
    unittest.main()
