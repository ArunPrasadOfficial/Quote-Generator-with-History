import os
import tempfile
import unittest
from unittest.mock import patch

import requests

from app import app, init_db


class AppTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        app.config["DATABASE"] = os.path.join(self.tmp.name, "test.db")
        init_db()
        self.client = app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_page_and_assets(self):
        for url in ("/", "/static/style.css", "/static/script.js"):
            with self.client.get(url) as response:
                self.assertEqual(response.status_code, 200)


    def test_quotes(self):
        with patch("app.requests.get") as get:
            get.return_value.json.return_value = {"quote": "Stay curious.", "author": "A"}
            self.assertFalse(self.client.post("/quotes/fetch").json["duplicate"])
            self.assertTrue(self.client.post("/quotes/fetch").json["duplicate"])
            self.assertEqual(get.call_args.kwargs["timeout"], 5)
            self.assertEqual(len(self.client.get("/quotes").json["history"]), 1)
            for i in range(12):
                get.return_value.json.return_value = {"quote": f"Q{i}", "author": "B"}
                self.client.post("/quotes/fetch")
            data = self.client.get("/quotes").json
            self.assertEqual((len(data["history"]), data["latest"]["text"]), (10, "Q11"))
            for failure in (requests.Timeout(), requests.ConnectionError()):
                get.side_effect = failure
                self.assertEqual(self.client.post("/quotes/fetch").status_code, 502)
            get.side_effect = None
            get.return_value.json.return_value = {"oops": 1}
            self.assertEqual(self.client.post("/quotes/fetch").status_code, 502)
        self.assertEqual(len(self.client.get("/quotes").json["history"]), 10)


if __name__ == "__main__":
    unittest.main()
