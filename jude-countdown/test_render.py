#!/usr/bin/env python3
"""Tests for the Hey Jude DAKboard countdown renderer."""
import datetime
import hashlib
import os
import tempfile
import unittest

from PIL import Image

import render

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
LIVE_JPEG = os.path.join(REPO_ROOT, "jude-countdown.jpg")


class ThemeAndCountdownTests(unittest.TestCase):
    def test_nye_theme_holds_through_dec_31_2026(self):
        self.assertEqual(render.theme_for(datetime.date(2026, 12, 26)), "nye")
        self.assertEqual(render.theme_for(datetime.date(2026, 12, 31)), "nye")
        self.assertEqual(render.days_info(datetime.date(2026, 12, 31)), 0)

    def test_valentines_theme_starts_jan_1_2027(self):
        self.assertEqual(render.theme_for(datetime.date(2027, 1, 1)), "valentines")
        self.assertEqual(render.valentine_days(datetime.date(2027, 1, 1)), 44)
        copy = render.valentine_copy(datetime.date(2027, 1, 1))
        self.assertEqual(copy["days"], 44)
        self.assertEqual(copy["headline"], "44 DAYS TILL VALENTINE'S DAY & THE SUPER BOWL!")

    def test_singular_day_on_feb_13(self):
        copy = render.valentine_copy(datetime.date(2027, 2, 13))
        self.assertEqual(copy["days"], 1)
        self.assertEqual(copy["day_word"], "DAY")
        self.assertEqual(copy["headline"], "1 DAY TILL VALENTINE'S DAY & THE SUPER BOWL!")

    def test_day_of_and_after_never_go_negative(self):
        for d in (
            datetime.date(2027, 2, 14),
            datetime.date(2027, 2, 15),
            datetime.date(2027, 12, 31),
        ):
            copy = render.valentine_copy(d)
            self.assertEqual(copy["days"], 0)
            self.assertEqual(copy["headline"], "IT'S VALENTINE'S DAY & SUPER BOWL SUNDAY!")
            self.assertGreaterEqual(render.valentine_days(d), 0)

    def test_chicago_today_uses_america_chicago(self):
        self.assertEqual(str(render.CHI), "America/Chicago")
        today = render.chicago_today()
        self.assertIsInstance(today, datetime.date)


class RenderOutputTests(unittest.TestCase):
    def _render(self, iso_date):
        fd, path = tempfile.mkstemp(suffix=".jpg")
        os.close(fd)
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        today = datetime.date.fromisoformat(iso_date)
        days = render.render(today, path)
        with Image.open(path) as im:
            size = im.size
            mode = im.mode
        return days, path, size, mode

    def test_output_size_matches_dakboard_plate(self):
        for iso in ("2026-12-31", "2027-01-01", "2027-02-13", "2027-02-14"):
            days, path, size, mode = self._render(iso)
            self.assertEqual(size, (1536, 1024), iso)
            self.assertEqual(mode, "RGB", iso)

    def test_dec_31_2026_matches_live_nye_graphic(self):
        days, path, size, mode = self._render("2026-12-31")
        self.assertEqual(days, 0)
        with open(LIVE_JPEG, "rb") as live, open(path, "rb") as preview:
            self.assertEqual(
                hashlib.sha256(live.read()).hexdigest(),
                hashlib.sha256(preview.read()).hexdigest(),
            )

    def test_jan_1_reports_44_days(self):
        days, path, size, mode = self._render("2027-01-01")
        self.assertEqual(days, 44)

    def test_feb_15_keeps_day_of_graphic(self):
        days_14, path_14, _, _ = self._render("2027-02-14")
        days_15, path_15, _, _ = self._render("2027-02-15")
        self.assertEqual(days_14, 0)
        self.assertEqual(days_15, 0)
        with open(path_14, "rb") as a, open(path_15, "rb") as b:
            self.assertEqual(a.read(), b.read())


if __name__ == "__main__":
    unittest.main()
