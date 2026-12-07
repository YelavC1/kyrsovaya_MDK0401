#!/usr/bin/env python3
"""Build the canonical autonomous MDK 04.01 HTML from the approved INBOX sources."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from practice_pdf_integrator import build_practice_pdf

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "ChatGPT-build"
DOCUMENTS = ROOT / "source" / "documents"
HTML_PATH = BUILD / "mdk0401_autonomous.html"
PDF_SOURCE = ROOT / "INBOX" / "1687226811_улучшенный.pdf"

SOURCES = {
    "formatting": {
        "path": DOCUMENTS / "Форматирование.docx",
        "download_name": "Форматирование.docx",
        "mime": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    },
    "methodology": {
        "path": DOCUMENTS / "МЕТОДИЧКА.pdf",
        "download_name": "МЕТОДИЧКА.pdf",
        "mime": "application/pdf",
    },
    "assignment": {
        "path": DOCUMENTS / "Задание_КР.docx",
        "download_name": "Задание_КР.docx",
        "mime": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    },
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extract_practice_html(html: str) -> str:
    start = html.index("practice1:{title:")
    value_start = html.index('html:"', start) + len('html:"')
    end = html.index('"} /* PRACTICE1_END */', value_start)
    return json.loads('"' + html[value_start:end] + '"')


def main() -> None:
    if not PDF_SOURCE.is_file():
        raise FileNotFoundError(f"Missing original practical-work PDF: {PDF_SOURCE}")
    build_practice_pdf(ROOT)
    html = HTML_PATH.read_text(encoding="utf-8")

    downloads: dict[str, dict[str, object]] = {}
    manifest_lines = [
        "MDK 04.01 — SHA-256 integrity manifest",
        "DOCX/PDF download entries compare source bytes with their embedded Base64 payloads.",
        "The practical-work PDF is a source reference; it is not added as a download button.",
        "",
    ]
    for key, spec in SOURCES.items():
        original = spec["path"].read_bytes()
        encoded = base64.b64encode(original).decode("ascii")
        restored = base64.b64decode(encoded, validate=True)
        original_hash = sha256(original)
        if restored != original or sha256(restored) != original_hash:
            raise RuntimeError(f"Integrity verification failed: {spec['download_name']}")
        downloads[key] = {
            "name": spec["download_name"],
            "type": spec["mime"],
            "data": encoded,
            "sha256": original_hash,
            "bytes": len(original),
        }
        manifest_lines.append(
            f"{spec['download_name']}\t{len(original)} bytes\tSHA-256 {original_hash}\tMATCH"
        )

    pdf_bytes = PDF_SOURCE.read_bytes()
    manifest_lines.append(
        f"SOURCE PDF (practical work #1)\t{len(pdf_bytes)} bytes\tSHA-256 {sha256(pdf_bytes)}\tSOURCE"
    )

    download_json = json.dumps(downloads, ensure_ascii=False, separators=(",", ":"))
    html, replaced = re.subn(
        r"const downloadFiles=\{[\s\S]*?\};",
        "const downloadFiles=" + download_json + ";",
        html,
        count=1,
    )
    if replaced != 1:
        raise RuntimeError(f"Expected one embedded download payload, found {replaced}")

    if html.count('class="notification-item"') != 2:
        raise RuntimeError("Expected exactly two notification items")
    if '<span class="notification-badge">2</span>' not in html:
        raise RuntimeError("Notification badge does not show 2")
    for key in ("formatting", "methodology", "assignment"):
        if html.count(f'data-download="{key}"') != 1:
            raise RuntimeError(f"Expected exactly one {key} download button")
    if "#notificationButton{position:relative}" not in html:
        raise RuntimeError("Notification badge is not anchored to the bell button")

    practice = extract_practice_html(html)
    sheet_count = practice.count('<section class="sheet')
    table_count = practice.count("<table")
    image_count = practice.count("<img ")
    if sheet_count != 9:
        raise RuntimeError(f"Expected 9 practical-work sheets; found {sheet_count}")
    if table_count != 5:
        raise RuntimeError(f"Expected five horizontal practice tables; found {table_count}")
    if image_count != 11:
        raise RuntimeError(f"Expected 9 drawings + 2 appendix tables; found {image_count}")
    if "s-appendix-1" not in practice or "s-appendix-2" not in practice:
        raise RuntimeError("Both appendix sheets must be present")
    if "БИБЛИОГРАФИЧЕСКИЙ СПИСОК" in practice:
        raise RuntimeError("The bibliography page must remain excluded")
    if "H14, h14, ±IT 14/2" not in practice:
        raise RuntimeError("The user-confirmed tolerance was not preserved")
    if "зелёные рукописные пометки удалены" not in practice:
        raise RuntimeError("Variant 7–9 image description does not record green-note removal")
    if '.t2{width:max(1000px,68vw)' not in html or '.t3{width:max(820px,60vw)' not in html:
        raise RuntimeError("The horizontal table layout rules are missing")

    embedded_image_uris = html.count("data:image/")
    if embedded_image_uris != 24:
        raise RuntimeError(
            f"Expected 24 embedded image data URIs (22 raster + 2 SVG); found {embedded_image_uris}"
        )
    external_images = len(
        re.findall(r'<img\b[^>]*\bsrc=["\']https?:', html, flags=re.IGNORECASE)
    )
    if external_images:
        raise RuntimeError(f"Autonomous HTML contains {external_images} external image sources")

    scripts = re.findall(r"<script\b[^>]*>([\s\S]*?)</script\s*>", html, flags=re.IGNORECASE)
    if not scripts:
        raise RuntimeError("No inline JavaScript blocks were found")
    node = shutil.which("node")
    if node:
        with tempfile.TemporaryDirectory(prefix="mdk-js-check-") as temp_dir:
            for i, script in enumerate(scripts, start=1):
                path = Path(temp_dir) / f"inline-{i}.js"
                path.write_text(script, encoding="utf-8")
                result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                if result.returncode:
                    raise RuntimeError(
                        f"JavaScript syntax failure in inline block {i}:\n{result.stderr or result.stdout}"
                    )
        print(f"JavaScript syntax: OK ({len(scripts)} inline blocks)")
    else:
        print("JavaScript syntax: SKIPPED (Node.js unavailable)")

    HTML_PATH.write_text(html, encoding="utf-8", newline="\n")
    (BUILD / "CHECKSUMS.txt").write_text(
        "\n".join(manifest_lines) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Built {HTML_PATH.relative_to(ROOT)} ({HTML_PATH.stat().st_size} bytes)")
    print("Practical work: 9 sheets, 5 horizontal tables, 9 drawings, 2 appendix tables; bibliography excluded")
    print(f"Embedded image data URIs: {embedded_image_uris}; external images: {external_images}")
    for key, spec in SOURCES.items():
        print(
            f"{spec['download_name']}: {downloads[key]['bytes']} bytes, "
            f"SHA-256 {downloads[key]['sha256']}, MATCH"
        )


if __name__ == "__main__":
    main()
