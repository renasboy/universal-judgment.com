import os
from datetime import timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from django.test import Client, TestCase
from django.utils.timezone import now

from .models import Account, Report, Review, Subject


class BoardTests(TestCase):
    def setUp(self):
        self.s = Subject.objects.create(name="Orange", italian="Arancia", kind="food")
        self.url = f"/api/subjects/{self.s.pk}"

    def board(self, **params):
        return self.client.get("/api/board", params).json()

    def post(self, action="vote", **data):
        return self.client.post(
            self.url, {"action": action, **data}, content_type="application/json"
        )

    def test_vote_edit_remove(self):
        self.assertEqual(self.board()["neutral"][0]["net"], 0)
        self.post(score=1, body="Excellent", qualities={"quality": 4})
        self.assertEqual(self.board()["good"][0]["net"], 1)
        self.assertEqual(self.post(score=-1).json()["net"], -1)
        self.assertEqual(Review.objects.count(), 1)
        self.assertEqual(len(self.board()["bad"]), 1)
        self.post("remove")
        self.assertFalse(Review.objects.exists())

    def test_time_category_locale(self):
        self.post(score=1)
        Review.objects.update(updated=now() - timedelta(days=10))
        self.assertFalse(self.board(period="week")["good"])
        self.assertTrue(self.board(period="month")["good"])
        self.assertFalse(self.board(kind="person")["good"])
        self.assertEqual(self.board(q="arancia")["items"][0]["name"], "Orange")

    def test_separate_guests(self):
        self.post("save", value=True)
        self.post(score=1, body="Good")
        self.assertEqual(len(self.board(mode="saved")["items"]), 1)
        self.client = Client()
        self.assertEqual(self.board(mode="saved")["items"], [])
        self.assertEqual(self.post(score=-1).json()["net"], 0)
        self.assertNotIn("account", self.client.get(self.url).json()["reviews"][0])

    def test_reports(self):
        rid = self.post(score=1, body="Test").json()["mine"]["id"]
        self.post("report", review=rid)
        self.post("report", review=rid)
        self.assertEqual(Report.objects.count(), 1)
        Review.objects.update(hidden=True)
        self.assertFalse(self.board()["good"])
        self.assertEqual(self.client.get(self.url).json()["reviews"], [])

    def test_bad_input(self):
        for score in [0, 2, True, {}, None]:
            self.assertEqual(self.post(score=score).status_code, 400)
        self.assertEqual(self.post(score=1, qualities={"quality": 6}).status_code, 400)
        self.assertEqual(self.post(score=1, body="x" * 801).status_code, 400)
        self.assertFalse(Review.objects.exists())

    def test_creation(self):
        for kind in ("person", "business"):

            def add(name):
                return self.client.post(
                    "/api/subjects",
                    dict(kind=kind, name=name),
                    content_type="application/json",
                ).status_code

            self.assertEqual(add("Sample"), 201)
            self.assertEqual(add("saMple "), 409)

    def test_csrf(self):
        self.client = Client(enforce_csrf_checks=True)
        self.assertEqual(self.post(score=1).status_code, 403)
        self.client.defaults["HTTP_X_CSRFTOKEN"] = self.board()["csrf"]
        self.assertEqual(self.post(score=1).status_code, 200)

    @patch.dict(
        os.environ,
        FACEBOOK_ID="app",
        FACEBOOK_SECRET="secret",
        INSTAGRAM_ID="ig",
        INSTAGRAM_SECRET="secret",
    )
    @patch("board.auth.httpx.Client")
    def test_oauth(self, mock):
        client = mock.return_value.__enter__.return_value
        client.post.return_value.raise_for_status.return_value.json.return_value = {
            "access_token": "temporary"
        }
        for provider in ("facebook", "instagram"):
            url = "/auth/" + provider
            callback = url + "/callback"
            self.assertEqual(
                self.client.get(callback, dict(state="fake", code="x")).url,
                "/?login=failed",
            )
            params = parse_qs(urlparse(self.client.get(url).url).query)
            self.assertEqual(
                params["scope"],
                [
                    "public_profile,email"
                    if provider == "facebook"
                    else "instagram_business_basic"
                ],
            )
            client.get.return_value.raise_for_status.return_value.json.return_value = {
                "id": "123",
                "profile_picture_url": "https://example.org/avatar",
            }
            args = dict(code="x", state=params["state"][0])
            self.assertEqual(self.client.get(callback, args).url, "/")
            self.assertEqual(self.board()["provider"], provider)
            self.assertEqual(self.client.get(callback, args).url, "/?login=failed")
            self.client.post("/api/logout")
        self.assertEqual(Account.objects.count(), 2)


class ImportTests(TestCase):
    def test_preview_and_apply(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from django.core.management import call_command

        with TemporaryDirectory() as tmp:
            subjects = Path(tmp) / "subjects.csv"
            reviews = Path(tmp) / "reviews.csv"
            subjects.write_text("id,name,kind\n2,Sample,person\n")
            reviews.write_text(
                "judge_id,judged_id,score,why,created\n0,2,3,fine,2015-03-01T10:00:00Z\n0,2,2,okay,2015-03-02T10:00:00Z\n"
            )
            args = ["import_legacy", str(subjects), str(reviews)]
            call_command(*args)
            self.assertFalse(Subject.objects.exists())
            call_command(*args, apply=True)
            self.assertEqual(Review.objects.get().updated.year, 2015)
            self.assertEqual(Review.objects.get().score, 1)


class ReputationTests(TestCase):
    def setUp(self):
        self.target = Subject.objects.create(name="Ada", kind="person")
        self.url = f"/api/subjects/{self.target.pk}"

    def post(self, action, **data):
        return self.client.post(
            self.url, dict(action=action, **data), content_type="application/json"
        ).json()

    def test_quality_history(self):
        self.post("vote", score=1, qualities={"honesty": 5, "respect": 1})
        self.client = Client()
        result = self.post("vote", score=-1, qualities={"honesty": 3})
        self.assertEqual(result["rating"], 2)
        self.assertEqual(result["averages"], {"honesty": 3, "respect": 0})
        self.assertEqual([x["net"] for x in result["history"]], [0, 1])
        self.assertEqual(self.post("remove")["rating"], 2)

    def test_thread(self):
        rid = self.post("vote", score=1, body="Review")["mine"]["id"]
        self.client = Client()
        self.post("react", review=rid, value=1)
        self.post("reply", review=rid, body="Thanks")
        row = self.post("react", review=rid, value=-1)["reviews"][0]
        self.assertEqual((row["likes"], row["dislikes"]), (0, 1))
        self.assertEqual(row["replies"][0]["body"], "Thanks")

    def test_consent(self):
        data = dict(personal=True, photo=True, name="My Name", kind="person")

        def create():
            return self.client.post(
                "/api/subjects", data, content_type="application/json"
            )

        self.assertEqual(create().status_code, 400)
        user = Account.objects.create(
            identity="instagram:tester", avatar="https://example.test/a"
        )
        session = self.client.session
        session["account"] = user.pk
        session.save()
        self.assertEqual(create().status_code, 201)
        self.assertIsNone(self.post("vote", score=1, body="test")["mine"]["author"])
        result = self.post("vote", score=1, body="test", signed=True)
        self.assertEqual(result["mine"]["author"]["photo"], user.avatar)
        self.client.post("/api/unpublish")
        self.assertIsNone(self.client.get(self.url).json()["mine"]["author"])

    def test_discovery(self):
        self.post("vote", score=1)
        Subject.objects.create(name="Ciao", kind="other", audience="it")

        def names(mode, lang):
            return [
                s["name"]
                for s in self.client.get(
                    "/api/board", dict(mode=mode, lang=lang)
                ).json()["items"]
            ]

        self.assertEqual(names("popular", "en")[0], "Ada")
        self.assertEqual(names("recommended", "it")[0], "Ciao")
        self.assertNotIn("Ciao", names("recommended", "en"))
        self.assertContains(self.client.get("/sitemap.xml"), "/profile/")
