#!/usr/bin/env python3
"""A reader can see which words in a story are links.

WHY THIS EXISTS. css/style.css resets every link on the site to
`a { color: inherit; text-decoration: none; }`, and nothing gave the links inside a
story's text their look back. A link written in a story's Markdown rendered in the same
colour as its paragraph with no underline, so the three links that close a Tuesday story
could not be told apart from plain text (aigovops-foundation/aigovops#62).

The rule is `.post-body a` in css/wren-cafe.css, and it underlines. The underline is the
part this suite insists on: WCAG 1.4.1 (Use of Color) does not accept colour as the only
cue, and the design system's link green is 1.15:1 against the body text colour,
far short of the 3:1 a colour-only link would need.

What it checks, without a browser:
  [1] the check bites: it fails on a stylesheet without the rule, and on the ways the
      rule can be undone
  [2] css/wren-cafe.css underlines a link inside .post-body
  [3] every page under blog/ that has a story body loads that stylesheet
  [4] nothing takes the underline away again: no rule in a stylesheet the story pages
      load, no <style> block on a story page, no inline style on a link

It reads the files. It does not render them, so it cannot see a rule that wins by
specificity from an unrelated selector. A browser measurement is in the pull request.

Run:  python3 scripts/test-story-links.py      (bash scripts/test-a11y.sh runs it too)
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
BLOG = ROOT / "blog"
SHEET = "css/wren-cafe.css"

PASS = FAIL = 0


def check(label, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  ✅  {label}")
    else:
        FAIL += 1
        print(f"  ❌  {label}" + (f"\n       → {detail}" if detail else "") + "  ← FAIL")


# ── reading CSS ──────────────────────────────────────────────────────────────

def rules(css):
    """Every (selector, declarations) pair in a stylesheet, one per selector in a list.

    Rules inside @media are found too. The @media line itself is not a rule and is skipped.
    """
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        declarations = {}
        for part in m.group(2).split(";"):
            if ":" in part:
                prop, value = part.split(":", 1)
                declarations[prop.strip().lower()] = " ".join(value.lower().split())
        for selector in m.group(1).split(","):
            yield " ".join(selector.split()), declarations


def decoration(declarations):
    """The underline setting a rule declares, or '' when it declares none."""
    return declarations.get("text-decoration-line") or declarations.get("text-decoration") or ""


# `.post-body a`, `.post-body p a`, `.post-body > p > a`: a story link in its resting state.
RESTING_LINK = re.compile(r"\.post-body(?![\w-])(?:.*[\s>+~])?a$")
# The same link in any state or with any qualifier (`a:hover`, `a[href]`, `a.x`), named
# through the story body or the article around it.
ANY_STORY_LINK = re.compile(r"\.post-(?:body|article)(?![\w-])(?:.*[\s>+~])?a(?:[.:\[#][^\s>+~]*)?$")
# A bare `a` rule reaches story links too, but `.post-body a` outranks it unless it is !important.
BARE_LINK = re.compile(r"^a(?:[:\[][^\s>+~]*)?$")


def underlines_story_links(css):
    """True when the stylesheet underlines a link inside .post-body at rest."""
    return any(RESTING_LINK.search(selector) and "underline" in decoration(declarations)
               for selector, declarations in rules(css))


def underline_removed_by(css):
    """Selectors in this CSS that would take the underline off a story link."""
    found = []
    for selector, declarations in rules(css):
        value = decoration(declarations)
        if "none" not in value:
            continue
        if ANY_STORY_LINK.search(selector) or (BARE_LINK.match(selector) and "!important" in value):
            found.append(selector)
    return found


# ── reading a story page ─────────────────────────────────────────────────────

class StoryPage(HTMLParser):
    """Collects a page's stylesheets, its <style> blocks and the links inside .post-body."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stylesheets = []      # href of every <link rel="stylesheet">
        self.style_blocks = []     # text of every <style>
        self.body_links = []       # (href, style) of every <a> inside .post-body
        self.has_body = False
        self._depth = 0            # how many <div>s deep inside .post-body we are
        self._in_style = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and "stylesheet" in (a.get("rel") or "").lower().split():
            self.stylesheets.append(a.get("href") or "")
        elif tag == "style":
            self._in_style = True
            self.style_blocks.append("")
        elif tag == "div":
            if self._depth:
                self._depth += 1
            elif "post-body" in (a.get("class") or "").split():
                self.has_body = True
                self._depth = 1
        elif tag == "a" and self._depth:
            self.body_links.append((a.get("href") or "", a.get("style") or ""))

    def handle_endtag(self, tag):
        if tag == "style":
            self._in_style = False
        elif tag == "div" and self._depth:
            self._depth -= 1

    def handle_data(self, data):
        if self._in_style:
            self.style_blocks[-1] += data


def read_page(html):
    page = StoryPage()
    page.feed(html)
    page.close()
    return page


def loads_sheet(page, sheet=SHEET):
    return any(urlsplit(href).path.endswith(sheet) for href in page.stylesheets)


def inline_underline_removed(page):
    """Links inside the story body whose own style attribute switches the underline off."""
    out = []
    for href, style in page.body_links:
        declarations = next((d for _, d in rules("a{" + style + "}")), {})
        if "none" in decoration(declarations):
            out.append(href)
    return out


def local_sheet(page_path, href):
    """The file a stylesheet href points at, or None for another site's stylesheet."""
    parts = urlsplit(href)
    if parts.scheme or parts.netloc or not parts.path:
        return None
    target = ROOT / parts.path.lstrip("/") if parts.path.startswith("/") else page_path.parent / parts.path
    target = target.resolve()
    return target if target.is_file() and ROOT in target.parents else None


# ── the checks ───────────────────────────────────────────────────────────────

GOOD = ".post-body a { color: var(--wc-green-ink); text-decoration: underline; }"
RESET = "a { color: inherit; text-decoration: none; }"


def main():
    print("\n\U0001f517  Story links look like links\n")

    print("  [1] the check bites")
    check("the site-wide reset alone is caught: no rule underlines a story link",
          not underlines_story_links(RESET))
    check("a rule that only changes the colour is caught (WCAG 1.4.1: never colour alone)",
          not underlines_story_links(RESET + ".post-body a { color: #1F5E3A; }"))
    check("an underline that appears only on hover is caught",
          not underlines_story_links(RESET + ".post-body a:hover { text-decoration: underline; }"))
    check("a rule for some other body (.post-body-note a) is not mistaken for it",
          not underlines_story_links(RESET + ".post-body-note a { text-decoration: underline; }"))
    check("the rule itself passes, inside @media and as `.post-body p > a` too",
          underlines_story_links(RESET + GOOD)
          and underlines_story_links("@media (min-width: 1px) { " + GOOD + " }")
          and underlines_story_links(".post-body p > a { text-decoration-line: underline; }"))
    check("a later rule that switches the underline off again is caught",
          underline_removed_by(GOOD + ".post-article a { text-decoration: none; }") == [".post-article a"]
          and underline_removed_by("a { text-decoration: none !important; }") == ["a"]
          and underline_removed_by(RESET + GOOD) == [])
    styled = read_page('<div class="post-body"><div><p><a href="x" style="text-decoration:none">x</a></p></div>'
                       '<a href="y">y</a></div><a href="z" style="text-decoration:none">z</a>')
    check("a link in the story body that switches its own underline off is caught; one outside the body is not counted",
          inline_underline_removed(styled) == ["x"] and len(styled.body_links) == 2)

    print("\n  [2] the rule is in the design system's stylesheet")
    sheet_css = (ROOT / SHEET).read_text(encoding="utf-8")
    check(f"{SHEET} underlines a link inside .post-body", underlines_story_links(sheet_css),
          "without it a story's links render exactly like the text around them")

    print("\n  [3] every story page loads it")
    pages = {}
    for path in sorted(BLOG.rglob("*.html")):
        page = read_page(path.read_text(encoding="utf-8"))
        if page.has_body:
            pages[path] = page
    links = sum(len(page.body_links) for page in pages.values())
    check(f"found the story pages to check ({len(pages)} with a .post-body, {links} links in their text)",
          len(pages) > 0 and links > 0,
          "nothing to check means this suite proves nothing: has the story markup changed?")
    missing = [str(path.relative_to(ROOT)) for path, page in pages.items() if not loads_sheet(page)]
    check(f"all {len(pages)} load {SHEET}", not missing, f"{len(missing)} page(s) do not: {missing}")

    print("\n  [4] nothing takes the underline away again")
    sheets = {}
    for path, page in pages.items():
        for href in page.stylesheets:
            target = local_sheet(path, href)
            if target is not None:
                sheets[target] = None
    undone = {str(target.relative_to(ROOT)): removed
              for target in sheets
              if (removed := underline_removed_by(target.read_text(encoding="utf-8")))}
    check(f"no rule in the {len(sheets)} stylesheets the story pages load removes it", not undone, str(undone))
    undone_inline = {str(path.relative_to(ROOT)): removed
                     for path, page in pages.items()
                     if (removed := [s for block in page.style_blocks for s in underline_removed_by(block)])}
    check("no <style> block on a story page removes it", not undone_inline, str(undone_inline))
    own = {str(path.relative_to(ROOT)): removed
           for path, page in pages.items() if (removed := inline_underline_removed(page))}
    check(f"none of the {links} links in a story's text switches its own underline off", not own, str(own))

    print(f"\n  {PASS} passed, {FAIL} failed\n")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
