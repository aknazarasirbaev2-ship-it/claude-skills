#!/usr/bin/env python3
"""A4 partner one-pager for StroyLink (300 dpi PNG + PDF). Usage: python3 make_onepager.py FONT_DIR"""
import sys, urllib.parse
import qrcode
from PIL import Image, ImageDraw, ImageFont

FD = sys.argv[1]
W, H = 2480, 3508
M = 180
NAVY, YEL, INK, GREY, LIGHT = (14, 26, 43), (255, 205, 0), (22, 26, 33), (95, 104, 118), (244, 246, 249)
F = lambda w, s: ImageFont.truetype(f"{FD}/Montserrat-{w}.ttf", s)
img = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(img)


def wrap(text, font, maxw):
    lines, cur = [], ""
    for w in text.split(" "):
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]


def para(x, y, text, font, color, maxw, lh=1.35):
    for ln in wrap(text, font, maxw):
        d.text((x, y), ln, font=font, fill=color); y += int(font.size * lh)
    return y


# header band
d.rectangle([0, 0, W, 880], fill=NAVY)
d.text((M, 150), "STROY", font=F(900, 92), fill="white")
d.text((M + d.textlength("STROY", font=F(900, 92)), 150), "LINK", font=F(900, 92), fill=YEL)
d.text((W - M, 175), "Алматы · ремонт квартир", font=F(500, 52), fill=(185, 195, 210), anchor="ra")
y = para(M, 310, "Новые клиенты на ремонт — без затрат на рекламу", F(900, 128), "white", W - 2 * M, 1.12)
para(M, y + 40, "Приглашаем проверенные ремонтные компании Алматы стать партнёрами StroyLink",
     F(500, 60), (205, 213, 225), W - 2 * M)

# how it works
y = 970
d.text((M, y), "КАК ЭТО РАБОТАЕТ", font=F(900, 58), fill=GREY); y += 105
steps = [("Клиент оставляет заявку", "через наш Instagram и сайт: «хочу ремонт квартиры»."),
         ("Мы уточняем задачу", "площадь, тип ремонта, бюджет, сроки, адрес."),
         ("Передаём клиента вам", "не более чем 2–3 компаниям. Договор клиент заключает напрямую с\u00a0вами.")]
for i, (t, s) in enumerate(steps, 1):
    cx, cy = M + 70, y + 70
    d.ellipse([cx - 70, cy - 70, cx + 70, cy + 70], fill=YEL)
    d.text((cx, cy), str(i), font=F(900, 84), fill=NAVY, anchor="mm")
    d.text((M + 200, y), t, font=F(700, 64), fill=INK)
    y2 = para(M + 200, y + 88, s, F(500, 52), GREY, W - 2 * M - 200)
    y = max(y + 180, y2 + 20)

# two columns
y += 10
colw = (W - 2 * M - 80) // 2
cards = [("ЧТО ВЫ ПОЛУЧАЕТЕ", ["Первые заявки — бесплатно, без обязательств",
                               "Заявку видят 2–3 компании, а\u00a0не\u00a0десятки",
                               "Мы не вмешиваемся в ваши цены и работу",
                               "Бесплатные рилсы о ваших объектах в нашем Instagram"]),
         ("ЧТО ВАЖНО ДЛЯ НАС", ["Официальный договор с клиентом и гарантия",
                                "Реальное портфолио и отзывы",
                                "Ответ клиенту в течение рабочего\u00a0дня",
                                "Честная смета без «сюрпризов»"])]
top = y
heights = []
for k, (title, items) in enumerate(cards):
    x = M + k * (colw + 80)
    yy = top + 70
    yy += 110
    for it in items:
        yy = para(x + 110, yy, it, F(500, 46), INK, colw - 160) + 24
    heights.append(yy - top + 40)
hh = max(heights)
for k, (title, items) in enumerate(cards):
    x = M + k * (colw + 80)
    d.rounded_rectangle([x, top, x + colw, top + hh], radius=40, fill=LIGHT)
    d.text((x + 60, top + 70), title, font=F(900, 52), fill=NAVY)
    yy = top + 180
    for it in items:
        d.rounded_rectangle([x + 60, yy + 14, x + 84, yy + 38], radius=6, fill=YEL)
        yy = para(x + 110, yy, it, F(500, 46), INK, colw - 160) + 24
y = top + hh + 60

# contacts + QR
qsz = 400
wa_text = "Здравствуйте! Хотим стать партнёром StroyLink"
qrs = [("WhatsApp", "https://wa.me/77472023969?text=" + urllib.parse.quote(wa_text)),
       ("Instagram", "https://instagram.com/stroy.ling")]
d.text((M, y), "СВЯЖИТЕСЬ С НАМИ", font=F(900, 58), fill=GREY)
cy = y + 130
for lab, val in [("WhatsApp", "+7 747 202 39 69"), ("Instagram", "@stroy.ling"), ("E-mail", "stroyling12@gmail.com")]:
    d.text((M, cy), lab, font=F(500, 42), fill=GREY)
    d.text((M + 330, cy - 14), val, font=F(700, 62), fill=INK); cy += 110
d.text((M, cy + 30), "Ваш менеджер:", font=F(500, 46), fill=GREY)
d.line([M + 330, cy + 78, M + 1150, cy + 78], fill=(170, 178, 190), width=4)
for i, (lab, url) in enumerate(qrs):
    q = qrcode.QRCode(border=1, box_size=10, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(url); q.make(fit=True)
    qi = q.make_image(fill_color=NAVY, back_color="white").convert("RGB").resize((qsz, qsz), Image.NEAREST)
    x = W - M - qsz - i * (qsz + 60)
    img.paste(qi, (x, y + 120))
    d.text((x + qsz // 2, y + 120 + qsz + 20), lab, font=F(700, 50), fill=INK, anchor="ma")

# footer
d.rectangle([0, H - 150, W, H], fill=NAVY)
d.text((W // 2, H - 75), "StroyLink подбирает подрядчика — договор и работы напрямую между клиентом и компанией",
       font=F(500, 42), fill=(185, 195, 210), anchor="mm")
img.save("stroylink_partners_A4.png", dpi=(300, 300))
img.save("stroylink_partners_A4.pdf", resolution=300)
print("ok", y, cy)
