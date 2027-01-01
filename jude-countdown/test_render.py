#!/usr/bin/env python3
"""Tests for the Hey Jude DAKboard countdown renderer."""
import datetime
import os
import tempfile
import unittest

import numpy as np
from PIL import Image

import render

HERE = os.path.dirname(os.path.abspath(__file__))
THEME_BACKGROUNDS = {
    "nye": os.path.join(HERE, "bg_clean.png"),
    "valentines": os.path.join(HERE, "bg_valentines.png"),
}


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

    def test_dec_31_2026_renders_nye_graphic(self):
        days, path, size, mode = self._render("2026-12-31")
        self.assertEqual(days, 0)
        self.assertEqual(render.theme_for(datetime.date(2026, 12, 31)), "nye")
        self.assertEqual(size, (1536, 1024))
        self.assertEqual(mode, "RGB")

    def test_jan_1_reports_44_days(self):
        days, path, size, mode = self._render("2027-01-01")
        self.assertEqual(days, 44)

    def test_safe_zone_bounds_are_ten_percent(self):
        left, right = render.safe_horizontal_bounds(1536)
        self.assertEqual((left, right), (154, 1381))
        self.assertGreaterEqual(left / 1536, 0.10)
        self.assertGreaterEqual((1536 - 1 - right) / 1536, 0.10)

    def _content_x_range(self, iso_date):
        fd, path = tempfile.mkstemp(suffix=".png")
        os.close(fd)
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        today = datetime.date.fromisoformat(iso_date)
        render.render(today, path)
        theme = render.theme_for(today)
        with Image.open(path) as rendered, Image.open(THEME_BACKGROUNDS[theme]) as background:
            plate = np.asarray(rendered.convert("RGB"), dtype=np.int16)
            base = np.asarray(background.convert("RGB"), dtype=np.int16)
            width = rendered.size[0]
        changed = np.max(np.abs(plate - base), axis=2) > 8
        ys, xs = np.where(changed)
        self.assertGreater(len(xs), 0, iso_date)
        return int(xs.min()), int(xs.max()), width

    def test_drawn_content_stays_inside_horizontal_safe_zone(self):
        for iso in (
            "2026-01-01",
            "2026-12-01",
            "2026-12-30",
            "2026-12-31",
            "2027-01-01",
            "2027-02-13",
            "2027-02-14",
        ):
            left_x, right_x, width = self._content_x_range(iso)
            safe_left, safe_right = render.safe_horizontal_bounds(width)
            self.assertGreaterEqual(left_x, safe_left, f"{iso} left {left_x} < {safe_left}")
            self.assertLessEqual(right_x, safe_right, f"{iso} right {right_x} > {safe_right}")
            self.assertGreaterEqual(left_x / width, 0.10, iso)
            self.assertGreaterEqual((width - 1 - right_x) / width, 0.10, iso)

    def test_feb_15_keeps_day_of_graphic(self):
        days_14, path_14, _, _ = self._render("2027-02-14")
        days_15, path_15, _, _ = self._render("2027-02-15")
        self.assertEqual(days_14, 0)
        self.assertEqual(days_15, 0)
        with open(path_14, "rb") as a, open(path_15, "rb") as b:
            self.assertEqual(a.read(), b.read())


if __name__ == "__main__":
    unittest.main()
