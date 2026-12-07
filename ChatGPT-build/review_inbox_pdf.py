#!/usr/bin/env python3
"""Read-only inventory and rendering of the PDF currently staged in INBOX."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFont

PDF = Path("INBOX/1687226811_улучшенный.pdf")
OUT = Path("/tmp/mdk-pdf-audit")
PAGES = OUT / "pages"
IMAGES = OUT / "embedded-images"
CONTACTS = OUT / "contact-sheets"
for folder in (PAGES, IMAGES, CONTACTS):
    folder.mkdir(parents=True, exist_ok=True)

raw = PDF.read_bytes()
doc = fitz.open(stream=raw, filetype="pdf")
sha = hashlib.sha256(raw).hexdigest()
manifest = {
    "filename": PDF.name,
    "bytes": len(raw),
    "sha256": sha,
    "page_count": len(doc),
    "pdf_metadata": doc.metadata,
    "pages": [],
    "embedded_images": [],
}

font = ImageFont.load_default()
for index, page in enumerate(doc, 1):
    page_text = page.get_text("text", sort=True)
    words = page.get_text("words")
    drawings = page.get_drawings()
    images = page.get_images(full=True)
    links = page.get_links()
    pix = page.get_pixmap(matrix=fitz.Matrix(2.2, 2.2), alpha=False)
    page_path = PAGES / f"page-{index:02d}.png"
    pix.save(page_path)
    page_info = {
        "page": index,
        "width_pt": round(page.rect.width, 2),
        "height_pt": round(page.rect.height, 2),
        "text_chars": len(page_text),
        "words": len(words),
        "vector_drawing_objects": len(drawings),
        "image_references": len(images),
        "links": len(links),
        "render": str(page_path.relative_to(OUT)),
        "text": page_text,
    }
    manifest["pages"].append(page_info)

# Extract every unique embedded image object once, preserving its original bytes.
seen = set()
for page_number, page in enumerate(doc, 1):
    for image_info in page.get_images(full=True):
        xref = image_info[0]
        if xref in seen:
            continue
        seen.add(xref)
        extracted = doc.extract_image(xref)
        ext = extracted.get("ext", "bin")
        image_path = IMAGES / f"xref-{xref}.{ext}"
        image_path.write_bytes(extracted["image"])
        manifest["embedded_images"].append({
            "xref": xref,
            "width": extracted.get("width"),
            "height": extracted.get("height"),
            "extension": ext,
            "bytes": len(extracted["image"]),
            "first_seen_page": page_number,
            "path": str(image_path.relative_to(OUT)),
        })

# Build 4-page contact sheets for quick navigation; individual page PNGs are also included.
page_files = sorted(PAGES.glob("page-*.png"))
for batch_index in range(0, len(page_files), 4):
    batch = page_files[batch_index:batch_index + 4]
    tile_w, tile_h, label_h, gap = 620, 880, 30, 18
    canvas = Image.new("RGB", (gap + 2 * (tile_w + gap), gap + 2 * (tile_h + label_h + gap)), "white")
    draw = ImageDraw.Draw(canvas)
    for offset, path in enumerate(batch):
        img = Image.open(path).convert("RGB")
        img.thumbnail((tile_w, tile_h))
        col, row = offset % 2, offset // 2
        x = gap + col * (tile_w + gap)
        y = gap + row * (tile_h + label_h + gap)
        draw.text((x, y), path.stem, fill="black", font=font)
        canvas.paste(img, (x, y + label_h))
    out_path = CONTACTS / f"pages-{batch[0].stem[-2:]}-to-{batch[-1].stem[-2:]}.jpg"
    canvas.save(out_path, quality=90)

(OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
with (OUT / "text_by_page.txt").open("w", encoding="utf-8") as f:
    f.write(f"PDF: {PDF.name}\nBytes: {len(raw)}\nSHA-256: {sha}\nPages: {len(doc)}\n")
    for item in manifest["pages"]:
        f.write("\n" + "=" * 90 + f"\nPAGE {item['page']}\n" + "=" * 90 + "\n")
        f.write(item["text"])

lines = [
    "# PDF inventory",
    "",
    f"- File: `{PDF.name}`",
    f"- Size: {len(raw):,} bytes",
    f"- SHA-256: `{sha}`",
    f"- Pages: {len(doc)}",
    f"- Unique embedded images: {len(manifest['embedded_images'])}",
    "",
    "| Page | Text chars | Words | Vector objects | Image refs | Links |",
    "|---:|---:|---:|---:|---:|---:|",
]
for item in manifest["pages"]:
    lines.append(f"| {item['page']} | {item['text_chars']} | {item['words']} | {item['vector_drawing_objects']} | {item['image_references']} | {item['links']} |")
lines += ["", "## Embedded images", "", "| XRef | Dimensions | Format | Bytes | First page |", "|---:|---:|---|---:|---:|"]
for item in manifest["embedded_images"]:
    lines.append(f"| {item['xref']} | {item['width']}×{item['height']} | {item['extension']} | {item['bytes']:,} | {item['first_seen_page']} |")
(OUT / "audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"PDF audit complete: {len(doc)} pages, {len(manifest['embedded_images'])} unique images")
print(f"Text: {OUT / 'text_by_page.txt'}")
print(f"Rendered pages: {len(page_files)}")
