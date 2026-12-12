#!/usr/bin/env python3
""""Blueprint -> clay model -> real room" reel renderer (beat-synced, procedural, no AI).

Each finished-room photo is turned into three looks of the SAME frame:
  blueprint  - cyan line drawing on a navy grid, drawn outward from the vanishing area
  clay       - white "architect's model" render (edge-preserving, desaturated, soft AO)
  real       - the photo; revealed by "lights on" (brightest areas first) on a beat
plus a montage of finished rooms with zoom punches, and a calm tail for the end card.

Usage: python3 blueprint.py plan.json out_noaudio_or_with_audio.mp4
plan = {"bpm":..,"phase":0,"audio":"track.mp3","audio_offset":..,"audio_af":"...",
        "segments":[{"type":"room","img":..,"hook":2,"blue":4,"clay":4,"real":4,"x":0.5},
                    {"type":"montage","imgs":[..],"beats":1},
                    {"type":"tail","img":..,"beats":8}]}
"""
import json, os, subprocess, sys
import cv2
import numpy as np

W, H, FPS = 1080, 1920, 30
SW, SH = 1296, 2304  # working canvas (headroom for zooms)
NAVY = np.array([40, 22, 12], np.float32)       # BGR
CYAN = np.array([255, 225, 120], np.float32)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def out_expo(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - 2 ** (-8 * x) if x < 1 else 1.0


def load(path, x=0.5):
    im = cv2.imread(path)
    h, w = im.shape[:2]
    tw = int(h * 9 / 16)
    if tw <= w:
        x0 = int((w - tw) * x); im = im[:, x0:x0 + tw]
    else:
        th = int(w * 16 / 9); y0 = (h - th) // 2; im = im[y0:y0 + th]
    return cv2.resize(im, (SW, SH), interpolation=cv2.INTER_AREA)


def looks(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gray)  # pull lines out of bright, low-contrast rooms
    sm = cv2.bilateralFilter(gray, 9, 50, 9)
    v = float(np.median(sm))
    edges = cv2.Canny(sm, max(10, 0.33 * v * 0.5), max(30, 0.66 * v * 0.6))
    # drop speckle: keep only connected strokes of some length
    n, lab, st, _ = cv2.connectedComponentsWithStats(edges, 8)
    keep = np.zeros(n, bool); keep[1:] = (st[1:, cv2.CC_STAT_WIDTH] + st[1:, cv2.CC_STAT_HEIGHT]) > 40
    edges = (keep[lab] * 255).astype(np.uint8)
    edges = cv2.dilate(edges, np.ones((2, 2), np.uint8))
    e = edges.astype(np.float32) / 255
    glow = cv2.GaussianBlur(e, (0, 0), 6) * 2.2
    # navy blueprint with a faint grid
    bp = np.empty((SH, SW, 3), np.float32); bp[:] = NAVY
    grid = np.zeros((SH, SW), np.float32); grid[::54, :] = 1; grid[:, ::54] = 1
    bp += grid[..., None] * np.array([30, 22, 10], np.float32)
    # clay model: smooth, desaturated, bright, soft occlusion from the photo's own shading
    smooth = cv2.edgePreservingFilter(img, flags=1, sigma_s=60, sigma_r=0.35)
    g = cv2.cvtColor(smooth, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    g = cv2.normalize(g, None, 0, 1, cv2.NORM_MINMAX)
    ao = cv2.GaussianBlur(g, (0, 0), 25)
    shade = 0.48 + 0.42 * g + 0.12 * ao
    clay = shade[..., None] * np.array([228, 236, 242], np.float32)  # warm white (BGR)
    clay = clay * (1 - 0.35 * e[..., None])                            # pencil edges
    # reveal orders
    yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    cy, cx = SH * 0.45, SW * 0.5
    d = np.sqrt(((xx - cx) / SW) ** 2 + ((yy - cy) / SH) ** 2); d /= d.max()
    noise = cv2.GaussianBlur(np.random.default_rng(3).random((SH, SW)).astype(np.float32), (0, 0), 30)
    noise = (noise - noise.min()) / (np.ptp(noise) + 1e-6)
    draw_order = 0.8 * d + 0.2 * noise
    lum = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255, (0, 0), 18)
    light_order = 1 - (lum - lum.min()) / (np.ptp(lum) + 1e-6)
    return dict(real=img.astype(np.float32), bp=bp, e=e, glow=glow, clay=clay,
                draw=draw_order, light=light_order)


def blueprint_frame(L, p):
    """p 0..1: lines grow outward, bright pen front."""
    thr = p * 1.08
    vis = np.clip((thr - L["draw"]) / 0.04, 0, 1)
    front = np.clip(1 - np.abs(thr - L["draw"]) / 0.05, 0, 1) * (p < 1)
    line = L["e"] * vis
    glow = L["glow"] * vis * 0.35
    out = L["bp"] + (line[..., None] * CYAN) + glow[..., None] * CYAN * 0.6
    out += (L["e"] * front)[..., None] * 255 * 0.9
    return out


def clay_frame(L, p):
    """laser scan line sweeps top->bottom: clay above, blueprint below."""
    y = int(ease(p) * (SH + 40)) - 20
    bp = blueprint_frame(L, 1.0)
    out = bp.copy()
    if y > 0:
        out[:min(y, SH)] = L["clay"][:min(y, SH)]
    band = np.arange(SH, dtype=np.float32)
    beam = np.exp(-((band - y) / 7.0) ** 2)[:, None, None]
    halo = np.exp(-((band - y) / 60.0) ** 2)[:, None, None] * 0.35
    out = out + beam * np.array([255, 255, 255], np.float32) * 0.9 + halo * CYAN * 0.5
    return out


def real_frame(L, p):
    """lights off for a moment, then the room lights up from its brightest spots."""
    if p < 0.06:
        return L["clay"] * (1 - 0.6 * p / 0.06)
    q = (p - 0.06) / 0.94
    m = np.clip((out_expo(q) * 1.15 - L["light"]) / 0.12, 0, 1)[..., None]
    base = L["clay"] * 0.4
    out = base * (1 - m) + L["real"] * m
    bloom = max(0.0, 1 - q / 0.25) * 0.5
    return out + bloom * cv2.GaussianBlur(L["real"], (0, 0), 25) * m


def camera(frame, scale, rot=0.0, dx=0.0, dy=0.0, ca=0.0, zoomblur=0.0):
    """crop/zoom the working canvas to 1080x1920; optional chromatic aberration and zoom blur."""
    s = scale * W / SW
    M = cv2.getRotationMatrix2D((SW / 2, SH / 2), rot, s)
    M[0, 2] += W / 2 - SW / 2 + dx; M[1, 2] += H / 2 - SH / 2 + dy
    out = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if zoomblur > 0:
        acc = out.copy(); n = 6
        for k in range(1, n):
            Mk = cv2.getRotationMatrix2D((SW / 2, SH / 2), rot, s * (1 + zoomblur * k / n))
            Mk[0, 2] += W / 2 - SW / 2 + dx; Mk[1, 2] += H / 2 - SH / 2 + dy
            acc += cv2.warpAffine(frame, Mk, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        out = acc / n
    if ca > 0.5:
        sh = int(ca)
        b, g, r = cv2.split(out)
        out = cv2.merge([np.roll(b, -sh, axis=1), g, np.roll(r, sh, axis=1)])
    return out


def glitch(frame, amt, rng):
    out = frame.copy()
    for _ in range(int(10 * amt) + 1):
        y = rng.integers(0, H - 40); h = rng.integers(8, 60); sh = int(rng.integers(-80, 80) * amt)
        out[y:y + h] = np.roll(out[y:y + h], sh, axis=1)
    return out


def main():
    plan_path, out = sys.argv[1], sys.argv[2]
    plan = json.load(open(plan_path)); base = os.path.dirname(os.path.abspath(plan_path))
    P = 60.0 / plan["bpm"]
    total_beats = 0
    for sgm in plan["segments"]:
        if sgm["type"] == "room":
            sgm["n"] = sgm.get("hook", 0) + sgm["blue"] + sgm["clay"] + sgm["real"]
        elif sgm["type"] == "montage":
            sgm["n"] = len(sgm["imgs"]) * sgm.get("beats", 1)
        else:
            sgm["n"] = sgm["beats"]
        sgm["b0"] = total_beats; total_beats += sgm["n"]
    nfr = round(total_beats * P * FPS)
    tmpv = out + ".video.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "12", "-preset", "medium",
                           "-pix_fmt", "yuv420p", tmpv], stdin=subprocess.PIPE)
    cache = {}
    rng = np.random.default_rng(7)

    def get(img, x=0.5):
        k = (img, x)
        if k not in cache:
            cache[k] = looks(load(os.path.join(base, img), x)); print("looks:", img, flush=True)
        return cache[k]

    for fr in range(nfr):
        b = fr / FPS / P  # beat position
        sgm = next(s for s in plan["segments"] if s["b0"] <= b < s["b0"] + s["n"]) if b < total_beats else plan["segments"][-1]
        lb = b - sgm["b0"]
        hit = (b % 1.0)                                    # 0 at each beat
        punch = max(0.0, 1 - hit / 0.35)                   # decays over a third of a beat
        if sgm["type"] == "room":
            L = get(sgm["img"], sgm.get("x", 0.5))
            hk, bl, cl, rl = sgm.get("hook", 0), sgm["blue"], sgm["clay"], sgm["real"]
            push = 1.0 + 0.10 * ease(lb / sgm["n"])
            if lb < hk:                                   # result first, then rewind-glitch into the drawing
                f = L["real"]; t = lb / hk
                frame = camera(f, 1.12 - 0.05 * t, ca=12 * max(0, t - 0.75) / 0.25)
                if t > 0.75:
                    frame = glitch(frame, (t - 0.75) / 0.25, rng)
            elif lb < hk + bl:
                p = (lb - hk) / bl
                frame = camera(blueprint_frame(L, p), push)
            elif lb < hk + bl + cl:
                p = (lb - hk - bl) / cl
                frame = camera(clay_frame(L, p), push)
            else:
                p = (lb - hk - bl - cl) / rl
                f = real_frame(L, min(1.0, p * 2.2))
                # beat punches once the room is real; whip zoom out of the room on its last half beat
                end = max(0.0, (lb - (sgm["n"] - 0.5)) / 0.5)
                frame = camera(f, push + 0.035 * punch + 0.5 * end ** 2, rot=0.6 * punch * (1 if int(b) % 2 else -1),
                               ca=6 * punch, zoomblur=0.25 * end)
        elif sgm["type"] == "montage":
            per = sgm.get("beats", 1); i = int(lb // per); t = (lb - i * per) / per
            L = get(sgm["imgs"][i])
            sc = 1.18 - 0.14 * out_expo(t * 1.6)
            frame = camera(L["real"], sc, rot=(1.2 if i % 2 else -1.2) * (1 - out_expo(t * 2)), ca=10 * punch)
            if t < 0.06:
                frame = frame * 0.5 + 255 * 0.5
        else:  # tail: slow drift on the last room, end card is drawn by fxburn
            L = get(sgm["img"]); t = lb / sgm["n"]
            frame = camera(L["real"], 1.04 + 0.05 * ease(t))
        ff.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
        if fr % 60 == 0:
            print(f"frame {fr}/{nfr}", flush=True)
    ff.stdin.close(); ff.wait()
    dur = nfr / FPS
    af = plan.get("audio_af", "anull") + f",afade=t=in:st=0:d=0.05,afade=t=out:st={dur - 0.6:.3f}:d=0.6"
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", tmpv, "-ss", str(plan["audio_offset"]),
                           "-i", os.path.join(base, plan["audio"]), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                           "-af", af, "-c:a", "pcm_s16le", "-t", f"{dur:.3f}", out.replace(".mp4", ".mov")])
    os.replace(out.replace(".mp4", ".mov"), out)
    os.remove(tmpv)
    print(f"Done: {out} ({dur:.2f}s, {total_beats} beats)")


if __name__ == "__main__":
    main()
