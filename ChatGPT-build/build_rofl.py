#!/usr/bin/env python3
"""Build a separate ROFL variant with snowfall only; never modify the normal autonomous HTML."""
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


CSS = r"""
/* ROFL variant: snowfall only; the original page layout remains unchanged */
#homeSnow.rofl-snow-canvas{position:fixed;inset:0;width:100vw;height:100vh;display:block;z-index:0;pointer-events:none;opacity:.76;transition:opacity .25s ease}
#homeSnow.rofl-snow-canvas.is-hidden{opacity:0;visibility:hidden}
.page{position:relative;z-index:1}
"""

JS = r"""<script>
/* Home-only snowfall; no game or casino logic */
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
})();
</script>"""


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    html = SOURCE.read_text(encoding="utf-8")

    title = '<title>Курсовые материалы — МДК 04.01</title>'
    html = replace_once(
        html,
        title,
        '<title>Курсовые материалы — МДК 04.01 · Snow edition</title>',
        "snow edition page title",
    )

    body_marker = '<body data-theme="light">'
    if html.count(body_marker) != 1:
        raise RuntimeError("Could not find the original body opening tag")
    html = html.replace(
        body_marker,
        body_marker + '\n<canvas id="homeSnow" class="rofl-snow-canvas" aria-hidden="true"></canvas>',
        1,
    )

    home_marker = '    </div></section>\n  </div>\n  <section class="view" id="contentView">'
    if html.count(home_marker) != 1:
        raise RuntimeError("Could not identify the unchanged home-view closing point")

    if html.count("</style>") != 1:
        raise RuntimeError("Expected one main stylesheet")
    html = html.replace("</style>", CSS + "\n</style>", 1)
    html = replace_once(html, "</body>", JS + "\n</body>", "body closing tag")

    embedded_images = html.count("data:image/")
    external_images = len(re.findall(r'<img\b[^>]*src=["\']https?://', html, flags=re.I))
    if embedded_images != 20 or external_images:
        raise RuntimeError(f"Image autonomy check failed: {embedded_images} embedded, {external_images} external")

    if html.count('id="homeSnow"') != 1 or html.count("function drawSnowflake(f){") != 1:
        raise RuntimeError("The snowfall canvas or drawing routine is missing or duplicated")

    forbidden = (
        'id="roflCasino"',
        'id="roflSpinButton"',
        'data-rofl-reel',
        "slot-machine-shell",
        "slot-reel-frame",
        "slot-paytable",
        "rofl-status",
        "rofl-stats",
        "Math.random()<0.10",
        "FROST ARCADE",
        "LUCKY SLOT",
    )
    for marker in forbidden:
        if marker.casefold() in html.casefold():
            raise RuntimeError(f"Casino content is not allowed in the snow-only build: {marker}")

    if html.count("data-download=") != 3:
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
    print("Snowfall only: no casino markup, styles, or event handlers.")
    print("Original mdk0401_autonomous.html was read-only and has not been modified.")


if __name__ == "__main__":
    main()
