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

    <section class="rofl-casino" id="roflCasino" aria-label="Механический игровой автомат">
      <div class="slot-machine-shell">
        <div class="slot-top-arch">
          <div class="slot-arch-inner">
            <div class="slot-arch-stars" aria-hidden="true"><span>✿</span><span>✦</span><span>✿</span></div>
            <div class="slot-marquee">
              <span class="slot-marquee-small">LUCKY</span>
              <strong>SLOT</strong>
              <span class="slot-marquee-bottom">777 · FRUIT MACHINE</span>
            </div>
            <span class="slot-arch-lamp slot-arch-lamp-left" aria-hidden="true"></span>
            <span class="slot-arch-lamp slot-arch-lamp-right" aria-hidden="true"></span>
          </div>
        </div>

        <div class="slot-paytable" aria-label="Таблица выигрышных комбинаций">
          <div class="slot-paytable-title"><span>✦</span> WINNING <span>✦</span></div>
          <div class="slot-paytable-grid">
            <div class="paytable-row">
              <span class="pay-symbol">🍒 🍒 🍒</span><b>×8</b>
              <span class="pay-symbol">🔔 🔔 🔔</span><b>×6</b>
            </div>
            <div class="paytable-row">
              <span class="pay-symbol pay-seven">7&nbsp; 7&nbsp; 7</span><b>×10</b>
              <span class="pay-symbol">🍇 🍇 🍇</span><b>×5</b>
            </div>
            <div class="paytable-row">
              <span class="pay-symbol">⭐ ⭐ ⭐</span><b>×4</b>
              <span class="pay-symbol">🍋 🍋 🍋</span><b>×3</b>
            </div>
          </div>
        </div>

        <div class="slot-reel-frame">
          <div class="slot-reel-side slot-reel-side-left" aria-hidden="true">‹</div>
          <div class="slot-reels" aria-label="Три вертикальных барабана">
            <div class="reel-viewport"><div class="reel-strip" data-rofl-reel><span class="reel-symbol">🍒</span><span class="reel-symbol symbol-seven">7</span><span class="reel-symbol">🍊</span></div></div>
            <div class="reel-viewport"><div class="reel-strip" data-rofl-reel><span class="reel-symbol">🍇</span><span class="reel-symbol symbol-seven">7</span><span class="reel-symbol">🍇</span></div></div>
            <div class="reel-viewport"><div class="reel-strip" data-rofl-reel><span class="reel-symbol">🍒</span><span class="reel-symbol symbol-seven">7</span><span class="reel-symbol">🍋</span></div></div>
          </div>
          <div class="slot-payline" aria-hidden="true"></div>
          <div class="slot-reel-side slot-reel-side-right" aria-hidden="true">›</div>
        </div>

        <div class="slot-lower-panel" aria-label="Панель автомата">
          <span class="slot-panel-orbit slot-panel-orbit-left" aria-hidden="true"></span>
          <span class="slot-panel-orbit slot-panel-orbit-right" aria-hidden="true"></span>
          <span class="slot-lower-word">BONUS</span>
          <span class="slot-smiley" aria-hidden="true">☺</span>
          <span class="slot-lower-word">WINNER</span>
        </div>
        <div class="slot-base-panels" aria-hidden="true">
          <span></span><span class="slot-base-center">777</span><span></span>
        </div>

        <button class="slot-lever" id="roflSpinButton" type="button" aria-label="Потянуть рычаг и запустить барабаны" title="Потянуть рычаг">
          <span class="slot-lever-base"></span>
          <span class="slot-lever-arm"><span class="slot-lever-ball"></span></span>
        </button>
      </div>

      <div class="slot-game-footer">
        <p class="rofl-status" id="roflStatus" aria-live="polite">Потяни рычаг — проверим удачу ✨</p>
        <div class="rofl-stats" aria-label="Статистика игры">
          <div><span>ПРОКРУТКИ</span><strong id="roflSpins">0</strong></div>
          <div><span>ДЖЕКПОТЫ</span><strong id="roflWins">0</strong></div>
          <div><span>ШАНС</span><strong>10%</strong></div>
        </div>
      </div>
    </section>
  </div>
"""

CSS = r"""
/* ROFL HOME EDITION — preserve snowfall; rebuild only the mechanical slot */
#homeSnow.rofl-snow-canvas{position:fixed;inset:0;width:100vw;height:100vh;display:block;z-index:0;pointer-events:none;opacity:.76;transition:opacity .25s ease}
#homeSnow.rofl-snow-canvas.is-hidden{opacity:0;visibility:hidden}
.page{position:relative;z-index:1}
#homeView.active{display:flex;flex-direction:column;min-height:calc(100vh - 170px);min-height:calc(100svh - 170px)}
#homeView.active>.group:last-of-type{margin-bottom:20px}

.rofl-casino{position:relative;isolation:isolate;width:min(100%,420px);margin:auto auto 0;padding:24px 44px 12px 0;color:#f9efda;font-family:Arial,Helvetica,sans-serif}
.slot-machine-shell{position:relative;width:100%;max-width:342px;margin:0 0 0 auto;padding:9px 10px 10px;border:2px solid #68451e;border-radius:49% 49% 15px 15px / 11% 11% 12px 12px;background:linear-gradient(90deg,#66401d 0%,#a87332 4%,#e0c071 10%,#a67432 17%,#f0d48a 27%,#9a692c 38%,#e0bd68 49%,#936126 61%,#e9cd7d 74%,#996629 86%,#f3d991 94%,#68431e 100%);box-shadow:0 17px 34px rgba(0,0,0,.42),inset 0 0 0 2px rgba(255,239,185,.46),inset 0 0 0 5px rgba(83,49,16,.48),inset 0 10px 17px rgba(255,246,203,.35),inset 0 -12px 16px rgba(53,29,9,.48)}
.slot-machine-shell:before{content:"";position:absolute;inset:7px;border:1px solid rgba(255,231,163,.58);border-radius:48% 48% 10px 10px / 10% 10% 10px 10px;pointer-events:none}
.slot-machine-shell:after{content:"";position:absolute;inset:12px 6px 5px;border:1px solid rgba(77,47,17,.4);border-top:0;border-radius:0 0 10px 10px;pointer-events:none}

.slot-top-arch{position:relative;z-index:1;width:84%;height:100px;margin:0 auto -2px;padding:7px 8px 0;border:4px double #b9904a;border-bottom:0;border-radius:50% 50% 0 0 / 100% 100% 0 0;background:radial-gradient(ellipse at 50% 100%,#342412 0%,#17120c 60%,#080807 100%);box-shadow:inset 0 5px 9px rgba(255,222,151,.15),0 -2px 7px rgba(255,232,171,.25)}
.slot-arch-inner{position:relative;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;border-bottom:4px solid #9f7738}
.slot-arch-stars{position:absolute;top:6px;left:0;right:0;display:flex;justify-content:space-between;padding:0 18px;color:#d9a44c;font-size:13px;text-shadow:0 0 5px #e68d32}
.slot-marquee{display:flex;flex-direction:column;align-items:center;justify-content:center;margin-top:6px;color:#f2d58c;text-align:center;text-shadow:0 2px 0 #6d2c12,0 0 8px rgba(255,177,57,.75)}
.slot-marquee-small{font:900 15px/.95 Georgia,serif;letter-spacing:.16em;color:#e9bd57}
.slot-marquee strong{margin-top:2px;color:#ffd66c;font:900 23px/.93 Georgia,serif;letter-spacing:.14em;-webkit-text-stroke:.5px #783f19}
.slot-marquee-bottom{margin-top:5px;color:#d3b36e;font:800 6px/1 Arial,sans-serif;letter-spacing:.18em}
.slot-arch-lamp{position:absolute;bottom:15px;width:7px;height:7px;border-radius:50%;background:#c66a30;box-shadow:0 0 5px rgba(242,146,69,.65),inset 0 1px 2px rgba(255,239,173,.7)}
.slot-arch-lamp-left{left:10%}.slot-arch-lamp-right{right:10%}

.slot-paytable{position:relative;z-index:1;margin:0 3px 8px;padding:5px 7px 6px;border:3px ridge #c19a52;border-radius:5px;background:linear-gradient(180deg,#f6f0df 0%,#e9dfc5 100%);box-shadow:inset 0 0 0 1px #fff9e9,0 2px 3px rgba(0,0,0,.5)}
.slot-paytable-title{display:flex;justify-content:center;align-items:center;gap:10px;margin:0 0 4px;color:#9b271d;text-align:center;font:900 8px/1 Arial,sans-serif;letter-spacing:.15em;text-shadow:0 1px 0 #fff}
.slot-paytable-title span{color:#b88a42;font-size:9px}
.slot-paytable-grid{display:grid;gap:0;border-top:1px solid rgba(115,79,34,.34)}
.paytable-row{display:grid;grid-template-columns:minmax(0,1fr) 22px minmax(0,1fr) 22px;align-items:center;gap:2px;min-height:24px;padding:2px 3px;border-bottom:1px solid rgba(115,79,34,.28)}
.paytable-row:last-child{border-bottom:0}
.pay-symbol{overflow:hidden;white-space:nowrap;text-align:center;color:#39291c;font:900 9px/1.1 Georgia,serif;text-shadow:0 1px 0 rgba(255,255,255,.65)}
.pay-symbol.pay-seven{color:#c52219;font:1000 13px/1 Georgia,serif;-webkit-text-stroke:.25px #7f170f;text-shadow:0 1px 0 #fff}
.paytable-row b{color:#8f261e;text-align:center;font:900 8px/1 Arial,sans-serif}

.slot-reel-frame{position:relative;z-index:1;margin:0 1px;padding:9px 16px 10px;border:4px ridge #c69b4d;border-radius:9px;background:linear-gradient(180deg,#231708,#6b4a1c 16%,#2a1b0b 50%,#8a6427 100%);box-shadow:inset 0 0 0 2px #61441e,inset 0 4px 12px rgba(0,0,0,.65),0 4px 5px rgba(0,0,0,.45)}
.slot-reels{position:relative;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;overflow:hidden}
.reel-viewport{--reel-row:44px;position:relative;height:132px;overflow:hidden;border:3px solid #b99555;border-radius:4px;background:linear-gradient(90deg,#8b7141 0%,#fff6d8 15%,#ece0ba 50%,#c7b58e 85%,#5d4828 100%);box-shadow:inset 0 4px 7px rgba(32,18,4,.55),inset 0 -5px 7px rgba(32,18,4,.3),0 1px 2px rgba(255,230,166,.5)}
.reel-viewport:before,.reel-viewport:after{content:"";position:absolute;z-index:2;left:0;right:0;height:5px;background:linear-gradient(180deg,rgba(80,54,20,.35),transparent);pointer-events:none}
.reel-viewport:before{top:0}.reel-viewport:after{bottom:0;transform:rotate(180deg)}
.reel-strip{display:flex;flex-direction:column;align-items:center;will-change:transform;transform:translateY(0)}
.reel-symbol{display:grid;place-items:center;flex:0 0 var(--reel-row);width:100%;height:var(--reel-row);color:#321d10;font:900 29px/1 Arial,sans-serif;filter:drop-shadow(0 1px 1px rgba(0,0,0,.24));user-select:none}
.reel-symbol.symbol-seven{color:#c82219;font:1000 38px/.95 Georgia,serif;-webkit-text-stroke:.65px #71150e;text-shadow:0 1px 0 #ffe4b9,1px 2px 1px #61200b}
.slot-payline{position:absolute;z-index:4;left:12px;right:12px;top:50%;height:2px;transform:translateY(-1px);background:rgba(186,36,19,.18);box-shadow:0 0 0 1px rgba(255,232,180,.22);pointer-events:none}
.slot-reel-side{position:absolute;z-index:3;top:50%;width:19px;height:26px;display:grid;place-items:center;transform:translateY(-50%);color:#e6c881;font:900 27px/1 Georgia,serif;text-shadow:0 2px 2px #1c1007}
.slot-reel-side-left{left:0}.slot-reel-side-right{right:0}

.slot-lower-panel{position:relative;z-index:1;display:flex;align-items:center;justify-content:space-around;gap:8px;overflow:hidden;margin:9px 3px 0;padding:9px 10px;height:76px;border:4px ridge #c29a52;border-radius:5px;background:radial-gradient(ellipse at center,#24201a 0%,#070707 72%);box-shadow:inset 0 0 0 1px #49351d,0 2px 4px rgba(0,0,0,.4)}
.slot-panel-orbit{position:absolute;width:58px;height:58px;border:2px solid rgba(196,206,210,.26);border-radius:50%;pointer-events:none}
.slot-panel-orbit:before,.slot-panel-orbit:after{content:"";position:absolute;border:1px solid rgba(196,206,210,.22);border-radius:50%}
.slot-panel-orbit:before{inset:8px}.slot-panel-orbit:after{inset:18px}
.slot-panel-orbit-left{left:5px;transform:rotate(-18deg)}.slot-panel-orbit-right{right:5px;transform:rotate(18deg)}
.slot-lower-word{position:relative;z-index:1;color:#edbd66;font:900 8px/1 Arial,sans-serif;letter-spacing:.11em;text-shadow:0 1px 2px #8a260b}
.slot-smiley{position:relative;z-index:1;flex:0 0 53px;width:53px;height:53px;display:grid;place-items:center;border:2px solid #ce9c35;border-radius:50%;color:#38220b;background:radial-gradient(circle at 35% 25%,#ffe89d,#df9e17 72%,#8a4d09);font:900 39px/1 Arial,sans-serif;text-shadow:0 1px 1px rgba(255,255,255,.6);box-shadow:0 2px 6px rgba(0,0,0,.65),0 0 9px rgba(233,179,67,.22)}
.slot-base-panels{position:relative;z-index:1;display:grid;grid-template-columns:.75fr 1.8fr .75fr;gap:4px;margin:8px 4px 0;height:43px}
.slot-base-panels>span{display:block;border:2px ridge #bd9145;border-radius:3px;background:linear-gradient(100deg,#9b6b2b,#d7b05f 50%,#a47732);box-shadow:inset 0 1px 2px rgba(255,238,180,.48),inset 0 -3px 5px rgba(68,39,10,.23)}
.slot-base-panels .slot-base-center{display:grid;place-items:center;color:#76501f;font:900 8px/1 Arial,sans-serif;letter-spacing:.28em;text-shadow:0 1px rgba(255,255,255,.35)}
.slot-lever{position:absolute;z-index:6;top:238px;right:-41px;width:57px;height:175px;padding:0;border:0;background:transparent;cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent}
.slot-lever:focus-visible{outline:2px solid #f7d98d;outline-offset:2px;border-radius:30px}
.slot-lever:disabled{cursor:default}
.slot-lever-base{position:absolute;left:6px;bottom:12px;width:42px;height:35px;border:3px ridge #b88f4a;border-radius:45% 45% 35% 35%;background:linear-gradient(90deg,#3b2815,#d2a953 48%,#4a2c10);box-shadow:0 4px 5px rgba(0,0,0,.55)}
.slot-lever-arm{position:absolute;left:22px;bottom:35px;width:11px;height:123px;transform:rotate(11deg);transform-origin:50% 100%;border:1px solid #17130f;border-radius:9px;background:linear-gradient(90deg,#080808,#55504a 37%,#171614 72%,#050505);box-shadow:2px 2px 4px rgba(0,0,0,.65);transition:transform .32s cubic-bezier(.2,.8,.2,1)}
.slot-lever-ball{position:absolute;left:50%;top:-18px;width:39px;height:39px;transform:translateX(-50%);border:2px solid #060606;border-radius:50%;background:radial-gradient(circle at 34% 26%,#6c6b67 0%,#252422 36%,#080808 73%);box-shadow:inset -3px -4px 6px rgba(0,0,0,.75),0 3px 5px rgba(0,0,0,.45)}
.rofl-casino.is-pulling .slot-lever-arm{transform:rotate(34deg) translateY(6px)}
.rofl-casino.is-spinning .reel-viewport{box-shadow:inset 0 0 13px rgba(193,135,48,.55),0 0 8px rgba(255,222,140,.28)}
.rofl-casino.is-winning .slot-machine-shell{filter:drop-shadow(0 0 12px rgba(255,210,103,.55))}
.rofl-casino.is-winning .slot-marquee strong{color:#fff0a5;text-shadow:0 0 12px #ffbb35,0 2px 0 #70200e}
.slot-game-footer{max-width:350px;margin:10px auto 0;text-align:center}
.rofl-status{min-height:18px;margin:0 0 8px;color:#ead9b7;font:600 11px/1.35 Arial,sans-serif;text-shadow:0 1px 3px rgba(0,0,0,.85)}
.rofl-status.is-win{color:#ffe18b;text-shadow:0 0 10px rgba(255,210,100,.7)}
.rofl-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;padding-top:8px;border-top:1px solid rgba(226,198,143,.25)}
.rofl-stats>div{display:flex;align-items:center;justify-content:center;gap:6px;min-width:0}
.rofl-stats span{color:#b9a47b;font:800 7px/1.2 Arial,sans-serif;letter-spacing:.1em}
.rofl-stats strong{color:#fff0c8;font:900 12px/1 Arial,sans-serif;font-variant-numeric:tabular-nums}

@media(max-width:600px){
 #homeView.active{min-height:calc(100svh - 135px)}
 .rofl-casino{width:min(100%,390px);margin:auto auto 0;padding:20px 38px 12px 0}
 .slot-machine-shell{max-width:330px;padding:8px 8px 9px}
 .slot-top-arch{height:88px}
 .slot-marquee strong{font-size:22px}
 .slot-paytable{margin-bottom:7px;padding:5px 5px}
 .paytable-row{grid-template-columns:minmax(0,1fr) 19px minmax(0,1fr) 19px;min-height:22px;gap:2px}
 .pay-symbol{font-size:8px}
 .pay-symbol.pay-seven{font-size:12px}
 .slot-reel-frame{padding:8px 14px 9px}
 .slot-reels{gap:5px}
 .reel-viewport{--reel-row:40px;height:120px}
 .reel-symbol{font-size:27px}
 .reel-symbol.symbol-seven{font-size:35px}
 .slot-lower-panel{height:68px;margin-top:8px}
 .slot-smiley{flex-basis:48px;width:48px;height:48px;font-size:35px}
 .slot-lever{top:218px;right:-33px;transform:scale(.86);transform-origin:top right}
 .slot-game-footer{width:calc(100% - 18px)}
}
@media(max-width:370px){
 .rofl-casino{width:100%;padding-right:35px}
 .slot-machine-shell{max-width:none;padding-right:7px;padding-left:7px}
 .slot-top-arch{width:87%}
 .slot-reel-frame{padding-right:12px;padding-left:12px}
 .slot-lever{top:211px;right:-29px;transform:scale(.78);transform-origin:top right}
 .slot-lower-word{font-size:7px}
 .paytable-row{grid-template-columns:minmax(0,1fr) 17px minmax(0,1fr) 17px;gap:1px}
 .pay-symbol{font-size:7px}
}
@media(prefers-reduced-motion:reduce){
 .slot-lever-arm,.reel-strip{transition:none!important}
 .rofl-casino,.rofl-casino *{scroll-behavior:auto!important;animation:none!important}
}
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
  const strips=Array.from(document.querySelectorAll('[data-rofl-reel]'));
  if(!button||!casino||!status||strips.length!==3)return;

  const symbols=['7','🍒','🍇','🍋','🔔','⭐','🍀'];
  const randomSymbol=()=>symbols[Math.floor(Math.random()*symbols.length)];
  function getOutcome(){
    if(Math.random()<0.10){const symbol=randomSymbol();return [symbol,symbol,symbol]}
    let result;
    do{result=[randomSymbol(),randomSymbol(),randomSymbol()]}while(result[0]===result[1]&&result[1]===result[2]);
    return result;
  }
  function cell(symbol){
    const cls=symbol==='7'?'reel-symbol symbol-seven':'reel-symbol';
    return '<span class="'+cls+'" data-symbol="'+symbol+'">'+symbol+'</span>';
  }
  let spins=0,wins=0,busy=false;
  button.addEventListener('click',function(){
    if(busy)return;
    busy=true;spins++;spinCounter.textContent=String(spins);
    const outcome=getOutcome();
    casino.classList.remove('is-winning');casino.classList.add('is-spinning','is-pulling');
    status.classList.remove('is-win');status.textContent='Рычаг сработал… барабаны вращаются!';
    button.disabled=true;button.setAttribute('aria-label','Барабаны вращаются');
    const targetIndex=19;
    const stopOffsets=[18,18,18];
    const durations=reducedMotion?[0,0,0]:[1120,1370,1620];
    strips.forEach((strip,index)=>{
      const symbolsForReel=Array.from({length:25},()=>randomSymbol());
      symbolsForReel[targetIndex]=outcome[index];
      strip.innerHTML=symbolsForReel.map(cell).join('');
      strip.style.transition='none';strip.style.transform='translateY(0)';
      void strip.offsetHeight;
      window.setTimeout(()=>{
        strip.style.transition='transform '+durations[index]+'ms cubic-bezier(.12,.73,.16,1)';
        const rowHeight=parseFloat(window.getComputedStyle(strip.parentElement).getPropertyValue('--reel-row'))||44;
        strip.style.transform='translateY(-'+(stopOffsets[index]*rowHeight)+'px)';
      },reducedMotion?0:index*135+30);
    });
    const totalDuration=Math.max.apply(null,durations)+(reducedMotion?0:410);
    window.setTimeout(()=>{
      strips.forEach((strip,index)=>{
        const top=randomSymbol(),bottom=randomSymbol();
        strip.style.transition='none';strip.style.transform='translateY(0)';
        strip.innerHTML=[top,outcome[index],bottom].map(cell).join('');
      });
      casino.classList.remove('is-spinning','is-pulling');
      button.disabled=false;button.setAttribute('aria-label','Потянуть рычаг и запустить барабаны');busy=false;
      const won=outcome[0]===outcome[1]&&outcome[1]===outcome[2];
      if(won){
        wins++;winCounter.textContent=String(wins);casino.classList.add('is-winning');status.classList.add('is-win');status.textContent='777 — ДЖЕКПОТ! ТРИ В РЯД! ✨';
      }else{
        const messages=['Не в этот раз. Потянем ещё?','Почти! Барабаны остановились.','Фрукты, звонок и семёрка — удача рядом!','Автомат задумался… следующая попытка!'];
        status.textContent=messages[Math.floor(Math.random()*messages.length)];
      }
    },totalDuration);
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
    if len(re.findall(r'class="reel-strip" data-rofl-reel>', html)) != 3 or html.count('id="roflSpinButton"') != 1:
        raise RuntimeError("The retro slot must contain one lever and exactly three reels")
    for marker in ("slot-machine-shell", "slot-top-arch", "slot-paytable", "slot-lower-panel", "slot-lever-ball", "slot-base-panels", "LUCKY", "SLOT"):
        if marker not in html:
            raise RuntimeError(f"Retro slot detail missing: {marker}")
    if html.count('class="paytable-row"') != 3:
        raise RuntimeError("The reference paytable must contain exactly three rows")
    if html.count('class="reel-symbol symbol-seven">7</span>') != 3:
        raise RuntimeError("The three initial reel centers must show the red sevens")
    if ".rofl-spin-button" in html or ".rofl-casino-heading" in html:
        raise RuntimeError("Previous mini-card slot design is still present")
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
