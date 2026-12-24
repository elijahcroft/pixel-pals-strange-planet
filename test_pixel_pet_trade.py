"""🐾 Pets you can swap (Dec 14): every pet has a rarity, a 🌈 Mythic can hatch from any egg, kids trade pets
face to face or sell them on their 🛒 stall, a 🔒 locked pet stays put, and the teacher can undo a trade."""
import unittest
from unittest.mock import patch

import pixel
import server
from test_pixel_more_fun import Room


class PetsBase(Room):
    def setUp(self):
        super().setUp()
        roll = patch.object(server.random, "randrange", return_value=1)       # no shiny, no Mythic, unless a test asks
        roll.start()
        self.addCleanup(roll.stop)
        for p in (self.mia, self.ben):
            server.pixel_entry(p)["coins"] = 1000

    def pet(self, p, **data):
        return server.room_do(p, dict(data, what="pet"))

    def trade(self, p, action, **data):
        return server.room_do(p, dict(data, what="trade", action=action))

    def give(self, p, kind, **more):
        entry = server.pixel_entry(p)
        entry["pets"].append(dict({"kind": kind, "name": pixel.PETS[kind]["name"]}, **more))
        return server.pet_id(entry["pets"][-1])

    def kinds(self, p):
        return [pet["kind"] for pet in server.pixel_entry(p)["pets"]]

    def near(self, a, b, gap=40):
        self.spot(b)["x"] = self.spot(a)["x"] + gap


class Rarity(PetsBase):
    def test_every_pet_has_a_rarity_and_the_mythics_have_odds_but_no_egg(self):
        keys = [r[0] for r in pixel.PET_RARITIES]
        for kind, pet in pixel.PETS.items():
            self.assertIn(pet["rarity"], keys, kind)
        self.assertGreaterEqual(len(pixel.MYTHIC), 5)
        odds = {pixel.PETS[k]["odds"] for k in pixel.MYTHIC}
        self.assertGreater(len(odds), 1)          # a mix: some rarer than others
        self.assertTrue(all(pixel.PETS[k]["egg"] is None for k in pixel.MYTHIC))

    def test_the_page_knows_the_mythics_and_draws_each(self):
        import re
        with open("pixel_stage.js", encoding="utf-8") as f:
            stage = f.read()
        listed = re.search(r"MYTHIC_PETS = new Set\(\[(.*?)\]\)", stage).group(1)
        self.assertEqual(set(re.findall(r'"([a-z]+)"', listed)), set(pixel.MYTHIC))

    def test_a_high_roll_hatches_a_mythic_and_the_whole_class_hears(self):
        top = pixel.PETS[pixel.MYTHIC[0]]["odds"] - 1
        with patch.object(server.random, "randrange", return_value=top):
            self.assertEqual(server.pet_hatch(server.pixel_entry(self.mia), "egg"), pixel.MYTHIC[0])
        server.pixel_entry(self.mia)["eggs"] = [{"egg": "egg", "warm": pixel.PET_WARM - 1}]
        with patch.object(server, "pet_hatch", return_value="cosmicwhale"):
            out = self.pet(self.mia, do="warm", egg=0)
        self.assertTrue(out["hatched"]["mythic"])
        self.assertTrue(any("MYTHIC" in line["text"] for line in server.pixel_feed))
        hatched = self.events("hatched")[-1]
        self.assertTrue(hatched["mythic"] and hatched["moment"])

    def test_the_dear_eggs_are_luckier(self):
        odds = pixel.PETS[pixel.MYTHIC[0]]["odds"]
        with patch.object(server.random, "randrange", return_value=odds - 2):
            self.assertNotIn(server.pet_hatch(server.pixel_entry(self.mia), "egg"), pixel.MYTHIC)
            self.assertEqual(server.pet_hatch(server.pixel_entry(self.mia), "golden"), pixel.MYTHIC[0])

    def test_the_pet_book_says_how_many_have_each_kind(self):
        self.give(self.mia, "fox")
        self.give(self.ben, "fox")
        self.give(self.ben, "fox")
        out = self.pet(self.mia, do="list")
        self.assertEqual(out["owners"]["fox"], 2)
        self.assertTrue(all(pet["id"] for pet in out["pets"]))


class Lock(PetsBase):
    def test_a_locked_pet_cant_be_sold_or_traded(self):
        self.give(self.mia, "unicorn")
        self.assertTrue(self.pet(self.mia, do="lock", pet=0)["pets"][0]["locked"])
        self.assertIn("locked", self.pet(self.mia, do="sell", pet=0, price=50)["error"])
        self.near(self.mia, self.ben)
        self.trade(self.mia, "ask", seat=self.spot(self.ben)["seat"])
        self.trade(self.ben, "yes")
        out = self.trade(self.mia, "offer", pets=[server.pixel_entry(self.mia)["pets"][0]["id"]], coins=0)
        self.assertIn("locked", out["error"])
        self.assertNotIn("locked", self.pet(self.mia, do="lock", pet=0)["pets"][0])


class Selling(PetsBase):
    def test_a_pet_on_a_stall_is_bought_and_the_coins_go_to_the_seller(self):
        self.give(self.mia, "dragon")
        self.give(self.mia, "puppy")
        server.pixel_entry(self.mia)["pet_out"] = 1           # the puppy is out, after the dragon in the list
        out = self.pet(self.mia, do="sell", pet=0, price=300)
        self.assertTrue(out["ok"], out)
        stall = next(s for s in server.market_stalls() if s["by"] == "Mia")
        thing = stall["things"][0]
        self.assertEqual((thing["kind"], thing["pet"], thing["rarity"], thing["price"]), ("pet", "dragon", "legendary", 300))
        self.assertIsNone(thing["art"])
        self.assertTrue(server.room_do(self.ben, {"what": "go", "name": pixel.MARKET})["ok"])
        out = server.room_do(self.ben, {"what": "market", "action": "buy", "sale": thing["id"]})
        self.assertTrue(out["ok"], out)
        self.assertEqual(self.kinds(self.ben), ["dragon"])
        self.assertEqual(self.kinds(self.mia), ["puppy"])
        self.assertEqual(server.pixel_entry(self.mia)["pet_out"], 0)        # still the puppy
        self.assertEqual(server.pixel_entry(self.ben)["coins"], 700)
        self.assertEqual(server.pixel_entry(self.mia)["coins"], 1300)
        self.assertNotIn("sale", server.pixel_entry(self.ben)["pets"][0])
        row = server.pixel_class["pet_log"][-1]
        self.assertEqual((row["kind"], row["a_gave"][0]["kind"], row["b_coins"]), ("sale", "dragon", 300))

    def test_a_stall_holds_three_things_pets_too_and_prices_go_higher(self):
        for kind in ("puppy", "kitten", "bunny", "frog"):
            self.give(self.mia, kind)
        self.assertTrue(self.pet(self.mia, do="sell", pet=0, price=pixel.PET_PRICE_MAX)["ok"])
        self.assertEqual(self.pet(self.mia, do="sell", pet=1, price=pixel.PET_PRICE_MAX + 1)["error"], "bad")
        self.pet(self.mia, do="sell", pet=1, price=5)
        self.pet(self.mia, do="sell", pet=2, price=5)
        self.assertIn("3 things", self.pet(self.mia, do="sell", pet=3, price=5)["error"])
        self.assertTrue(self.pet(self.mia, do="unsell", pet=0)["ok"])
        self.assertTrue(self.pet(self.mia, do="sell", pet=3, price=5)["ok"])

    def test_the_market_try_box_doesnt_break_on_a_pet(self):
        self.give(self.mia, "fox")
        self.pet(self.mia, do="sell", pet=0, price=10)
        sale = server.pixel_entry(self.mia)["pets"][0]["sale"]["id"]
        self.assertEqual(server.market_public(server.pixel_entry(self.mia)["pets"][0])["id"], sale)


class Trading(PetsBase):
    def open_trade(self):
        self.near(self.mia, self.ben)
        self.assertTrue(self.trade(self.mia, "ask", seat=self.spot(self.ben)["seat"])["ok"])
        self.assertEqual(server.room_view(self.ben, -1)["trade"]["state"], "ask")
        self.assertTrue(self.trade(self.ben, "yes")["ok"])

    def test_two_friends_swap_pets_and_coins_when_both_press_ready(self):
        fox = self.give(self.mia, "fox")
        owl = self.give(self.ben, "owl")
        self.open_trade()
        self.assertTrue(self.trade(self.mia, "offer", pets=[fox], coins=0)["ok"])
        self.assertTrue(self.trade(self.ben, "offer", pets=[owl], coins=20)["ok"])
        view = server.room_view(self.mia, -1)["trade"]
        self.assertEqual([p["kind"] for p in view["theirs"]["pets"]], ["owl"])
        self.assertEqual(view["theirs"]["coins"], 20)
        self.assertTrue(self.trade(self.mia, "ready")["ok"])
        self.assertTrue(self.trade(self.ben, "offer", pets=[owl], coins=10)["ok"])      # a change...
        self.assertFalse(server.room_view(self.mia, -1)["trade"]["ready"])            # ...takes Mia's ✅ off
        self.trade(self.mia, "ready")
        out = self.trade(self.ben, "ready")
        self.assertTrue(out["ok"], out)
        self.assertEqual((self.kinds(self.mia), self.kinds(self.ben)), (["owl"], ["fox"]))
        self.assertEqual((server.pixel_entry(self.mia)["coins"], server.pixel_entry(self.ben)["coins"]), (1010, 990))
        done = server.room_view(self.mia, -1)["trade"]
        self.assertEqual(done["state"], "done")
        self.assertEqual(done["got"][0]["kind"], "owl")
        self.clock += pixel.TRADE_DONE_SHOW + 1
        self.assertIsNone(server.room_view(self.mia, -1)["trade"])

    def test_you_have_to_be_close_and_can_only_be_in_one_trade(self):
        self.spot(self.ben)["x"] = self.spot(self.mia)["x"] + pixel.TRADE_NEAR + 50
        self.assertIn("Walk up close", self.trade(self.mia, "ask", seat=self.spot(self.ben)["seat"])["error"])
        self.open_trade()
        self.near(self.mia, self.zoe)
        self.assertIn("trading with someone", self.trade(self.zoe, "ask", seat=self.spot(self.mia)["seat"])["error"])

    def test_no_thanks_and_walking_away_stop_it(self):
        self.near(self.mia, self.ben)
        self.trade(self.mia, "ask", seat=self.spot(self.ben)["seat"])
        self.trade(self.ben, "no")
        self.assertIsNone(server.room_view(self.mia, -1)["trade"])
        self.open_trade()
        server.room_do(self.ben, {"what": "go", "name": "beach"})          # still the same loc, so it's fine...
        self.assertIsNotNone(server.trade_of(self.mia["id"]))
        self.clock += server.ROOM_AWAY + 1                               # ...but leaving the Hang out stops it
        server.pixel_room["here"][self.mia["id"]]["seen"] = self.clock
        server.room_keep_up()
        self.assertIsNone(server.trade_of(self.mia["id"]))

    def test_a_trade_needs_a_pet_and_a_pet_in_a_trade_cant_go_on_a_stall(self):
        fox = self.give(self.mia, "fox")
        self.open_trade()
        self.assertIn("pet in the trade", self.trade(self.mia, "ready")["error"])
        self.trade(self.mia, "offer", pets=[fox], coins=0)
        self.assertIn("in a trade", self.pet(self.mia, do="sell", pet=0, price=10)["error"])
        self.assertEqual(self.trade(self.ben, "offer", pets=[], coins=1500)["error"], "You have 1000 coins.")
        self.assertEqual(self.trade(self.ben, "offer", pets=[fox], coins=0)["error"], "bad")        # not Ben's to give

    def test_a_pet_out_goes_home_when_traded_away(self):
        self.give(self.mia, "puppy")
        fox = self.give(self.mia, "fox")
        server.room_do(self.mia, {"what": "pet", "do": "out", "pet": 1})
        self.assertEqual(self.spot(self.mia)["pet"]["kind"], "fox")
        self.open_trade()
        self.trade(self.mia, "offer", pets=[fox], coins=0)
        self.trade(self.mia, "ready")
        self.trade(self.ben, "ready")
        self.assertEqual(server.pixel_entry(self.mia)["pet_out"], -1)
        self.assertIsNone(self.spot(self.mia)["pet"])


class TeacherUndo(Trading):
    def test_the_teacher_sees_trades_and_can_undo_one(self):
        fox = self.give(self.mia, "fox")
        self.open_trade()
        self.trade(self.mia, "offer", pets=[fox], coins=0)
        self.trade(self.ben, "offer", pets=[], coins=50)
        self.trade(self.mia, "ready")
        self.trade(self.ben, "ready")
        log = server.pixel_overview()["pet_log"]
        self.assertEqual((log[0]["a_name"], log[0]["b_name"], log[0]["a_gave"][0]["kind"], log[0]["b_coins"]), ("Mia", "Ben", "fox", 50))
        out = server.pet_undo(log[0]["n"])
        self.assertTrue(out["ok"], out)
        self.assertEqual((self.kinds(self.mia), self.kinds(self.ben)), (["fox"], []))
        self.assertEqual((server.pixel_entry(self.mia)["coins"], server.pixel_entry(self.ben)["coins"]), (1000, 1000))
        self.assertIn("undone", server.pet_undo(log[0]["n"])["error"])

    def test_undo_waits_if_the_pet_moved_on_again(self):
        fox = self.give(self.mia, "fox")
        self.open_trade()
        self.trade(self.mia, "offer", pets=[fox], coins=0)
        self.trade(self.mia, "ready")
        self.trade(self.ben, "ready")
        first = server.pixel_class["pet_log"][-1]["n"]
        server.pixel_entry(self.zoe)["pets"].append(server.pet_take(self.ben, 0))      # Ben passed it on
        self.assertIn("again", server.pet_undo(first)["error"])


if __name__ == "__main__":
    unittest.main()
