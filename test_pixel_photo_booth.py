"""📸 A class photo the kids take themselves.

Anyone outside presses 📸 Class photo. Friends tap Get in the photo, everyone in it goes
to the 📸 Photo studio and lines up, everyone picks a pose, and when the countdown ends there's a flash: the projector
and everyone in it get the picture. The teacher's 📸 Class photo does the same,
with everyone outside already in it.
"""
import base64
import os
import tempfile
import unittest
from unittest.mock import patch

import pixel
import server
from test_pixel_photos import PhotoBase


class KidsPhoto(PhotoBase):
    def setUp(self):
        super().setUp()
        self.ana, self.ben, self.cy = self.kid("Ana"), self.kid("Ben"), self.kid("Cy")

    def spot(self, p):
        return server.pixel_room["here"][p["id"]]

    def test_anyone_outside_can_start_one_and_it_is_in_the_photo_studio(self):
        self.assertTrue(self.do(self.ana, "go", name="beach")["ok"])
        out = self.do(self.ana, "photo", do="start")
        self.assertTrue(out["ok"], out)
        middle = server.hang_places().index(pixel.STUDIO) * pixel.PLACE_W + pixel.PLACE_W // 2
        self.assertEqual((self.spot(self.ana)["x"], self.spot(self.ana)["y"]), (middle, .5))
        ready = self.photos()[-1]
        self.assertEqual((ready["style"], ready["by_name"], ready["x"]), ("ready", "Ana", middle))
        view = server.room_view(self.ben, -1)["photo"]
        self.assertEqual((view["by"], view["in"], view["count"]), ("Ana", False, 1))
        self.assertTrue(server.room_view(self.ana, -1)["photo"]["in"])

    def test_friends_get_in_and_line_up_side_by_side(self):
        self.do(self.ana, "photo", do="start")
        self.assertTrue(self.do(self.ben, "photo", do="join")["ok"])
        self.assertTrue(self.do(self.cy, "photo", do="join")["ok"])
        spots = [self.spot(p) for p in (self.ana, self.ben, self.cy)]
        self.assertEqual(len({s["x"] for s in spots}), 3)          # nobody on top of anybody
        self.assertEqual({s["y"] for s in spots}, {.5})
        self.assertEqual([s["x"] for s in spots], sorted(s["x"] for s in spots))      # in the order they got in

    def test_a_pose_is_seen_by_everyone_and_only_from_the_photo(self):
        self.do(self.ana, "photo", do="start")
        self.assertIn("Get in the photo", self.do(self.ben, "photo", do="pose", name="peace")["error"])
        self.assertTrue(self.do(self.ana, "photo", do="pose", name="peace")["ok"])
        self.assertEqual(self.do(self.ana, "photo", do="pose", name="moonwalk")["error"], "bad")
        rows = {r["seat"]: r for r in server.room_view(self.cy, -1)["members"]}
        self.assertEqual(rows[self.seat(self.ana)]["pose"], "peace")
        self.assertIsNone(rows[self.seat(self.ben)]["pose"])
        self.assertEqual(server.room_view(self.ana, -1)["photo"]["pose"], "peace")

    def test_the_countdown_ends_in_a_flash_then_the_poses_go(self):
        self.do(self.ana, "photo", do="start")
        self.do(self.ben, "photo", do="join")
        self.do(self.ben, "photo", do="pose", name="silly")
        self.advance(server.PHOTO_READY_SECONDS - 1)
        self.assertEqual(self.photos()[-1]["style"], "ready")       # not yet
        self.advance(1)
        snap = self.photos()[-1]
        self.assertEqual(snap["style"], "snap")
        self.assertEqual(snap["caption"], "📸 Our class photo · 18 Nov 2026")
        self.assertEqual(snap["who"], [self.seat(self.ana), self.seat(self.ben)])
        self.assertEqual(snap["count"], 2)
        self.assertIsNone(server.room_view(self.cy, -1)["photo"])
        self.assertIn("already taken", self.do(self.cy, "photo", do="join")["error"])
        self.assertEqual(self.spot(self.ben)["pose"], "silly")       # held a moment after the flash
        self.advance(server.PHOTO_HOLD_SECONDS)
        self.assertNotIn("pose", self.spot(self.ben))
        self.assertIsNone(server.pixel_room["photo"])
        self.assertEqual([e for e in server.pixel_room["events"] if e["kind"] == "pose"][-1]["clear"], True)

    def test_one_photo_at_a_time_and_the_camera_rests_between(self):
        self.do(self.ana, "photo", do="start")
        self.assertIn("happening", self.do(self.ben, "photo", do="start")["error"])
        self.advance(server.PHOTO_READY_SECONDS + server.PHOTO_HOLD_SECONDS)
        self.assertIn("rest", self.do(self.ben, "photo", do="start")["error"])
        self.advance(server.PHOTO_GAP_SECONDS)
        self.assertTrue(self.do(self.ben, "photo", do="start")["ok"])

    def test_admin_does_not_wait_for_the_camera(self):
        self.do(self.ana, "photo", do="start")
        self.advance(server.PHOTO_READY_SECONDS + server.PHOTO_HOLD_SECONDS)
        server.pixel_entry(self.ben)["admin"] = True
        self.assertTrue(self.do(self.ben, "photo", do="start")["ok"])

    def test_no_photo_in_a_game_or_from_inside_a_home(self):
        server.room_do(self.ana, {"what": "home"})
        self.assertIn("outside", self.do(self.ana, "photo", do="start")["error"])
        self.assertTrue(self.do(self.ben, "game", action="create", kind="tag")["ok"])
        self.assertIn("game", self.do(self.cy, "photo", do="start")["error"])

    def test_nobody_left_means_no_flash(self):
        self.do(self.ana, "photo", do="start")
        server.room_leave(self.ana["id"])
        self.advance(server.PHOTO_READY_SECONDS)
        self.assertEqual([e["style"] for e in self.photos()], ["ready"])
        self.assertIsNone(server.pixel_room["photo"])


JPEG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0" + b"photo" * 20 + b"\xff\xd9").decode()


class KeptPhotos(PhotoBase):
    """📌 At the flash, a screen in the photo sends the picture in, and it goes in a frame on the
    🖼️ Photo wall next to the studio. Tapping the wall opens every kept photo."""
    def setUp(self):
        super().setUp()
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        folder = patch.object(server, "photo_folder", return_value=self.folder.name)
        folder.start()
        self.addCleanup(folder.stop)
        self.ana, self.ben, self.cy = self.kid("Ana"), self.kid("Ben"), self.kid("Cy")

    def snap(self, *kids):
        self.do(kids[0], "photo", do="start")
        for q in kids[1:]:
            self.do(q, "photo", do="join")
        self.advance(server.PHOTO_READY_SECONDS)
        return self.photos()[-1]

    def test_the_flash_asks_one_screen_in_it_to_send_the_picture_in(self):
        snap = self.snap(self.ana, self.ben)
        self.assertEqual(snap["maker"], self.seat(self.ana))
        self.assertIsInstance(snap["keep"], int)
        self.assertEqual(server.room_view(self.cy, -1)["photos"], [])         # not on the board until it's in

    def test_a_sent_in_photo_goes_up_on_the_board(self):
        n = self.snap(self.ana, self.ben)["keep"]
        self.assertTrue(self.do(self.ben, "photo", do="keep", n=n, img=JPEG)["ok"])
        wall = [{"n": n, "caption": "📸 Our class photo · 18 Nov 2026"}]
        self.assertEqual(server.room_view(self.cy, -1)["photos"], wall)
        self.assertEqual([e for e in server.pixel_room["events"] if e["kind"] == "photos"][-1]["photos"], wall)
        with open(server.photo_file(n), "rb") as f:
            self.assertTrue(f.read().startswith(b"\xff\xd8"))
        self.assertTrue(self.do(self.ana, "photo", do="keep", n=n, img=JPEG)["ok"])       # a friend's screen was first: fine
        self.assertEqual(len(server.room_view(self.cy, -1)["photos"]), 1)

    def test_only_someone_in_it_can_send_it_and_only_a_picture(self):
        n = self.snap(self.ana)["keep"]
        self.assertEqual(self.do(self.cy, "photo", do="keep", n=n, img=JPEG)["error"], "bad")
        for img in (None, "hello", "data:image/png;base64,AAAA", "data:image/jpeg;base64,!!!",
                    "data:image/jpeg;base64," + base64.b64encode(b"not a jpeg").decode(),
                    "data:image/jpeg;base64," + "A" * (server.PHOTO_MAX_BYTES * 2)):
            self.assertEqual(self.do(self.ana, "photo", do="keep", n=n, img=img)["error"], "bad", img and img[:30])
        self.assertEqual(self.do(self.ana, "photo", do="keep", n=str(n), img=JPEG)["error"], "bad")
        self.advance(server.PHOTO_SEND_SECONDS + 1)
        self.assertEqual(self.do(self.ana, "photo", do="keep", n=n, img=JPEG)["error"], "bad")       # too late
        self.assertEqual(server.room_view(self.cy, -1)["photos"], [])

    def test_the_album_has_every_photo_newest_first_and_says_who_is_in_it(self):
        first = self.snap(self.ana, self.ben)["keep"]
        self.do(self.ana, "photo", do="keep", n=first, img=JPEG)
        self.advance(server.PHOTO_HOLD_SECONDS + server.PHOTO_GAP_SECONDS)
        second = self.snap(self.cy)["keep"]
        self.do(self.cy, "photo", do="keep", n=second, img=JPEG)
        album = self.do(self.ben, "photo", do="album")["photos"]
        self.assertEqual([(p["n"], p["names"], p["me"]) for p in album], [(second, ["Cy"], False), (first, ["Ana", "Ben"], True)])

    def test_only_the_newest_photos_stay(self):
        kept = []
        with patch.object(server, "PHOTO_KEEP", 2):
            for _ in range(3):
                n = self.snap(self.ana)["keep"]
                self.do(self.ana, "photo", do="keep", n=n, img=JPEG)
                kept.append(n)
                self.advance(server.PHOTO_HOLD_SECONDS + server.PHOTO_GAP_SECONDS)
        self.assertEqual([p["n"] for p in server.room_view(self.cy, -1)["photos"]], kept[:0:-1])
        self.assertFalse(os.path.exists(server.photo_file(kept[0])))
        self.assertTrue(os.path.exists(server.photo_file(kept[2])))

    def test_a_photo_nobody_sent_in_goes(self):
        self.snap(self.ana)
        self.advance(server.PHOTO_HOLD_SECONDS + server.PHOTO_GAP_SECONDS + server.PHOTO_SEND_SECONDS)
        self.snap(self.ben)
        self.assertEqual(len(server.pixel_class["photos"]), 1)


class TeachersPhoto(PhotoBase):
    def test_the_teachers_photo_has_everyone_in_it_ready_to_pose(self):
        ana, ben = self.kid("Ana"), self.kid("Ben")
        self.assertTrue(server.pixel_teacher({"action": "photo"})["ok"])
        self.assertEqual([(e.get("style"), e["seconds"]) for e in self.photos()], [(None, server.PHOTO_READY_SECONDS)])
        self.assertTrue(server.room_view(ben, -1)["photo"]["in"])
        self.assertTrue(self.do(ana, "photo", do="pose", name="star")["ok"])
        self.advance(server.PHOTO_READY_SECONDS)
        self.assertEqual(self.photos()[-1]["count"], 2)
        self.assertEqual(self.photos()[-1]["x"], server.studio_middle())


class PhotoStudio(PhotoBase):
    """📸 The Photo studio and 🖼️ the Photo wall: two places side by side, open from the start. A
    friend who gets in a photo from anywhere is brought to the studio, and anyone in the studio
    can change what's on the green screen, for everyone."""
    def setUp(self):
        super().setUp()
        self.ana, self.ben = self.kid("Ana"), self.kid("Ben")

    def test_the_wall_is_next_to_the_studio(self):
        places = server.hang_places()
        self.assertEqual(places[places.index(pixel.ART_PARK) + 1:][:2], [pixel.STUDIO, pixel.PHOTO_WALL])
        self.assertNotIn(pixel.STUDIO, pixel.HANG_WORLD)
        for place in (pixel.STUDIO, pixel.PHOTO_WALL):
            self.assertTrue(self.do(self.ana, "go", name=place)["ok"])

    def test_a_friend_who_gets_in_comes_to_the_studio(self):
        self.do(self.ana, "photo", do="start")
        self.do(self.ben, "go", name="beach")
        self.assertTrue(self.do(self.ben, "photo", do="join")["ok"])
        for q in (self.ana, self.ben):
            self.assertLess(abs(server.pixel_room["here"][q["id"]]["x"] - server.studio_middle()), pixel.PLACE_W // 2)

    def test_a_click_on_the_screen_changes_the_backdrop_for_everyone(self):
        names = pixel.STUDIO_BACKDROPS
        self.assertEqual(server.room_view(self.ben, -1)["backdrop"], names[0])
        self.assertIn("error", self.do(self.ana, "photo", do="backdrop"))         # not in the studio
        self.do(self.ana, "go", name=pixel.STUDIO)
        seen = []
        for _ in names:
            seen.append(self.do(self.ana, "photo", do="backdrop")["name"])
            self.advance(1)
        self.assertEqual(seen, list(names[1:]) + [names[0]])                     # round and back to the green screen
        self.assertEqual([e["name"] for e in server.pixel_room["events"] if e["kind"] == "backdrop"][-1], names[0])
        self.do(self.ana, "photo", do="backdrop")
        self.assertEqual(self.do(self.ben, "photo", do="backdrop")["error"][:2], "Go")
        self.assertEqual(server.room_view(self.ben, -1)["backdrop"], names[1])

    def test_two_clicks_at_once_change_it_once(self):
        self.do(self.ana, "go", name=pixel.STUDIO)
        self.do(self.ana, "photo", do="backdrop")
        self.assertEqual(self.do(self.ana, "photo", do="backdrop")["name"], pixel.STUDIO_BACKDROPS[1])

    def test_every_backdrop_is_painted_and_named(self):
        with open("pixel_hangout.js", encoding="utf-8") as f:
            hang = f.read()
        with open("pixel_photo.js", encoding="utf-8") as f:
            words = f.read().split("BACKDROP_WORDS = {")[1].split("}")[0]
        for name in pixel.STUDIO_BACKDROPS:
            self.assertIn(f"\n    {name}: [\"#", hang, name)
            self.assertIn(f"{name}: \"", words, name)

    def test_the_wall_gets_a_photo_for_every_frame(self):
        with open("pixel_hangout.js", encoding="utf-8") as f:
            slots = f.read().split("const PHOTO_SLOTS = [")[1].split("];")[0]
        self.assertEqual(slots.count("["), server.PHOTO_ON_WALL)

    def test_drawings_put_out_after_the_art_park_moved_along_once(self):
        studio = server.hang_places().index(pixel.STUDIO) * pixel.PLACE_W
        saved = dict(server.pixel_class)
        self.addCleanup(lambda: (server.pixel_class.clear(), server.pixel_class.update(saved)))
        server.pixel_class["placed"] = [{"x": studio - 20}, {"x": studio + 30}]
        server.pixel_studio_added({"world_dec10": True, "street_dec11": True})
        server.pixel_studio_added({"world_dec10": True, "street_dec11": True, "studio_dec11": True})
        self.assertEqual([r["x"] for r in server.pixel_class["placed"]], [studio - 20, studio + 30 + 2 * pixel.PLACE_W])
        self.assertTrue(server.pixel_class["studio_dec11"])


if __name__ == "__main__":
    unittest.main()
