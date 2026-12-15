#!/usr/bin/env python3
"""Impose the card onto A4 for duplex home/office printing: page 1 = 10 fronts, page 2 = 10 backs.
The grid is centred on the page, so the backs line up with the fronts whichever edge the sheet is flipped on.
Cards are 90x50 mm with 2 mm bleed and a 4 mm gap between them; crop marks sit in the outer margin."""
from PIL import Image, ImageDraw

DPI = 600; mm = DPI / 25.4
PW, PH = round(210 * mm), round(297 * mm)
CW, CH, BLEED, GAP, COLS, ROWS = 90, 50, 2, 4, 2, 5
gw, gh = COLS * CW + (COLS - 1) * GAP, ROWS * CH + (ROWS - 1) * GAP
x0, y0 = (210 - gw) / 2, (297 - gh) / 2          # trim box of the grid, mm

xs = [x0 + c * (CW + GAP) for c in range(COLS)]
ys = [y0 + r * (CH + GAP) for r in range(ROWS)]
cut_x = sorted({v for x in xs for v in (x, x + CW)})
cut_y = sorted({v for y in ys for v in (y, y + CH)})


def sheet(card_png):
    card = Image.open(card_png).convert("RGB")
    page = Image.new("RGB", (PW, PH), "white"); d = ImageDraw.Draw(page)
    for x in xs:
        for y in ys:
            page.paste(card, (round((x - BLEED) * mm), round((y - BLEED) * mm)))
    lw = max(1, round(0.15 * mm)); k = (40, 40, 40)
    m_out = 3      # marks run from 3 mm off the page edge up to 2 mm before the bleed
    for cx in cut_x:
        X = round(cx * mm)
        d.line([X, round(m_out * mm), X, round((y0 - BLEED - 2) * mm)], fill=k, width=lw)
        d.line([X, round((y0 + gh + BLEED + 2) * mm), X, round((297 - m_out) * mm)], fill=k, width=lw)
    for cy in cut_y:
        Y = round(cy * mm)
        d.line([round(m_out * mm), Y, round((x0 - BLEED - 2) * mm), Y], fill=k, width=lw)
        d.line([round((x0 + gw + BLEED + 2) * mm), Y, round((210 - m_out) * mm), Y], fill=k, width=lw)
    return page


front, back = sheet("stroylink_card_front.png"), sheet("stroylink_card_back.png")
front.save("stroylink_cards_A4_duplex.pdf", resolution=DPI, save_all=True, append_images=[back])
front.save("stroylink_cards_A4_1_front.pdf", resolution=DPI)
back.save("stroylink_cards_A4_2_back.pdf", resolution=DPI)
pv = Image.new("RGB", (2 * 620 + 60, 877 + 40), (210, 210, 210))
pv.paste(front.resize((620, 877)), (20, 20)); pv.paste(back.resize((620, 877)), (660, 20))
pv.save("stroylink_cards_A4_preview.png")
print("grid", gw, gh, "margins", round(x0, 1), round(y0, 1))
