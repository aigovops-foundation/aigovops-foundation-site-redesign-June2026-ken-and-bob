#!/usr/bin/env python3
"""Render the club-program QR card for the AI guide for Rotary members.

Writes, next to the page:
  learning/ai-for-rotarians/qr.svg       the QR code alone (for newsletters and slides)
  learning/ai-for-rotarians/qr-card.pdf  a Letter sheet of four cards to print and cut
                                         (clubhouse wall, tables at a club program)

The code points at the guide with utm_source=qr-card, so Plausible can count scans without
collecting anything about the person scanning.

Usage: python3 scripts/build_qr_card.py
Needs: qrcode (pip install "qrcode[pil]"), playwright (Python) and a Chrome or Chromium binary.
"""
import asyncio
import pathlib
import shutil
import tempfile

import qrcode
import qrcode.image.svg

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIR = ROOT / "learning" / "ai-for-rotarians"
TARGET = "https://www.aigovops-foundation.com/learning/ai-for-rotarians/?utm_source=qr-card"
SHOWN = "aigovops-foundation.com/learning/ai-for-rotarians"


def qr_svg():
    """A path-based SVG (no raster), error correction M, so a slightly worn card still scans."""
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=2,
                      image_factory=qrcode.image.svg.SvgPathImage)
    q.add_data(TARGET)
    q.make(fit=True)
    return q.make_image().to_string(encoding="unicode")


CSS = """
@page { size: Letter; margin: 0.4in; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: "Source Sans 3", "Segoe UI", sans-serif; color: #2B2B28; }
.sheet { display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 0;
  width: 7.7in; height: 10.1in; }
.card { border: 1px dashed rgba(43,43,40,.35); padding: 0.32in 0.3in; display: flex; flex-direction: column;
  align-items: center; text-align: center; gap: 8pt; background: #FAF7F0; }
.eyebrow { font-family: "IBM Plex Mono", monospace; font-weight: 600; font-size: 7pt; letter-spacing: .14em;
  text-transform: uppercase; color: #1F5E3A; }
h1 { font-family: "Fraunces", Georgia, serif; font-weight: 600; font-size: 19pt; line-height: 1.08; }
.lede { font-size: 10.5pt; line-height: 1.35; color: #4C4A42; max-width: 2.9in; }
.qr { width: 1.85in; height: 1.85in; background: #fff; border-radius: 8pt; padding: 4pt; }
.qr svg { width: 100%; height: 100%; display: block; }
.url { font-family: "IBM Plex Mono", monospace; font-size: 7.5pt; color: #2B2B28; }
.lamps { display: flex; gap: 5pt; justify-content: center; }
.lamps i { width: 8pt; height: 8pt; border-radius: 50%; display: block; }
.fine { font-size: 6.8pt; line-height: 1.3; color: #4C4A42; max-width: 3in; margin-top: auto; }
"""


def card(svg):
    return f"""<div class="card">
  <p class="eyebrow">Learning · AiGovOps Foundation</p>
  <div class="lamps"><i style="background:#A2352B"></i><i style="background:#E07A2A"></i><i style="background:#2E7D4F"></i></div>
  <h1>AI guide for<br>Rotary members</h1>
  <p class="lede">Check an AI use before you paste anything in. One minute, free, nothing to sign up for.</p>
  <div class="qr">{svg}</div>
  <p class="url">{SHOWN}</p>
  <p class="fine">An independent guide by the AiGovOps Foundation, based on Rotary International's AI Guidelines
  for Members (February 2026). Not operated or endorsed by Rotary International. Created using AI tools.</p>
</div>"""


async def main():
    svg = qr_svg()
    (DIR / "qr.svg").write_text(svg, encoding="utf-8")
    fonts = (ROOT / "fonts" / "fonts.css").as_uri()
    html_doc = (f'<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{fonts}">'
                f'<style>{CSS}</style></head><body><div class="sheet">' + card(svg) * 4 + "</div></body></html>")
    from playwright.async_api import async_playwright
    with tempfile.TemporaryDirectory() as d:
        tmp = pathlib.Path(d) / "card.html"
        tmp.write_text(html_doc, encoding="utf-8")
        async with async_playwright() as p:
            kw = {}
            chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
            if chrome:
                kw["executable_path"] = chrome
            browser = await p.chromium.launch(**kw)
            page = await browser.new_page()
            await page.goto(tmp.as_uri(), wait_until="networkidle")
            await page.evaluate("document.fonts.ready")
            await page.pdf(path=str(DIR / "qr-card.pdf"), format="Letter", print_background=True,
                           prefer_css_page_size=True)
            await browser.close()
    print("wrote", (DIR / "qr.svg").relative_to(ROOT), "and", (DIR / "qr-card.pdf").relative_to(ROOT))


if __name__ == "__main__":
    asyncio.run(main())
