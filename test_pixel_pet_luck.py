"""🐾 Pets kids chase (Dec 17): 🍀 luck meters that make the next egg shiny or Mythic for sure, 💡 Neon and
🌟 Mega Neon pets melted from three of a kind, 📖 coins for a full Pet book page, and Legendary hatches
reaching the whole class."""
from unittest.mock import patch

import pixel
import server
from test_pixel_pet_trade import PetsBase, Trading


class Luck(PetsBase):
    def hatch(self, p, egg="egg"):
        server.pixel_entry(p)["eggs"] = [{"egg": egg, "warm": pixel.PET_WARM - 1}]
        return self.pet(p, do="warm", egg=0)["hatched"]

    def test_every_plain_hatch_fills_both_meters(self):
        self.hatch(self.mia)
        self.hatch(self.mia)
        self.assertEqual(server.pixel_entry(self.mia)["pet_luck"], {"shiny": 2, "mythic": 2})
        self.assertEqual(self.pet(self.mia, do="list")["luck"], {"shiny": 2, "mythic": 2})

    def test_a_full_shiny_meter_makes_the_next_egg_shiny_and_starts_again(self):
        server.pixel_entry(self.mia)["pet_luck"]["shiny"] = pixel.SHINY_LUCK - 1
        got = self.hatch(self.mia)
        self.assertTrue(got["shiny"])
        self.assertEqual(server.pixel_entry(self.mia)["pet_luck"]["shiny"], 0)
        self.assertIn("shiny", server.pixel_entry(self.mia)["badges"])

    def test_a_full_mythic_meter_makes_the_next_egg_a_mythic_you_dont_have(self):
        entry = server.pixel_entry(self.mia)
        for kind in pixel.MYTHIC[:-1]:
            self.give(self.mia, kind)
        entry["pet_luck"]["mythic"] = pixel.MYTHIC_LUCK - 1
        got = self.hatch(self.mia)
        self.assertEqual(got["kind"], pixel.MYTHIC[-1])
        self.assertTrue(got["mythic"])
        self.assertEqual(entry["pet_luck"]["mythic"], 0)
        self.assertIn("mythic", entry["badges"])

    def test_a_mission_won_fills_both_meters_once_but_never_past_full(self):
        entry = server.pixel_entry(self.mia)
        key = next(k for k in pixel.LEVEL_ORDER if not (entry["solved"].get(k) or [False])[0])
        lv = pixel.LEVEL_BY_KEY[key]
        out = server.pixel_record(self.mia, key, lv["reference"], pixel.run_level(lv, lv["reference"], pixel.PIP))
        self.assertEqual(entry["pet_luck"], {"shiny": 1, "mythic": 1})
        self.assertEqual(out["pet_luck"]["shiny_max"], pixel.SHINY_LUCK)
        server.pixel_record(self.mia, key, lv["reference"], pixel.run_level(lv, lv["reference"], pixel.PIP))
        self.assertEqual(entry["pet_luck"], {"shiny": 1, "mythic": 1})         # a second win of the same mission adds none
        entry["pet_luck"]["shiny"] = pixel.SHINY_LUCK - 1
        server.pet_luck_up(entry, 5)
        self.assertEqual(entry["pet_luck"]["shiny"], pixel.SHINY_LUCK - 1)

    def test_the_meters_still_take_a_while(self):
        self.assertGreaterEqual(pixel.SHINY_LUCK, pixel.SHINY_ODDS)       # luck is a safety net, not a shortcut
        self.assertGreaterEqual(pixel.MYTHIC_LUCK, 50)

    def test_a_legendary_hatch_reaches_the_class_screen(self):
        with patch.object(server, "pet_hatch", return_value="dragon"):
            got = self.hatch(self.mia, "golden")
        self.assertEqual(got["rarity"], "legendary")
        hatched = self.events("hatched")[-1]
        self.assertEqual(hatched["rarity"], "legendary")
        self.assertTrue(hatched["moment"])
        self.assertTrue(any("LEGENDARY" in line["text"] for line in server.pixel_feed))

    def test_a_common_hatch_is_no_class_moment(self):
        got = self.hatch(self.mia)
        self.assertEqual(got["egg"], "egg")
        self.assertNotIn("moment", self.events("hatched")[-1])


class BookPages(PetsBase):
    def test_finding_every_pet_in_an_egg_pays_once(self):
        pool = [k for k, pet in pixel.PETS.items() if pet["egg"] == "egg"]
        for kind in pool[:-1]:
            self.give(self.mia, kind)
        entry = server.pixel_entry(self.mia)
        coins = entry["coins"]
        entry["eggs"] = [{"egg": "egg", "warm": pixel.PET_WARM - 1}]
        got = self.pet(self.mia, do="warm", egg=0)["hatched"]
        self.assertEqual(got["kind"], pool[-1])            # the egg gives the one missing
        self.assertEqual(got["pages"], [{"egg": "egg", "name": pixel.EGGS["egg"]["name"], "coins": pixel.BOOK_PRIZE["egg"]}])
        self.assertEqual(entry["coins"], coins + pixel.BOOK_PRIZE["egg"])
        entry["eggs"] = [{"egg": "egg", "warm": pixel.PET_WARM - 1}]
        self.assertEqual(self.pet(self.mia, do="warm", egg=0)["hatched"]["pages"], [])
        self.assertEqual(entry["pet_pages"], ["egg"])

    def test_every_egg_has_a_page_prize(self):
        self.assertEqual(set(pixel.BOOK_PRIZE), set(pixel.EGGS))


class BookByTrade(Trading):
    def test_a_trade_can_fill_a_page(self):
        pool = [k for k, pet in pixel.PETS.items() if pet["egg"] == "legend"]
        for kind in pool[:-1]:
            self.give(self.mia, kind)
        fox = self.give(self.mia, "fox")
        last = self.give(self.ben, pool[-1])
        self.open_trade()
        self.trade(self.mia, "offer", pets=[fox], coins=0)
        self.trade(self.ben, "offer", pets=[last], coins=0)
        self.trade(self.mia, "ready")
        self.assertTrue(self.trade(self.ben, "ready")["ok"])
        self.assertEqual(server.pixel_entry(self.mia)["pet_pages"], ["legend"])
        self.assertEqual(server.pixel_entry(self.mia)["coins"], 1000 + pixel.BOOK_PRIZE["legend"])


class Neon(PetsBase):
    def test_three_of_a_kind_melt_into_one_neon_that_keeps_the_best(self):
        keep = self.give(self.mia, "puppy", love=4, name="Biscuit")
        self.give(self.mia, "puppy", love=20, grown=3)
        self.give(self.mia, "puppy", shiny=True)
        self.give(self.mia, "kitten")
        entry = server.pixel_entry(self.mia)
        entry["pet_out"] = 3
        out = self.pet(self.mia, do="neon", pet=0)
        self.assertTrue(out["ok"], out)
        self.assertEqual(self.kinds(self.mia), ["puppy", "kitten"])
        pet = entry["pets"][0]
        self.assertEqual((pet["id"], pet["name"], pet["glow"], pet["love"], pet["grown"], pet["shiny"]), (keep, "Biscuit", 1, 20, 3, True))
        self.assertEqual(entry["pet_out"], 1)          # the kitten is still the one out
        self.assertEqual(out["neon"]["glow"], 1)
        self.assertIn("neon", entry["badges"])
        self.assertEqual(server.pet_public(pet)["glow"], 1)
        self.assertTrue(any("NEON" in line["text"] for line in server.pixel_feed))

    def test_locked_and_stall_pets_dont_melt(self):
        self.give(self.mia, "puppy")
        self.give(self.mia, "puppy", locked=True)
        self.give(self.mia, "puppy")
        out = self.pet(self.mia, do="neon", pet=0)
        self.assertIn("You have 2", out["error"])
        self.assertEqual(len(self.kinds(self.mia)), 3)
        self.give(self.mia, "puppy")
        self.assertTrue(self.pet(self.mia, do="neon", pet=1)["ok"])         # the locked one can be the one that stays
        entry = server.pixel_entry(self.mia)
        self.assertEqual([(p["kind"], p.get("glow", 0), bool(p.get("locked"))) for p in entry["pets"]], [("puppy", 1, True), ("puppy", 0, False)])

    def test_three_neons_make_a_mega_neon_and_thats_the_top(self):
        for _ in range(3):
            self.give(self.mia, "fox", glow=1)
        self.give(self.mia, "fox")
        self.assertTrue(self.pet(self.mia, do="neon", pet=0)["ok"])
        entry = server.pixel_entry(self.mia)
        self.assertEqual(sorted(p.get("glow", 0) for p in entry["pets"]), [0, 2])
        self.assertIn("meganeon", entry["badges"])
        top = next(i for i, p in enumerate(entry["pets"]) if p.get("glow") == 2)
        self.assertIn("Mega Neon already", self.pet(self.mia, do="neon", pet=top)["error"])

    def test_the_class_screen_sees_a_neon(self):
        for _ in range(3):
            self.give(self.mia, "owl")
        self.pet(self.mia, do="neon", pet=0)
        event = self.events("petneon")[-1]
        self.assertEqual((event["glow"], event["word"]), (1, "Neon"))
        self.assertTrue(server.room_moment(event))


class Sizes(PetsBase):
    def hatch(self, p):
        server.pixel_entry(p)["eggs"] = [{"egg": "egg", "warm": pixel.PET_WARM - 1}]
        return self.pet(p, do="warm", egg=0)["hatched"]

    def test_most_pets_are_the_normal_size(self):
        got = self.hatch(self.mia)
        self.assertIsNone(got["size"])
        self.assertNotIn("size", server.pixel_entry(self.mia)["pets"][-1])

    def test_a_titanic_pet_is_news_for_the_class_and_drawn_big(self):
        with patch.object(server, "pet_size_roll", return_value="titanic"):
            got = self.hatch(self.mia)
        entry = server.pixel_entry(self.mia)
        self.assertEqual((got["size"], entry["pets"][-1]["size"]), ("titanic", "titanic"))
        self.assertEqual(server.pet_public(entry["pets"][-1])["size"], "titanic")
        self.assertTrue(self.events("hatched")[-1]["moment"])
        self.assertTrue(any("TITANIC" in line["text"] for line in server.pixel_feed))

    def test_the_roll_goes_rarest_first(self):
        with patch.object(server.random, "randrange", return_value=0):
            self.assertEqual(server.pet_size_roll(), "titanic")
        self.assertEqual([k for k, *_ in pixel.PET_SIZES], ["titanic", "huge", "tiny"])

    def test_the_page_knows_every_size(self):
        import re
        with open("pixel_stage.js", encoding="utf-8") as f:
            listed = re.search(r"const PET_SIZE = \{(.*?)\}", f.read()).group(1)
        self.assertEqual({k: float(v) for k, v in re.findall(r"(\w+): ([\d.]+)", listed)}, {k: float(z) for k, _, z, _ in pixel.PET_SIZES})


class FirstFind(PetsBase):
    def hatch(self, p, kind):
        server.pixel_entry(p)["eggs"] = [{"egg": "egg", "warm": pixel.PET_WARM - 1}]
        with patch.object(server, "pet_hatch", return_value=kind):
            return self.pet(p, do="warm", egg=0)["hatched"]

    def test_the_first_in_the_class_gets_the_ribbon_and_the_next_doesnt(self):
        self.assertTrue(self.hatch(self.mia, "frog")["first"])
        self.assertTrue(server.pixel_entry(self.mia)["pets"][-1]["first"])
        self.assertEqual(self.events("petfirst")[-1]["pet"], "frog")
        self.assertTrue(any("FIRST" in line["text"] for line in server.pixel_feed))
        self.assertFalse(self.hatch(self.ben, "frog")["first"])
        self.assertNotIn("first", server.pixel_entry(self.ben)["pets"][-1])
        self.assertFalse(self.hatch(self.mia, "frog")["first"])

    def test_kinds_someone_already_had_give_no_ribbon(self):
        self.give(self.ben, "turtle")
        self.assertFalse(self.hatch(self.mia, "turtle")["first"])
        self.assertIsNone(server.pixel_class["first_finds"]["turtle"])
        self.assertTrue(self.hatch(self.mia, "chick")["first"])

    def test_the_ribbon_goes_with_the_pet_and_survives_a_neon_melt(self):
        self.hatch(self.mia, "kitten")
        self.give(self.mia, "kitten")
        self.give(self.mia, "kitten")
        entry = server.pixel_entry(self.mia)
        keep = next(i for i, p in enumerate(entry["pets"]) if p["kind"] == "kitten" and not p.get("first"))
        self.assertTrue(self.pet(self.mia, do="neon", pet=keep)["ok"])
        kitten = next(p for p in entry["pets"] if p["kind"] == "kitten")
        self.assertTrue(kitten["first"] and kitten["glow"] == 1)
        self.assertTrue(server.pet_public(kitten)["first"])
        self.assertTrue(server.trade_pet_row(kitten)["first"])


class PetHall(PetsBase):
    def test_the_hall_shows_each_students_most_special_pet_best_first(self):
        self.give(self.mia, "puppy")
        self.give(self.mia, "dragon", shiny=True)
        self.give(self.ben, "panda", glow=2)
        hall = server.class_pets_view()["hall"]
        self.assertEqual([(h["kind"], h["owner"]) for h in hall], [("dragon", server.hang_name(self.mia)), ("panda", server.hang_name(self.ben))])
        self.assertTrue(hall[0]["shiny"])
        self.assertEqual(hall[1]["glow"], 2)

    def test_plain_pets_stay_out_of_the_hall(self):
        self.give(self.mia, "puppy")
        self.give(self.ben, "fox")
        self.assertEqual(server.class_pets_view()["hall"], [])

    def test_the_scores_put_the_rarest_on_top(self):
        self.assertGreater(server.pet_score({"kind": "cosmicwhale"}), server.pet_score({"kind": "dragon", "shiny": True}))
        self.assertGreater(server.pet_score({"kind": "puppy", "glow": 2, "shiny": True}), server.pet_score({"kind": "puppy", "glow": 1}))


class HolidayEgg(PetsBase):
    def test_the_holiday_egg_has_three_new_pets_each_drawn(self):
        import re
        pool = [k for k, p in pixel.PETS.items() if p["egg"] == "holiday"]
        self.assertEqual(sorted(pool), ["elfkitty", "gingerpup", "presentmimic"])
        self.assertEqual(pixel.EGGS["holiday"]["season"], "winter")
        with open("pixel_stage.js", encoding="utf-8") as f:
            stage = f.read()
        for kind in pool:
            self.assertRegex(stage, '"%s":\\{"rows"' % kind)

    def test_it_can_be_bought_in_winter_and_hatches_its_own_pets(self):
        with patch.object(server, "winter", return_value=True):
            self.assertTrue(self.pet(self.mia, do="buy", egg="holiday")["ok"])
        entry = server.pixel_entry(self.mia)
        entry["eggs"] = [{"egg": "holiday", "warm": pixel.PET_WARM - 1}]
        got = self.pet(self.mia, do="warm", egg=0)["hatched"]
        self.assertEqual(pixel.PETS[got["kind"]]["egg"], "holiday")
        with patch.object(server, "winter", return_value=False):
            self.assertIn("Snow Village", self.pet(self.mia, do="buy", egg="holiday")["error"])
