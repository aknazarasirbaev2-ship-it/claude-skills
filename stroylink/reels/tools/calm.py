#!/usr/bin/env python3
"""calm.py - slow, relaxing reel: still photos with a gentle Ken Burns move, long cross-dissolves,
warm soft grade + bloom + vignette, calm music, a soft end card. No text over the rooms.

Usage: python3 calm.py spec.json out.mp4
spec: {"images": [...], "audio": "calm.mp3", "audio_start": 0.0, "step": 3.0, "xfade": 1.2,
       "last": 5.0, "end_card": {"text": "...", "subtext": "...", "seconds": 3.0},
       "moves": [[zoom0, zoom1, fx0, fy0, fx1, fy1], ...]}   (optional, per image)
Paths are relative to the spec file. Output: 1080x1920@30 H.264 High + AAC, about -14 LUFS.
"""
import json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
PRE = 1.25  # pre-scale for sub-pixel motion

DEFAULT_MOVES = [
    (1.00, 1.09, .50, .55, .50, .45),
    (1.08, 1.00, .45, .50, .55, .50),
    (1.00, 1.08, .60, .50, .45, .50),
    (1.07, 1.00, .50, .45, .50, .58),
    (1.00, 1.09, .42, .55, .55, .45),
    (1.00, 1.07, .50, .50, .50, .42),
]


def ease(x):  # easeInOutSine
    x = min(1.0, max(0.0, x)); return 0.5 - 0.5 * np.cos(np.pi * x)


def load(path):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    h, w = im.shape[:2]
    s = max(W / w, H / h) * PRE
    im = cv2.resize(im, (int(round(w * s)), int(round(h * s))), interpolation=cv2.INTER_LANCZOS4)
    f = im.astype(np.float32) / 255.0
    # warm, soft grade: tiny lift in the blacks, warm balance, gentle highlight roll-off
    f = f * 0.94 + 0.03
    f[..., 2] *= 1.035   # R (BGR order)
    f[..., 0] *= 0.955   # B
    gray = f.mean(2, keepdims=True)
    f = gray + (f - gray) * 0.92
    f = 1 - np.exp(-f * 2.1) * 1.0 if False else f
    # bloom: blurred highlights added back softly
    hi = np.clip(f - 0.62, 0, 1)
    bloom = cv2.GaussianBlur(hi, (0, 0), 38)
    f = np.clip(f + bloom * 0.9, 0, 1)
    return f


def frame(img, mv, p, vign):
    z0, z1, x0, y0, x1, y1 = mv
    e = ease(p)
    z = z0 + (z1 - z0) * e
    fx, fy = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e
    ih, iw = img.shape[:2]
    sc = (iw / PRE / W) if False else 1.0
    s = z  # output = crop of size (W/z*? ) from pre-scaled image
    cw, ch = W * PRE / z, H * PRE / z
    cx = min(max(fx * iw, cw / 2), iw - cw / 2)
    cy = min(max(fy * ih, ch / 2), ih - ch / 2)
    sx = W / cw
    M = np.array([[sx, 0, -(cx - cw / 2) * sx], [0, sx, -(cy - ch / 2) * sx]], np.float32)
    out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return out * vign


def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    return (1 - 0.22 * np.clip(d - 0.35, 0, 1) ** 1.6)[..., None]


def font(name, size):
    return ImageFont.truetype(os.path.join(HERE, "fonts", name), size)


def tracked(draw, xy_center, text, f, fill, track=0):
    widths = [draw.textlength(ch, font=f) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x = xy_center[0] - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, xy_center[1]), ch, font=f, fill=fill, anchor="lm")
        x += w + track


def end_layer(ec, t):
    """soft white text that fades in and rises a few pixels; returns (RGBA float layer)"""
    a = ease(t / 0.9)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rise = (1 - a) * 22
    cy = (220 + H - 420) // 2 + 20
    tracked(d, (W / 2, cy - 36 + rise), ec["text"], font("Manrope-800.ttf", 66), (255, 255, 255, int(255 * a)), 3)
    if ec.get("subtext"):
        a2 = ease((t - 0.35) / 0.9)
        # thin line between
        d.line((W / 2 - 60, cy + 22, W / 2 + 60, cy + 22), fill=(255, 255, 255, int(200 * a2)), width=2)
        tracked(d, (W / 2, cy + 78 + (1 - a2) * 18), ec["subtext"], font("Manrope-500.ttf", 32), (255, 255, 255, int(235 * a2)), 4)
    sh = lay.filter(ImageFilter.GaussianBlur(14))
    sa = sh.getchannel("A").point(lambda v: int(v * 0.55))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow.putalpha(sa)
    shadow.alpha_composite(lay)
    return np.asarray(shadow, np.float32) / 255.0


def main():
    spec_path, out = sys.argv[1:3]
    base = os.path.dirname(os.path.abspath(spec_path))
    spec = json.load(open(spec_path, encoding="utf-8"))
    imgs = [load(os.path.join(base, p)) for p in spec["images"]]
    n = len(imgs)
    step, xf, last = spec.get("step", 3.0), spec.get("xfade", 1.2), spec.get("last", 5.0)
    moves = spec.get("moves") or DEFAULT_MOVES
    starts = [i * step for i in range(n)]
    lens = [step + xf] * (n - 1) + [last]
    total = starts[-1] + last
    ec = spec.get("end_card")
    ec_start = total - ec["seconds"] if ec else None
    vign = vignette()
    nfr = int(round(total * FPS))
    a_start = spec.get("audio_start", 0.0)
    afilter = (f"atrim=start={a_start}:duration={total + 0.2:.3f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.6,"
               f"afade=t=out:st={total - 2.6:.3f}:d=2.6,loudnorm=I=-14:TP=-1.5:LRA=7")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", os.path.join(base, spec["audio"]), "-af", afilter,
                           "-map", "0:v", "-map", "1:a", "-vf", "unsharp=5:5:0.3:5:5:0,format=yuv420p",
                           "-c:v", "libx264", "-preset", "slow", "-tune", "film", "-profile:v", "high", "-level:v", "4.2",
                           "-b:v", "16M", "-maxrate", "20M", "-bufsize", "32M", "-g", "30", "-keyint_min", "30",
                           "-sc_threshold", "0", "-bf", "2",
                           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                           "-r", str(FPS), "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
                           "-movflags", "+faststart", "-t", f"{total:.3f}", out], stdin=subprocess.PIPE)
    rng = np.random.default_rng(7)
    for fr in range(nfr):
        t = fr / FPS
        # which images are visible at t
        acc = None
        for i in range(n):
            s, L = starts[i], lens[i]
            if t < s or t >= s + L + 1e-6:
                continue
            lt = t - s
            f = frame(imgs[i], moves[i % len(moves)], lt / L, vign)
            if i > 0 and lt < xf:
                al = ease(lt / xf)
            else:
                al = 1.0
            if t < 0.25 and i == 0:
                al = 0.55 + 0.45 * ease(t / 0.25)  # tiny soft open, the room is already visible
            acc = f * al if acc is None else acc * (1 - al) + f * al
        if acc is None:
            acc = np.zeros((H, W, 3), np.float32)
        if ec and t >= ec_start:
            k = ease((t - ec_start) / 0.8)
            acc = acc * (1 - 0.38 * k)           # gentle dim under the text, no dark box
            lay = end_layer(ec, t - ec_start)
            acc = acc * (1 - lay[..., 3:4]) + lay[..., [2, 1, 0]] * lay[..., 3:4]
        # fine film grain, very light
        acc = acc + rng.normal(0, 0.006, acc.shape[:2])[..., None].astype(np.float32)
        rgb = np.clip(acc[..., ::-1] * 255.0 + 0.5, 0, 255).astype(np.uint8)
        ff.stdin.write(rgb.tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")
    print("Done:", out, f"{total:.2f}s")


if __name__ == "__main__":
    main()
