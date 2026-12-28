#!/usr/bin/env python3
"""Deterministic, brand-consistent Arabic editorial covers.

Uses a single RTL shaping pass via Pillow + libraqm. Do NOT run
arabic_reshaper/get_display before Pillow's direction='rtl': on supported
Pillow builds that double-processes bidirectional text and corrupts titles.

Default publishing behavior only creates missing covers for approved drafts.
Explicit --rebuild-published is reserved for the supervised cover repair job.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, features
import argparse
import json
import os
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
APPROVED = ROOT / "content" / "approved"
IMAGES = ROOT / "blog" / "images"
ARTICLES = ROOT / "blog" / "articles.json"
SIZE = (1200, 630)
RTL_KW = {"direction": "rtl", "language": "ar"}

PALETTE = {
    "store": ((116, 214, 78), (30, 78, 62)),
    "ads": ((91, 181, 236), (26, 66, 102)),
    "finance": ((241, 192, 99), (91, 70, 46)),
    "ops": ((98, 218, 188), (27, 78, 82)),
}

def font_contains(path, text):
    """Check actual glyph coverage using fontconfig, before shaping."""
    try:
        charset = subprocess.check_output(
            ["fc-query", "-f", "%{charset}", str(path)], text=True
        ).strip()
        ranges = []
        for token in charset.split():
            parts = token.split("-")
            ranges.append((int(parts[0], 16), int(parts[-1], 16)))
        return all(any(lo <= ord(ch) <= hi for lo, hi in ranges)
                   for ch in set(text) if not ch.isspace())
    except (OSError, ValueError, subprocess.CalledProcessError):
        return False


def font_file(required_text="كن أونلاين | ABC 123"):
    explicit = os.getenv("EDITORIAL_ARABIC_FONT")
    candidates = [explicit] if explicit else []
    for name in ("Noto Sans Arabic:style=Bold", "Noto Kufi Arabic:style=Bold", "DejaVu Sans:style=Bold"):
        try:
            candidates.append(subprocess.check_output(
                ["fc-match", "-f", "%{file}", name], text=True
            ).strip())
        except (OSError, subprocess.CalledProcessError):
            pass
    for result in dict.fromkeys(candidates):
        if result and Path(result).is_file() and font_contains(result, required_text):
            return result
    raise RuntimeError("A font covering every Arabic/Latin headline and brand glyph is required")


def require_raqm():
    if not features.check("raqm"):
        raise RuntimeError("Pillow with libraqm is required for correct Arabic cover text")

def get_font(path, size):
    return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)

def text_width(draw, line, font):
    return draw.textlength(line, font=font, **RTL_KW)

def wrap_title(draw, text, font, max_width):
    words = str(text).strip().split()
    if not words:
        raise ValueError("Missing cover title")
    lines = []
    current = ""
    for word in words:
        candidate = (current + " " + word).strip()
        if text_width(draw, candidate, font) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            if text_width(draw, word, font) > max_width:
                raise ValueError("Unbreakable word does not fit cover")
            current = word
    if current:
        lines.append(current)
    return lines

def color_category(meta):
    category = meta.get("category", "store")
    return PALETTE.get(category, PALETTE["store"])

def cover_topic(meta):
    """Choose relevant, face-free pictograms from editorial subject and category."""
    slug = str(meta.get("slug", "")).lower()
    category = str(meta.get("category", "store")).lower()
    # Explicitly distinguish common editorial topics before broad keywords.
    if "dashboard" in slug or "kpis" in slug:
        return "dashboard"
    if "brand-name" in slug:
        return "brand-name"
    if "branding-beyond-logo" in slug:
        return "identity"
    if "unique-value-proposition" in slug:
        return "value"
    if "platform" in slug or "shopify-vs-woocommerce" in slug:
        return "platform"
    if any(word in slug for word in ("lifetime", "ltv", "retention", "repeat-purchase")):
        return "retention"
    if any(word in slug for word in ("profit", "cost", "budget", "price", "finance")):
        return "finance"
    if any(word in slug for word in ("shipping", "delivery", "order-confirmation", "returns")):
        return "ops"
    if any(word in slug for word in ("inventory", "barcode", "bundle")):
        return "inventory"
    if any(word in slug for word in ("research", "selection", "competitor", "demand", "reviews")):
        return "research"
    if any(word in slug for word in ("funnel", "conversion", "checkout")):
        return "cro"
    if any(word in slug for word in ("seo", "search", "google")):
        return "seo"
    if any(word in slug for word in ("scale", "growth", "expansion")):
        return "growth"
    return category

def draw_motif(draw, category, accent):
    """Subtle category-specific abstract chart, no unverified data or text."""
    pale = tuple(max(0, min(255, round(x * .53))) for x in accent)
    if category == "dashboard":
        draw.rounded_rectangle((111,300,370,474),radius=15,fill=(14,48,63),outline=accent,width=4)
        draw.line((132,330,348,330),fill=pale,width=4)
        for x in (135,247):
            draw.rounded_rectangle((x,346,x+97,382),radius=7,outline=pale,width=3)
            draw.line((x+12,364,x+49,364),fill=accent,width=3)
        for i,h in enumerate((26,42,33,57)):
            xx=133+i*35
            draw.rounded_rectangle((xx,450-h,xx+23,450),radius=4,fill=pale)
        draw.line(((279,440),(301,418),(320,430),(345,403)),fill=accent,width=5,joint="curve")
    elif category == "brand-name":
        for x,y in ((116,320),(204,339),(164,402)):
            draw.rounded_rectangle((x,y,x+100,y+48),radius=7,fill=(14,48,63),outline=pale,width=3)
            draw.line((x+14,y+17,x+78,y+17),fill=accent,width=4)
            draw.line((x+14,y+31,x+58,y+31),fill=pale,width=3)
        draw.ellipse((274,383,334,443),outline=accent,width=6)
        draw.line((325,433,354,462),fill=accent,width=7)
        draw.line(((181,427),(192,438),(212,417)),fill=accent,width=5,joint="curve")
    elif category == "identity":
        cx,cy=241,386
        for x,y in ((126,315),(286,315),(126,420),(286,420)):
            draw.line((cx,cy,x+38,y+20),fill=pale,width=3)
            draw.rounded_rectangle((x,y,x+76,y+40),radius=7,fill=(14,48,63),outline=pale,width=3)
            draw.line((x+14,y+13,x+62,y+13),fill=accent,width=3)
            draw.line((x+14,y+26,x+47,y+26),fill=pale,width=3)
        draw.ellipse((201,346,281,426),fill=(14,48,63),outline=accent,width=4)
        draw.polygon(((241,357),(267,386),(241,415),(215,386)),outline=accent,width=4)
    elif category == "value":
        for i,(x,y) in enumerate(((119,330),(222,330),(119,408),(222,408))):
            draw.rounded_rectangle((x,y,x+91,y+59),radius=8,fill=(14,48,63),outline=accent if i==0 else pale,width=3)
            draw.line((x+13,y+17,x+76,y+17),fill=accent,width=4)
            draw.line((x+13,y+34,x+64,y+34),fill=pale,width=3)
            draw.line((x+13,y+45,x+49,y+45),fill=pale,width=2)
        draw.line((211,360,222,360),fill=pale,width=3)
        draw.line((211,438,222,438),fill=pale,width=3)
        draw.line((164,390,164,408),fill=pale,width=3)
        draw.line((267,390,267,408),fill=pale,width=3)
    elif category == "platform":
        for i,x in enumerate((112,200,288)):
            y=329
            draw.rounded_rectangle((x,y,x+74,y+125),radius=7,fill=(14,48,63),outline=pale,width=3)
            draw.polygon(((x+7,y+27),(x+18,y+11),(x+56,y+11),(x+67,y+27)),outline=accent,width=3)
            draw.rectangle((x+13,y+30,x+61,y+61),outline=pale,width=2)
            draw.line((x+13,y+77,x+61,y+77),fill=accent,width=3)
            draw.line((x+13,y+94,x+51,y+94),fill=pale,width=3)
            draw.ellipse((x+13,y+104,x+22,y+113),fill=accent)
            draw.line((x+29,y+109,x+61,y+109),fill=pale,width=2)
    elif category == "finance":
        for i, h in enumerate((76, 118, 170, 130)):
            x = 120 + 62 * i
            draw.rounded_rectangle((x, 467-h, x+37, 467), radius=7,
                                   fill=(17, 49, 70), outline=pale, width=3)
    elif category == "ads":
        coords = [(118, 461), (180, 421), (240, 447), (302, 343), (365, 324)]
        draw.line(coords, fill=pale, width=7, joint="curve")
        for x, y in coords:
            draw.ellipse((x-7,y-7,x+7,y+7), fill=accent)
    elif category == "ops":
        for x, y in ((125,340),(200,340),(163,418)):
            draw.rounded_rectangle((x,y,x+65,y+55),radius=10,
                                   fill=(14,49,65),outline=pale,width=3)
            draw.line((x+32,y+8,x+32,y+43),fill=pale,width=2)
    elif category == "retention":
        # Three consecutive purchase cards linked by a circular return path.
        # Conceptual repeat orders and growing customer value, never real data.
        for x, y in ((124, 357), (211, 318), (298, 357)):
            draw.rounded_rectangle((x, y, x+68, y+69), radius=11,
                                   fill=(14, 49, 65), outline=accent, width=3)
            draw.line((x+13, y+25, x+55, y+25), fill=pale, width=4)
            draw.line((x+13, y+40, x+48, y+40), fill=pale, width=3)
            draw.ellipse((x+18, y+49, x+27, y+58), fill=accent)
            draw.ellipse((x+42, y+49, x+51, y+58), fill=accent)
        draw.arc((116, 291, 398, 507), start=202, end=351, fill=pale, width=6)
        draw.polygon(((384, 340), (361, 336), (378, 362)), fill=accent)
    elif category == "research":
        draw.ellipse((133,299,281,447),outline=accent,width=11)
        draw.ellipse((161,327,253,419),outline=pale,width=3)
        draw.line((260,427,344,508),fill=accent,width=14)
    elif category == "inventory":
        for x,y in ((132,327),(225,327),(179,411)):
            draw.polygon(((x,y),(x+70,y),(x+90,y+27),(x+20,y+27)),
                         outline=accent,width=3)
            draw.rectangle((x+20,y+27,x+90,y+90),outline=pale,width=3)
            draw.line((x+55,y+30,x+55,y+84),fill=pale,width=2)
    elif category == "cro":
        for i in range(3):
            x=120+i*91
            draw.rounded_rectangle((x,350,x+73,430),radius=13,
                                   outline=accent,width=4)
            draw.line((x+17,374,x+56,374),fill=pale,width=4)
            draw.line((x+17,393,x+47,393),fill=pale,width=3)
            if i<2:
                draw.line((x+75,391,x+88,391),fill=accent,width=3)
    elif category == "seo":
        draw.rounded_rectangle((119,328,362,473),radius=17,
                               fill=(14,48,63),outline=pale,width=4)
        draw.rounded_rectangle((140,353,341,388),radius=12,outline=accent,width=3)
        draw.ellipse((166,401,207,442),outline=accent,width=5)
        draw.line((201,438,225,460),fill=accent,width=5)
        for y in (409,426,443):
            draw.line((250,y,323,y),fill=pale,width=3)
    elif category == "growth":
        for i,height in enumerate((40,72,110,165)):
            x=126+i*59
            draw.rounded_rectangle((x,474-height,x+37,474),radius=7,
                                   fill=(14,49,65),outline=pale,width=3)
        draw.line(((131,408),(207,381),(282,328),(358,299)),
                  fill=accent,width=6,joint="curve")
    else:
        draw.rounded_rectangle((128,360,340,468),radius=17,
                               fill=(14,48,63),outline=pale,width=4)
        draw.polygon([(118,362),(235,274),(350,362)],outline=accent)
        draw.rounded_rectangle((216,411,251,468),radius=6,fill=pale)


def ensure_responsive_variants(png_path):
    """Create ONLY missing WebP derivatives from the existing approved 1200x630 PNG.

    Re-running is idempotent. Do not re-render artwork, change the PNG, or
    overwrite any previously reviewed WebP asset.
    """
    png_path = Path(png_path)
    if not png_path.is_file():
        raise FileNotFoundError("Published source cover is missing: " + str(png_path))
    full = png_path.with_suffix(".webp")
    small = png_path.with_name(png_path.stem + "-640.webp")
    requested = [(full, (1200, 630), 87), (small, (640, 336), 85)]
    missing = [(target, size, quality) for target, size, quality in requested if not target.exists()]
    if not missing:
        return []
    created = []
    with Image.open(png_path) as source:
        if source.format != "PNG" or source.size != SIZE:
            raise ValueError("Approved source PNG must remain 1200x630: " + str(png_path))
        pixels = source.convert("RGB")
        for target, size, quality in missing:
            frame = pixels if size == SIZE else pixels.resize(size, Image.Resampling.LANCZOS)
            temp = target.with_name(target.name + ".tmp")
            try:
                frame.save(temp, format="WEBP", quality=quality, method=6)
                with Image.open(temp) as check:
                    if check.format != "WEBP" or check.size != size:
                        raise ValueError("Responsive image output invalid: " + str(target))
                os.replace(temp, target)
                created.append(target.name)
            finally:
                if temp.exists():
                    temp.unlink()
    if created:
        print("RESPONSIVE COVER BACKFILL:", png_path.name, ", ".join(created))
    return created

# Reserve disjoint design zones for the subject artwork and the headline.
TITLE_RIGHT = 1080
TITLE_LEFT = 405
TITLE_TOP = 205
TITLE_BOTTOM = 508


def fit_headline(draw, headline, fontpath):
    """Use the actual shaped glyph boxes, not estimated font heights."""
    for size in range(76, 37, -2):
        font = get_font(fontpath, size)
        try:
            lines = wrap_title(draw, headline, font, TITLE_RIGHT - TITLE_LEFT)
        except ValueError:
            continue
        if len(lines) > 4:
            continue
        boxes = [draw.textbbox((0, 0), line, font=font, anchor="rt", **RTL_KW)
                 for line in lines]
        heights = [box[3] - box[1] for box in boxes]
        gap = max(10, round(size * .20))
        total = sum(heights) + gap * (len(lines) - 1)
        if total > TITLE_BOTTOM - TITLE_TOP or any(box[0] + TITLE_RIGHT < TITLE_LEFT for box in boxes):
            continue
        y = TITLE_TOP + (TITLE_BOTTOM - TITLE_TOP - total) // 2
        positions = []
        for box, height in zip(boxes, heights):
            row_y = y - box[1]
            actual = (box[0] + TITLE_RIGHT, box[1] + row_y, box[2] + TITLE_RIGHT, box[3] + row_y)
            if not (TITLE_LEFT <= actual[0] <= actual[2] <= TITLE_RIGHT + 2 and
                    TITLE_TOP <= actual[1] <= actual[3] <= TITLE_BOTTOM):
                break
            positions.append((TITLE_RIGHT, row_y, actual))
            y += height + gap
        if len(positions) == len(lines):
            return font, lines, positions
    raise ValueError("Cover headline cannot fit in reserved title zone")


def generate(meta, overwrite=False):
    require_raqm()
    name = str(meta["slug"])
    if meta.get("image") != name + ".png":
        raise ValueError("Cover path does not match the published slug: " + name)
    target = IMAGES / (name + ".png")
    if target.exists() and not overwrite:
        # The PNG might be pre-approved and already present while WebP variants are missing.
        # Encode only missing variants; never repaint or replace published source artwork.
        ensure_responsive_variants(target)
        return False

    accent, tint = color_category(meta)
    canvas = Image.new("RGB", SIZE)
    draw = ImageDraw.Draw(canvas)
    # Lightweight branded gradient: deterministic and independently topic-specific.
    for y in range(SIZE[1]):
        r = y / (SIZE[1] - 1)
        draw.line((0,y,SIZE[0],y), fill=(int(6+7*r),int(25+16*r),int(46+16*r)))
    draw.ellipse((820,-310,1500,370), outline=tint, width=4)
    draw.ellipse((995,-155,1390,240), outline=tint, width=4)
    draw.rounded_rectangle((48,46,1152,581),radius=27,
                           outline=(37,78,99),width=2)
    draw.rounded_rectangle((78,75,1123,160),radius=13,fill=(16,47,63))
    draw_motif(draw,cover_topic(meta),accent)

    brand_text = "كن أونلاين | دليلك للتجارة الإلكترونية"
    label_text = "معلومات عملية تساعدك على اتخاذ قرار أفضل"
    headline = str(meta["title"]).strip()
    fontpath = font_file(brand_text + headline + label_text)
    brand = get_font(fontpath, 27)
    draw.text((1080,118), brand_text, font=brand,
              fill=(229,241,238),anchor="rm",**RTL_KW)
    draw.rounded_rectangle((1020,176,1080,183),radius=3,fill=accent)

    font, lines, positions = fit_headline(draw, headline, fontpath)
    for line, (x, y, _) in zip(lines, positions):
        draw.text((x,y),line,font=font,fill=(248,252,255),anchor="rt",**RTL_KW)

    label_font = get_font(fontpath, 25)
    draw.rounded_rectangle((760,531,1081,540),radius=4,fill=accent)
    draw.text((1080,559), label_text, font=label_font,
              fill=(184,207,219),anchor="rm",**RTL_KW)

    IMAGES.mkdir(parents=True,exist_ok=True)
    canvas.save(target,optimize=True)
    # Preserve the canonical PNG while providing lighter responsive WebP variants.
    canvas.save(target.with_suffix(".webp"),"WEBP",quality=87,method=6)
    smaller=canvas.resize((640,336),resample=Image.Resampling.LANCZOS)
    smaller.save(target.with_name(name+"-640.webp"),"WEBP",quality=85,method=6)
    with Image.open(target) as check:
        assert check.size == SIZE and check.format == "PNG"
    print("COVER READY:",target.relative_to(ROOT))
    return True

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebuild-published",action="store_true",
                        help="Rebuild ALL published covers; requires explicit invocation")
    args = parser.parse_args()
    if args.rebuild_published:
        items = json.loads(ARTICLES.read_text(encoding="utf-8"))
        if not isinstance(items,list) or not items:
            raise RuntimeError("Published article list is empty")
        for item in items:
            generate(item,overwrite=True)
        print("REBUILT",len(items),"PUBLISHED COVERS")
        return
    # Published PNGs remain the visual source of truth. Backfill only absent
    # derivatives under the existing approved one-article-per-day publisher path.
    # This never creates a new article or changes any metadata/lastmod.
    published = json.loads(ARTICLES.read_text(encoding="utf-8"))
    for entry in published:
        slug = str(entry["slug"])
        if entry.get("image") != slug + ".png":
            raise ValueError("Published image/slug mismatch: " + slug)
        ensure_responsive_variants(IMAGES / entry["image"])
    cairo_today = os.getenv("EDITORIAL_CAIRO_DATE") or datetime.now(
        ZoneInfo("Africa/Cairo")).date().isoformat()
    log_path = ROOT / "content" / "publication-log.json"
    logged = {entry["slug"] for entry in json.loads(log_path.read_text(encoding="utf-8"))}
    for item in sorted(APPROVED.glob("*.json")):
        meta = json.loads(item.read_text(encoding="utf-8"))
        if meta.get("approved") is True and meta.get("eligibleFrom","9999-12-31") <= cairo_today and meta["slug"] not in logged:
            generate(meta)
if __name__ == "__main__":
    main()
