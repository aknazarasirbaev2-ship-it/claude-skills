#!/usr/bin/env python3
"""Burn animated captions (textfx.py effects) and an animated end card onto a video.

Usage: python3 fxburn.py in.mp4 plan.json out.mp4
plan = {"overlays": [{start, end, text, style, position, effect, word_step?}],
        "end_card": {"text": "...", "subtext": "...", "seconds": 2.5}}
Frames are piped straight into ffmpeg; the source audio is kept.
"""
import json, subprocess, sys
from PIL import Image, ImageDraw
import textfx as T

W, H, FPS = T.W, T.H, T.FPS


def anim_end(spec):
    lay = spec["_lay"]
    eff = spec["effect"]
    n_ch = sum(len(w["text"]) + 1 for w in lay["words"])
    return {"pop": 0.5, "slam": len(lay["words"]) * 0.09 + 0.32, "apple": 0.06 + n_ch * 0.028 + 0.42,
            "wipe": 0.62, "rise": lay["lines"] * 0.09 + 0.55, "karaoke": 1e9}[eff]


def end_card_frame(ec, t):
    """Dim layer + yellow pill title (pop) + white subtext (rise)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, int(120 * T.out_cubic(t / 0.35))))
    title = ec.setdefault("_t", dict(text=ec["text"], style="accent_big", position="center", effect="pop"))
    sub = ec.setdefault("_s", dict(text=ec.get("subtext", ""), style="step", position="center", effect="rise"))
    a = T.render(title, max(0.0, t - 0.05))
    lay_t = title["_lay"]
    if sub["text"]:
        b = T.render(sub, max(0.0, t - 0.25))
        lay_s = sub["_lay"]
        gap = 34
        total = lay_t["box"][1] + gap + lay_s["box"][1]
        y0 = (T.SAFE_TOP + H - T.SAFE_BOTTOM) // 2 - total // 2
        _, ty = T.place(lay_t, "center")
        _, sy = T.place(lay_s, "center")
        img.alpha_composite(a, (0, y0 - ty))
        img.alpha_composite(b, (0, y0 + lay_t["box"][1] + gap - sy))
    else:
        img.alpha_composite(a)
    return img


T.STYLES["accent_big"] = dict(size=72, color=(20, 20, 20), box=(255, 205, 0, 250), pad=(36, 22), radius=28,
                              font="Montserrat-900.ttf")


def main():
    src, plan_path, out = sys.argv[1:4]
    plan = json.load(open(plan_path, encoding="utf-8"))
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", src]).decode())
    items = [dict(it) for it in plan.get("overlays", [])]
    for it in items:
        it.setdefault("effect", "pop"); it.setdefault("style", "step"); it.setdefault("position", "center")
        it["dur"] = it["end"] - it["start"]
        T.render(it, 0)  # builds the layout
        it["_static"] = None
    ec = plan.get("end_card")
    ec_start = dur - float(ec.get("seconds", 2.5)) if ec else None

    nframes = int(round(dur * FPS))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", src,
                           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]",
                           "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "17", "-preset", "medium",
                           "-profile:v", "high", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                           "-movflags", "+faststart", "-t", f"{dur:.3f}", out], stdin=subprocess.PIPE)
    blank = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for fr in range(nframes):
        t = fr / FPS
        frame = blank.copy()
        for it in items:
            if not (it["start"] <= t < it["end"]):
                continue
            lt = t - it["start"]
            out_zone = lt > it["dur"] - it.get("out", 0.12)
            if lt > anim_end(it) and not out_zone:
                if it["_static"] is None:
                    it["_static"] = T.render(it, lt)
                frame.alpha_composite(it["_static"])
            else:
                frame.alpha_composite(T.render(it, lt))
        if ec and t >= ec_start:
            frame.alpha_composite(end_card_frame(ec, t - ec_start))
        ff.stdin.write(frame.tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")
    print("Done:", out)


if __name__ == "__main__":
    main()
