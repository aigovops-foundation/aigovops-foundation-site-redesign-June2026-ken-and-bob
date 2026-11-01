#!/usr/bin/env python3
"""Render learning/ai-policy-10-questions/10-questions-ai-policy.pdf from the page's own data.

The ten questions live once, in the page's <script id="lq-data"> JSON block. This script reads
that block, lays out a printable workbook (questions, answer key, the policy in ten lines) with
the site's self-hosted Wren Café faces, and prints it to PDF with headless Chrome.

Usage: python3 scripts/build_policy_pdf.py
Needs: playwright (Python) and a Chrome or Chromium binary.
"""
import asyncio
import html
import json
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "learning" / "ai-policy-10-questions" / "index.html"
OUT = ROOT / "learning" / "ai-policy-10-questions" / "10-questions-ai-policy.pdf"
URL = "aigovops-foundation.com/learning/ai-policy-10-questions"
LETTERS = "ABCD"

CSS = """
@page { size: Letter; margin: 0.7in 0.75in 0.8in; }
:root { --cream:#FAF7F0; --deep:#F1EAD8; --ink:#2B2B28; --soft:#4C4A42; --green:#2E7D4F;
  --green-ink:#1F5E3A; --orange:#E07A2A; --orange-ink:#9C4E12; --line:rgba(43,43,40,.16); }
* { box-sizing: border-box; margin: 0; padding: 0; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: "Source Sans 3", "Segoe UI", sans-serif; font-size: 10.5pt; line-height: 1.45; color: var(--ink); }
.eyebrow, .label { font-family: "IBM Plex Mono", monospace; font-weight: 600; font-size: 7.5pt; letter-spacing: .14em; text-transform: uppercase; }
.eyebrow { color: var(--green-ink); }
.label { color: var(--orange-ink); }
h1 { font-family: "Fraunces", Georgia, serif; font-weight: 560; font-size: 30pt; line-height: 1.05; letter-spacing: -.01em; margin-top: 8pt; }
h2 { font-family: "Fraunces", Georgia, serif; font-weight: 700; font-size: 17pt; line-height: 1.2; margin-bottom: 4pt; }
.lede { margin-top: 8pt; color: var(--soft); font-size: 11.5pt; max-width: 6in; }
.moves { margin-top: 6pt; font-family: "Fraunces", Georgia, serif; font-weight: 640; font-size: 12pt; color: var(--green-ink); }
.moves span { color: var(--orange-ink); font-weight: 400; padding: 0 .3em; }
.how { margin-top: 10pt; padding: 8pt 12pt; background: var(--deep); border-radius: 8pt; font-size: 10pt; }
.q { break-inside: avoid; margin-top: 8pt; padding-top: 8pt; border-top: 1px solid var(--line); display: grid; grid-template-columns: 26pt 1fr; gap: 10pt; }
.num { width: 22pt; height: 22pt; border-radius: 50%; background: var(--green); color: #fff; display: grid; place-items: center; font-family: "IBM Plex Mono", monospace; font-weight: 600; font-size: 9pt; }
.qt { font-family: "Fraunces", Georgia, serif; font-weight: 500; font-size: 11.5pt; line-height: 1.32; margin-top: 2pt; }
.opts { list-style: none; margin-top: 4pt; display: flex; flex-direction: column; gap: 2.5pt; }
.opts li { display: grid; grid-template-columns: 18pt 1fr; gap: 6pt; align-items: start; }
.bubble { width: 14pt; height: 14pt; border-radius: 50%; border: 1.2pt solid var(--ink); display: grid; place-items: center; font-family: "IBM Plex Mono", monospace; font-size: 7.5pt; font-weight: 600; margin-top: 1pt; }
.break { break-before: page; }
.key { break-inside: avoid; margin-top: 10pt; padding-top: 9pt; border-top: 1px solid var(--line); display: grid; grid-template-columns: 26pt 1fr; gap: 10pt; }
.ans { font-weight: 700; }
.why { margin-top: 3pt; color: var(--soft); }
.src { margin-top: 3pt; font-size: 8.5pt; color: var(--soft); }
.src b { color: var(--green-ink); font-weight: 600; }
.src code { font-family: "IBM Plex Mono", monospace; font-size: 7.5pt; }
.lines { list-style: none; margin-top: 10pt; }
.lines li { break-inside: avoid; display: grid; grid-template-columns: 16pt 1fr 1.7in; gap: 10pt; align-items: start; padding: 8pt 0; border-bottom: 1px solid var(--line); }
.box { width: 11pt; height: 11pt; border: 1.2pt solid var(--ink); border-radius: 2pt; margin-top: 2pt; }
.own { font-size: 8.5pt; color: var(--soft); border-bottom: 1px solid var(--ink); padding-bottom: 1pt; margin-top: 6pt; }
.next { margin-top: 16pt; padding: 11pt 13pt; background: var(--deep); border-radius: 8pt; }
.next p + p { margin-top: 5pt; }
.mono { font-family: "IBM Plex Mono", monospace; font-size: 8.5pt; }
.fine { margin-top: 14pt; font-size: 8.5pt; color: var(--soft); }
.tag { display: inline-block; font-family: "IBM Plex Mono", monospace; font-size: 7.5pt; font-weight: 600; letter-spacing: .06em; padding: 2pt 6pt; border: 1pt solid var(--soft); border-radius: 4pt; margin-bottom: 5pt; }
"""

FOOTER = (
    '<div style="width:100%;font-family:Helvetica,Arial,sans-serif;font-size:7pt;color:#6b6960;'
    'padding:0 0.75in;display:flex;justify-content:space-between">'
    '<span>10 Questions About Your AI Policy · ' + URL + '</span>'
    '<span>© 2026 AiGovOps Foundation · <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>'
)


def e(text: str) -> str:
    return html.escape(text, quote=False)


def build_html(qs: list) -> str:
    fonts = (ROOT / "fonts" / "fonts.css").as_uri()
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<title>10 Questions About Your AI Policy</title>',
        '<link rel="stylesheet" href="%s"><style>%s</style></head><body>' % (fonts, CSS),
        '<p class="eyebrow">Learning · AiGovOps Foundation</p>',
        '<h1>10 Questions About Your AI Policy</h1>',
        '<p class="lede">How your organization can create an AI policy, one decision at a time, '
        "from the AiGovOps Foundation's open-source work.</p>",
        '<p class="moves">Get to Yes<span>·</span>Stay at Yes<span>·</span>Recover to Yes</p>',
        '<p class="how"><b>How to use it.</b> Circle one answer for each question, alone or with your team. '
        'The answer key follows the questions, and the last page turns the ten answers into your policy, '
        'with a line for who owns each one. The interactive version is at <span class="mono">' + URL + '</span>.</p>',
    ]
    for i, q in enumerate(qs, 1):
        opts = "".join(
            '<li><span class="bubble">%s</span><span>%s</span></li>' % (LETTERS[k], e(o))
            for k, o in enumerate(q["opts"])
        )
        parts.append(
            '<div class="q"><span class="num">%d</span><div><p class="label">%s · %s</p>'
            '<p class="qt">%s</p><ul class="opts">%s</ul></div></div>'
            % (i, e(q["move"]), e(q["topic"]), e(q["q"]), opts)
        )
    parts.append('<div class="break"></div><p class="eyebrow">Answer key</p><h2>The answers, and why</h2>')
    for i, q in enumerate(qs, 1):
        parts.append(
            '<div class="key"><span class="num">%d</span><div><p class="ans">%s. %s</p><p class="why">%s</p>'
            '<p class="src"><b>From the Foundation:</b> %s · <code>%s</code></p></div></div>'
            % (i, LETTERS[q["a"]], e(q["opts"][q["a"]]), e(q["why"]), e(q["src"][0]),
               e(re.sub(r"^https://(www\.)?", "", q["src"][1])))
        )
    parts.append('<div class="break"></div><p class="eyebrow">Your AI policy</p><h2>In ten lines</h2>'
                 '<p class="lede" style="margin-top:2pt">Tick each line when it is true for your organization, '
                 'and write down who owns it.</p><ol class="lines">')
    for i, q in enumerate(qs, 1):
        parts.append('<li><span class="box"></span><span><b>%d.</b> %s</span><span class="own">Owner</span></li>'
                     % (i, e(q["line"])))
    parts.append(
        '</ol><div class="next"><p><b>One next step:</b> run the ten-minute Gate Check on one AI system you use. '
        '<span class="mono">community.aigovops-foundation.com/gate-check.html</span></p>'
        '<p><b>Talk it through:</b> Bob Rapp, <span class="mono">bob.rapp@aigovops.community</span> · '
        'Ken Johnston, <span class="mono">ken.johnston@aigovops.community</span></p>'
        '<p><b>Keep going:</b> the Tuesday Letter at <span class="mono">aigovops.substack.com</span> and the Library at '
        '<span class="mono">aigovops-foundation.com/library.html</span></p></div>'
        '<div class="fine"><span class="tag">Created using AI tools</span><br>'
        "A starting point drawn from the AiGovOps Foundation's open-source practice, the Policy Foundry and the "
        "Library. It isn't legal advice or a certification. © 2026 AiGovOps Foundation. All rights reserved.</div>"
        "</body></html>"
    )
    return "".join(parts)


async def render(doc: str) -> None:
    from playwright.async_api import async_playwright

    tmp = OUT.with_suffix(".print.html")
    tmp.write_text(doc, encoding="utf-8")
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    try:
        async with async_playwright() as p:
            kw = {"args": ["--no-sandbox"]}
            if chrome:
                kw["executable_path"] = chrome
            browser = await p.chromium.launch(**kw)
            page = await browser.new_page()
            await page.goto(tmp.as_uri(), wait_until="networkidle")
            await page.evaluate("document.fonts.ready")
            await page.pdf(path=str(OUT), format="Letter", print_background=True, prefer_css_page_size=True,
                           display_header_footer=True, header_template="<span></span>", footer_template=FOOTER,
                           margin={"top": "0.7in", "bottom": "0.8in", "left": "0.75in", "right": "0.75in"})
            await browser.close()
    finally:
        tmp.unlink(missing_ok=True)


def main() -> None:
    src = PAGE.read_text(encoding="utf-8")
    data = re.search(r'<script type="application/json" id="lq-data">(.*?)</script>', src, re.S).group(1)
    qs = json.loads(data)
    assert len(qs) == 10, "expected ten questions"
    asyncio.run(render(build_html(qs)))
    print("wrote", OUT.relative_to(ROOT), OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
