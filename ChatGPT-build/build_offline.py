#!/usr/bin/env python3
"""Build the single canonical MDK 04.01 HTML from the approved INBOX sources."""
from __future__ import annotations
import base64, hashlib, json, re, shutil, subprocess, tempfile, lzma
from pathlib import Path
import cv2, fitz, numpy as np
from PIL import Image, ImageDraw, ImageFont
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/"INBOX/mdk0401_autonomous_rofl.html"
PDF=ROOT/"INBOX/1687226811_улучшенный.pdf"
OUT=ROOT/"ChatGPT-build/mdk0401_autonomous.html"
ASSETS=ROOT/"source/images/practice1"
MAIN_SOURCE_XZ=ROOT/"INBOX/mdk0401_autonomous_main_source.xz"


PRACTICE1_GUIDANCE = r"""
<section class="practice-guidance" aria-label="Пояснения к выполнению практической работы">
  <p class="practice-guidance-lead">Данную практическую работу нужно выполнять в отдельно заведённых тетрадях для практических работ по МДК 04.01 со Старченко.</p>
  <p>В тетрадь первоначально нужно записать:</p>
  <ul>
    <li>Тема (практическая работа №1)</li>
    <li><a href="#s-purpose">Цель и задачи работы</a></li>
    <li><a href="#s-theory-definitions">Теоретические сведения</a> (Не полностью, только важными определениями. их нужно знать наизусть, будут спрашивать досканально.)</li>
    <li><a href="#s-method">Методика проектирования тех. процесса</a> (так же тезисно, определениями)</li>
    <li><a href="#s-t3">Эскиз детали исключительно по своему варианту.</a> ( Вариант 7-9 - одна деталь. вариант 10-12 - вторая деталь. Нужно рисовать эскиз именно для своего варианта.)</li>
  </ul>
  <table class="groups-table">
    <thead>
      <tr><th>7</th><th>8</th><th>9</th><th>10</th><th>11</th><th>12</th></tr>
    </thead>
    <tbody>
      <tr><td>Реуцкий</td><td>Манченко</td><td>Долгополов</td><td>Петров</td><td>Базик</td><td>Торопенко</td></tr>
      <tr><td>Танасов</td><td>Масловский</td><td>Суслов</td><td>Матвеев</td><td>Колесников</td><td>Ткаченко</td></tr>
      <tr><td>Корнеев</td><td>Кожемяко</td><td>Романов</td><td>Красий</td><td>Маханько</td><td>Сердюков</td></tr>
      <tr><td>Котовский</td><td>Котовский</td><td>Беляев</td><td>Ерин</td><td>Соляник</td><td>Зырянов</td></tr>
      <tr><td>Власенко</td><td>Власенко</td><td>Юрченко</td><td>Старостяк</td><td></td><td>Козловский</td></tr>
    </tbody>
  </table>
  <p class="practice-guidance-end">Вся информация здесь будет постепенно обновляться мною. Ожидайте крайних пар МДК.</p>
</section>
"""


def apply_practice1_guidance(html: str) -> str:
    """Replace only the guidance text below the practice sheets and add its anchor targets."""
    marker_start = html.find("/* PRACTICE1_BEGIN */")
    marker_end = html.find("/* PRACTICE1_END */", marker_start + 1)
    if marker_start < 0 or marker_end < 0:
        raise RuntimeError("Canonical Practice 1 markers are missing")

    value_start = html.find('html:"', marker_start) + len('html:"')
    value_end = html.find('"} /* PRACTICE1_END */', value_start)
    if value_start < len('html:"') or value_end < 0:
        raise RuntimeError("Canonical Practice 1 HTML value is missing")

    practice = json.loads('"' + html[value_start:value_end] + '"')
    guidance_start = practice.find('<section class="practice-guidance"')
    guidance_end = practice.find("</section>", guidance_start) + len("</section>")
    if guidance_start < 0 or guidance_end < len("</section>"):
        raise RuntimeError("Practice guidance section is missing")

    lead = '<p class="practice-guidance-lead">Данную практическую работу нужно выполнять в отдельно заведённых тетрадях для практических работ по МДК 04.01 со Старченко.</p>'
    if practice.count(lead) != 1:
        raise RuntimeError("Expected practice guidance lead is missing or duplicated")
    practice = practice[:guidance_start] + PRACTICE1_GUIDANCE.strip() + practice[guidance_end:]

    purpose = '<h2 class="sec">ЦЕЛЬ И ЗАДАЧИ РАБОТЫ</h2>'
    theory = '<h2 class="sec">ТЕОРЕТИЧЕСКИЕ СВЕДЕНИЯ</h2>'
    if 'id="s-purpose"' not in practice:
        if practice.count(purpose) != 1:
            raise RuntimeError("Purpose heading is missing or duplicated")
        practice = practice.replace(purpose, '<h2 class="sec" id="s-purpose">ЦЕЛЬ И ЗАДАЧИ РАБОТЫ</h2>', 1)
    if 'id="s-theory-definitions"' not in practice:
        if practice.count(theory) != 1:
            raise RuntimeError("Theory heading is missing or duplicated")
        practice = practice.replace(theory, '<h2 class="sec" id="s-theory-definitions">ТЕОРЕТИЧЕСКИЕ СВЕДЕНИЯ</h2>', 1)

    for target in ("s-purpose", "s-theory-definitions", "s-method", "s-t3"):
        if f'id="{target}"' not in practice or f'href="#{target}"' not in practice:
            raise RuntimeError(f"Practice anchor {target} is missing")

    if practice.count('<table class="groups-table">') != 1:
        raise RuntimeError("Practice variant groups table is missing")
    if practice.count('<section class="sheet') != 9:
        raise RuntimeError("Practice sheets were unexpectedly changed")
    if practice.count("<img ") != 11:
        raise RuntimeError("Practice drawings were unexpectedly changed")

    updated_value = json.dumps(practice, ensure_ascii=False, separators=(",", ":"))
    return html[:value_start - 1] + updated_value + html[value_end + 1:]

# The user-approved main HTML snapshot takes precedence over legacy PDF/HTML inputs.
if MAIN_SOURCE_XZ.is_file():
    raw=lzma.decompress(MAIN_SOURCE_XZ.read_bytes(),format=lzma.FORMAT_XZ)
    html=raw.decode("utf-8")
    html=apply_practice1_guidance(html)
    raw=html.encode("utf-8")
    soup=BeautifulSoup(html,"html.parser")
    faq=soup.select("#homeView .faq details.faq-item")
    if len(faq)!=3 or soup.select_one("#homeView table.titleblock") is not None or soup.select_one("#homeSnow") is None:
        raise SystemExit("Canonical source validation failed: FAQ/titleblock/snow check")
    start=html.find("/* PRACTICE1_BEGIN */")
    end=html.find("/* PRACTICE1_END */",start+1)
    practice=html[start:end] if start>=0 and end>start else ""
    if practice.count("data:image/")!=11 or practice.count("<table")!=6 or practice.count('class="groups-table"')!=1:
        raise SystemExit("Canonical source validation failed: practice images/tables/groups table")
    if 'src="http' in html or "src='http" in html:
        raise SystemExit("Canonical source validation failed: external resource reference")
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_bytes(raw)
    checks=ROOT/"ChatGPT-build/CHECKSUMS.txt"
    if checks.exists():
        rows=checks.read_text(encoding="utf-8").splitlines()
        digest=hashlib.sha256(raw).hexdigest()
        rows=[f"Canonical HTML\t{len(raw)} bytes\tSHA-256 {digest}" if row.startswith("Canonical HTML\t") else row for row in rows]
        checks.write_text("\n".join(rows)+"\n",encoding="utf-8")
    print(f"Restored approved user-supplied canonical HTML ({len(raw):,} bytes)")
    raise SystemExit(0)

FAQ_HTML="""<section class="group faq" id="faq" aria-labelledby="faqHeading">
<h2 id="faqHeading">FAQ</h2>
<div class="faq-list">
<details class="faq-item"><summary><span>Нахера?</span><svg class="faq-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg></summary>
<div class="faq-answer"><p>Для удобства и структурирования информации. У нас будет много практических, и засирать личку группы бессмысленно. Легче - одним файлом, который содержит всё.</p></div></details>
<details class="faq-item"><summary><span>А если тг не работает?</span><svg class="faq-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg></summary>
<div class="faq-answer"><p>Увы, в макс я скинуть не могу, или в вк. Это ограничения сервисов. Но, файл полностью автономный, тобишь если вы его один раз скачаете, и будете запускать именно со своего телефона или компьютера, то интернет не потребуется для этого.</p></div></details>
<details class="faq-item"><summary><span>Как скачать файлы?</span><svg class="faq-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg></summary>
<div class="faq-answer"><p>Все файлы для скачивания (а конкретно форматирование, задание кд, методичка), доступны по соответствующим кнопкам со значком скачивания.</p></div></details>
</div></section>"""

FAQ_CSS="""
/* Homepage FAQ accordion */
#homeView .faq{width:100%;max-width:820px;margin:2px 0 0}
#homeView .faq h2{font-size:clamp(26px,3.2vw,34px);line-height:1.1;margin:0 0 20px}
.faq-list{display:grid;border-top:2px solid var(--ink)}
.faq-item{border-bottom:1px solid var(--hair);min-width:0}
.faq-item summary{list-style:none;display:grid;grid-template-columns:minmax(0,1fr) 22px;align-items:center;gap:16px;min-height:64px;padding:14px 12px;cursor:pointer;font:500 18px/1.3 var(--sans);color:var(--ink)}
.faq-item summary::-webkit-details-marker{display:none}
.faq-item summary::marker{content:""}
.faq-item summary:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.faq-arrow{width:22px;height:22px;color:var(--accent);transition:transform .2s ease}
.faq-item[open] .faq-arrow{transform:rotate(180deg)}
.faq-answer{padding:0 50px 18px 12px;max-width:76ch;color:var(--muted);font:400 16px/1.6 var(--sans)}
.faq-answer p{margin:0}
@media(max-width:560px){
#homeView .faq{margin-top:0}
.faq-item summary{font-size:16px;gap:10px;padding:13px 10px}
.faq-answer{padding:0 12px 16px;font-size:15px;line-height:1.55}
}
"""
APP_CSS="""
/* PDF appendix: landscape table sheets */
.practice-document .appendix-sheet{width:1120px;min-width:1120px;flex-direction:column;gap:8px;overflow-x:auto;overflow-y:hidden;padding:18px 22px}
.practice-document .appendix-sheet h3{margin:0;text-align:center;font:600 1.15em/1.25 var(--sans)}
.practice-document .appendix-sheet .appendix-subtitle{margin:0;text-align:center;font:500 1em/1.3 var(--serif)}
.practice-document .appendix-figure{display:flex;flex:1;min-height:0;margin:0;align-items:center;justify-content:center;overflow:auto;background:#fff;padding:6px;border:1px solid var(--tbl-line);cursor:zoom-in}
.practice-document .appendix-figure img{display:block;width:100%;height:100%;object-fit:contain;max-height:100%}
.practice-document .appendix-page{margin:0;text-align:center;font:400 .9em/1 var(--serif)}
"""

def sha(data:bytes)->str:
    return hashlib.sha256(data).hexdigest()

def enhance(data:bytes,scale:int)->np.ndarray:
    im=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)
    if im is None: raise RuntimeError("Cannot decode an embedded drawing")
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    gray=np.clip((gray.astype(np.float32)-7)*1.08+7,0,255).astype(np.uint8)
    h,w=gray.shape
    up=cv2.resize(gray,(w*scale,h*scale),interpolation=cv2.INTER_LANCZOS4)
    blur=cv2.GaussianBlur(up,(0,0),0.8*scale/2)
    result=np.clip(cv2.addWeighted(up,1.22,blur,-0.22,0),0,255).astype(np.uint8)
    result[result>250]=255
    return result

def confirmed_tolerance(path:Path)->None:
    im=Image.open(path).convert("RGB")
    draw=ImageDraw.Draw(im)
    box=(1160,688,1718,866)
    draw.rectangle(box,fill="white")
    font_paths=[
      "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
      "/usr/share/fonts/truetype/liberation2/LiberationSerif-Italic.ttf"]
    font=None
    for fp in font_paths:
      if Path(fp).exists():
        font=ImageFont.truetype(fp,56);break
    if font is None: raise RuntimeError("Required serif italic font is missing")
    label="H14, h14, ±IT 14/2"
    while draw.textbbox((0,0),label,font=font)[2]>(box[2]-box[0]-25) and font.size>30:
      fp=font_paths[0] if Path(font_paths[0]).exists() else font_paths[1]
      font=ImageFont.truetype(fp,font.size-2)
    bb=draw.textbbox((0,0),label,font=font)
    x=box[0]+(box[2]-box[0]-(bb[2]-bb[0]))//2
    y=box[1]+(box[3]-box[1]-(bb[3]-bb[1]))//2-bb[1]
    draw.text((x,y),label,font=font,fill=(10,10,10))
    im.save(path,"PNG",optimize=True,compress_level=9)

def main()->None:
    for p in (BASE,PDF):
      if not p.is_file(): raise FileNotFoundError(p)
    ASSETS.mkdir(parents=True,exist_ok=True)
    html=BASE.read_text("utf-8")
    table_start=html.find('<table class="titleblock">')
    table_end=html.find("</tbody></table>",table_start)
    if table_start<0 or table_end<0: raise RuntimeError("Cannot locate the old Discipline / Release table")
    table_end+=len("</tbody></table>")
    old=html[table_start:table_end]
    if "Дисциплина" not in old or "Выпуск" not in old: raise RuntimeError("Unexpected title block")
    html=html[:table_start]+FAQ_HTML+html[table_end:]
    title_css=""".titleblock{margin:auto 0 0 auto;width:min(100%,400px);border-collapse:collapse;border:2px solid var(--ink);font:400 15px/1.3 var(--sans);background:var(--paper)}
.titleblock th,.titleblock td{border:1px solid var(--ink);padding:8px 12px;text-align:left;vertical-align:middle}
.titleblock th{width:34%;font:400 13px/1.2 var(--sans);color:var(--muted)}
.titleblock td{font-weight:500}
.titleblock tr:first-child td{font:700 18px/1.2 var(--serif)}
"""
    if html.count(title_css)!=1: raise RuntimeError("Cannot find title-block CSS")
    html=html.replace(title_css,"",1)
    html=html.replace("  .titleblock{width:100%}\n","",1)
    item_rule=".item-kind{font:400 14px/1.2 var(--sans);color:var(--muted);white-space:nowrap}"
    if html.count(item_rule)!=1: raise RuntimeError("Cannot find homepage item-kind rule")
    html=html.replace(item_rule,item_rule+"\n"+FAQ_CSS,1)

    a=html.index("practice1:{title:")
    vstart=html.index('html:"',a)+len('html:"')
    vend=html.index('"} /* PRACTICE1_END */',vstart)
    practice=json.loads('"'+html[vstart:vend]+'"')
    imgs=BeautifulSoup(practice,"html.parser").find_all("img")
    if len(imgs)!=9: raise RuntimeError(f"Expected 9 source drawings; got {len(imgs)}")
    output_images={}
    for i,img in enumerate(imgs,1):
      src=img.get("src","")
      if not src.startswith("data:image/jpeg;base64,"): raise RuntimeError(f"Drawing {i} is not an embedded JPEG")
      raw=base64.b64decode(src.split(",",1)[1],validate=True)
      scale=3 if i in (4,5,6) else 2
      arr=enhance(raw,scale)
      dest=ASSETS/f"practice1_drawing_{i:02d}.png"
      if not cv2.imwrite(str(dest),arr,[cv2.IMWRITE_PNG_COMPRESSION,9]): raise RuntimeError(f"Cannot save {dest}")
      output_images[i]=dest
    hsv=cv2.cvtColor(cv2.imread(str(output_images[8])),cv2.COLOR_BGR2HSV)
    green=cv2.countNonZero(cv2.inRange(hsv,np.array([32,45,35],np.uint8),np.array([95,255,255],np.uint8)))
    if green: raise RuntimeError(f"Green handwritten marks remain in variants 7–9: {green}")
    confirmed_tolerance(output_images[9])
    for i,img in enumerate(imgs,1):
      old_src=img.get("src","")
      new_src="data:image/png;base64,"+base64.b64encode(output_images[i].read_bytes()).decode("ascii")
      if not old_src or old_src not in practice: raise RuntimeError(f"Cannot replace drawing {i}")
      practice=practice.replace(old_src,new_src,1)
    practice=practice.replace(
      'alt="Эскиз детали с припусками на обработку, варианты 7–9"',
      'alt="Эскиз детали с припусками на обработку, варианты 7–9; зелёные рукописные пометки удалены"',1)
    practice=practice.replace(
      'alt="Эскиз детали с припусками на обработку, варианты 10–12"',
      'alt="Эскиз детали с припусками на обработку, варианты 10–12; допуск H14, h14, ±IT 14/2"',1)
    toc_old='<li><a href="#s-order2">Требования к отчету</a><span class="dots"></span><span class="pg">14</span></li>'
    toc_new=toc_old+'\n<li><a href="#s-appendix-1">Приложение. Классификация металлообрабатывающих станков</a><span class="dots"></span><span class="pg">17–18</span></li>'
    if practice.count(toc_old)!=1: raise RuntimeError("Cannot find table-of-contents insertion point")
    practice=practice.replace(toc_old,toc_new,1)

    pdf=fitz.open(PDF)
    appendix={}
    # The current 16-page PDF uses printed page numbers 17–18 on physical PDF pages 15–16.
    # Physical page 14 is the bibliography and is intentionally excluded.
    if pdf.page_count != 16: raise RuntimeError(f"Expected the approved 16-page source PDF; got {pdf.page_count} pages")
    for pdf_page_number,key in [(15,"appendix_17"),(16,"appendix_18")]:
      page=pdf[pdf_page_number-1]
      ims=page.get_images(full=True)
      if not ims: raise RuntimeError(f"Appendix source image missing on physical PDF page {pdf_page_number}")
      raw=pdf.extract_image(ims[0][0])["image"]
      im=Image.open(__import__("io").BytesIO(raw)).convert("RGB")
      if im.width<im.height: raise RuntimeError(f"Appendix table {n} is not landscape: {im.size}")
      dest=ASSETS/f"{key}.jpg"
      im.save(dest,"JPEG",quality=96,subsampling=0,optimize=True)
      appendix[key]=base64.b64encode(dest.read_bytes()).decode("ascii")
    pdf.close()
    appendix_html=f'''
<section class="sheet scroll-y appendix-sheet" id="s-appendix-1" aria-label="Приложение, страница 17">
<h3>ПРИЛОЖЕНИЕ</h3><p class="appendix-subtitle">Классификация металлообрабатывающих станков</p>
<figure class="appendix-figure" data-zoom><img src="data:image/jpeg;base64,{appendix["appendix_17"]}" alt="Приложение. Классификация металлообрабатывающих станков, первая часть, страница 17 оригинального PDF" loading="eager"></figure><p class="appendix-page">17</p>
</section>
<section class="sheet scroll-y appendix-sheet" id="s-appendix-2" aria-label="Приложение, страница 18">
<h3>ПРИЛОЖЕНИЕ</h3><p class="appendix-subtitle">Продолжение классификации металлообрабатывающих станков</p>
<figure class="appendix-figure" data-zoom><img src="data:image/jpeg;base64,{appendix["appendix_18"]}" alt="Приложение. Классификация металлообрабатывающих станков, продолжение, страница 18 оригинального PDF" loading="eager"></figure><p class="appendix-page">18</p>
</section>
'''
    deck_marker='\n\n</div>\n\n<section class="practice-guidance"'
    if practice.count(deck_marker)!=1: raise RuntimeError("Cannot locate end of horizontal practice deck")
    practice=practice.replace(deck_marker,"\n"+appendix_html+"\n</div>\n\n<section class=\"practice-guidance\"",1)
    if "БИБЛИОГРАФИЧЕСКИЙ СПИСОК" in practice: raise RuntimeError("Bibliography page must be excluded")
    if practice.count('<section class="sheet')!=9 or practice.count("<table")!=5 or practice.count("<img ")!=11:
      raise RuntimeError("Expected 9 practice sheets, 5 tables, and 11 images")
    if "H14, h14, ±IT 14/2" not in practice: raise RuntimeError("Confirmed tolerance label is missing")
    new_js=json.dumps(practice,ensure_ascii=False,separators=(",",":"))
    html=html[:vstart-1]+new_js+html[vend+1:]
    if APP_CSS not in html:
      marker="/* PRACTICE1_CSS_END */"
      if html.count(marker)!=1: raise RuntimeError("Practice CSS insertion marker is missing")
      html=html.replace(marker,APP_CSS+"\n"+marker,1)
    if html.count('id="homeSnow"')!=1 or html.count("function drawSnowflake(f){")!=1:
      raise RuntimeError("The main page must retain exactly one snow canvas and animation function")
    if html.count('<section class="group faq"')!=1 or html.count('<details class="faq-item">')!=3:
      raise RuntimeError("FAQ must contain exactly three accordion questions")
    if '<table class="titleblock">' in html or ".titleblock{" in html or "Дисциплина</th>" in html:
      raise RuntimeError("The Discipline / Release table must be removed")
    if html.count('data-page="practice1"')!=1 or html.count('data-download="formatting"')!=1 or html.count('data-download="methodology"')!=1:
      raise RuntimeError("Existing navigation/download buttons were changed")
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(html,encoding="utf-8",newline="\n")
    manifest=[
      "MDK 04.01 — one canonical snowy standalone HTML",
      f"Baseline HTML\t{BASE.stat().st_size} bytes\tSHA-256 {sha(BASE.read_bytes())}",
      f"Source PDF\t{PDF.stat().st_size} bytes\tSHA-256 {sha(PDF.read_bytes())}",
      f"Canonical HTML\t{OUT.stat().st_size} bytes\tSHA-256 {sha(OUT.read_bytes())}",
    ]
    (ROOT/"ChatGPT-build/CHECKSUMS.txt").write_text("\n".join(manifest)+"\n",encoding="utf-8")
    (ASSETS/"README.md").write_text(
      "# Практическая работа №1 — производные изображения\n\n"
      "- practice1_drawing_01.png–practice1_drawing_09.png — увеличенные рисунки из утверждённой HTML-основы.\n"
      "- Рисунок 4 сохраняет звёздочку у Ø70.\n"
      "- Варианты 7–9 используют очищенный монохромный исходник без зелёных пометок.\n"
      "- Варианты 10–12 содержат согласованное обозначение H14, h14, ±IT 14/2.\n"
      "- appendix_17.jpg и appendix_18.jpg — широкие таблицы из приложения оригинального PDF.\n",encoding="utf-8")
    checks=[]
    for p in sorted(ASSETS.iterdir()):
      if p.is_file(): checks.append(f"{p.name}\t{p.stat().st_size}\tSHA-256 {sha(p.read_bytes())}")
    (ASSETS/"ASSET_CHECKSUMS.txt").write_text("\n".join(checks)+"\n",encoding="utf-8")
    a=html.index("practice1:{title:");st=html.index('html:"',a)+len('html:"');en=html.index('"} /* PRACTICE1_END */',st)
    final= json.loads('"'+html[st:en]+'"')
    soup=BeautifulSoup(final,"html.parser")
    if len(soup.select("section.sheet"))!=9 or len(soup.find_all("table"))!=5 or len(soup.find_all("img"))!=11:
      raise RuntimeError("Serialized practice verification failed")
    if not soup.find(id="s-appendix-1") or not soup.find(id="s-appendix-2"): raise RuntimeError("Appendix sheets are missing")
    scripts=re.findall(r"<script\b[^>]*>([\s\S]*?)</script\s*>",html,re.I)
    node=shutil.which("node")
    if node:
      with tempfile.TemporaryDirectory() as td:
        for i,code in enumerate(scripts,1):
          f=Path(td)/f"inline-{i}.js";f.write_text(code,encoding="utf-8")
          r=subprocess.run([node,"--check",str(f)],capture_output=True,text=True)
          if r.returncode: raise RuntimeError(r.stderr or r.stdout)
    print("BUILT",OUT,OUT.stat().st_size,"bytes; FAQ=3; snow=1; sheets=9; tables=5; images=11")

if __name__=="__main__":
    main()
