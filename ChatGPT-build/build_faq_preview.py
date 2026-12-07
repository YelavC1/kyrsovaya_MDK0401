#!/usr/bin/env python3
"""Build a non-production FAQ preview from the approved homepage HTML in INBOX."""
from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "INBOX" / "mdk0401_autonomous_rofl.html"
OUTPUT = ROOT / "ChatGPT-build" / "mdk0401_autonomous.html"

FAQ_HTML = """    <section class="group faq" id="faq" aria-labelledby="faqHeading">
      <h2 id="faqHeading">FAQ</h2>
      <div class="faq-list">
        <details class="faq-item">
          <summary>
            <span>Нахера?</span>
            <svg class="faq-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg>
          </summary>
          <div class="faq-answer"><p>Для удобства и структурирования информации. У нас будет много практических, и засирать личку группы бессмысленно. Легче - одним файлом, который содержит всё.</p></div>
        </details>
        <details class="faq-item">
          <summary>
            <span>А если тг не работает?</span>
            <svg class="faq-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg>
          </summary>
          <div class="faq-answer"><p>Увы, в макс я скинуть не могу, или в вк. Это ограничения сервисов. Но, файл полностью автономный, тобишь если вы его один раз скачаете, и будете запускать именно со своего телефона или компьютера, то интернет не потребуется для этого.</p></div>
        </details>
        <details class="faq-item">
          <summary>
            <span>Как скачать файлы?</span>
            <svg class="faq-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg>
          </summary>
          <div class="faq-answer"><p>Все файлы для скачивания (а конкретно форматирование, задание кд, методичка), доступны по соответствующим кнопкам со значком скачивания.</p></div>
        </details>
      </div>
    </section>
  </div>
"""

FAQ_CSS = """
/* Home FAQ accordion */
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

TITLEBLOCK_CSS = """.titleblock{margin:auto 0 0 auto;width:min(100%,400px);border-collapse:collapse;border:2px solid var(--ink);font:400 15px/1.3 var(--sans);background:var(--paper)}
.titleblock th,.titleblock td{border:1px solid var(--ink);padding:8px 12px;text-align:left;vertical-align:middle}
.titleblock th{width:34%;font:400 13px/1.2 var(--sans);color:var(--muted)}
.titleblock td{font-weight:500}
.titleblock tr:first-child td{font:700 18px/1.2 var(--serif)}
"""


def replace_exactly_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"Expected one {label}; found {count}")
    return text.replace(old, new, 1)


def main() -> None:
    if not SOURCE.is_file():
        raise FileNotFoundError(f"Missing approved homepage source: {SOURCE}")
    html = SOURCE.read_text(encoding="utf-8")

    home_start = html.find('<main class="page">')
    table_start = html.find('    <table class="titleblock">', home_start)
    content_start = html.find('  <section class="view" id="contentView">', table_start)
    if min(home_start, table_start, content_start) < 0:
        raise RuntimeError("Could not locate the homepage discipline/release table")
    old_table_block = html[table_start:content_start]
    if "<th scope=\"row\">Дисциплина</th>" not in old_table_block:
        raise RuntimeError("The expected Discipline row was not found")
    if "<th scope=\"row\">Выпуск</th>" not in old_table_block:
        raise RuntimeError("The expected Release row was not found")
    html = html[:table_start] + FAQ_HTML + html[content_start:]

    item_kind_rule = '.item-kind{font:400 14px/1.2 var(--sans);color:var(--muted);white-space:nowrap}'
    html = replace_exactly_once(html, item_kind_rule, item_kind_rule + "\n" + FAQ_CSS, "item-kind CSS rule")
    if TITLEBLOCK_CSS in html:
        html = html.replace(TITLEBLOCK_CSS, "", 1)

    if '<table class="titleblock"' in html or "Дисциплина" in html or "<th scope=\"row\">Выпуск</th>" in html:
        raise RuntimeError("The old title block remains in the generated homepage")
    if html.count('<section class="group faq"') != 1:
        raise RuntimeError("Expected one FAQ section")
    if html.count('<details class="faq-item">') != 3:
        raise RuntimeError("Expected exactly three collapsible FAQ questions")
    if html.count('<summary>') != 3:
        raise RuntimeError("Each FAQ question must have its own summary control")
    if html.count('<div class="faq-answer">') != 3:
        raise RuntimeError("Each FAQ question must have one answer")
    if html.count('data-page="practice1"') != 1 or html.count('data-download="formatting"') != 1 or html.count('data-download="methodology"') != 1:
        raise RuntimeError("The existing homepage buttons were changed")
    if html.count("data:image/") != SOURCE.read_text(encoding="utf-8").count("data:image/"):
        raise RuntimeError("Embedded image data changed during the FAQ patch")
    external_image_refs = re.findall(r'<img\b[^>]*\bsrc=["\']https?:', html, flags=re.IGNORECASE)
    if external_image_refs:
        raise RuntimeError("The autonomous homepage must not gain external image dependencies")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(html, encoding="utf-8", newline="\n")
    print(f"Built {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size} bytes)")
    print("FAQ: 3 native details/summary accordions; title block removed; all existing buttons and embedded images preserved.")


if __name__ == "__main__":
    main()
