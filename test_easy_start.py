"""🍎 Starting the game: the teacher page, who gets the key, and the key that stays the same."""
import json
import os
import tempfile
import threading
import unittest
from unittest import mock
from urllib.request import Request, urlopen

import server


class EasyStart(unittest.TestCase):
    def setUp(self):
        self.httpd = server.ClassroomServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.port = self.httpd.server_address[1]

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def info(self, host="localhost"):
        with urlopen(Request(f"http://127.0.0.1:{self.port}/teacher/info", headers={"Host": f"{host}:{self.port}"})) as r:
            return json.loads(r.read())

    def test_only_this_computer_is_told_the_key(self):
        self.assertEqual(self.info()["key"], server.ADMIN_KEY)
        self.assertNotIn("key", self.info("some-website.example"))
        with mock.patch.object(server.Handler, "_this_computer", return_value=False):
            self.assertNotIn("key", self.info())

    def test_it_knows_when_it_is_already_running(self):
        with mock.patch.object(server, "PORT", self.port):
            self.assertTrue(server.already_running())
        with mock.patch.object(server, "PORT", 1):
            self.assertFalse(server.already_running())

    def test_the_key_stays_the_same_and_can_be_changed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "teacher_key.txt")
            env = {k: v for k, v in os.environ.items() if k != "TEACHER_KEY"}
            with mock.patch.object(server, "KEY_FILE", path), mock.patch.dict(os.environ, env, clear=True):
                first = server.teacher_key()
                self.assertRegex(first, r"^[0-9]{6}$")
                self.assertEqual(server.teacher_key(), first)
                with open(path, "w", encoding="utf-8-sig") as f:       # Notepad can add an invisible mark
                    f.write("sunflower\n")
                self.assertEqual(server.teacher_key(), "sunflower")


if __name__ == "__main__":
    unittest.main()
