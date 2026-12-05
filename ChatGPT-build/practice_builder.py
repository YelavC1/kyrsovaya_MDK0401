"""Embed the complete practical work source into the autonomous MDK HTML."""
from __future__ import annotations

import json
import re
from pathlib import Path


PRACTICE_CSS = r"""
/* Horizontal sheets and compact text columns for practical work 1 */
.practice-document{--practice-cw:clamp(270px,20.5vw,360px);--practice-gap:24px;width:100%;color:var(--text);font-family:Georgia,"Times New Roman",serif;font-size:clamp(13px,.78vw,16px);line-height:1.5}
.practice-document *{box-sizing:border-box}
.practice-deck{display:flex;align-items:flex-start;gap:14px;width:100%;height:calc(100dvh - 260px);min-height:430px;max-height:760px;padding:0 2px 12px;overflow-x:auto;overflow-y:hidden;scroll-snap-type:x proximity;scroll-padding:2px;overscroll-behavior-x:contain;-webkit-overflow-scrolling:touch}
.practice-document .sheet{flex:none;height:100%;padding:22px 26px;background:var(--paper);border:1px solid var(--line);scroll-snap-align:start;display:flex;gap:calc(var(--practice-gap) + 6px);color:var(--text)}
.practice-document .sheet.scroll-y{overflow-y:auto;overflow-x:auto}
.practice-document .flow{flex:none;height:100%;column-width:var(--practice-cw);column-count:var(--n,2);column-gap:var(--practice-gap);column-fill:auto;width:calc(var(--n,2)*var(--practice-cw) + (var(--n,2) - 1)*var(--practice-gap));text-align:justify;hyphens:auto;-webkit-hyphens:auto}
.practice-document .flow p{margin:0 0 .7em;text-indent:1.5em}
.practice-document .flow p.ni{text-indent:0;break-after:avoid}
.practice-document .flow ul,.practice-document .flow ol{margin:0 0 .7em;padding:0;list-style:none}
.practice-document .flow ul li{margin:0;text-indent:0;padding-left:1.1em;position:relative}
.practice-document .flow ul li::before{content:"–";position:absolute;left:0}
.practice-document .flow ol li{margin:0 0 .35em;text-indent:1.5em}
.practice-document h2{font-family:"Arial Narrow",Arial,sans-serif;font-weight:700;font-size:1.32em;line-height:1.2;text-align:center;margin:.2em 0 .7em;color:#1c4d80;padding-bottom:.35em;border-bottom:2px solid #1c4d80;break-after:avoid;break-inside:avoid;hyphens:manual}
.practice-document h2.sec{margin-top:1.1em}
.practice-document .flow h2:first-child{margin-top:0}
.practice-document .fig{margin:.2em 0 .9em;break-inside:avoid;border:1px solid var(--line);padding:8px 8px 6px;background:#fff;cursor:zoom-in}
.practice-document .fig img{display:block;width:100%;height:auto}
.practice-document .fig figcaption{font-family:Arial,sans-serif;font-size:.95em;text-align:center;margin-top:6px;color:#1b2127;line-height:1.3}
.practice-document .cap{font-family:Arial,sans-serif;font-size:1.02em;text-align:left;margin:0 0 .5em;font-weight:700}
.practice-document .cap span{font-weight:400}
.practice-document .blk{flex:none}
.practice-document .blk p{margin:0 0 .7em;text-align:justify;hyphens:auto}
.practice-document table{border-collapse:collapse;font-family:Georgia,"Times New Roman",serif;font-size:.93em;line-height:1.3;background:#fff;color:#1b2127}
.practice-document th,.practice-document td{border:1px solid #2a3138;padding:5px 7px;vertical-align:middle}
.practice-document th{background:#e8eff6;font-weight:700;font-family:Arial,sans-serif;font-size:1.02em;text-align:center}
.practice-document td.c{text-align:center}
.practice-document td.n{font-family:Arial,sans-serif;text-align:center;color:#5b6670}
.practice-document tr.nums td{font-family:Arial,sans-serif;text-align:center;background:#f4f6f8;padding:2px;color:#5b6670}
.practice-document td.sk{padding:6px;text-align:center}
.practice-document td.sk img{display:block;width:100%;height:auto;cursor:zoom-in}
.practice-document .t1{width:100%;font-size:1.04em}
.practice-document .t1 td:nth-child(n+2),.practice-document .t1 th{text-align:center}
.practice-document .t1 td:first-child{text-align:left}
.practice-document .t2{width:max(1000px,68vw);table-layout:fixed}
.practice-document .t2 th{font-size:.92em;overflow-wrap:anywhere;padding:5px 4px}
.practice-document .t2 td.sk img{width:auto;max-width:100%;max-height:185px;margin:0 auto}
.practice-document .t3{width:max(820px,60vw)}
.practice-document .t3 th,.practice-document .t3 td{text-align:center}
.practice-document .t3 td.sk{width:36%}
.practice-document .t3 .bigcell{font-family:Arial,sans-serif;font-size:1.12em;font-weight:700}
.practice-document .end{font-style:italic;text-align:right;margin:0 0 .5em}
.practice-document .gap{display:block;height:.9em}
.practice-guidance{max-width:980px;margin:28px auto 0;padding:24px 4px 38px;border-top:1px solid var(--line);font-family:Georgia,"Times New Roman",serif;font-size:clamp(14px,1vw,16px);line-height:1.55;color:var(--text)}
.practice-guidance p{margin:0 0 12px}
.practice-guidance-lead{font-weight:600}
.practice-order-link{color:#1c4d80;font-weight:700;text-decoration:none}
.practice-order-link:hover{text-decoration:underline}
.practice-guidance-intro{font-weight:600;margin-top:12px}
.practice-guidance-list{list-style:none;padding:0;margin:0 0 16px;display:grid;gap:12px}
.practice-guidance-list li{display:grid;grid-template-columns:42px minmax(0,1fr);gap:8px;align-items:start}
.practice-guidance-number{font-weight:700;white-space:nowrap}
.practice-image-placeholder{width:min(100%,280px);aspect-ratio:16/9;display:grid;place-items:center;margin-top:10px;border:1px dashed var(--muted);border-radius:8px;background:var(--hover);color:var(--muted);font:600 14px Arial,sans-serif;letter-spacing:.02em}
.practice-guidance-note{margin-top:18px!important}
.practice-guidance-end{margin-top:20px!important;font-weight:600}
.practice-document .toc{list-style:none;margin:0;padding:0;font-family:Georgia,"Times New Roman",serif}
.practice-document .flow ul.toc li{display:flex;align-items:baseline;gap:6px;margin:0 0 .65em;line-height:1.25;text-indent:0;padding-left:0}
.practice-document .flow ul.toc li::before{content:none}
.practice-document .toc a{color:var(--text);text-decoration:none}
.practice-document .toc a:hover{color:#1c4d80}
.practice-document .toc .dots{flex:1;align-self:flex-end;border-bottom:2px dotted #6c767f;margin-bottom:.35em;min-width:12px}
.practice-document .toc .pg{font-variant-numeric:tabular-nums}
.practice-document .toc.flowtoc{padding-top:.4em}
.practice-document sup{font-size:.7em;line-height:0}
.practice-document i.v{font-style:italic}
.practice-zoom{border:0;padding:0;background:transparent;max-width:96vw;max-height:96vh}
.practice-zoom::backdrop{background:rgba(15,20,25,.78)}
.practice-zoom img{display:block;max-width:96vw;max-height:94vh;background:#fff;padding:10px;cursor:zoom-out}
@media(max-width:700px){.practice-document{--practice-cw:78vw}.practice-document .sheet{padding:18px 16px}.practice-document .t1{min-width:440px}}
"""

PRACTICE_JS = r"""
const practiceZoom=document.getElementById('practiceZoom');
const practiceZoomImage=practiceZoom.querySelector('img');
function fitPracticeColumns(){
  document.querySelectorAll('#contentBody .practice-document .flow').forEach(flow=>{
    let count=1;
    flow.style.setProperty('--n',count);
    while(flow.scrollWidth>flow.clientWidth+2&&count<24){
      count++;
      flow.style.setProperty('--n',count);
    }
  });
}
function schedulePracticeLayout(){
  requestAnimationFrame(()=>requestAnimationFrame(fitPracticeColumns));
}
window.addEventListener('resize',schedulePracticeLayout);
document.addEventListener('load',event=>{
  if(event.target&&event.target.matches&&event.target.matches('#contentBody .practice-document img'))schedulePracticeLayout();
},true);
document.addEventListener('click',event=>{
  const image=event.target.closest('#contentBody .practice-document figure[data-zoom] img,#contentBody .practice-document td.sk img');
  if(image){
    practiceZoomImage.src=image.src;
    practiceZoomImage.alt=image.alt||'';
    if(typeof practiceZoom.showModal==='function')practiceZoom.showModal();
    else practiceZoom.setAttribute('open','');
    return;
  }
  if(event.target===practiceZoom||event.target===practiceZoomImage){
    if(practiceZoom.open&&typeof practiceZoom.close==='function')practiceZoom.close();
    else practiceZoom.removeAttribute('open');
    return;
  }
  const link=event.target.closest('#contentBody .practice-document a[href^="#"]');
  if(link){
    const target=document.getElementById(link.getAttribute('href').slice(1));
    if(target){
      const sheet=target.closest('.sheet')||target;
      const deck=sheet.closest('.practice-deck');
      if(deck){
        event.preventDefault();
        const left=sheet.getBoundingClientRect().left-deck.getBoundingClientRect().left+deck.scrollLeft;
        deck.scrollTo({left:left-8,behavior:'smooth'});
      }
    }
  }
});
"""

PRACTICE_GUIDANCE = r"""
<section class="practice-guidance" aria-label="Пояснения к выполнению практической работы">
  <p class="practice-guidance-lead">Данную практическую работу нужно выполнять в отдельно заведённых тетрадях для практических работ по МДК 04.01 со Старченко.</p>
  <p>Вся работа выполняется по плану оглавления <a class="practice-order-link" href="#s-order">Порядок выполнения работы</a>.</p>
  <p class="practice-guidance-intro">Если простыми словами:</p>
  <ol class="practice-guidance-list">
    <li><span class="practice-guidance-number">1.</span><div>Прочитать всё содержимое и ознакомиться с ним.</div></li>
    <li><span class="practice-guidance-number">2.</span><div>В понедельник 07.12 каждому выдадут индивидуальный вариант задания:<div class="practice-image-placeholder" role="img" aria-label="Иллюстрация будет добавлена позже">скоро...</div></div></li>
    <li><span class="practice-guidance-number">3–4.</span><div>Просмотреть искомую деталь и перечертить её себе в тетрадь (рис. 4).</div></li>
    <li><span class="practice-guidance-number">5.</span><div>Составить технологический процесс: расписать по шагам, как изготовить эту деталь. Ориентироваться на таблицу 2.</div></li>
    <li><span class="practice-guidance-number">6.</span><div>Продолжить выполнение работы по оглавлению.</div></li>
    <li><span class="practice-guidance-number">7.</span><div>По таблице 2 разработать эскизы, проставив на них размеры своего индивидуального варианта из таблицы 3.</div></li>
    <li><span class="practice-guidance-number">8.</span><div>Окончательно заполнить таблицу 2 по своему варианту.</div></li>
    <li><span class="practice-guidance-number">9.</span><div>Подготовить текст по пунктам, указанным в разделе оглавления «Требования к отчёту».</div></li>
  </ol>
  <p class="practice-guidance-note"><strong>Таблица 3</strong> — это варианты размеров; преподаватель выдаёт каждому свой вариант индивидуально.</p>
  <p class="practice-guidance-end">Вся информация здесь будет постепенно обновляться мною. Ожидайте крайних пар МДК.</p>
</section>
"""


PAGE9_HTML = r"""
<p>Поэтому такие поверхности, называемые черновыми базами, можно использовать в качестве баз только один раз – на первой операции, когда на заготовке еще нет обработанных поверхностей. Из тех же соображений на первой операции нужно стремиться обработать поверхности, которые будут служить базами на последующих операциях.</p>
<p>Разработка технологического процесса завершается подготовкой ряда текстовых и графических технологических документов. К основным текстовым документам относят маршрутную, операционную карту и карту контроля. Важнейшим графическим технологическим документом является карта операционного эскиза.</p>
<p>Разрабатывая технологический процесс изготовления детали, необходимо в целом придерживаться следующей последовательности:</p>
<ul>
<li>изучить чертеж детали и размер партии изготовления деталей;</li>
<li>определить тип производства;</li>
<li>выбрать вид заготовки и метод ее получения;</li>
<li>произвести разметку чертежа детали, пронумеровав все поверхности, подвергаемые механической обработке;</li>
<li>выбрать в соответствии с рекомендациями таблицы 1 для каждой из пронумерованных поверхностей требуемое количество технологических переходов (черновой, получистовой, чистовой переходы) и для каждого перехода – технологический метод обработки;</li>
<li>составить из выбранных таким образом переходов их общую последовательность, то есть технологический маршрут изготовления детали, предусматривающий последовательную черновую, затем получистовую, а при необходимости – чистовую и отделочную обработку поверхностей заготовки;</li>
<li>выделить в рамках технологического маршрута технологические операции, включающие группы технологических переходов, реализация которых возможна на одном виде оборудования непрерывно;</li>
<li>для каждой технологической операции назначить технологическое оборудование, определяя название операции;</li>
<li>разработать последовательно структуру каждой из технологических операций с выделением ее позиций, установов, технологических и вспомогательных переходов, рабочих и вспомогательных ходов;</li>
<li>выбрать поверхности, по которым заготовка будет базироваться и закрепляться в приспособлении для каждой из операций и при каждом установе;</li>
<li>назначить перечни приспособлений для закрепления заготовки, режущего и вспомогательного инструментов;</li>
<li>выбрать контрольно-измерительный инструмент;</li>
<li>назначить режимы резания по каждой технологической операции и технологическому переходу;</li>
<li>разработать технологическую документацию.</li>
</ul>
"""

def _replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected exactly one {label}; found {count}")
    return text.replace(old, new, 1)


def _replace_marked_block(text: str, start_marker: str, end_marker: str, replacement: str, label: str) -> str | None:
    if start_marker not in text and end_marker not in text:
        return None
    if text.count(start_marker) != 1 or text.count(end_marker) != 1:
        raise RuntimeError(f"Expected one marked {label} block")
    start = text.index(start_marker)
    end = text.index(end_marker, start) + len(end_marker)
    return text[:start] + replacement + text[end:]


def integrate_practice_work(html: str, source_path: Path) -> str:
    """Add/refresh Practice 1 from tehprocess.html, without importing its outer UI."""
    source = source_path.read_text(encoding="utf-8")
    start = source.find("<!-- 1. СОДЕРЖАНИЕ -->")
    end = source.find("</main>", start)
    if start < 0 or end < 0:
        raise RuntimeError("Could not locate the horizontal document content in tehprocess.html")

    source_markup = source[start:end].strip()

    # Remove the bibliography/appendix sheet from the rendered practice document.
    final_sheet_pattern = (
        r'<!--\s*8\.\s*СПИСОК\s*/\s*ПРИЛОЖЕНИЕ\s*-->\s*'
        r'<section\b(?=[^>]*\bid="s-end")[\s\S]*?</section>'
    )
    source_markup, final_sheet_count = re.subn(final_sheet_pattern, "", source_markup, count=1)
    if final_sheet_count != 1:
        raise RuntimeError(f"Expected to remove one bibliography/appendix sheet; removed {final_sheet_count}")

    # Remove the two now-obsolete links from the table of contents.
    source_markup, toc_end_count = re.subn(
        r'\s*<li><a href="#s-end">(?:БИБЛИОГРАФИЧЕСКИЙ СПИСОК|ПРИЛОЖЕНИЕ)</a>.*?</li>',
        "",
        source_markup,
        flags=re.DOTALL,
    )
    if toc_end_count != 2:
        raise RuntimeError(f"Expected two bibliography/appendix TOC entries; removed {toc_end_count}")

    # Restore the missing page 9 text from the user's photograph; join its opening phrase to the preceding paragraph.
    source_markup, photo9_count = re.subn(
        r'<div class="missing">Страница 9[^<]*</div>',
        "<!-- PHOTO9_INSERT_HERE -->",
        source_markup,
        count=1,
    )
    if photo9_count != 1:
        raise RuntimeError(f"Expected one missing-page-9 notice; replaced {photo9_count}")

    page9_join = "не обеспечивают необходимую точность базирования</p>\n    <!-- PHOTO9_INSERT_HERE -->"
    page9_replacement = "не обеспечивают необходимую точность базирования на заключительных операциях.</p>\n    " + PAGE9_HTML.strip()
    source_markup = _replace_once(source_markup, page9_join, page9_replacement, "page 9 text insertion")

    if re.search(r'<div\b[^>]*class="[^"]*\bmissing\b[^"]*"[^>]*>', source_markup, flags=re.IGNORECASE):
        raise RuntimeError("A yellow missing-page warning remains in the practical-work content")

    sheet_ids = re.findall(
        r'<section\b[^>]*class="[^"]*\bsheet\b[^"]*"[^>]*id="([^"]+)"',
        source_markup,
    )
    expected_sheet_ids = ["s-toc", "s-theory", "s-t1", "s-t2", "s-t2b", "s-order", "s-t3"]
    image_tags = re.findall(r"<img\b[^>]*>", source_markup)
    table_count = len(re.findall(r"<table\b", source_markup))
    if sheet_ids != expected_sheet_ids or len(image_tags) != 9 or table_count != 5:
        raise RuntimeError(
            f"Unexpected practical-work structure: sheets={sheet_ids}, "
            f"{len(image_tags)} content images, {table_count} tables"
        )
    if "PHOTO9_INSERT_HERE" in source_markup:
        raise RuntimeError("The page-9 placeholder marker must not appear in rendered content")
    if "Разработка технологического процесса завершается подготовкой ряда текстовых" not in source_markup:
        raise RuntimeError("The page-9 text was not inserted")
    if any(not re.search(r'\bsrc="data:image/', tag) for tag in image_tags):
        raise RuntimeError("A practical-work image is not embedded as Base64")
    if re.search(r'<img\b[^>]*\bsrc=["\']https?:', source_markup, flags=re.IGNORECASE):
        raise RuntimeError("External image URL found in the practical-work source")
    page_markup = (
        '<div class="practice-document"><div class="practice-deck" id="practiceDeck">\n'
        + source_markup
        + "\n</div>\n"
        + PRACTICE_GUIDANCE
        + "\n</div>"
    )

    page_entry = (
        "\n /* PRACTICE1_BEGIN */ "
        "practice1:{title:'Практическая работа №1',html:"
        + json.dumps(page_markup, ensure_ascii=False, separators=(",", ":"))
        + "} /* PRACTICE1_END */"
    )

    entry_start = "/* PRACTICE1_BEGIN */"
    entry_end = "/* PRACTICE1_END */"
    if entry_start in html or entry_end in html:
        updated = _replace_marked_block(html, entry_start, entry_end, page_entry.lstrip("\n "), "practice page entry")
        if updated is None:
            raise RuntimeError("Could not update the existing practice page entry")
        html = updated
    else:
        html = _replace_once(
            html,
            "\n};\nconst downloadFiles=",
            "," + page_entry + "\n};\nconst downloadFiles=",
            "pages object end",
        )

    old_buttons = (
        '<button class="item-button" type="button" data-page="practice1"><span>Практика №1</span><span class="arrow">→</span></button>\n'
        '      <button class="item-button" type="button" data-page="practice2"><span>Практика №2</span><span class="arrow">→</span></button>'
    )
    new_button = (
        '<button class="item-button" type="button" data-page="practice1">'
        '<span>Практическая работа №1</span><span class="arrow">→</span></button>'
    )
    if old_buttons in html:
        html = _replace_once(html, old_buttons, new_button, "practice navigation buttons")
    elif new_button not in html or 'data-page="practice2"' in html:
        raise RuntimeError("Could not safely update the practice navigation buttons")

    old_fallback = (
        "({file3:'Файл 3',file4:'Файл 4',practice1:'Практика №1',"
        "practice2:'Практика №2'}[key]||'Страница')"
    )
    new_fallback = "({file3:'Файл 3',file4:'Файл 4',practice1:'Практическая работа №1'}[key]||'Страница')"
    if old_fallback in html:
        html = _replace_once(html, old_fallback, new_fallback, "practice title fallback")
    elif new_fallback not in html:
        raise RuntimeError("Could not safely update the practice page title fallback")

    old_show_tail = (
        "contentView.classList.add('active');closeDrawer();"
        "window.scrollTo({top:0,behavior:'instant'})"
    )
    new_show_tail = (
        "contentView.classList.add('active');if(key==='practice1')schedulePracticeLayout();"
        "closeDrawer();window.scrollTo({top:0,behavior:'instant'})"
    )
    if old_show_tail in html:
        html = _replace_once(html, old_show_tail, new_show_tail, "showPage practice layout hook")
    elif new_show_tail not in html:
        raise RuntimeError("Could not safely add the practice layout hook")

    css_block = (
        "/* PRACTICE1_CSS_BEGIN */\n"
        + PRACTICE_CSS.strip()
        + "\n/* PRACTICE1_CSS_END */"
    )
    css_start = "/* PRACTICE1_CSS_BEGIN */"
    css_end = "/* PRACTICE1_CSS_END */"
    if css_start in html or css_end in html:
        updated = _replace_marked_block(html, css_start, css_end, css_block, "practice CSS")
        if updated is None:
            raise RuntimeError("Could not update the existing practice CSS")
        html = updated
    elif ".practice-document{" in html:
        raise RuntimeError("Practice CSS exists without its maintenance markers")
    else:
        html = _replace_once(html, "</style>", css_block + "\n</style>", "style block end")

    dialog = '<dialog id="practiceZoom" class="practice-zoom"><img alt=""></dialog>'
    if 'id="practiceZoom"' not in html:
        html = _replace_once(
            html,
            "</main>\n<script>",
            "</main>\n" + dialog + "\n<script>",
            "main end for practice zoom dialog",
        )
    elif html.count('id="practiceZoom"') != 1:
        raise RuntimeError("Duplicate practice zoom dialog")

    js_block = "// PRACTICE1_JS_BEGIN\n" + PRACTICE_JS.strip() + "\n// PRACTICE1_JS_END"
    js_start = "// PRACTICE1_JS_BEGIN"
    js_end = "// PRACTICE1_JS_END"
    if js_start in html or js_end in html:
        updated = _replace_marked_block(html, js_start, js_end, js_block, "practice JavaScript")
        if updated is None:
            raise RuntimeError("Could not update the existing practice JavaScript")
        html = updated
    elif "function fitPracticeColumns()" in html:
        raise RuntimeError("Practice JavaScript exists without its maintenance markers")
    else:
        html = _replace_once(
            html,
            "function closeDrawer(){",
            js_block + "\nfunction closeDrawer(){",
            "JavaScript practice insertion point",
        )

    if "practice2" in html or "Практика №2" in html:
        raise RuntimeError("Practice 2 placeholder was not fully removed")
    for marker in ('data-download="formatting"', 'data-download="methodology"', 'data-download="assignment"'):
        if html.count(marker) != 1:
            raise RuntimeError(f"Expected exactly one download control: {marker}")

    source_ids = set(re.findall(r'\bid="([^"]+)"', source_markup))
    toc_targets = set(re.findall(r'href="#([^"]+)"', source_markup))
    missing_targets = toc_targets - source_ids
    if missing_targets:
        raise RuntimeError(f"Unresolved table-of-contents anchors: {sorted(missing_targets)}")
    if "Изделия получают из материалов и полуфабрикатов" not in html:
        raise RuntimeError("The introduction text was not embedded")
    if "токарно-револьверной" not in html or "Окончание табл. 2" not in html:
        raise RuntimeError("The later theory/table content was not embedded")

    embedded_images = html.count("data:image/")
    external_images = len(re.findall(
        r'<img\b[^>]*\bsrc=["\']https?:', html, flags=re.IGNORECASE
    ))
    if embedded_images != 20 or external_images:
        raise RuntimeError(
            f"Image verification failed after practice integration: "
            f"{embedded_images} embedded, {external_images} external"
        )
    return html
