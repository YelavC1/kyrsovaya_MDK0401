#!/usr/bin/env python3
"""Build a single-file, offline MDK 04.01 page with byte-identical downloads."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from practice_builder import integrate_practice_work

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "ChatGPT-build"
SOURCE = ROOT / "source"
COURSEWORK = SOURCE / "coursework"
DOCUMENTS = SOURCE / "documents"
HTML_PATH = BUILD / "mdk0401_autonomous.html"

SOURCES = {
    "formatting": {
        "path": DOCUMENTS / "Форматирование.docx",
        "filename": "Форматирование.docx",
        "download_name": "Форматирование.docx",
        "mime": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    },
    "methodology": {
        "path": DOCUMENTS / "МЕТОДИЧКА.pdf",
        "filename": "МЕТОДИЧКА.pdf",
        "download_name": "МЕТОДИЧКА.pdf",
        "mime": "application/pdf",
    },
    "assignment": {
        "path": DOCUMENTS / "Задание_КР.docx",
        "filename": "Задание_КР.docx",
        "download_name": "Задание_КР.docx",
        "mime": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    },
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f"Expected exactly one {label}; found {count}")
    return source.replace(old, new, 1)


html = HTML_PATH.read_text(encoding="utf-8")

notification_css_old = '.topbar-actions{display:flex;align-items:center;gap:8px;position:relative}'
notification_css_anchor = '#notificationButton{position:relative}'
# Collapse old duplicate anchors before adding exactly one button-level positioning context.
html = html.replace(notification_css_anchor, '')
if notification_css_old not in html:
    raise RuntimeError("Could not locate notification actions positioning rule")
html = replace_once(html, notification_css_old, notification_css_old + notification_css_anchor, "notification badge anchor")

badge_one = '<span class="notification-badge">1</span>'
badge_two = '<span class="notification-badge">2</span>'
if badge_one in html:
    html = replace_once(html, badge_one, badge_two, "notification counter")
elif badge_two not in html:
    raise RuntimeError("Could not locate notification counter")

first_notification_end = '<strong>ЭТО ОБЯЗАТЕЛЬНО ДЛЯ ВСЕХ.</strong></article>'
second_notification = (
    '<article class="notification-item"><span class="notification-meta">05.12.2026 18:35 · vsk_</span>'
    'В понедельник 07.12 числа всем индивидуально по списку либо же по разбивке на группы, выдадутся '
    'индивидуальные варианты для выполнения практической работы №1. Советую быть всем, ведь преподаватель '
    'будет объяснять что делать, и будет это объяснять доходчивее того что пишу здесь я.</article>'
)
if second_notification not in html:
    html = replace_once(
        html,
        first_notification_end,
        first_notification_end + "\n      " + second_notification,
        "second notification insertion point",
    )

old_format = '<button class="item-button" type="button" data-page="file3"><span>Файл 3</span><span class="arrow">→</span></button>'
new_format = '<button class="item-button" type="button" data-download="formatting"><span>Форматирование скачать</span><span class="arrow">↓</span></button>'
if old_format in html:
    html = replace_once(html, old_format, new_format, "File 3 button")
elif 'data-download="formatting"' not in html:
    raise RuntimeError("Could not locate File 3 placeholder")

old_method = '<button class="item-button" type="button" data-page="file4"><span>Файл 4</span><span class="arrow">→</span></button>'
new_method = '<button class="item-button" type="button" data-download="methodology"><span>Методичка скачать</span><span class="arrow">↓</span></button>'
if old_method in html:
    html = replace_once(html, old_method, new_method, "File 4 button")
elif 'data-download="methodology"' not in html:
    raise RuntimeError("Could not locate File 4 placeholder")

tick = chr(96)
assignment_marker = '</article>' + tick + '}\n};\nfunction closeDrawer(){'
assignment_replacement = '</article><div class="download-row"><button class="download-button" type="button" data-download="assignment">Скачать ЗАДАНИЕ_КР</button></div>' + tick + '}\n};\nfunction closeDrawer(){'
if assignment_marker in html:
    html = replace_once(html, assignment_marker, assignment_replacement, "assignment page end")
elif 'data-download="assignment"' not in html:
    raise RuntimeError("Could not locate the end of the assignment page")

css_marker = '.course-article a{color:#3875a8;overflow-wrap:anywhere}'
css_addition = '.download-row{margin:28px 0 8px;padding-top:18px;border-top:1px solid var(--line)}.download-button{display:inline-flex;align-items:center;gap:9px;padding:12px 17px;border:1px solid var(--line);border-radius:8px;background:var(--paper);color:var(--text);font:600 15px Arial,Helvetica,sans-serif;cursor:pointer}.download-button:hover{background:var(--hover)}'
if css_addition not in html:
    html = replace_once(html, css_marker, css_marker + "\n" + css_addition, "article CSS marker")

downloads = {}
manifest_lines = [
    "MDK 04.01 — checksums for embedded downloadable originals",
    "Hashes are SHA-256 of original bytes and of the bytes reconstructed from embedded Base64.",
    "",
]
for key, spec in SOURCES.items():
    source_path = spec["path"]
    original = source_path.read_bytes()
    encoded = base64.b64encode(original).decode("ascii")
    original_hash = sha256(original)
    restored = base64.b64decode(encoded, validate=True)
    restored_hash = sha256(restored)
    if restored != original or restored_hash != original_hash:
        raise RuntimeError(f"Integrity verification failed: {spec['filename']}")
    downloads[key] = {
        "name": spec["download_name"],
        "type": spec["mime"],
        "data": encoded,
        "sha256": original_hash,
        "bytes": len(original),
    }
    manifest_lines.append(f'{spec["filename"]}\t{len(original)} bytes\tSHA-256 {original_hash}\tMATCH')

download_json = json.dumps(downloads, ensure_ascii=False, separators=(",", ":"))
js = (
    "const downloadFiles=" + download_json + ";\n"
    "function downloadEmbeddedFile(key){\n"
    " const file=downloadFiles[key];if(!file)return;\n"
    " const binary=atob(file.data),bytes=new Uint8Array(binary.length);\n"
    " for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);\n"
    " const blob=new Blob([bytes],{type:file.type}),url=URL.createObjectURL(blob),a=document.createElement('a');\n"
    " a.href=url;a.download=file.name;document.body.appendChild(a);a.click();a.remove();\n"
    " setTimeout(()=>URL.revokeObjectURL(url),1500);\n"
    "}\n"
    "document.addEventListener('click',event=>{const button=event.target.closest('[data-download]');if(button)downloadEmbeddedFile(button.dataset.download);});\n"
)
if "function downloadEmbeddedFile(key)" not in html:
    html = replace_once(html, "function closeDrawer(){", js + "function closeDrawer(){", "JavaScript insertion point")
else:
    old_handler = "document.querySelectorAll('[data-download]').forEach(button=>button.addEventListener('click',()=>downloadEmbeddedFile(button.dataset.download)));"
    new_handler = "document.addEventListener('click',event=>{const button=event.target.closest('[data-download]');if(button)downloadEmbeddedFile(button.dataset.download);});"
    if old_handler in html:
        html = replace_once(html, old_handler, new_handler, "download click handler")
    elif new_handler not in html:
        raise RuntimeError("Could not locate a supported download click handler")

html = integrate_practice_work(html, COURSEWORK / "tehprocess.html")

if html.count('class="notification-item"') != 2:
    raise RuntimeError("Expected exactly two notification items")
if '<span class="notification-badge">2</span>' not in html:
    raise RuntimeError("Notification badge does not show 2")
if "#notificationButton{position:relative}" not in html:
    raise RuntimeError("Notification badge is not anchored to the bell button")
if "05.12.2026 18:35" not in html or "Разработка технологического процесса завершается подготовкой ряда текстовых" not in html or "PHOTO9_INSERT_HERE" in html:
    raise RuntimeError("Second notification or restored page-9 text is missing")


# Validate all inline JavaScript with Node.js when it is available (GitHub Actions runner).
script_blocks = re.findall(r"<script\b[^>]*>([\s\S]*?)</script\s*>", html, flags=re.IGNORECASE)
if not script_blocks:
    raise RuntimeError("No inline JavaScript blocks were found")
node_binary = shutil.which("node")
if node_binary:
    with tempfile.TemporaryDirectory(prefix="mdk-js-check-") as temp_dir:
        for index, script in enumerate(script_blocks, start=1):
            script_path = Path(temp_dir) / f"inline-{index}.js"
            script_path.write_text(script, encoding="utf-8")
            checked = subprocess.run(
                [node_binary, "--check", str(script_path)],
                capture_output=True,
                text=True,
            )
            if checked.returncode:
                raise RuntimeError(
                    f"JavaScript syntax validation failed in inline script {index}:\n"
                    f"{checked.stderr or checked.stdout}"
                )
    print(f"JavaScript syntax: OK ({len(script_blocks)} inline block(s))")
else:
    print("JavaScript syntax: SKIPPED (Node.js is not installed)")

embedded_images = html.count("data:image/")
external_images = len(re.findall(
    r'<img\b[^>]*\bsrc=["\']https?:', html, flags=re.IGNORECASE
))
if embedded_images != 20 or external_images:
    raise RuntimeError(f"Image verification failed: {embedded_images} embedded, {external_images} external")

HTML_PATH.write_text(html, encoding="utf-8", newline="\n")
(BUILD / "CHECKSUMS.txt").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8", newline="\n")

print(f"Built {HTML_PATH.relative_to(ROOT)} ({HTML_PATH.stat().st_size} bytes)")
print(f"Embedded images: {embedded_images}; external image sources: {external_images}")
print("Download payloads:")
for key, spec in SOURCES.items():
    print(f'  {spec["filename"]}: {downloads[key]["bytes"]} bytes, SHA-256 {downloads[key]["sha256"]}, MATCH')
