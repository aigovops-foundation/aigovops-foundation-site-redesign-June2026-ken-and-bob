#!/usr/bin/env python3
"""Render the printable QR cards for the learning pages.

Two cards, each written next to its page:
  learning/ai-for-rotarians/   the AI guide for Rotary members (club programs, the clubhouse wall)
  learning/ai-guide/           any community group: nonprofits, schools, teams, faith groups

For each:
  qr.svg       the QR code alone (for newsletters and slides)
  qr-card.pdf  two Letter pages: four QR cards, then four matching backs with do's and don'ts.
               Print double-sided and cut. The back answers the first test interview's request
               for "an index-card-sized do's and don'ts guide"; the any-group card exists because
               neither test interview was with a Rotary club.

Each code points at its page with utm_source=qr-card, so Plausible can count scans without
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
SITE = "https://www.aigovops-foundation.com"


def qr_svg(target):
    """A path-based SVG (no raster), error correction M, so a slightly worn card still scans."""
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=2,
                      image_factory=qrcode.image.svg.SvgPathImage)
    q.add_data(target)
    q.make(fit=True)
    return q.make_image().to_string(encoding="unicode")


CSS = """
@page { size: Letter; margin: 0.4in; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: "Source Sans 3", "Segoe UI", sans-serif; color: #2B2B28; }
.sheet { display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: repeat(2, minmax(0, 1fr)); gap: 0;
  width: 7.7in; height: 10.1in; }
.card { border: 1px dashed rgba(43,43,40,.35); padding: 0.32in 0.3in; display: flex; flex-direction: column;
  align-items: center; text-align: center; gap: 8pt; background: #FAF7F0; min-height: 0; overflow: hidden; }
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
.page2 { break-before: page; }
.back { text-align: left; align-items: stretch; gap: 8pt; padding-top: 0.26in; padding-bottom: 0.24in; }
.back h2 { font-family: "Fraunces", Georgia, serif; font-weight: 600; font-size: 16pt; line-height: 1.1; text-align: center; }
.cols { display: grid; grid-template-columns: 1fr; gap: 8pt; }
.col h3 { font-family: "IBM Plex Mono", monospace; font-weight: 600; font-size: 7.5pt; letter-spacing: .12em;
  text-transform: uppercase; margin-bottom: 3pt; }
.do h3 { color: #1F5E3A; } .dont h3 { color: #A2352B; }
.col ul { list-style: none; display: flex; flex-direction: column; gap: 3pt; }
.col li { font-size: 9.5pt; line-height: 1.28; padding-left: 13pt; position: relative; }
.do li::before { content: "✓"; position: absolute; left: 0; color: #2E7D4F; font-weight: 700; }
.dont li::before { content: "✕"; position: absolute; left: 0; color: #A2352B; font-weight: 700; }
.rule { font-family: "Fraunces", Georgia, serif; font-style: italic; font-size: 12pt; text-align: center; color: #2B2B28; }
"""

RULE = "If in doubt, don't upload it."

CARDS = [
    {   # The AI guide for Rotary members. Do's and don'ts follow Rotary International's AI
        # Guidelines for Members (February 2026), sections 2 to 10, as the checker does.
        "slug": "ai-for-rotarians",
        "title": "AI guide for<br>Rotary members",
        "lede": "Check an AI use before you paste anything in. One minute, free, nothing to sign up for.",
        "front_fine": "An independent guide by the AiGovOps Foundation, based on Rotary International's AI Guidelines "
                      "for Members (February 2026). Not operated or endorsed by Rotary International. Created using AI tools.",
        "do": [
            "Use it for public club details: event posts, newsletters, translations",
            "Fact-check names, dates and figures",
            "Label it when AI did real work: \u201cCreated using AI tools\u201d",
            "Use a licensed tool that doesn't train on your data",
            "Add your club logo by hand, afterward",
        ],
        "dont": [
            "Paste donor, dues, member, grant or contract details",
            "Upload photos of people without their OK; children need a guardian's written approval",
            "Let AI record or transcribe a sensitive meeting",
            "Make or change a logo with AI",
        ],
        "back_fine": "From Rotary International's AI Guidelines for Members (February 2026), sections 2 to 10. "
                     "Check any use in a minute: scan the front.",
    },
    {   # Any community group. General good practice, not any organization's rules; the
        # advice item is the first test interview's top worry (inaccurate or dangerous advice).
        "slug": "ai-guide",
        "title": "Using AI in<br>your group",
        "lede": "Nonprofits, clubs, schools, teams: talk it through with Wren. Five minutes, free.",
        "front_fine": "General guidance from the AiGovOps Foundation, a nonprofit, not your organization's "
                      "approval. Created using AI tools.",
        "do": [
            "Use it for public posts, newsletters and translations",
            "Check names, dates, figures and advice",
            "Say when AI did real work: \u201cCreated using AI tools\u201d",
            "Use a tool your group approved that doesn't train on your data",
            "Name one person to answer AI questions",
        ],
        "dont": [
            "Paste names, contacts, donations, health or money details",
            "Post photos of people without their OK; children need a parent's written approval",
            "Publish AI advice on health, safety, law or animal care no expert has checked",
            "Let AI record or transcribe a meeting without everyone's OK",
        ],
        "back_fine": "General good practice from the AiGovOps Foundation; your group's own rules come first. "
                     "Talk it through in five minutes: scan the front.",
    },
]


def target(c):
    return f"{SITE}/learning/{c['slug']}/?utm_source=qr-card"


def shown(c):
    return f"aigovops-foundation.com/learning/{c['slug']}"


def back(c):
    lis = lambda items: "".join(f"<li>{t}</li>" for t in items)
    return f"""<div class="card back">
  <h2>Before you paste anything into AI</h2>
  <div class="cols">
    <div class="col do"><h3>Do</h3><ul>{lis(c["do"])}</ul></div>
    <div class="col dont"><h3>Don't</h3><ul>{lis(c["dont"])}</ul></div>
  </div>
  <p class="rule">{RULE}</p>
  <p class="fine">{c["back_fine"]}</p>
</div>"""


def card(c, svg):
    return f"""<div class="card">
  <p class="eyebrow">Learning · AiGovOps Foundation</p>
  <div class="lamps"><i style="background:#A2352B"></i><i style="background:#E07A2A"></i><i style="background:#2E7D4F"></i></div>
  <h1>{c["title"]}</h1>
  <p class="lede">{c["lede"]}</p>
  <div class="qr">{svg}</div>
  <p class="url">{shown(c)}</p>
  <p class="fine">{c["front_fine"]}</p>
</div>"""


async def render(page, c):
    d = ROOT / "learning" / c["slug"]
    svg = qr_svg(target(c))
    (d / "qr.svg").write_text(svg, encoding="utf-8")
    fonts = (ROOT / "fonts" / "fonts.css").as_uri()
    html_doc = (f'<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{fonts}">'
                f'<style>{CSS}</style></head><body><div class="sheet">' + card(c, svg) * 4 + "</div>"
                '<div class="sheet page2">' + back(c) * 4 + "</div></body></html>")
    with tempfile.TemporaryDirectory() as t:
        tmp = pathlib.Path(t) / "card.html"
        tmp.write_text(html_doc, encoding="utf-8")
        await page.goto(tmp.as_uri(), wait_until="networkidle")
        await page.evaluate("document.fonts.ready")
        await page.emulate_media(media="print")
        # A card whose text no longer fits would otherwise be clipped (or, before the fixed rows,
        # spill onto a third page). Fail the build instead, naming the card.
        over = await page.evaluate("""() => [...document.querySelectorAll('.card')]
            .filter(el => el.scrollHeight > el.clientHeight + 1)
            .map(el => (el.querySelector('h1,h2') || el).innerText.replace(/\\s+/g, ' ').trim()
                 + ' by ' + (el.scrollHeight - el.clientHeight) + 'px')""")
        if over:
            raise SystemExit(f"{c['slug']}: text overflows the card ({over[0]!r}); shorten it")
        await page.pdf(path=str(d / "qr-card.pdf"), format="Letter", print_background=True,
                       prefer_css_page_size=True)
    print("wrote", (d / "qr.svg").relative_to(ROOT), "and", (d / "qr-card.pdf").relative_to(ROOT))


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        kw = {}
        chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
        if chrome:
            kw["executable_path"] = chrome
        browser = await p.chromium.launch(**kw)
        page = await browser.new_page()
        for c in CARDS:
            await render(page, c)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
