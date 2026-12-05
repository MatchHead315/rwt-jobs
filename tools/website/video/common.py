"""Generates one HTML file per scene for the RWT 'start to finish' video."""
import pathlib, json

OUT = pathlib.Path(__file__).parent / "scenes"
OUT.mkdir(exist_ok=True)

DUR = [12, 16, 20, 14, 13, 15, 12, 11, 12]
STEPS = ["Request", "Review", "Estimate", "Schedule", "Work", "Invoice"]

CSS = r"""
*{box-sizing:border-box}
body{margin:0;width:1920px;height:1080px;overflow:hidden;background:#0f1216;font-family:Inter,sans-serif;color:#fff}
.bg{position:absolute;inset:0;background:
 radial-gradient(1200px 800px at 78% 40%, rgba(242,140,40,.13), transparent 60%),
 radial-gradient(900px 700px at 10% 90%, rgba(60,90,130,.25), transparent 60%), #0f1216}
.hz{position:absolute;left:0;right:0;bottom:0;height:14px;background:repeating-linear-gradient(-45deg,#F28C28 0 26px,#1a1d22 26px 52px)}
.stage{position:absolute;inset:0;animation:sIn .5s ease both, sOut .5s ease both;animation-delay:0s,var(--out)}
@keyframes sIn{from{opacity:0}} @keyframes sOut{to{opacity:0}}
.a{animation:up .7s cubic-bezier(.2,.8,.2,1) both;animation-delay:var(--d,0s)}
@keyframes up{from{opacity:0;transform:translateY(40px)}}
.pop{animation:pop .55s cubic-bezier(.3,1.5,.5,1) both;animation-delay:var(--d,0s)}
@keyframes pop{from{opacity:0;transform:scale(.5)}}
.fade{animation:fd .5s ease both;animation-delay:var(--d,0s)} @keyframes fd{from{opacity:0}}
.left{position:absolute;left:130px;top:0;bottom:60px;width:860px;display:flex;flex-direction:column;justify-content:center}
.step{font:700 28px Inter;color:#F28C28;letter-spacing:.22em;text-transform:uppercase}
h1{font-family:'Archivo Black';font-weight:400;font-size:88px;line-height:1.02;margin:16px 0 40px;letter-spacing:-.01em}
.pt{font-size:38px;color:#d6dce4;margin:12px 0;display:flex;align-items:center;gap:22px}
.pt i{width:46px;height:46px;border-radius:50%;background:#F28C28;color:#14171c;font:800 26px Inter;font-style:normal;display:flex;align-items:center;justify-content:center;flex:none}
.brand{position:absolute;left:130px;bottom:58px;font:800 20px Inter;letter-spacing:.24em;color:#8b95a3}
.brand b{color:#F28C28}
.dots{position:absolute;left:560px;bottom:52px;display:flex;gap:10px}
.dots span{font:700 17px Inter;padding:8px 16px;border-radius:30px;background:#1c2129;color:#6f7a88;letter-spacing:.04em}
.dots span.on{background:#F28C28;color:#14171c}
.dots span.done{color:#c9d1db}
.phone{position:absolute;right:210px;top:84px;width:470px;height:912px;border-radius:66px;background:#07090b;padding:16px;box-shadow:0 50px 140px rgba(0,0,0,.65),0 0 0 3px #2b313a}
.screen{width:100%;height:100%;border-radius:52px;background:#f5f3ef;color:#1b1f24;overflow:hidden;position:relative}
.sb{height:44px;display:flex;justify-content:space-between;align-items:flex-end;padding:0 34px 4px;font:700 17px Inter}
.ah{background:#1b1f24;color:#fff;padding:14px 26px 16px;margin-top:6px}
.ah small{display:block;font:800 12px Inter;letter-spacing:.2em;color:#F28C28}
.ah div{font:800 26px Inter;margin-top:2px}
.body{padding:18px 22px}
.lbl{font:700 14px Inter;color:#5c6672;letter-spacing:.06em;text-transform:uppercase;margin:16px 0 8px}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{font:600 17px Inter;padding:9px 15px;border-radius:22px;background:#fff;border:2px solid #dcd8d1;color:#333}
.field{background:#fff;border:2px solid #dcd8d1;border-radius:14px;padding:12px 14px;font:500 18px/1.4 Inter;min-height:52px;color:#1b1f24}
.caret{display:inline-block;width:2px;height:20px;background:#F28C28;vertical-align:-3px;margin-left:1px}
.btn{background:#F28C28;color:#14171c;font:800 20px Inter;text-align:center;padding:16px;border-radius:16px}
.card{background:#fff;border-radius:22px;padding:22px 26px;color:#1b1f24;box-shadow:0 30px 80px rgba(0,0,0,.45)}
.card h3{margin:0 0 12px;font:800 15px Inter;letter-spacing:.14em;text-transform:uppercase;color:#F28C28}
.ok{color:#1d8a4c;font-weight:800}
"""

JS = r"""
function render(t){
  document.getAnimations().forEach(a=>{a.pause();a.currentTime=t*1000;});
  document.querySelectorAll('[data-text]').forEach(el=>{
    const s=+el.dataset.s, cps=+(el.dataset.cps||22), txt=el.dataset.text;
    const n=Math.max(0,Math.min(txt.length,Math.floor((t-s)*cps)));
    const typing = t>=s && n<txt.length;
    el.innerHTML = txt.slice(0,n).replace(/&/g,'&amp;').replace(/</g,'&lt;') + (typing || (t>=s-0.6 && n==0 && t>=s-0.6 && t<s) ? '<span class="caret"></span>':'');
  });
  if(window.extra) window.extra(t);
}
"""


