#!/usr/bin/env python3
"""StroyLink business card 90x50 mm + 2 mm bleed, 600 dpi. Usage: make_card.py FONT_DIR SITE"""
import sys, qrcode
from PIL import Image, ImageDraw, ImageFont

FD, SITE = sys.argv[1], sys.argv[2]
DPI = 600; mm = DPI / 25.4
BLEED = 2
W, H = round((90 + 2 * BLEED) * mm), round((50 + 2 * BLEED) * mm)
SAFE = round((BLEED + 5) * mm)          # 5 mm inside the trim line
DARK, PEACH, BG, ACC, GREY = (19, 29, 36), (248, 207, 160), (245, 238, 232), (63, 90, 118), (110, 118, 126)
F = lambda w, s: ImageFont.truetype(f"{FD}/Manrope-{w}.ttf", round(s * mm))
WA = "+7 747 202 39 69"; IG = "@stroy.ling"


def logo_mark(d, x, y, size, bg=DARK, fg=PEACH):
    """the site's favicon mark (32-unit grid) scaled to `size` px."""
    k = size / 32; P = lambda a, b: (x + a * k, y + b * k); sw = round(2.8 * k)
    d.rounded_rectangle([x, y, x + size, y + size], radius=8 * k, fill=bg)
    d.line([P(7, 21.5), P(16, 9), P(25, 21.5)], fill=fg, width=sw, joint="curve")
    d.line([P(11.5, 21.5), P(20.5, 21.5)], fill=fg, width=sw)
    for a, b in [(7, 21.5), (25, 21.5), (16, 9), (11.5, 21.5), (20.5, 21.5)]:
        cx, cy = P(a, b); d.ellipse([cx - sw / 2, cy - sw / 2, cx + sw / 2, cy + sw / 2], fill=fg)
    cx, cy = P(16, 17); d.ellipse([cx - 2 * k, cy - 2 * k, cx + 2 * k, cy + 2 * k], fill=fg)


def front():
    im = Image.new("RGB", (W, H), DARK); d = ImageDraw.Draw(im)
    size = round(16 * mm)
    f = F(800, 9.2); word = "StroyLink"
    tw = d.textlength("Stroy", font=f) + d.textlength("Link", font=f)
    gap = round(3.5 * mm); total = size + gap + tw
    x0 = (W - total) / 2; y0 = H / 2 - size / 2 - 3 * mm
    logo_mark(d, x0, y0, size, bg=(30, 44, 54))
    tx = x0 + size + gap; ty = y0 + size / 2
    d.text((tx, ty), "Stroy", font=f, fill="white", anchor="lm")
    d.text((tx + d.textlength("Stroy", font=f), ty), "Link", font=f, fill=PEACH, anchor="lm")
    d.text((W / 2, y0 + size + 6.5 * mm), "РЕМОНТ КВАРТИР В АЛМАТЫ", font=F(700, 2.6), fill=(190, 198, 205), anchor="mm")
    d.text((W / 2, y0 + size + 10.5 * mm), "подбор проверенных мастеров", font=F(500, 2.5), fill=(150, 160, 168), anchor="mm")
    return im


def icon(d, kind, x, y, s):
    """small round badge with a simple glyph."""
    d.ellipse([x, y, x + s, y + s], fill=DARK)
    c = (x + s / 2, y + s / 2); lw = max(2, round(s * 0.08)); r = s * 0.26
    if kind == "wa":   # speech bubble with tail
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=PEACH, width=lw)
        d.polygon([(c[0] - r * 0.95, c[1] + r * 0.45), (c[0] - r * 1.15, c[1] + r * 1.15), (c[0] - r * 0.35, c[1] + r * 0.9)], fill=PEACH)
        for k in (-1, 0, 1):  # chat dots
            dx = c[0] + k * r * 0.45; dr = lw * 0.75
            d.ellipse([dx - dr, c[1] - dr, dx + dr, c[1] + dr], fill=PEACH)
    elif kind == "web":  # globe
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=PEACH, width=lw)
        d.ellipse([c[0] - r * 0.45, c[1] - r, c[0] + r * 0.45, c[1] + r], outline=PEACH, width=lw)
        d.line([c[0] - r, c[1], c[0] + r, c[1]], fill=PEACH, width=lw)
    else:              # instagram
        q = r * 1.05
        d.rounded_rectangle([c[0] - q, c[1] - q, c[0] + q, c[1] + q], radius=q * 0.55, outline=PEACH, width=lw)
        d.ellipse([c[0] - q * 0.45, c[1] - q * 0.45, c[0] + q * 0.45, c[1] + q * 0.45], outline=PEACH, width=lw)
        d.ellipse([c[0] + q * 0.5, c[1] - q * 0.72, c[0] + q * 0.72, c[1] - q * 0.5], fill=PEACH)


def back():
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    # thin peach strip on the left edge (into the bleed)
    d.rectangle([0, 0, round((BLEED + 2.2) * mm), H], fill=DARK)
    x = SAFE + round(1 * mm)
    logo_mark(d, x, SAFE, round(7 * mm))
    f = F(800, 4.2)
    d.text((x + 9 * mm, SAFE + 3.5 * mm), "Stroy", font=f, fill=DARK, anchor="lm")
    d.text((x + 9 * mm + d.textlength("Stroy", font=f), SAFE + 3.5 * mm), "Link", font=f, fill=ACC, anchor="lm")
    rows = [("wa", "WhatsApp", WA), ("web", "Сайт", SITE), ("ig", "Instagram", IG)]
    s = round(5.2 * mm); y = SAFE + round(12 * mm)
    for kind, lab, val in rows:
        icon(d, kind, x, y, s)
        d.text((x + s + 2.4 * mm, y + s * 0.30), lab, font=F(500, 1.9), fill=GREY, anchor="lm")
        vf = F(700, 3.0)
        while d.textlength(val, font=vf) > W - SAFE - round(22 * mm) - (x + s + 2.4 * mm) and vf.size > 20:
            vf = ImageFont.truetype(vf.path, vf.size - 4)
        d.text((x + s + 2.4 * mm, y + s * 0.78), val, font=vf, fill=DARK, anchor="lm")
        y += round(7.6 * mm)
    # WhatsApp QR on the right
    q = qrcode.QRCode(border=0, box_size=10, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data("https://wa.me/77472023969"); q.make(fit=True)
    qs = round(17 * mm)
    qi = q.make_image(fill_color=DARK, back_color=BG).convert("RGB").resize((qs, qs), Image.NEAREST)
    qx, qy = W - SAFE - qs, H - SAFE - qs - round(3.5 * mm)
    im.paste(qi, (qx, qy))
    d.text((qx + qs / 2, qy + qs + 2.2 * mm), "Написать в WhatsApp", font=F(600 if False else 500, 1.7), fill=GREY, anchor="mm")
    return im


fr, bk = front(), back()
for name, im in [("front", fr), ("back", bk)]:
    im.save(f"stroylink_card_{name}.png", dpi=(DPI, DPI))
fr.save("stroylink_card_print.pdf", resolution=DPI, save_all=True, append_images=[bk])
# preview with trim box
tb = round(BLEED * mm)
pv = Image.new("RGB", (2 * (W - 2 * tb) + 80, H - 2 * tb + 40), (220, 220, 220))
pv.paste(fr.crop((tb, tb, W - tb, H - tb)), (20, 20)); pv.paste(bk.crop((tb, tb, W - tb, H - tb)), (W - 2 * tb + 60, 20))
pv.save("stroylink_card_preview.png")
print(W, H)
