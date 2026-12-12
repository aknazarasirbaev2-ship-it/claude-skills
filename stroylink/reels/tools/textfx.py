#!/usr/bin/env python3
"""Animated captions for vertical reels (1080x1920), drawn with Pillow frame by frame.

Effects (entrance; the caption then stays still until it is replaced):
  pop      whole caption springs in (scale 0.7 -> 1.06 -> 1, easeOutBack)
  apple    letters appear one by one from blur + small lift (Apple keynote style)
  slam     words land one by one from big + blurred to normal size
  wipe     box grows from the centre, then the text rises inside it (masked)
  karaoke  all words visible, an accent box jumps from word to word
  rise     each line slides up from behind an invisible edge, staggered

Library use:  frame = render(caption_spec, t)  -> RGBA 1080x1920 (transparent)
CLI preview:  python3 textfx.py preview out.mp4 bg1.png bg2.png ...
"""
import math, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "fonts")
SAFE_TOP, SAFE_BOTTOM, SIDE = 220, 420, 80

STYLES = {
    # clean editorial look: white text, soft shadow, no dark box
    "hook":   dict(size=78, color=(255, 255, 255), box=None, pad=(10, 8), radius=0, font="Montserrat-Italic-900.ttf"),
    "step":   dict(size=60, color=(255, 255, 255), box=None, pad=(10, 8), radius=0, font="Montserrat-900.ttf"),
    "plain":  dict(size=46, color=(255, 255, 255), box=None, pad=(10, 8), radius=0, font="Montserrat-900.ttf"),
    # small yellow pill for labels like "РЕАЛЬНОСТЬ"
    "accent": dict(size=50, color=(20, 20, 20), box=(255, 205, 0, 250), pad=(28, 14), radius=22, font="Montserrat-900.ttf"),
    # red "warning" pill for red-flag stamps
    "flag":   dict(size=52, color=(255, 255, 255), box=(226, 32, 40, 252), pad=(30, 16), radius=20, font="Montserrat-900.ttf"),
    # green "checked" pill for checklist stamps
    "ok":     dict(size=52, color=(255, 255, 255), box=(22, 163, 90, 252), pad=(30, 16), radius=20, font="Montserrat-900.ttf"),
    "pill":   dict(size=50, color=(20, 20, 20), box=(255, 255, 255, 240), pad=(28, 14), radius=22, font="Montserrat-900.ttf"),
}
ACCENT = (255, 205, 0, 250)


# ---------------- easing ----------------
def clamp(x): return max(0.0, min(1.0, x))
def out_quint(x): x = clamp(x); return 1 - (1 - x) ** 5
def out_cubic(x): x = clamp(x); return 1 - (1 - x) ** 3
def in_out_cubic(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def out_back(x, s=1.9): x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


_font_cache = {}
def font(name, size):
    path = name if os.path.isabs(name) else os.path.join(FONT_DIR, name)
    k = (path, size)
    if k not in _font_cache:
        _font_cache[k] = ImageFont.truetype(path, size)
    return _font_cache[k]


# ---------------- layout ----------------
def balanced(words, f, limit, max_lines):
    """Fewest lines that fit, then the most even widths (no lonely short first line)."""
    from itertools import combinations
    n = len(words)
    for k in range(1, min(max_lines, n) + 1):
        best = None
        for cuts in combinations(range(1, n), k - 1):
            idx = (0,) + cuts + (n,)
            ls = [words[idx[i]:idx[i + 1]] for i in range(k)]
            ws = [f.getlength(" ".join(l)) for l in ls]
            if max(ws) > limit:
                continue
            score = max(ws) - min(ws) * 0.5
            if best is None or score < best[0]:
                best = (score, ls)
        if best:
            return best[1]
    return None


def layout(text, st, max_w=W - 2 * SIDE - 60, max_lines=3):
    """Greedy wrap, shrinking the size until it fits. Returns dict with words placed in box coords."""
    size = st["size"]
    padx, pady = st["pad"]
    while True:
        f = font(st["font"], size)
        space = f.getlength(" ")
        words_ = [w for w in text.split(" ") if w]
        lines = balanced(words_, f, max_w - 2 * padx, max_lines)
        if lines is None:
            lines = [[w] for w in words_]
        widest = max(f.getlength(" ".join(l)) for l in lines)
        if (len(lines) <= max_lines and widest <= max_w - 2 * padx) or size < 40:
            break
        size -= 4
    asc = -f.getbbox("Н", anchor="ls")[1]
    pitch = int(size * 1.12)
    desc = int(size * 0.22)
    text_h = asc + (len(lines) - 1) * pitch + desc
    box_w = int(widest + 2 * padx)
    box_h = int(text_h + 2 * pady)
    words = []
    for li, l in enumerate(lines):
        lw = f.getlength(" ".join(l))
        x = (box_w - lw) / 2
        base = pady + asc + li * pitch
        for w in l:
            ww = f.getlength(w)
            words.append(dict(text=w, x=x, base=base, w=ww, line=li))
            x += ww + space
    return dict(font=f, size=size, asc=asc, pitch=pitch, box=(box_w, box_h), words=words, lines=len(lines))


def place(lay, position):
    bw, bh = lay["box"]
    x = (W - bw) // 2
    if position == "top":
        y = SAFE_TOP + 20
    elif position == "bottom":
        y = H - SAFE_BOTTOM - bh - 20
    else:
        y = (SAFE_TOP + H - SAFE_BOTTOM) // 2 - bh // 2
    return x, y


# ---------------- drawing helpers ----------------
def draw_box(img, x0, y0, x1, y1, radius, fill, shadow=True):
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 10, x1, y1 + 10), radius, fill=(0, 0, 0, int(110 * fill[3] / 255)))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(img).rounded_rectangle((x0, y0, x1, y1), min(radius, (x1 - x0) // 2, (y1 - y0) // 2), fill=fill)


def glyph(text, f, color, alpha=1.0, blur=0.0, glow=False):
    """Text on its own transparent tile; returns (tile, offset_x, offset_y_of_baseline)."""
    m = int(f.size * 0.45 + blur * 3)
    tw = int(f.getlength(text)) + 2 * m
    th = int(f.size * 1.5) + 2 * m
    tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    base = m + int(f.size * 1.05)
    if glow:
        g = Image.new("RGBA", tile.size, (0, 0, 0, 0))
        sw = max(3, f.size // 14)
        ImageDraw.Draw(g).text((m, base + 3), text, font=f, fill=(0, 0, 0, 175), anchor="ls", stroke_width=sw, stroke_fill=(0, 0, 0, 175))
        tile.alpha_composite(g.filter(ImageFilter.GaussianBlur(max(6, f.size // 9))))
        d = ImageDraw.Draw(tile)
    d.text((m, base), text, font=f, fill=tuple(color) + (255,), anchor="ls")
    if blur > 0.3:
        tile = tile.filter(ImageFilter.GaussianBlur(blur))
    if alpha < 1:
        a = tile.getchannel("A").point(lambda v: int(v * clamp(alpha)))
        tile.putalpha(a)
    return tile, m, base


def paste_scaled(dst, tile, cx, cy, scale):
    if scale <= 0.02:
        return
    if abs(scale - 1) > 1e-3:
        tile = tile.resize((max(1, int(tile.width * scale)), max(1, int(tile.height * scale))), Image.BICUBIC)
    dst.alpha_composite(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)))


# ---------------- effects ----------------
def render(spec, t):
    """spec: dict(text, style, position, effect). t: seconds since caption start. Returns RGBA canvas."""
    st = STYLES[spec.get("style", "step")]
    lay = spec.get("_lay") or layout(spec["text"], st)
    spec["_lay"] = lay
    eff = spec.get("effect", "pop")
    f, (bw, bh) = lay["font"], lay["box"]
    X, Y = place(lay, spec.get("position", "center"))
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow = st["box"] is None
    color = st["color"]

    # the static, finished caption on its own layer (used by several effects)
    def full_layer(text_alpha=1.0, box_alpha=1.0, words_visible=None):
        L = Image.new("RGBA", (bw + 80, bh + 80), (0, 0, 0, 0))
        if st["box"] and box_alpha > 0:
            fill = st["box"][:3] + (int(st["box"][3] * box_alpha),)
            draw_box(L, 40, 40, 40 + bw, 40 + bh, st["radius"], fill)
        for i, w in enumerate(lay["words"]):
            if words_visible is not None and i not in words_visible:
                continue
            tile, m, base = glyph(w["text"], f, color, text_alpha, glow=glow)
            L.alpha_composite(tile, (int(40 + w["x"] - m), int(40 + w["base"] - base)))
        return L

    if eff == "pop":
        p = t / 0.42
        sc = 0.7 + 0.3 * out_back(p)
        a = clamp(t / 0.12)
        L = full_layer(a, a)
        paste_scaled(canvas, L, X + bw / 2, Y + bh / 2, sc)

    elif eff == "slam":
        step, d = 0.09, 0.26
        n = len(lay["words"])
        box_a = clamp(t / 0.15)
        if st["box"]:
            fill = st["box"][:3] + (int(st["box"][3] * box_a),)
            draw_box(canvas, X, Y, X + bw, Y + bh, st["radius"], fill)
        for i, w in enumerate(lay["words"]):
            p = (t - i * step) / d
            if p <= 0:
                continue
            e = out_cubic(p)
            tile, m, base = glyph(w["text"], f, color, alpha=clamp(p * 2.5), blur=(1 - e) * 6, glow=glow)
            cx = X + w["x"] + w["w"] / 2
            cy = Y + w["base"] - lay["asc"] / 2
            # tile centre vs glyph centre
            tcx = m + w["w"] / 2; tcy = base - lay["asc"] / 2
            sc = 1.7 - 0.7 * e
            tile2 = tile.resize((max(1, int(tile.width * sc)), max(1, int(tile.height * sc))), Image.BICUBIC) if abs(sc - 1) > 1e-3 else tile
            canvas.alpha_composite(tile2, (int(cx - tcx * sc), int(cy - tcy * sc)))

    elif eff == "apple":
        step, d = 0.028, 0.38
        box_a = out_cubic(t / 0.2)
        if st["box"]:
            fill = st["box"][:3] + (int(st["box"][3] * box_a),)
            draw_box(canvas, X, Y, X + bw, Y + bh, st["radius"], fill)
        k = 0
        for w in lay["words"]:
            for ci, ch in enumerate(w["text"]):
                p = (t - 0.06 - k * step) / d
                k += 1
                if p <= 0:
                    continue
                e = out_quint(p)
                tile, m, base = glyph(ch, f, color, alpha=clamp(p * 1.6), blur=(1 - e) * 9, glow=glow)
                x = X + w["x"] + f.getlength(w["text"][:ci])
                y = Y + w["base"] + (1 - e) * 34
                canvas.alpha_composite(tile, (int(x - m), int(y - base)))
            k += 1  # small gap between words

    elif eff == "stamp":
        # hard "stamp" hit: big -> normal with overshoot shake, tilted a few degrees
        p = clamp(t / 0.16)
        sc = 2.1 - 1.1 * out_cubic(p)
        shake = math.sin(t * 60) * 7 * max(0.0, 1 - t / 0.28) if t > 0.16 else 0.0
        a = clamp(t / 0.06)
        L = full_layer(a, a)
        L = L.rotate(spec.get("tilt", 3.5) + shake * 0.15, resample=Image.BICUBIC, expand=True)
        paste_scaled(canvas, L, X + bw / 2 + shake, Y + bh / 2 + (shake * 0.6), sc)

    elif eff == "wipe":
        p1 = in_out_cubic(t / 0.28)
        cx = X + bw / 2
        hw = bw / 2 * p1
        if st["box"]:
            draw_box(canvas, int(cx - hw), Y, int(cx + hw), Y + bh, st["radius"], st["box"])
        L = full_layer(1.0, 0.0)
        p2 = out_quint((t - 0.16) / 0.42)
        dy = (1 - p2) * (bh * 0.75)
        # mask = the box rectangle, text slides up inside it
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.alpha_composite(L, (X - 40, int(Y - 40 + dy)))
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).rectangle((int(cx - hw), Y, int(cx + hw), Y + bh), fill=255)
        layer.putalpha(Image.composite(layer.getchannel("A"), Image.new("L", (W, H), 0), mask))
        canvas.alpha_composite(layer)

    elif eff == "karaoke":
        n = len(lay["words"])
        step = spec.get("word_step", 0.32)
        a = clamp(t / 0.12)
        if st["box"]:
            fill = st["box"][:3] + (int(st["box"][3] * a),)
            draw_box(canvas, X, Y, X + bw, Y + bh, st["radius"], fill)
        i = min(n - 1, int(t / step))
        p = out_back((t - i * step) / 0.16, 1.4)
        w = lay["words"][i]
        prev = lay["words"][i - 1] if i > 0 else w
        # accent pill slides from previous word to current word
        x0 = prev["x"] + (w["x"] - prev["x"]) * p
        wd = prev["w"] + (w["w"] - prev["w"]) * p
        yb = prev["base"] + (w["base"] - prev["base"]) * p
        pad = 10
        draw_box(canvas, int(X + x0 - pad), int(Y + yb - lay["asc"] - pad), int(X + x0 + wd + pad),
                 int(Y + yb + lay["size"] * 0.16 + pad), 14, ACCENT[:3] + (int(250 * a),), shadow=False)
        for j, ww in enumerate(lay["words"]):
            col = (20, 20, 20) if j == i else color
            tile, m, base = glyph(ww["text"], f, col, a, glow=glow)
            canvas.alpha_composite(tile, (int(X + ww["x"] - m), int(Y + ww["base"] - base)))

    elif eff == "rise":
        a_box = out_cubic(t / 0.2)
        if st["box"]:
            fill = st["box"][:3] + (int(st["box"][3] * a_box),)
            draw_box(canvas, X, Y, X + bw, Y + bh, st["radius"], fill)
        for li in range(lay["lines"]):
            p = out_quint((t - 0.05 - li * 0.09) / 0.45)
            if p <= 0:
                continue
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            for w in [w for w in lay["words"] if w["line"] == li]:
                tile, m, base = glyph(w["text"], f, color, glow=glow)
                dy = (1 - p) * lay["pitch"] * 1.0
                layer.alpha_composite(tile, (int(X + w["x"] - m), int(Y + w["base"] - base + dy)))
            top = Y + w["base"] - lay["asc"] - 8
            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).rectangle((0, int(top - 30), W, int(Y + w["base"] + lay["size"] * 0.24)), fill=255)
            layer.putalpha(Image.composite(layer.getchannel("A"), Image.new("L", (W, H), 0), mask))
            canvas.alpha_composite(layer)
    else:
        raise ValueError(eff)

    # exit: quick fade + tiny drop in the last `out` seconds
    out = spec.get("out", 0.12)
    dur = spec.get("dur")
    if dur and t > dur - out:
        a = clamp((dur - t) / out)
        canvas.putalpha(canvas.getchannel("A").point(lambda v: int(v * a)))
    return canvas


# ---------------- preview ----------------
DEMO = [
    ("A · POP", dict(text="НЕ ВЕРИТСЯ, ЧТО ЭТО ТА ЖЕ КУХНЯ", style="hook", position="center", effect="pop")),
    ("B · APPLE (буква за буквой)", dict(text="НЕ ВЕРИТСЯ, ЧТО ЭТО ТА ЖЕ КУХНЯ", style="hook", position="center", effect="apple")),
    ("C · SLAM (слово за словом)", dict(text="ПРОШЛО 7 МЕСЯЦЕВ…", style="hook", position="bottom", effect="slam")),
    ("D · WIPE (шторка)", dict(text="РЕАЛЬНОСТЬ", style="accent", position="center", effect="wipe")),
    ("E · KARAOKE (подсветка слов)", dict(text="СРОКИ И СМЕТА — В ДОГОВОРЕ", style="hook", position="bottom", effect="karaoke", word_step=0.3)),
    ("F · RISE (строки снизу)", dict(text="ДЕМОНТАЖ ШТУКАТУРКА ПОКРАСКА", style="step", position="bottom", effect="rise")),
]


def preview(out, bgs, seg=2.0):
    tmp = tempfile.mkdtemp(prefix="tfx_")
    lab_f = font("Montserrat-900.ttf", 44)
    n = 0
    for k, (label, spec) in enumerate(DEMO):
        bg = Image.open(bgs[k % len(bgs)]).convert("RGBA").resize((W, H))
        spec = dict(spec, dur=seg)
        for fr in range(int(seg * FPS)):
            t = fr / FPS
            img = bg.copy()
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((40, 60, 40 + lab_f.getlength(label) + 48, 140), 20, fill=(255, 255, 255, 235))
            d.text((64, 118), label, font=lab_f, fill=(20, 20, 20), anchor="ls")
            img.alpha_composite(render(spec, max(0, t - 0.15)))
            img.convert("RGB").save(os.path.join(tmp, f"f{n:05d}.jpg"), quality=92)
            n += 1
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%05d.jpg"),
                    "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
    print("preview:", out)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "preview":
        preview(sys.argv[2], sys.argv[3:])
    else:
        print(__doc__)
