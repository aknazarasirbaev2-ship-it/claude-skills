#!/usr/bin/env python3
"""Render an Instagram carousel (1080x1350 PNG slides) + an A4 PDF checklist from one content file.

Usage: python3 carousel.py content.json out_dir
Needs: node + playwright (chromium). Fonts: Manrope from Google Fonts (falls back to system sans).
"""
import json, os, subprocess, sys, base64, html

PALETTE = dict(navy="#131d24", ink="#0d1317", steel="#577290", sky="#a7b9d5", peach="#f8cfa0",
               sand="#efe3d8", sand2="#e3d2c3", brown="#43393a")

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700;800&display=swap');
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Manrope',system-ui,sans-serif;background:#000}
.slide{width:1080px;height:1350px;position:relative;overflow:hidden;padding:96px 88px;display:flex;flex-direction:column}
.dark{background:%(navy)s;color:#f3ece4}
.light{background:%(sand)s;color:%(navy)s}
.photo{background-size:cover;background-position:center}
.photo::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(13,19,23,.55) 0%%,rgba(13,19,23,.35) 35%%,rgba(13,19,23,.92) 78%%,rgba(13,19,23,.98) 100%%)}
.slide>*{position:relative}
.top{display:flex;justify-content:space-between;align-items:center;font-weight:800;font-size:28px;letter-spacing:.06em}
.brand{display:flex;align-items:center;gap:14px;font-size:30px;letter-spacing:0}
.brand img{width:52px;height:52px}
.tag{background:%(peach)s;color:%(navy)s;padding:12px 22px;border-radius:999px;font-size:24px;letter-spacing:.08em}
.light .tag{background:%(navy)s;color:%(peach)s}
.count{font-size:26px;opacity:.7;letter-spacing:.04em}
h1{font-size:96px;line-height:1.02;font-weight:800;letter-spacing:-.03em;margin-top:auto}
h1 em{font-style:normal;color:%(peach)s}
.light h1 em{color:%(steel)s}
h2{font-size:68px;line-height:1.05;font-weight:800;letter-spacing:-.025em;margin:56px 0 40px}
h2 em{font-style:normal;color:%(steel)s}
.dark h2 em{color:%(peach)s}
.sub{font-size:38px;line-height:1.35;font-weight:600;margin-top:36px;opacity:.92}
.swipe{margin-top:56px;display:flex;justify-content:space-between;align-items:center;font-size:30px;font-weight:700}
.swipe .arrow{background:%(peach)s;color:%(navy)s;padding:18px 30px;border-radius:999px;font-weight:800}
.cards{display:flex;flex-direction:column;gap:26px;flex:1}
.card{background:#fff;border-radius:34px;padding:38px 40px;display:flex;gap:30px;align-items:flex-start;box-shadow:0 10px 30px rgba(19,29,36,.08)}
.dark .card{background:#1b2a35}
.num{flex:none;width:84px;height:84px;border-radius:24px;background:%(navy)s;color:%(peach)s;font-weight:800;font-size:40px;display:grid;place-items:center}
.dark .num{background:%(peach)s;color:%(navy)s}
.card h3{font-size:42px;line-height:1.15;font-weight:800;margin-bottom:10px}
.card p{font-size:32px;line-height:1.38;font-weight:500;color:#3b4650}
.dark .card p{color:#c7d2de}
.big{font-size:46px;line-height:1.35;font-weight:600}
.big b{color:%(steel)s}
.dark .big b{color:%(peach)s}
.kit{display:flex;flex-wrap:wrap;gap:18px;margin-top:40px}
.kit span{background:#fff;border-radius:999px;padding:18px 28px;font-size:32px;font-weight:700}
.cards.n3 .card{flex:1;align-items:center}
.cards.n3 .card h3{font-size:46px}.cards.n3 .card p{font-size:34px}
.cards.n4{gap:20px}.cards.n4 .card{padding:28px 34px;gap:26px}.cards.n4 .num{width:74px;height:74px;font-size:36px}
.cards.n4 .card h3{font-size:38px;margin-bottom:6px}.cards.n4 .card p{font-size:29px}
.s4 h2{margin:44px 0 30px}
.foot{margin-top:auto;display:flex;justify-content:space-between;align-items:center;font-size:28px;font-weight:700;opacity:.75;padding-top:30px}
.cta-box{margin-top:auto;background:%(peach)s;color:%(navy)s;border-radius:40px;padding:56px 52px}
.cta-box .k{font-size:34px;font-weight:700;opacity:.8}
.cta-box .w{font-size:88px;font-weight:800;letter-spacing:-.02em;margin:10px 0 16px}
.cta-box p{font-size:34px;line-height:1.35;font-weight:600}
.contacts{margin-top:34px;font-size:32px;font-weight:700;display:flex;justify-content:space-between}
""" % PALETTE


def img_uri(path):
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    mime = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "svg": "svg+xml", "webp": "webp"}[ext]
    return f"data:image/{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def top(c, i, n, tag=None):
    brand = f'<div class="brand"><img src="{c["_logo"]}">StroyLink</div>'
    right = f'<span class="tag">{tag}</span>' if tag else f'<span class="count">{i}/{n}</span>'
    return f'<div class="top">{brand}{right}</div>'


def render_slide(c, s, i, n):
    t = s["type"]
    if t == "cover":
        bg = f'style="background-image:url({img_uri(s["photo"])})"' if s.get("photo") else ""
        return (f'<section class="slide dark photo" {bg}>{top(c,i,n,s.get("tag"))}'
                f'<h1>{s["title"]}</h1><div class="sub">{s["sub"]}</div>'
                f'<div class="swipe"><span>{s.get("note","Сохраните, пригодится")}</span><span class="arrow">Листайте →</span></div></section>')
    if t == "text":
        kit = "".join(f"<span>{k}</span>" for k in s.get("kit", []))
        return (f'<section class="slide {s.get("theme","light")}">{top(c,i,n)}<h2>{s["title"]}</h2>'
                f'<div class="big">{s["body"]}</div>' + (f'<div class="kit">{kit}</div>' if kit else "") +
                f'<div class="foot"><span>{c["handle"]}</span><span>→</span></div></section>')
    if t == "list":
        cards = "".join(f'<div class="card"><div class="num">{it["n"]}</div><div><h3>{it["h"]}</h3><p>{it["p"]}</p></div></div>'
                        for it in s["items"])
        k = len(s["items"])
        return (f'<section class="slide {s.get("theme","light")} s{k}">{top(c,i,n)}<h2>{s["title"]}</h2>'
                f'<div class="cards n{k}">{cards}</div><div class="foot"><span>{c["handle"]}</span><span>→</span></div></section>')
    if t == "cta":
        bg = f'style="background-image:url({img_uri(s["photo"])})"' if s.get("photo") else ""
        return (f'<section class="slide dark photo" {bg}>{top(c,i,n)}<h2 style="margin-top:auto">{s["title"]}</h2>'
                f'<div class="sub" style="margin-top:0">{s["sub"]}</div>'
                f'<div class="cta-box" style="margin-top:56px"><div class="k">{s["k"]}</div><div class="w">{s["word"]}</div><p>{s["p"]}</p></div>'
                f'<div class="contacts"><span>{c["handle"]}</span><span>{c["phone"]}</span></div></section>')
    raise ValueError(t)


PDF_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700;800&display=swap');
*{box-sizing:border-box;margin:0;padding:0} body{font-family:'Manrope',system-ui,sans-serif;color:#131d24;padding:34px 40px}
.h{display:flex;justify-content:space-between;align-items:center;border-bottom:3px solid #131d24;padding-bottom:14px;margin-bottom:18px}
.h b{font-size:26px} .h span{font-size:13px;color:#577290;font-weight:700}
h1{font-size:30px;line-height:1.1;margin-bottom:6px} .lead{font-size:13.5px;color:#43393a;margin-bottom:16px}
.sec{margin:14px 0 6px;font-size:15px;font-weight:800;color:#577290;text-transform:uppercase;letter-spacing:.06em}
.row{display:flex;gap:10px;align-items:flex-start;padding:7px 0;border-bottom:1px solid #e3d2c3;font-size:13.5px;line-height:1.35}
.box{flex:none;width:16px;height:16px;border:2px solid #131d24;border-radius:3px;margin-top:2px}
.row b{font-weight:800}
.note{margin-top:16px;background:#f8cfa0;border-radius:10px;padding:12px 14px;font-size:13px;font-weight:600}
.f{margin-top:14px;font-size:12px;color:#577290;font-weight:700;display:flex;justify-content:space-between}
"""


def render_pdf_html(c):
    p = c["pdf"]
    rows = ""
    for sec in p["sections"]:
        rows += f'<div class="sec">{sec["title"]}</div>'
        rows += "".join(f'<div class="row"><div class="box"></div><div><b>{r[0]}</b> {r[1]}</div></div>' for r in sec["rows"])
    return (f'<html><head><meta charset="utf-8"><style>{PDF_CSS}</style></head><body>'
            f'<div class="h"><b>StroyLink</b><span>{c["handle"]} · {c["phone"]}</span></div>'
            f'<h1>{p["title"]}</h1><div class="lead">{p["lead"]}</div>{rows}'
            f'<div class="note">{p["note"]}</div><div class="f"><span>{p["footer"]}</span><span>stroylink</span></div></body></html>')


RENDER_JS = r"""
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [,,htmlPath,outDir,n,pdfHtml]=process.argv;const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:1});
await p.goto('file://'+htmlPath,{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
const els=await p.$$('section.slide');
for(let i=0;i<els.length;i++){await els[i].screenshot({path:`${outDir}/slide_${String(i+1).padStart(2,'0')}.png`});}
if(pdfHtml){const q=await b.newPage();await q.goto('file://'+pdfHtml,{waitUntil:'networkidle'});await q.evaluate(()=>document.fonts.ready);
await q.pdf({path:`${outDir}/checklist.pdf`,format:'A4',printBackground:true,margin:{top:'0',bottom:'0',left:'0',right:'0'}});}
await b.close();})();
"""


def main():
    content_path, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    c = json.load(open(content_path))
    base = os.path.dirname(os.path.abspath(content_path))
    for s in c["slides"]:
        if s.get("photo"):
            s["photo"] = os.path.join(base, s["photo"]) if not os.path.isabs(s["photo"]) else s["photo"]
    c["_logo"] = img_uri(c["logo"] if os.path.isabs(c["logo"]) else os.path.join(base, c["logo"]))
    n = len(c["slides"])
    body = "".join(render_slide(c, s, i + 1, n) for i, s in enumerate(c["slides"]))
    hp = os.path.abspath(os.path.join(out, "_slides.html"))
    open(hp, "w").write(f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}</body></html>')
    pp = ""
    if c.get("pdf"):
        pp = os.path.abspath(os.path.join(out, "_pdf.html"))
        open(pp, "w").write(render_pdf_html(c))
    js = os.path.join(out, "_render.js")
    open(js, "w").write(RENDER_JS)
    subprocess.run(["node", js, hp, os.path.abspath(out), str(n), pp], check=True)
    for f in (hp, pp, js):
        if f and os.path.exists(f):
            os.remove(f)
    print("done", out)


if __name__ == "__main__":
    main()
