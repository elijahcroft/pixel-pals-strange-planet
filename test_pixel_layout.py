"""🗺️ The Hang out's layout (Dec 2026): the 🌳 Park is in the middle and everyone starts there, the
⚽ Play field (once the Wedding garden) is its other half, the class games follow the Park wherever
it is, and a place that opens never moves anybody or anything out of the place they were in."""

import unittest
from unittest.mock import patch

import pixel
import server

W = pixel.PLACE_W


class LayoutBase(unittest.TestCase):
    def setUp(self):
        self.saved = server.pixel_room, server.players, server.pixel_class, server.pixel_feed
        server.pixel_room = dict(server.room_empty(), open=True, words=False)
        server.players = {}
        server.pixel_class = {"open": len(pixel.LEVEL_ORDER) - 1}
        server.pixel_feed = []
        self.clock = 1000.
        for p in (patch.object(server.time, "time", side_effect=lambda: self.clock), patch.object(server, "pixel_save_soon"),
                  patch.object(server, "winter", return_value=False)):       # no Snow Village, no Tree Lane
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.restore)

    def restore(self):
        server.pixel_room, server.players, server.pixel_class, server.pixel_feed = self.saved

    def kid(self, name):
        p = {"id": "private-" + name, "name": name}
        server.players[p["id"]] = p
        server.pixel_entry(p)["hang_let_in"] = True
        self.assertTrue(server.room_do(p, {"what": "join"})["ok"])
        return p

    def spot(self, p):
        return server.pixel_room["here"][p["id"]]

    def place_of(self, x):
        return server.hang_places()[int(x // W)]

    def advance(self, seconds=1):
        self.clock += seconds
        for spot in server.pixel_room["here"].values():
            spot["seen"] = self.clock
        server.room_keep_up()


class Order(LayoutBase):
    def test_the_park_is_in_the_middle_with_out_and_about_left_and_making_right(self):
        self.assertEqual(server.hang_places(), ["night", "beach", "funpark", "park", "field", "market", "street", "artpark",
                                                "studio", "photowall", "pizza", "school", "doctor", "court"])
        self.assertNotIn("wedding", server.hang_places())
        self.assertEqual(server.game_left(), 3 * W)

    def test_places_that_open_go_in_at_their_own_spot(self):
        server.hang_meter().update(level=len(pixel.HANG_REWARDS), museum=True)
        server.pixel_room["cave"]["open"] = True
        places = server.hang_places()
        self.assertEqual(places[:places.index("park") + 2], ["night", "cavern", "space", "beach", "petpark", "funpark", "park", "field"])
        self.assertEqual(places[places.index("artpark") + 1], "museum")

    def test_everyone_starts_in_the_park(self):
        kids = [self.kid(name) for name in ("Ana", "Ben", "Cy")]
        for p in kids:
            self.assertEqual(self.place_of(self.spot(p)["x"]), "park")


class NobodyMoves(LayoutBase):
    def test_a_place_opening_on_the_left_keeps_pals_and_drawings_where_they_were(self):
        ana = self.kid("Ana")
        market = server.hang_places().index("market") * W
        server.pixel_class["placed"] = [{"id": 1, "x": market + 70, "y": .5}]
        self.advance()
        x_in_park = self.spot(ana)["x"] % W
        server.pixel_room["cave"]["open"] = True          # 💎 the cave opens next to the Night
        server.hang_meter()["level"] = len(pixel.HANG_REWARDS)        # 🚀 Space and 🐾 Pet Park too
        self.advance()
        self.assertEqual(self.place_of(self.spot(ana)["x"]), "park")
        self.assertEqual(self.spot(ana)["x"] % W, x_in_park)
        row = server.pixel_class["placed"][0]
        self.assertEqual((self.place_of(row["x"]), row["x"] % W), ("market", 70))
        server.pixel_room["cave"]["open"] = False          # and back again when it shuts
        self.advance()
        self.assertEqual(self.place_of(self.spot(ana)["x"]), "park")
        self.assertEqual(self.place_of(row["x"]), "market")

    def test_tree_lane_screens_stay_the_same_screen(self):
        server.pixel_class["places_laid"] = ["park", "lane", "lane", "lane"]
        server.pixel_class["placed"] = [{"id": 1, "x": 2 * W + 5, "y": .5}]       # on the lane's second screen
        with patch.object(server, "hang_places", return_value=["night", "park", "lane", "lane", "lane"]):
            server.hang_world_sync()
        self.assertEqual(server.pixel_class["placed"][0]["x"], 3 * W + 5)


class Christmas(LayoutBase):
    def test_tree_lane_is_right_by_the_park_on_its_left_and_growing_moves_nobody(self):
        with patch.object(server, "winter", return_value=True), patch.object(server, "lane_owners", return_value=[]):
            places = server.hang_places()
            self.assertEqual(places[places.index("park") - 1], "lane")
            self.assertEqual(places[places.index("lane") - 1], "funpark")
            self.assertEqual(places[-2:], ["village", "workshop"])
            ana = self.kid("Ana")
            lane = places.index("lane") * W
            server.pixel_class["placed"] = [{"id": 1, "x": lane + 40, "y": .5}]
            self.advance()
            x_in_park = self.spot(ana)["x"] % W
        many = [({}, {})] * (2 * server.pixel_lane.PER_PLACE)       # 🎄 more trees: the lane grows more screens
        with patch.object(server, "winter", return_value=True), patch.object(server, "lane_owners", return_value=many):
            self.advance()
            places = server.hang_places()
            self.assertGreater(places.count("lane"), 1)
            self.assertEqual(places[places.index("park") - 1], "lane")
            self.assertEqual((self.place_of(self.spot(ana)["x"]), self.spot(ana)["x"] % W), ("park", x_in_park))
            row = server.pixel_class["placed"][0]
            self.assertEqual(row["x"], places.index("lane") * W + 40)        # still on the lane's first screen


class OldSaves(LayoutBase):
    def test_the_wedding_garden_becomes_the_play_field_and_drawings_keep_their_place(self):
        # The old world: park wedding beach night pizza school doctor court market street artpark studio photowall funpark
        saved = {"hang": {"level": 0, "points": 0}, "world_dec10": True}
        server.pixel_class = {"hang": dict(saved["hang"]), "world_dec10": True,
                              "placed": [{"id": 1, "x": W + 50, "y": .5}, {"id": 2, "x": 8 * W + 60, "y": .5}, {"id": 3, "x": 13 * W + 70, "y": .5}]}
        server.players = {"p0": {"id": "p0", "name": "Mia", "pixel": {"found": ["park0", "wedding1"], "chests": {"day": "x", "open": ["wedding", "beach"]}}}}
        server.pixel_field_added(saved)
        where = [(self.place_of(row["x"]), row["x"] % W) for row in server.pixel_class["placed"]]
        self.assertEqual(where, [("field", 50), ("market", 60), ("funpark", 70)])
        entry = server.players["p0"]["pixel"]
        self.assertEqual(entry["found"], ["park0", "field1"])
        self.assertEqual(entry["chests"]["open"], ["field", "beach"])
        self.assertIn("field1", pixel.HANG_FINDS)
        before = [row["x"] for row in server.pixel_class["placed"]]
        server.pixel_field_added({"field_dec11": True})        # only once
        self.assertEqual([row["x"] for row in server.pixel_class["placed"]], before)


class GamesFollowThePark(LayoutBase):
    def start(self, kind):
        ana, ben = self.kid("Ana"), self.kid("Ben")
        self.assertTrue(server.room_do(ana, {"what": "game", "action": "create", "kind": kind})["ok"])
        self.assertTrue(server.room_do(ben, {"what": "game", "action": "join"})["ok"])
        self.advance(server.GAME_JOIN_SECONDS + 1)
        self.assertEqual(server.pixel_room["game"]["phase"], "playing")
        return ana, ben

    def test_a_race_starts_on_the_park_line_and_finishes_on_the_play_field(self):
        ana, ben = self.start("race")
        left = server.game_left()
        for p in (ana, ben):
            self.assertEqual(self.spot(p)["x"], left + server.RACE_START)
        view = server.game_view(self.spot(ana)["seat"])
        self.assertEqual(view["finish"], left + server.RACE_END)
        self.assertEqual(self.place_of(view["finish"]), "field")
        # A click is in the world: it walks the pal along the race, not off to the Night.
        self.assertTrue(server.room_do(ana, {"what": "walk", "x": left + 50, "y": .5})["ok"])
        self.assertEqual(server.pixel_room["game"]["motion"][self.spot(ana)["seat"]]["tx"], 50)
        self.advance(.5)
        self.assertGreater(self.spot(ana)["x"], left + server.RACE_START)
        self.assertEqual(self.place_of(self.spot(ana)["x"]), "park")

    def test_the_ball_and_the_hiding_places_are_in_the_park_and_the_play_field(self):
        ana, _ = self.start("ball")
        view = server.game_view(self.spot(ana)["seat"])
        self.assertEqual(view["ball"]["x"], server.game_left() + server.GAME_WIDTH / 2)
        cover = server.room_view(ana, -1)["cover"]
        self.assertEqual({self.place_of(c["x"]) for c in cover}, {"park", "field"})
        self.assertNotIn("Wedding", " ".join(c["name"] for c in cover))


class TheWeddingHasGone(LayoutBase):
    def test_no_wedding_to_hold_or_to_go_to(self):
        ana = self.kid("Ana")
        self.assertIn("error", server.room_do(ana, {"what": "wedding"}))
        self.assertIn("error", server.room_do(ana, {"what": "go", "name": "wedding"}))
        self.assertTrue(server.room_do(ana, {"what": "go", "name": "field"})["ok"])
        self.assertNotIn("wedding", server.room_view(ana, -1))
        self.assertNotIn("Wedding", pixel.ROOM_WORDS)


if __name__ == "__main__":
    unittest.main()
