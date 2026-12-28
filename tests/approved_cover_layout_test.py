"""Regression coverage for mixed Arabic/Latin approved cover layout."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("approved_cover_generator", ROOT / "scripts/generate-approved-covers.py")
COVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(COVER)
TITLES = [
    ("ecommerce-dashboard-profit-kpis", "لوحة مؤشرات المتجر الإلكتروني: اعرف بتكسب ولا بتخسر من 10 أرقام", "dashboard"),
    ("choose-ecommerce-brand-name", "اختيار اسم البراند: 12 اختبارًا قبل حجز الدومين وتسجيل العلامة", "brand-name"),
    ("branding-beyond-logo-ecommerce", "اللوجو مش هو البراند: ابنِ هوية ووعد وتجربة يتذكرها العميل", "identity"),
    ("ecommerce-unique-value-proposition", "ليه العميل يشتري منك أنت؟ ابنِ عرض قيمة يصعب مقارنته بالسعر", "value"),
    ("shopify-vs-woocommerce-arab-platform", "Shopify ولا WooCommerce ولا منصة عربية؟ دليل اختيار منصة متجرك", "platform"),
]


class ApprovedCoverLayoutTest(unittest.TestCase):
    def test_actual_glyph_boxes_stay_in_the_reserved_text_zone(self):
        draw = ImageDraw.Draw(Image.new("RGB", COVER.SIZE))
        for slug, title, topic in TITLES:
            with self.subTest(slug=slug):
                required = "كن أونلاين | دليلك للتجارة الإلكترونية " + title + " معلومات عملية تساعدك على اتخاذ قرار أفضل"
                fontpath = COVER.font_file(required)
                self.assertTrue(COVER.font_contains(fontpath, required))
                font, lines, positions = COVER.fit_headline(draw, title, fontpath)
                self.assertEqual(" ".join(lines), title)
                self.assertLessEqual(len(lines), 4)
                self.assertEqual(COVER.cover_topic({"slug": slug, "category": "store"}), topic)
                last_bottom = COVER.TITLE_TOP - 1
                for (_, _, (left, top, right, bottom)) in positions:
                    self.assertGreaterEqual(left, COVER.TITLE_LEFT)
                    self.assertLessEqual(right, COVER.TITLE_RIGHT + 2)
                    self.assertGreater(top, last_bottom)
                    self.assertLessEqual(bottom, COVER.TITLE_BOTTOM)
                    last_bottom = bottom

    def test_real_outputs_preserve_dimensions_and_default_does_not_repaint(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp, patch.object(COVER, "IMAGES", Path(tmp)):
            for slug, title, _ in TITLES:
                with self.subTest(slug=slug):
                    meta = {"slug": slug, "title": title, "category": "finance" if "dashboard" in slug else "store", "image": slug + ".png"}
                    self.assertTrue(COVER.generate(meta))
                    png = Path(tmp) / (slug + ".png")
                    for file_name, size, fmt in ((png.name, (1200, 630), "PNG"),
                                                (slug + ".webp", (1200, 630), "WEBP"),
                                                (slug + "-640.webp", (640, 336), "WEBP")):
                        with Image.open(Path(tmp) / file_name) as img:
                            self.assertEqual(img.size, size)
                            self.assertEqual(img.format, fmt)
                    data = png.read_bytes()
                    self.assertFalse(COVER.generate(meta))
                    self.assertEqual(png.read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
