"""'How it works' looping motion graphic for runningwithtoolshandyman.com.
Reuses the look and scenes of the 'Start to Finish' commercial, cut to the
four steps on the home page. Silent, made to loop."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import CSS, JS, OUT

DUR = [10, 10, 11, 11]
STEPS = ["Tell us about the job", "Get a clear estimate", "Pick a time", "Done, on record"]

EXTRA = """
h1{font-family:Inter;font-weight:900;font-size:112px;line-height:1.0;margin:18px 0 44px;letter-spacing:-.025em}
.step{font-size:32px}
.pt{font-size:46px;margin:14px 0}
.pt i{width:54px;height:54px;font-size:30px}
.left{left:120px;width:900px;bottom:30px}
.bar{position:absolute;left:0;right:0;bottom:44px;display:flex;justify-content:center;gap:14px}
.bar span{font:700 24px Inter;padding:10px 22px;border-radius:40px;background:#1c2129;color:#6f7a88}
.bar span.on{background:#F28C28;color:#14171c}
.bar span.done{color:#c9d1db}
.phone{top:60px;height:880px}
.screen>.body{height:calc(100% - 118px);overflow:hidden}
"""


def page(i, inner, extra_css="", extra_js=""):
    dur = DUR[i]
    spans = "".join(
        f'<span class="{"on" if k == i else ("done" if k < i else "")}">{k+1} &nbsp;{n}</span>'
        for k, n in enumerate(STEPS))
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{EXTRA}{extra_css}</style></head>
<body><div class="bg"></div><div class="hz"></div>
<div class="stage" style="--out:{dur-0.5}s">{inner}</div>
<script>{JS}{extra_js}</script></body></html>"""
    (OUT / f"s{i+1:02d}.html").write_text(html)


def left(i, title, points, d0=0.2):
    pts = "".join(f'<div class="pt a" style="--d:{d}s"><i>&#10003;</i>{p}</div>' for p, d in points)
    return (f'<div class="left"><div class="step a" style="--d:{d0}s">Step {i+1}</div>'
            f'<h1 class="a" style="--d:{d0+0.15}s">{title}</h1>{pts}</div>')


def phone(content, title, d=0.2):
    return (f'<div class="phone a" style="--d:{d}s"><div class="screen"><div class="sb"><span>9:41</span><span>&#9679;&#9679;&#9679;</span></div>'
            f'<div class="ah"><small>RUNNING WITH TOOLS HANDYMAN</small><div>{title}</div></div>{content}</div></div>')


SEL = "@keyframes sel{to{background:#F28C28;border-color:#F28C28;color:#14171c}}"

# ---------- 1. Tell us about the job ----------
s1_css = SEL + """
.c1{animation:sel .3s both;animation-delay:1.4s}.c2{animation:sel .3s both;animation-delay:1.8s}.c3{animation:sel .3s both;animation-delay:2.2s}
.thumbs{display:flex;gap:10px}
.th{width:96px;height:96px;border-radius:14px;background:linear-gradient(135deg,#8a6a4a,#5b4330);position:relative;overflow:hidden}
.th:nth-child(2){background:linear-gradient(135deg,#c9b79c,#8e7b62)}
.th:nth-child(3){background:linear-gradient(135deg,#6f7f8c,#3e4b56)}
.th::after{content:'';position:absolute;left:18px;right:18px;bottom:18px;height:30px;border-radius:4px;border:3px solid rgba(255,255,255,.55)}
.sent{position:relative;overflow:hidden}
.sent .done2{position:absolute;inset:0;background:#1d8a4c;color:#fff;display:flex;align-items:center;justify-content:center;opacity:0;animation:fd .3s forwards;animation-delay:8.4s}
.tap{position:absolute;left:50%;top:50%;width:70px;height:70px;margin:-35px;border-radius:50%;background:rgba(255,255,255,.6);animation:tap .6s ease-out both;animation-delay:7.9s}
@keyframes tap{from{transform:scale(.2);opacity:0}40%{opacity:1}to{transform:scale(1.8);opacity:0}}
"""
form = """<div class="body">
<div class="lbl">What needs doing? (pick all)</div>
<div class="chips"><span class="chip c1">Repairs</span><span class="chip c2">Painting</span><span class="chip c3">Doors</span><span class="chip">Flooring</span><span class="chip">Plumbing</span><span class="chip">Electrical</span></div>
<div class="lbl">Describe it</div>
<div class="field" style="min-height:150px" data-text="Two doors are sticking, the hallway needs paint, and there's a soft spot by the tub." data-s="2.7" data-cps="30"></div>
<div class="lbl">Photos</div>
<div class="thumbs"><div class="th pop" style="--d:5.9s"></div><div class="th pop" style="--d:6.3s"></div><div class="th pop" style="--d:6.7s"></div></div>
<div class="btn sent pop" style="--d:7.3s;margin-top:28px">Send request<div class="tap"></div><div class="done2">&#10003; Request sent</div></div>
</div>"""
page(0, left(0, "Tell us<br>about the job",
             [("A one-minute form", 0.9), ("Bundle the whole list", 1.9), ("Snap a few photos", 5.8)])
     + phone(form, "Request a quote"), extra_css=s1_css)

# ---------- 2. Get a clear estimate ----------
s2_css = """
.scr{animation:scr 1s ease-in-out both;animation-delay:4.2s} @keyframes scr{to{transform:translateY(-200px)}}
.grp{font:800 13px Inter;letter-spacing:.14em;text-transform:uppercase;color:#F28C28;margin:16px 0 6px}
.ln{display:flex;justify-content:space-between;background:#fff;border-radius:12px;padding:12px 14px;font:600 18px Inter}
.tot{display:flex;justify-content:space-between;font:800 24px Inter;margin-top:16px;padding-top:12px;border-top:2px solid #dcd8d1}
.dep{display:flex;justify-content:space-between;font:600 17px Inter;color:#5c6672;margin-top:6px}
.sig{background:#fff;border:2px dashed #c9c3b8;border-radius:14px;height:130px;position:relative}
.sig svg{position:absolute;inset:0}
.sig path{fill:none;stroke:#1b3a6b;stroke-width:4;stroke-linecap:round;stroke-dasharray:900;stroke-dashoffset:900;animation:draw 1.6s ease-in-out forwards;animation-delay:5.5s}
@keyframes draw{to{stroke-dashoffset:0}}
.signed{position:absolute;right:12px;bottom:10px;font:800 16px Inter}
"""
est = """<div class="body"><div class="scr">
<div style="font:600 16px Inter;color:#5c6672">For: 48 Harbor Pointe Ct, Clover</div>
<div class="grp a" style="--d:.8s">Safety first</div><div class="ln a" style="--d:.9s"><span>Repair soft subfloor at tub</span><span>$640</span></div>
<div class="grp a" style="--d:1.4s">Repairs</div><div class="ln a" style="--d:1.5s"><span>Plane &amp; rehang 2 doors</span><span>$180</span></div>
<div class="grp a" style="--d:2.0s">Painting</div><div class="ln a" style="--d:2.1s"><span>Paint hallway walls</span><span>$420</span></div>
<div class="tot a" style="--d:2.8s"><span>Total</span><span>$1,240</span></div>
<div class="dep a" style="--d:3.0s"><span>Deposit at signing</span><span>$150</span></div>
<div class="lbl" style="margin-top:22px">Sign here</div>
<div class="sig"><svg viewBox="0 0 400 130"><path d="M30 92 C 50 40, 70 40, 72 80 S 95 110, 110 70 S 140 30, 150 80 C 158 110, 175 60, 190 75 S 220 95, 240 60 C 250 45, 262 100, 280 82 S 330 60, 370 70"/></svg>
<div class="signed ok fade" style="--d:7.2s">&#10003; Signed</div></div>
</div></div>"""
page(1, left(1, "Get a clear<br>estimate", [("Line-by-line pricing", 0.9), ("Review it on your phone", 3.0), ("Sign it right there", 5.5)])
     + phone(est, "Estimate #1042"), extra_css=s2_css)

# ---------- 3. Pick a time ----------
s3_css = SEL + """
.days{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:6px}
.day{background:#fff;border:2px solid #dcd8d1;border-radius:14px;text-align:center;padding:8px 0;font:700 15px Inter;color:#5c6672}
.day b{display:block;font:800 26px Inter;color:#1b1f24}
.slots{display:flex;flex-direction:column;gap:8px}
.slot{display:flex;justify-content:space-between;align-items:center;background:#fff;border:2px solid #dcd8d1;border-radius:14px;padding:12px 16px;font:700 19px Inter}
.slot em{font:800 12px Inter;font-style:normal;letter-spacing:.12em;text-transform:uppercase;background:#1b1f24;color:#F28C28;padding:5px 9px;border-radius:8px}
.pick{animation:sel .3s both;animation-delay:3.2s}
.d2{animation:sel .3s both;animation-delay:1.6s}
.sw{position:absolute;left:0;right:0;top:112px;bottom:0;background:#f5f3ef;transform:translateX(100%);animation:swin .6s cubic-bezier(.2,.8,.2,1) forwards;animation-delay:5.3s}
@keyframes swin{to{transform:none}}
.now{background:#fff;border-left:6px solid #F28C28;border-radius:14px;padding:14px 16px}
.now b{display:block;font:800 13px Inter;letter-spacing:.14em;color:#F28C28;text-transform:uppercase;margin-bottom:4px}
.now p{margin:0;font:700 19px/1.35 Inter}
.now small{display:block;margin-top:6px;font:500 16px/1.35 Inter;color:#5c6672}
.prog{position:relative;height:74px;margin:18px 6px 4px}
.prog .rail{position:absolute;left:14px;right:14px;top:12px;height:6px;background:#dcd8d1;border-radius:3px}
.prog .fill{position:absolute;left:14px;top:12px;height:6px;background:#F28C28;border-radius:3px;width:0;animation:fill 2.4s ease-in-out forwards;animation-delay:6.4s}
@keyframes fill{to{width:calc((100% - 28px) * .6)}}
.prog .st{position:absolute;top:0;width:70px;margin-left:-35px;text-align:center;font:700 11.5px Inter;color:#5c6672}
.prog .st i{display:block;margin:0 auto 8px;width:30px;height:30px;border-radius:50%;background:#dcd8d1;border:4px solid #f5f3ef}
.prog .st i.on{animation:on .2s both}
@keyframes on{to{background:#F28C28}}
.inc div{font:600 16px Inter;padding:8px 0;border-bottom:1px solid #e6e2db}
.inc span{font:800 12px Inter;letter-spacing:.1em;color:#F28C28;text-transform:uppercase;display:block}
.mail{display:flex;gap:12px;align-items:center;background:#fff;border-radius:14px;padding:12px 14px;margin-top:14px;font:600 16px/1.3 Inter}
.mail i{font-style:normal;width:40px;height:40px;border-radius:10px;background:#F28C28;display:flex;align-items:center;justify-content:center;font:800 20px Inter;color:#14171c;flex:none}
"""
labels = ["Received", "Estimate", "Approved", "Scheduled", "Complete", "Paid"]
sts = "".join(
    f'<div class="st" style="left:calc(14px + (100% - 28px) * {k/5})"><i class="{"on" if k <= 3 else ""}" style="animation-delay:{6.4 + 2.4*k/3 if k else 0:.2f}s"></i>{l}</div>'
    for k, l in enumerate(labels))
pick = f"""<div class="body">
<div class="lbl">Pick a day</div>
<div class="days"><div class="day">Mon<b>11</b></div><div class="day d2">Tue<b>12</b></div><div class="day">Wed<b>13</b></div><div class="day">Thu<b>14</b></div></div>
<div class="lbl">Pick a time</div>
<div class="slots">
<div class="slot a" style="--d:2.0s"><span>8:00 AM</span></div>
<div class="slot a" style="--d:2.2s"><span>1:00 PM</span></div>
<div class="slot pick a" style="--d:2.4s"><span>6:00 PM</span><em>Evening</em></div>
</div>
<div class="btn pop" style="--d:3.8s;margin-top:20px">Confirm Tue, Jan 12 &middot; 6 PM</div>
</div>
<div class="sw"><div class="body">
<div class="now"><b>Right now</b><p>You're scheduled for Tuesday, Jan 12 at 6 PM.</p><small>Next: your technician arrives and gets to work.</small></div>
<div class="prog"><div class="rail"></div><div class="fill"></div>{sts}</div>
<div class="mail fade" style="--d:8.6s"><i>&#9993;</i>Confirmation sent to your inbox</div>
<div class="lbl fade" style="--d:9.0s;margin-top:20px">What's included</div>
<div class="inc fade" style="--d:9.1s"><div><span>Safety first</span>Repair soft subfloor at tub</div><div><span>Repairs</span>Plane &amp; rehang 2 doors</div><div><span>Painting</span>Paint hallway walls</div></div>
</div></div>"""
page(2, left(2, "Pick a time", [("Evenings included", 2.4), ("Your own job tracker", 5.6), ("Follow every step", 6.8)])
     + phone(pick, "Schedule your visit"), extra_css=s3_css)

# ---------- 4. Done, on record ----------
s4_css = """
.ba{position:absolute;left:1080px;top:70px;width:720px;height:470px;border-radius:26px;overflow:hidden;box-shadow:0 40px 100px rgba(0,0,0,.55)}
.ba .p{position:absolute;inset:0}
.before{background:radial-gradient(160px 110px at 55% 55%,rgba(30,18,8,.75),transparent 70%),repeating-linear-gradient(90deg,#6b4a2c 0 128px,#5a3d24 128px 132px),#6b4a2c}
.after{background:linear-gradient(115deg,rgba(255,255,255,.0) 30%,rgba(255,255,255,.18) 45%,rgba(255,255,255,0) 60%),repeating-linear-gradient(90deg,#b98a5a 0 128px,#a5784b 128px 132px);
 clip-path:inset(0 0 0 100%);animation:wipe 2.4s ease-in-out forwards;animation-delay:1.4s}
@keyframes wipe{to{clip-path:inset(0 0 0 0)}}
.div{position:absolute;top:0;bottom:0;width:8px;margin-left:-4px;background:#fff;left:100%;animation:mv 2.4s ease-in-out forwards;animation-delay:1.4s;box-shadow:0 0 20px rgba(0,0,0,.4)}
@keyframes mv{to{left:0%;opacity:0}}
.tagb{position:absolute;top:22px;font:800 20px Inter;letter-spacing:.2em;background:rgba(0,0,0,.6);padding:8px 14px;border-radius:10px}
.badge{position:absolute;left:1110px;top:470px;background:#1d8a4c;color:#fff;font:800 30px Inter;padding:16px 26px;border-radius:18px;box-shadow:0 20px 50px rgba(0,0,0,.4)}
.rec{position:absolute;left:1080px;top:600px;width:720px}
.rec .row{display:flex;align-items:center;gap:16px;padding:12px 0;border-bottom:1px solid #e6e2db;font:700 21px Inter}
.rec .row:last-child{border:0}
.rec .row i{font-style:normal;width:44px;height:44px;border-radius:12px;background:#f5f3ef;display:flex;align-items:center;justify-content:center;font-size:22px;flex:none}
.rec .row span{margin-left:auto;font:600 17px Inter;color:#5c6672}
"""
s4 = """<div class="ba a" style="--d:.3s"><div class="p before"><svg width="720" height="470" style="position:absolute;inset:0"><path d="M280 220 l40 30 l-10 40 l50 25 M360 270 l30 -20 l40 10" stroke="#1d120a" stroke-width="5" fill="none"/></svg></div>
<div class="p after"></div><div class="div"></div>
<div class="tagb" style="left:22px">BEFORE</div><div class="tagb fade" style="right:22px;--d:3.6s">AFTER</div></div>
<div class="badge pop" style="--d:4.0s">&#10003; Job complete</div>
<div class="rec card a" style="--d:5.2s"><h3>48 Harbor Pointe Ct &middot; Home record</h3>
<div class="row a" style="--d:5.8s"><i>&#128247;</i>12 photos of the finished work<span>Jan 12</span></div>
<div class="row a" style="--d:6.4s"><i>&#129534;</i>Receipt #1042<span>Paid</span></div>
<div class="row a" style="--d:7.0s"><i>&#128295;</i>Subfloor, doors, hallway paint<span>On record</span></div>
</div>"""
page(3, left(3, "Done,<br>on record", [("Photos of the finished work", 1.6), ("Your receipt", 6.4), ("Saved to your home", 7.0)])
     + s4, extra_css=s4_css)

json.dump(DUR, open(OUT / "durations.json", "w"))
print("ok")
