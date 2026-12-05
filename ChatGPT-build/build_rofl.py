#!/usr/bin/env python3
"""Build a separate ROFL variant; never modify the normal autonomous HTML."""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "ChatGPT-build"
SOURCE = BUILD / "mdk0401_autonomous.html"
OUTPUT = BUILD / "mdk0401_autonomous_rofl.html"


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"Expected one {label}; found {count}")
    return source.replace(old, new, 1)


CASINO = """    </div></section>

    <section class="rofl-casino" id="roflCasino" aria-label="Развлекательный игровой автомат">
      <div class="rofl-casino-topline">
        <span class="rofl-casino-eyebrow"><span class="rofl-live-dot"></span> FROST ARCADE <span class="rofl-divider">/</span> MINI SLOT</span>
        <span class="rofl-casino-mark">✦ WINTER EDITION</span>
      </div>
      <div class="rofl-casino-heading">
        <div>
          <h2>Снежный джекпот</h2>
          <p>Без ставок: поймай три одинаковых символа и забери победу</p>
        </div>
        <span class="rofl-casino-icon" aria-hidden="true">🎰</span>
      </div>
      <div class="rofl-slot-machine">
        <div class="rofl-reels" aria-label="Три игровых барабана">
          <div class="rofl-reel"><span data-rofl-reel>🍒</span></div>
          <div class="rofl-reel"><span data-rofl-reel>💎</span></div>
          <div class="rofl-reel"><span data-rofl-reel>⭐</span></div>
        </div>
        <button class="rofl-spin-button" id="roflSpinButton" type="button">
          <span>КРУТИТЬ</span><span class="rofl-spin-icon" aria-hidden="true">✦</span>
        </button>
      </div>
      <div class="rofl-status-row">
        <p class="rofl-status" id="roflStatus" aria-live="polite">Готов? Испытай удачу ✨</p>
        <span class="rofl-status-hint">3 × MATCH</span>
      </div>
      <div class="rofl-stats" aria-label="Статистика игры">
        <div><span>ПРОКРУТКИ</span><strong id="roflSpins">0</strong></div>
        <div><span>ДЖЕКПОТЫ</span><strong id="roflWins">0</strong></div>
        <div><span>ШАНС ПОБЕДЫ</span><strong>10%</strong></div>
      </div>
    </section>
  </div>
  <section class="view" id="contentView">"""

CSS = r"""
/* ROFL HOME EDITION — snowfall + mini slot, strictly scoped to the home view */
#homeSnow.rofl-snow-canvas{position:fixed;inset:0;width:100vw;height:100vh;display:block;z-index:0;pointer-events:none;opacity:.76;transition:opacity .25s ease}
#homeSnow.rofl-snow-canvas.is-hidden{opacity:0;visibility:hidden}
.page{position:relative;z-index:1}
#homeView.active{display:flex;flex-direction:column;min-height:calc(100vh - 170px);min-height:calc(100svh - 170px)}
#homeView.active>.group:last-of-type{margin-bottom:20px}
.rofl-casino{position:relative;isolation:isolate;overflow:hidden;margin-top:auto;padding:18px 19px 15px;border:1px solid rgba(164,190,255,.25);border-radius:22px;color:#f4f7ff;background:radial-gradient(ellipse at 9% 0%,rgba(55,207,255,.22),transparent 43%),radial-gradient(ellipse at 98% 100%,rgba(167,93,255,.24),transparent 46%),linear-gradient(135deg,#101827 0%,#19172d 55%,#111d30 100%);box-shadow:0 18px 44px rgba(0,0,0,.24),inset 0 1px 0 rgba(255,255,255,.09)}
.rofl-casino:before{content:"";position:absolute;z-index:-1;inset:0;opacity:.18;background-image:radial-gradient(rgba(220,237,255,.75) .7px,transparent .8px);background-size:18px 18px;mask-image:linear-gradient(120deg,#000,transparent 70%);pointer-events:none}
.rofl-casino:after{content:"";position:absolute;z-index:-1;right:-60px;top:-100px;width:210px;height:210px;border:1px solid rgba(170,204,255,.13);border-radius:50%;box-shadow:0 0 0 18px rgba(170,204,255,.025),0 0 0 38px rgba(170,204,255,.02);pointer-events:none}
.rofl-casino-topline{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:8px}
.rofl-casino-eyebrow{display:flex;align-items:center;gap:7px;color:#a8c8ed;font:800 9px/1.2 Arial,Helvetica,sans-serif;letter-spacing:.16em}
.rofl-live-dot{width:6px;height:6px;flex:none;border-radius:50%;background:#79edc1;box-shadow:0 0 10px rgba(121,237,193,.8)}
.rofl-divider{color:rgba(255,255,255,.35)}
.rofl-casino-mark{color:rgba(232,239,255,.48);font:700 8px/1 Arial,Helvetica,sans-serif;letter-spacing:.13em;white-space:nowrap}
.rofl-casino-heading{display:flex;align-items:center;justify-content:space-between;gap:12px}
.rofl-casino-heading h2{margin:0;color:#fff;font:800 22px/1.12 Arial,Helvetica,sans-serif;letter-spacing:-.035em}
.rofl-casino-heading p{margin:5px 0 0;color:#afbdd2;font:12px/1.4 Arial,Helvetica,sans-serif}
.rofl-casino-icon{width:42px;height:42px;display:grid;place-items:center;flex:none;border:1px solid rgba(255,255,255,.13);border-radius:14px;background:rgba(255,255,255,.07);font-size:23px;filter:drop-shadow(0 3px 8px rgba(0,0,0,.25))}
.rofl-slot-machine{display:flex;align-items:center;justify-content:space-between;gap:13px;margin:15px 0 10px}
.rofl-reels{display:flex;align-items:center;gap:8px}
.rofl-reel{width:clamp(52px,14vw,66px);height:62px;display:grid;place-items:center;overflow:hidden;border:1px solid rgba(193,216,255,.46);border-radius:15px;background:linear-gradient(155deg,#f9fbff 0%,#dce8f8 100%);box-shadow:inset 0 2px 5px rgba(255,255,255,.9),0 5px 13px rgba(0,0,0,.25)}
.rofl-reel span{display:block;font-family:Arial,sans-serif;font-size:30px;line-height:1;filter:drop-shadow(0 3px 2px rgba(31,48,77,.18));will-change:transform,filter}
.rofl-spin-button{min-width:122px;min-height:48px;display:flex;align-items:center;justify-content:center;gap:10px;padding:12px 17px;border:1px solid rgba(255,255,255,.25);border-radius:14px;color:#10182a;background:linear-gradient(135deg,#b9f4f0 0%,#7ed8f7 45%,#b4a2ff 100%);box-shadow:0 7px 20px rgba(85,184,235,.22),inset 0 1px 0 rgba(255,255,255,.7);font:900 12px/1 Arial,Helvetica,sans-serif;letter-spacing:.12em;cursor:pointer;transition:transform .16s ease,filter .16s ease,opacity .16s ease}
.rofl-spin-button:hover{filter:brightness(1.08);transform:translateY(-1px)}
.rofl-spin-button:active{transform:translateY(1px) scale(.99)}
.rofl-spin-button:disabled{opacity:.62;cursor:wait;transform:none}
.rofl-spin-icon{font-size:17px;line-height:10px}
.rofl-casino.is-spinning .rofl-reel span{animation:rofl-reel-jitter .12s linear infinite;filter:blur(.45px)}
@keyframes rofl-reel-jitter{0%{transform:translateY(-5px) scale(.96)}50%{transform:translateY(5px) scale(1.03)}100%{transform:translateY(-5px) scale(.96)}}
.rofl-status-row{display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:23px}
.rofl-status{margin:0;color:#d9e8fb;font:600 11px/1.35 Arial,Helvetica,sans-serif}
.rofl-status.is-win{color:#ffe28c;text-shadow:0 0 13px rgba(255,214,106,.45)}
.rofl-status-hint{flex:none;color:#91a9c8;font:800 8px/1 Arial,Helvetica,sans-serif;letter-spacing:.15em}
.rofl-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;margin-top:10px;padding-top:10px;border-top:1px solid rgba(204,222,255,.15)}
.rofl-stats>div{display:flex;align-items:center;justify-content:space-between;gap:5px;min-width:0}
.rofl-stats span{color:#8fa4c0;font:700 8px/1.2 Arial,Helvetica,sans-serif;letter-spacing:.09em}
.rofl-stats strong{color:#f3f6ff;font:800 13px/1 Arial,Helvetica,sans-serif;font-variant-numeric:tabular-nums}
.rofl-casino.is-winning{border-color:rgba(255,220,124,.72);box-shadow:0 0 0 1px rgba(255,220,124,.16),0 0 32px rgba(255,201,97,.18),0 18px 44px rgba(0,0,0,.24)}
.rofl-casino.is-winning .rofl-reel{border-color:#ffe08b;box-shadow:0 0 18px rgba(255,214,106,.35),inset 0 2px 5px rgba(255,255,255,.9)}
@media(max-width:600px){
 #homeView.active{min-height:calc(100svh - 135px)}
 .rofl-casino{padding:15px 14px 13px;border-radius:19px}
 .rofl-casino-topline{margin-bottom:7px}
 .rofl-casino-eyebrow{font-size:8px;letter-spacing:.13em}
 .rofl-casino-mark{font-size:7px}
 .rofl-casino-heading h2{font-size:20px}
 .rofl-casino-heading p{max-width:245px;font-size:11px}
 .rofl-casino-icon{width:38px;height:38px;border-radius:12px;font-size:21px}
 .rofl-slot-machine{display:grid;grid-template-columns:1fr;gap:10px;margin:13px 0 8px}
 .rofl-reels{justify-content:center;gap:9px}
 .rofl-reel{width:clamp(54px,17vw,66px);height:58px;border-radius:14px}
 .rofl-reel span{font-size:28px}
 .rofl-spin-button{width:100%;min-height:43px}
 .rofl-status{font-size:10px}
 .rofl-stats{gap:5px;margin-top:8px;padding-top:8px}
 .rofl-stats span{font-size:7px;letter-spacing:.06em}
 .rofl-stats strong{font-size:12px}
}
@media(max-width:360px){.rofl-casino-mark{display:none}.rofl-status-hint{font-size:7px}.rofl-stats span{font-size:6px}}
@media(prefers-reduced-motion:reduce){.rofl-casino,.rofl-casino *{scroll-behavior:auto!important;animation:none!important;transition:none!important}}
"""

JS = r"""<script>
/* FROST ARCADE — isolated home-only visual layer and slot game */
(function(){
  'use strict';
  const home=document.getElementById('homeView');
  const canvas=document.getElementById('homeSnow');
  if(!home||!canvas) return;
  const ctx=canvas.getContext('2d',{alpha:true});
  if(!ctx) return;
  const reducedMotion=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let width=0,height=0,dpr=1,flakes=[],frameId=0,lastTime=0,active=false;
  const random=(min,max)=>Math.random()*(max-min)+min;
  function makeFlake(randomY){
    return {x:random(0,width),y:randomY?random(-height,height):random(-35,-5),r:random(2.2,6.2),speed:random(.42,1.45),drift:random(.18,.75),phase:random(0,Math.PI*2),rotation:random(0,Math.PI*2),spin:random(-.006,.006),alpha:random(.28,.78)};
  }
  function resize(){
    width=Math.max(1,window.innerWidth);height=Math.max(1,window.innerHeight);dpr=Math.min(window.devicePixelRatio||1,2);
    canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);
    ctx.setTransform(dpr,0,0,dpr,0,0);
    const count=Math.min(112,Math.max(38,Math.round(width*height/9200)));
    flakes=Array.from({length:count},()=>makeFlake(true));
  }
  function drawSnowflake(f){
    ctx.save();ctx.translate(f.x,f.y);ctx.rotate(f.rotation);ctx.globalAlpha=f.alpha;
    ctx.lineWidth=Math.max(.65,f.r*.075);ctx.lineCap='round';ctx.lineJoin='round';
    const dark=document.body.dataset.theme==='dark';
    ctx.strokeStyle=dark?'rgba(232,245,255,.92)':'rgba(94,125,151,.72)';
    for(let arm=0;arm<6;arm++){
      ctx.save();ctx.rotate(arm*Math.PI/3);
      ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(0,-f.r);ctx.stroke();
      const forkStart=-f.r*.62,forkLength=f.r*.27;
      ctx.beginPath();ctx.moveTo(0,forkStart);ctx.lineTo(-forkLength*.72,forkStart+forkLength*.72);ctx.moveTo(0,forkStart);ctx.lineTo(forkLength*.72,forkStart+forkLength*.72);ctx.stroke();
      ctx.beginPath();ctx.moveTo(0,-f.r*.86);ctx.lineTo(-forkLength*.42,-f.r*.58);ctx.moveTo(0,-f.r*.86);ctx.lineTo(forkLength*.42,-f.r*.58);ctx.stroke();
      ctx.restore();
    }
    ctx.beginPath();ctx.arc(0,0,Math.max(.5,f.r*.085),0,Math.PI*2);ctx.fillStyle=dark?'rgba(255,255,255,.95)':'rgba(105,139,166,.8)';ctx.fill();
    ctx.restore();
  }
  function animate(now){
    frameId=0;
    if(!active||document.hidden||reducedMotion) return;
    const delta=lastTime?Math.min(2,(now-lastTime)/16.67):1;lastTime=now;
    ctx.clearRect(0,0,width,height);
    for(const f of flakes){
      f.y+=f.speed*delta;f.x+=Math.sin(now*.00045+f.phase)*f.drift*delta+.08*delta;f.rotation+=f.spin*delta;
      if(f.y>height+14){f.y=random(-32,-7);f.x=random(0,width)}
      if(f.x>width+12)f.x=-12;if(f.x< -12)f.x=width+12;
      drawSnowflake(f);
    }
    frameId=requestAnimationFrame(animate);
  }
  function syncSnow(){
    active=home.classList.contains('active')&&!document.hidden;
    canvas.classList.toggle('is-hidden',!active);
    if(active&&!reducedMotion&&!frameId){lastTime=0;frameId=requestAnimationFrame(animate)}
    if((!active||reducedMotion)&&frameId){cancelAnimationFrame(frameId);frameId=0;ctx.clearRect(0,0,width,height)}
  }
  resize();
  if('MutationObserver' in window)new MutationObserver(syncSnow).observe(home,{attributes:true,attributeFilter:['class']});
  window.addEventListener('resize',resize,{passive:true});
  document.addEventListener('visibilitychange',syncSnow);
  syncSnow();

  const button=document.getElementById('roflSpinButton');
  const casino=document.getElementById('roflCasino');
  const status=document.getElementById('roflStatus');
  const spinCounter=document.getElementById('roflSpins');
  const winCounter=document.getElementById('roflWins');
  const reels=Array.from(document.querySelectorAll('[data-rofl-reel]'));
  if(!button||!casino||!status||reels.length!==3)return;
  const symbols=['🍒','🍋','🍀','💎','⭐','🔔','🧊'];
  const randomSymbol=()=>symbols[Math.floor(Math.random()*symbols.length)];
  function getOutcome(){
    if(Math.random()<0.10){const symbol=randomSymbol();return [symbol,symbol,symbol]}
    let result;
    do{result=[randomSymbol(),randomSymbol(),randomSymbol()]}while(result[0]===result[1]&&result[1]===result[2]);
    return result;
  }
  let spins=0,wins=0,busy=false;
  button.addEventListener('click',function(){
    if(busy)return;
    busy=true;spins++;spinCounter.textContent=String(spins);
    const outcome=getOutcome();
    casino.classList.remove('is-winning');casino.classList.add('is-spinning');
    status.classList.remove('is-win');status.textContent='Барабаны уже крутятся…';
    button.disabled=true;button.querySelector('span').textContent='КРУТИТСЯ';
    const rolling=window.setInterval(()=>{reels.forEach(reel=>{reel.textContent=randomSymbol()})},78);
    window.setTimeout(()=>{
      window.clearInterval(rolling);
      reels.forEach((reel,index)=>{reel.textContent=outcome[index]});
      casino.classList.remove('is-spinning');button.disabled=false;button.querySelector('span').textContent='КРУТИТЬ';busy=false;
      const won=outcome[0]===outcome[1]&&outcome[1]===outcome[2];
      if(won){
        wins++;winCounter.textContent=String(wins);casino.classList.add('is-winning');status.classList.add('is-win');status.textContent='ДЖЕКПОТ! ТРИ В РЯД — КРАСОТА! ✨';
      }else{
        const messages=['Почти! Следующая прокрутка может быть твоей.','Символы разлетелись. Ещё попытка?','Зима любит интригу — крути ещё!','Не совпало, но выглядит красиво.'];
        status.textContent=messages[Math.floor(Math.random()*messages.length)];
      }
    },980);
  });
})();
</script>"""


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    html = SOURCE.read_text(encoding="utf-8")
    html = replace_once(html, '<title>Курсовые материалы — МДК 04.01</title>', '<title>Курсовые материалы — МДК 04.01 · ROFL edition</title>', "ROFL page title")

    body_marker = '<body data-theme="light">'
    if html.count(body_marker) != 1:
        raise RuntimeError("Could not find the original body opening tag")
    html = html.replace(
        body_marker,
        body_marker + '\n<canvas id="homeSnow" class="rofl-snow-canvas" aria-hidden="true"></canvas>',
        1,
    )

    home_marker = '    </div></section>\n  </div>\n  <section class="view" id="contentView">'
    html = replace_once(html, home_marker, CASINO, "home view insertion point")

    if html.count("</style>") != 1:
        raise RuntimeError("Expected one main stylesheet")
    html = html.replace("</style>", CSS + "\n</style>", 1)
    html = replace_once(html, "</body>", JS + "\n</body>", "body closing tag")

    embedded_images = html.count("data:image/")
    external_images = len(re.findall(r'<img\b[^>]*src=["\']https?://', html, flags=re.I))
    if embedded_images != 20 or external_images:
        raise RuntimeError(f"Image autonomy check failed: {embedded_images} embedded, {external_images} external")
    if html.count('id="roflCasino"') != 1 or html.count('id="homeSnow"') != 1:
        raise RuntimeError("ROFL elements are missing or duplicated")
    if html.count("<span data-rofl-reel>") != 3:
        raise RuntimeError("The slot must contain exactly three reels")
    if "Math.random()<0.10" not in html:
        raise RuntimeError("The 10% win branch is missing")
    if html.count('data-download=') != 3:
        raise RuntimeError("The three original download controls must remain")
    if html.count('class="notification-item"') != 2 or '<span class="notification-badge">2</span>' not in html:
        raise RuntimeError("Original notifications changed unexpectedly")
    if '<script src=' in html or '<link rel="stylesheet" href=' in html:
        raise RuntimeError("External script or stylesheet dependencies are not allowed")

    scripts = re.findall(r"<script\b[^>]*>([\s\S]*?)</script\s*>", html, flags=re.I)
    node = shutil.which("node")
    if node:
        with tempfile.TemporaryDirectory(prefix="mdk-rofl-js-") as temp_dir:
            for index, code in enumerate(scripts, start=1):
                path = Path(temp_dir) / f"inline-{index}.js"
                path.write_text(code, encoding="utf-8")
                check = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                if check.returncode:
                    raise RuntimeError(f"JavaScript syntax failed in block {index}:\n{check.stderr or check.stdout}")

    OUTPUT.write_text(html, encoding="utf-8", newline="\n")
    print(f"Built {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size} bytes)")
    print(f"Embedded images: {embedded_images}; external image sources: {external_images}")
    print(f"Inline JavaScript blocks: {len(scripts)}; syntax check: {'OK' if node else 'SKIPPED (Node.js unavailable)'}")
    print("Original mdk0401_autonomous.html was read-only and has not been modified.")


if __name__ == "__main__":
    main()
