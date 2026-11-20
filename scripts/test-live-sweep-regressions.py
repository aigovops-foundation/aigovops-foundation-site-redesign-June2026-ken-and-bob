from html.parser import HTMLParser
import re
from pathlib import Path
from subprocess import check_output

ROOT = Path(__file__).resolve().parent.parent
HTML = [
    ROOT / path
    for path in check_output(["git", "ls-files", "--", "*.html"], cwd=ROOT, text=True).splitlines()
]
HTML = [p for p in HTML if ".backups" not in p.parts]
failures = []

def check(condition, message):
    if not condition:
        failures.append(message)
    print(f"  {'ok' if condition else 'FAIL'} {message}")


class LinkNameParser(HTMLParser):
    VOID = {
        "area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr",
    }

    def __init__(self):
        super().__init__()
        self.links = []
        self.active_links = []
        self.frames = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        parent = self.frames[-1] if self.frames else {}
        in_svg = parent.get("in_svg", False) or tag == "svg"
        self_hidden = attrs.get("aria-hidden", "").lower() == "true" or "hidden" in attrs
        hidden = parent.get("hidden", False) or self_hidden
        if tag == "a" and "href" in attrs:
            link = {
                "href": attrs.get("href", ""),
                "aria_name": bool(attrs.get("aria-label", "").strip() or attrs.get("aria-labelledby", "").strip()),
                "text": [],
                "svg_title": [],
                "image_alt": False,
                # A link inside a `hidden` view (a tab or step the page reveals with JS) still has
                # its name; only something hidden *inside* the link takes text out of it.
                "depth": len(self.frames),
            }
            self.links.append(link)
            self.active_links.append(link)
        elif attrs.get("aria-label", "").strip() or attrs.get("aria-labelledby", "").strip():
            for link in self.active_links:
                if not self._hidden_within(link, self_hidden):
                    link["aria_name"] = True
        if tag == "img" and attrs.get("alt", "").strip():
            for link in self.active_links:
                if not self._hidden_within(link, self_hidden):
                    link["image_alt"] = True
        frame = {
            "tag": tag,
            "hidden": hidden,
            "self_hidden": self_hidden,
            "skip_text": parent.get("skip_text", False) or tag in ("script", "style"),
            "in_svg": in_svg,
            "in_svg_title": parent.get("in_svg_title", False) or (tag == "title" and in_svg),
        }
        if tag not in self.VOID:
            self.frames.append(frame)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "a" and self.active_links:
            self.active_links.pop()
        if tag in self.VOID:
            return
        for index in range(len(self.frames) - 1, -1, -1):
            if self.frames[index]["tag"] == tag:
                del self.frames[index:]
                break

    def handle_data(self, data):
        if not self.active_links or not self.frames:
            return
        frame = self.frames[-1]
        if frame["skip_text"]:
            return
        if frame["tag"] == "title" and not frame["in_svg"]:
            return
        for link in self.active_links:
            if self._hidden_within(link, False):
                continue
            if frame["in_svg_title"]:
                link["svg_title"].append(data)
            else:
                link["text"].append(data)

    def _hidden_within(self, link, self_hidden):
        """True when something between `link` and the current node (inclusive) is hidden."""
        if self_hidden:
            return True
        start = link["depth"] if link else 0
        return any(f["self_hidden"] for f in self.frames[start:])

    def unnamed_links(self):
        return [
            link for link in self.links
            if not (
                link["aria_name"]
                or "".join(link["text"]).strip()
                or "".join(link["svg_title"]).strip()
                or link["image_alt"]
            )
        ]


unnamed_links = []
for page in HTML:
    parser = LinkNameParser()
    parser.feed(page.read_text())
    unnamed_links.extend((page.relative_to(ROOT), link["href"]) for link in parser.unnamed_links())
for page, href in unnamed_links:
    print(f"  FAIL {page}: <a href={href!r}> has an empty accessible name")
check(not unnamed_links, f"all tracked HTML links have an accessible name ({len(HTML)} pages audited)")

feedback_tags = []
for page in HTML:
    text = page.read_text()
    if "feedback.js" in text:
        feedback_tags.extend(re.findall(r"<script\b[^>]*feedback\.js[^>]*>", text))
# A floor, not an equality: the publish job adds a feedback page with every new story.
check(len(feedback_tags) == 0, f"no page loads the retired feedback strip ({len(feedback_tags)} found)")
check(
    all('data-theme="light"' in tag and "?v=20261119a" in tag for tag in feedback_tags),
    "feedback pages use the light palette and bumped script version",
)
check(
    all('aria-label="AiGovOps Foundation home"' not in page.read_text() for page in HTML),
    "shared logo links do not override their visible/image names",
)
check(
    all(
        label not in page.read_text()
        for page in HTML
        for label in ('aria-label="Switch to English"', 'aria-label="Cambiar a español"', 'aria-label="Cambiar a espanol"')
    ),
    "language buttons do not mask their visible EN/ES labels",
)

buttons = [
    (page, button)
    for page in HTML
    for button in re.findall(r"<button\b[^>]*\blang-btn\b[^>]*>.*?</button>", page.read_text(), re.S)
]
check(not buttons, f"no page carries a language toggle ({len(buttons)} lang-btn found; the site is English only)")

main_js = (ROOT / "js/main.js").read_text()
check(
    'class="post-card"' in main_js and re.search(r'class="post-card".*aria-label', main_js, re.S) is None,
    "LinkedIn cards use their visible text as the name",
)
stale_fragments = ("#promise", "#ship", "#running", "#prove")
search_files = HTML
check(
    not any(fragment in page.read_text() for page in search_files for fragment in stale_fragments),
    "Practice cards do not link to dead level fragments",
)

if failures:
    print(f"\n{len(failures)} regression check(s) failed")
    raise SystemExit(1)
print("\nAll live-sweep regression checks passed")
