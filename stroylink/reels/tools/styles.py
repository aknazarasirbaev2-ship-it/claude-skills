#!/usr/bin/env python3
"""styles.py - seven different beat-synced photo-reel looks in one renderer (OpenCV + numpy).

Usage: python3 styles.py spec.json out.mp4        (captions are burned afterwards with fxburn.py)

spec = {"bpm": 130.03, "audio": "t.mp3", "audio_start": 44.33, "fade_out": 0.8,
        "segments": [ {"kind": ..., "beats": n, ...}, ... ]}
Paths are relative to the spec file. Every cut and punch lands exactly on a beat of `bpm`
(audio_start must be a downbeat of the track). Segment kinds:
  real   : full-frame finished room, zoom punch on every beat (imgs: 1 image, or a list = one per beat)
  warn   : darkened red "problem" look with glitch + scanlines (countdown items)
  mosaic : a 4x6 tile grid flips the room in piece by piece (reveal = beats used to build)
  slide  : before/after slider; the rough "before" is wiped away by the real room
  stack  : photos slam onto a dark table as tilted polaroids, one per beat; the last one fills the frame
  strip  : three vertical film strips scroll in opposite directions and pulse on the beat
  duo    : duotone pop-art flashes, a new colour pair every `step` beats (use half beats for slow tracks)
  dim    : blurred dark room, a calm stage for kinetic lyrics
  tail   : slow push on the finished room (end card is drawn by fxburn.py)
"""
import json, math, os, subprocess, sys
import cv2, numpy as np

W, H, FPS = 1080, 1920, 30
PRE = 1.18
rng = np.random.default_rng(11)


# ------------------------------------------------------------------ helpers
def load(path):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    h, w = im.shape[:2]
    s = max(W / w, H / h) * PRE
    return cv2.resize(im, (int(round(w * s)), int(round(h * s))), interpolation=cv2.INTER_LANCZOS4)


def view(im, z=1.0, fx=.5, fy=.5):
    ih, iw = im.shape[:2]
    cw, ch = W * PRE / z, H * PRE / z
    cx = min(max(fx * iw, cw / 2), iw - cw / 2)
    cy = min(max(fy * ih, ch / 2), ih - ch / 2)
    sx = W / cw
    M = np.float32([[sx, 0, -(cx - cw / 2) * sx], [0, sx, -(cy - ch / 2) * sx]])
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def ease_out(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def ease_io(x): x = min(1, max(0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)


def desat(im, k):
    g = cv2.cvtColor(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    return cv2.addWeighted(im, k, g, 1 - k, 0)


def tint(im, bgr, a):
    return cv2.addWeighted(im, 1 - a, np.full_like(im, bgr), a, 0)


def white(im, a):
    return cv2.addWeighted(im, 1 - a, np.full_like(im, 255), a, 0) if a > 0.01 else im


def split(im, dx):
    if dx == 0: return im
    out = im.copy()
    out[..., 0] = np.roll(im[..., 0], dx, 1)
    out[..., 2] = np.roll(im[..., 2], -dx, 1)
    return out


def scan(im, a=0.22):
    out = im.copy()
    out[::4] = (out[::4] * (1 - a)).astype(np.uint8)
    return out


def punch_z(lf, amp=0.07, k=6.0):
    return 1 + amp * math.exp(-lf * k)


def grade(im):
    """gentle, clean finish for the 'real' look"""
    f = im.astype(np.float32)
    f = (f - 128) * 1.06 + 128 + 3
    return np.clip(f, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ kinds
class Real:
    def __init__(self, seg, base):
        self.imgs = [load(os.path.join(base, p)) for p in (seg["imgs"] if "imgs" in seg else [seg["img"]])]
        self.amp = seg.get("amp", 0.07)

    def frame(self, b, lb):
        k, lf = int(lb), lb - int(lb)
        im = self.imgs[k % len(self.imgs)] if len(self.imgs) > 1 else self.imgs[0]
        d = 1 if k % 2 == 0 else -1
        fx = .5 + d * 0.04 * (1 - lf)
        out = grade(view(im, punch_z(lf, self.amp), fx, .5))
        return white(out, 0.20 * math.exp(-lf * 14))


class Warn:
    def __init__(self, seg, base):
        self.im = load(os.path.join(base, seg["img"]))

    def frame(self, b, lb):
        k, lf = int(lb), lb - int(lb)
        im = view(self.im, 1.0 + 0.05 * lb / max(1, 4) + 0.05 * math.exp(-lf * 8), .5 + 0.03 * math.sin(lb), .5)
        im = cv2.GaussianBlur(im, (0, 0), 9)
        im = desat(im, 0.55)
        im = (im.astype(np.float32) * 0.62).astype(np.uint8)
        im = tint(im, (30, 20, 200), 0.22 + 0.12 * math.exp(-lf * 7))
        glitch = max(0.0, 1 - lf * 5)
        if glitch > 0:
            for _ in range(4):
                y = int(rng.integers(0, H - 120)); hh = int(rng.integers(20, 120)); sh = int(rng.integers(-60, 60) * glitch)
                im[y:y + hh] = np.roll(im[y:y + hh], sh, 1)
        im = split(im, int(10 * glitch + 2))
        return scan(im, 0.25)


class Mosaic:
    def __init__(self, seg, base):
        self.im = load(os.path.join(base, seg["img"]))
        self.cols, self.rows = seg.get("cols", 4), seg.get("rows", 6)
        self.build = seg.get("build", 6)
        n = self.cols * self.rows
        order = rng.permutation(n)
        self.rank = np.empty(n, int); self.rank[order] = np.arange(n)
        self.n = n

    def frame(self, b, lb):
        k, lf = int(lb), lb - int(lb)
        done = lb >= self.build
        real = grade(view(self.im, punch_z(lf, 0.04, 7) if done else 1.0, .5, .5))
        bg = np.zeros((H, W, 3), np.uint8); bg[:] = (36, 26, 20)
        bg = cv2.addWeighted(bg, 1, (rng.normal(0, 5, (H, W, 1)) + 0).astype(np.float32).astype(np.uint8) if False else bg, 0, 0)
        tw, th = W // self.cols, H // self.rows
        prog = ease_io(lb / self.build) * self.n
        out = bg
        for r in range(self.rows):
            for c in range(self.cols):
                i = r * self.cols + c
                t_in = self.rank[i] + 0.0
                age = (prog - t_in) / 3.0  # tile flips in over ~3 tile slots
                x0, y0 = c * tw, r * th
                if age <= 0:
                    # empty cell: faint blueprint grid
                    cv2.rectangle(out, (x0 + 6, y0 + 6), (x0 + tw - 6, y0 + th - 6), (70, 50, 38), 2)
                    continue
                a = min(1.0, age)
                tile = real[y0:y0 + th, x0:x0 + tw]
                if a < 1:
                    s = 0.55 + 0.45 * ease_out(a)
                    nw, nh = max(2, int(tw * s)), max(2, int(th * s))
                    t2 = cv2.resize(tile, (nw, nh))
                    t2 = white(t2, 0.5 * (1 - a))
                    ox, oy = x0 + (tw - nw) // 2, y0 + (th - nh) // 2
                    out[oy:oy + nh, ox:ox + nw] = t2
                else:
                    out[y0:y0 + th, x0:x0 + tw] = tile
        if lb >= self.build:  # grid gaps fade away once the room is complete
            fade = ease_out((lb - self.build) / 0.8)
            out = cv2.addWeighted(out, 1 - fade, real, fade, 0)
            out = white(out, 0.18 * math.exp(-(lb - self.build) * 10))
        else:
            gap = 6
            for c in range(1, self.cols):
                out[:, c * tw - gap // 2:c * tw + gap // 2] = (36, 26, 20)
            for r in range(1, self.rows):
                out[r * th - gap // 2:r * th + gap // 2, :] = (36, 26, 20)
        return out


class Slide:
    def __init__(self, seg, base):
        im = load(os.path.join(base, seg["img"]))
        self.im = im
        small = cv2.resize(view(im), (W, H))
        g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        g = cv2.createCLAHE(3.0, (8, 8)).apply(g)
        rough = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR).astype(np.float32)
        noise = rng.normal(0, 22, (H // 4, W // 4, 1)).astype(np.float32)
        noise = cv2.resize(noise, (W, H))[..., None]
        rough = np.clip(rough * 0.55 + 38 + noise, 0, 255)
        rough[..., 0] *= 1.08; rough[..., 2] *= 0.9  # cool concrete
        edges = cv2.Canny(g, 60, 150)
        rough[edges > 0] = (rough[edges > 0] * 0.4 + 255 * 0.0).clip(0, 255)
        self.rough = rough.astype(np.uint8)
        self.beats = seg["beats"]

    def frame(self, b, lb):
        lf = lb - int(lb)
        p = ease_io((lb - 0.5) / max(0.5, self.beats - 1.6))
        after = grade(view(self.im, 1.0 + 0.03 * lb / self.beats, .5, .5))
        xs = int(W * p)
        out = self.rough.copy()
        out[:, :xs] = after[:, :xs]
        if 0 < xs < W:
            out[:, max(0, xs - 3):xs + 3] = 255
            glow = out[:, max(0, xs - 40):xs + 40].astype(np.float32)
            out[:, max(0, xs - 40):xs + 40] = np.clip(glow * 1.12 + 10, 0, 255).astype(np.uint8)
            cy = H // 2
            cv2.circle(out, (xs, cy), 40, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(out, (xs, cy), 40, (40, 40, 40), 3, cv2.LINE_AA)
            cv2.fillPoly(out, [np.array([[xs - 22, cy], [xs - 8, cy - 12], [xs - 8, cy + 12]])], (40, 40, 40), cv2.LINE_AA)
            cv2.fillPoly(out, [np.array([[xs + 22, cy], [xs + 8, cy - 12], [xs + 8, cy + 12]])], (40, 40, 40), cv2.LINE_AA)
        return out


class Stack:
    def __init__(self, seg, base):
        self.n = seg["beats"]
        paths = seg["imgs"]
        self.sprites = []
        pw, ph, bd, bb = 720, 900, 26, 110
        for i in range(self.n):
            im = load(os.path.join(base, paths[i % len(paths)]))
            ph_ = view(im, 1.0, .5, .5)
            ph_ = cv2.resize(ph_[:, :], (pw, int(pw * H / W)))
            ph_ = ph_[(ph_.shape[0] - ph) // 2:(ph_.shape[0] - ph) // 2 + ph]
            card = np.full((ph + bd + bb, pw + 2 * bd, 3), 246, np.uint8)
            card[bd:bd + ph, bd:bd + pw] = ph_
            self.sprites.append(card)
        self.ang = [(-7, 4, -3, 8, -5, 6, -9, 3, -4, 7, -2, 5, -8, 2, -6, 9, -3, 4)[i % 18] for i in range(self.n)]
        self.off = [((i * 83) % 200 - 100, ((i * 47) % 120) - 70) for i in range(self.n)]
        yy = np.linspace(0, 1, H)[:, None, None]
        self.bg = np.clip(np.concatenate([np.full((H, W, 1), 34), np.full((H, W, 1), 30), np.full((H, W, 1), 28)], 2) * (1 - 0.5 * yy) + 14, 0, 255).astype(np.uint8)

    def _place(self, canvas, card, cx, cy, ang, sc, shadow=True):
        h, w = card.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, sc)
        M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
        m = cv2.warpAffine(np.full((h, w), 255, np.uint8), M, (W, H))
        if shadow:
            sh = cv2.GaussianBlur(np.roll(np.roll(m, 26, 0), 12, 1), (0, 0), 20).astype(np.float32) / 255 * 0.55
            canvas[:] = (canvas.astype(np.float32) * (1 - sh[..., None])).astype(np.uint8)
        c = cv2.warpAffine(card, M, (W, H), flags=cv2.INTER_LINEAR)
        mm = (m.astype(np.float32) / 255)[..., None]
        canvas[:] = (canvas * (1 - mm) + c * mm).astype(np.uint8)

    def frame(self, b, lb):
        k, lf = int(lb), lb - int(lb)
        canvas = self.bg.copy()
        for i in range(min(k + 1, self.n)):
            age = (lb - i)
            sc = 1.0 if age >= 0.3 else 1.0 + 0.7 * (1 - ease_out(age / 0.3))
            cx, cy = W / 2 + self.off[i][0], H / 2 + 90 + self.off[i][1]
            sprite = self.sprites[i]
            if i == self.n - 1 and age >= 0.6:  # last polaroid grows to fill the frame
                g = ease_io((age - 0.6) / 0.9)
                sc = 1.0 + g * (W / (sprite.shape[1]) * 1.06 - 1.0 + 0.55)
                sc = 1.0 + g * 0.85
            self._place(canvas, sprite, cx, cy, self.ang[i] * (1 - (0.7 if i == self.n - 1 and age >= 0.6 else 0)), sc)
        return white(canvas, 0.14 * math.exp(-lf * 12))


class Strip:
    def __init__(self, seg, base):
        paths = seg["imgs"]
        self.cw, self.gap = 320, 30
        self.th = int(self.cw * H / W)
        tiles = []
        for p in paths:
            im = load(os.path.join(base, p))
            tiles.append(cv2.resize(view(im), (self.cw, self.th), interpolation=cv2.INTER_AREA))
        self.cols = []
        n = len(tiles)
        for c in range(3):
            lst = [tiles[(c * 2 + i) % n] for i in range(n)]
            tape = np.zeros((n * (self.th + self.gap), self.cw, 3), np.uint8); tape[:] = (16, 14, 14)
            for i, t in enumerate(lst):
                tape[i * (self.th + self.gap):i * (self.th + self.gap) + self.th] = t
            self.cols.append(np.concatenate([tape, tape, tape], 0))
        self.tape_h = n * (self.th + self.gap)
        self.beats = seg["beats"]

    def frame(self, b, lb):
        k, lf = int(lb), lb - int(lb)
        A, base = 5.0, 0.9 * (self.th + self.gap)
        pos = base * (lb + A / 6 * (1 - math.exp(-6 * lf)) + k * A / 6 * (1 - math.exp(-6)))
        out = np.zeros((H, W, 3), np.uint8); out[:] = (16, 14, 14)
        for c in range(3):
            d = 1 if c % 2 == 0 else -1
            off = int((pos * (1.0 + 0.25 * c) * d) % self.tape_h)
            seg = self.cols[c][self.tape_h + off:self.tape_h + off + H] if d > 0 else self.cols[c][self.tape_h - off:self.tape_h - off + H]
            x0 = self.gap + c * (self.cw + self.gap)
            out[:, x0:x0 + self.cw] = seg
        out = split(out, int(6 * math.exp(-lf * 7)))
        return white(out, 0.10 * math.exp(-lf * 10))


PAIRS = [((90, 0, 160), (60, 230, 255)), ((200, 60, 20), (90, 230, 255)), ((20, 20, 170), (170, 255, 255)),
         ((120, 20, 80), (200, 255, 160)), ((60, 90, 10), (150, 255, 230))]


class Duo:
    def __init__(self, seg, base):
        self.im = load(os.path.join(base, seg["img"]))
        self.step = seg.get("step", 1)
        self.pair0 = seg.get("pair0", 0)

    def frame(self, b, lb):
        k = int(lb / self.step); lf = (lb / self.step) - k
        d, l = PAIRS[(self.pair0 + k) % len(PAIRS)]
        lut = np.zeros((256, 1, 3), np.uint8)
        for ch in range(3):
            lut[:, 0, ch] = np.linspace(d[ch], l[ch], 256)
        g = cv2.cvtColor(view(self.im, punch_z(lf, 0.10, 6), .5 + (0.03 if k % 2 else -0.03), .5), cv2.COLOR_BGR2GRAY)
        g = cv2.createCLAHE(2.0, (8, 8)).apply(g)
        out = cv2.LUT(cv2.merge([g, g, g]), lut)
        out = split(out, int(14 * max(0, 1 - lf * 5)))
        return white(out, 0.22 * math.exp(-lf * 12))


class Dim:
    def __init__(self, seg, base):
        im = load(os.path.join(base, seg["img"]))
        self.im = cv2.GaussianBlur(cv2.resize(im, (im.shape[1] // 3, im.shape[0] // 3)), (0, 0), 14)
        self.im = cv2.resize(self.im, (im.shape[1], im.shape[0]))
        self.seg = seg

    def frame(self, b, lb):
        k, lf = int(lb), lb - int(lb)
        out = view(self.im, 1.0 + 0.06 * lb / max(1, self.seg["beats"]) + 0.02 * math.exp(-lf * 8), .5, .5)
        out = (out.astype(np.float32) * (0.42 + 0.10 * math.exp(-lf * 9))).astype(np.uint8)
        return tint(out, (60, 40, 20), 0.14)


class Tail(Real):
    def frame(self, b, lb):
        im = self.imgs[0]
        out = grade(view(im, 1.0 + 0.06 * lb / max(1, self.dur), .5, .5))
        return out


KINDS = {"real": Real, "warn": Warn, "mosaic": Mosaic, "slide": Slide, "stack": Stack, "strip": Strip,
         "duo": Duo, "dim": Dim, "tail": Tail}


def main():
    spec_path, out = sys.argv[1:3]
    base = os.path.dirname(os.path.abspath(spec_path))
    spec = json.load(open(spec_path, encoding="utf-8"))
    P = 60.0 / spec["bpm"]
    segs, start = [], 0.0
    for s in spec["segments"]:
        obj = KINDS[s["kind"]](s, base)
        obj.dur = s["beats"]
        segs.append((start, start + s["beats"], obj))
        start += s["beats"]
    total_beats = start
    total = total_beats * P
    nfr = int(round(total * FPS))
    a0 = spec["audio_start"]
    fo = spec.get("fade_out", 0.8)
    af = (f"atrim=start={a0}:duration={total + 0.3:.3f},asetpts=PTS-STARTPTS,"
          f"afade=t=out:st={total - fo:.3f}:d={fo},loudnorm=I=-14:TP=-1.5:LRA=7")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", os.path.join(base, spec["audio"]), "-af", af,
                           "-map", "0:v", "-map", "1:a", "-vf", "unsharp=5:5:0.3:5:5:0,format=yuv420p",
                           "-c:v", "libx264", "-preset", "slow", "-tune", "film", "-profile:v", "high", "-level:v", "4.2",
                           "-b:v", "16M", "-maxrate", "20M", "-bufsize", "32M", "-g", "30", "-keyint_min", "30",
                           "-sc_threshold", "0", "-bf", "2", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-colorspace", "bt709", "-color_range", "tv", "-r", str(FPS), "-c:a", "aac", "-b:a", "256k",
                           "-ar", "48000", "-ac", "2", "-movflags", "+faststart", "-t", f"{total:.3f}", out],
                          stdin=subprocess.PIPE)
    for fr in range(nfr):
        t = fr / FPS
        b = t / P
        for s0, s1, obj in segs:
            if s0 <= b < s1 or (obj is segs[-1][2] and b >= s0):
                frame = obj.frame(b, b - s0)
                break
        ff.stdin.write(np.ascontiguousarray(frame).tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")
    print("Done:", out, f"{total:.2f}s", f"{total_beats:g} beats")


if __name__ == "__main__":
    main()
