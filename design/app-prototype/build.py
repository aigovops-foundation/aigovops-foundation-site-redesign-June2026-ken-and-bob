#!/usr/bin/env python3
"""Build the app prototype from template.html.

  index.html            the repo copy (self-hosted fonts), served unlinked under /design/app-prototype/
  --artifact OUT.html   a self-contained copy for a shareable artifact (Google Fonts, no server: demo data)
  --check               exit 1 if index.html's rules differ from the checker's (no drift)

The checker's rules are copied in from learning/ai-for-rotarians/index.html between its
/* rules:start ... /* rules:end */ markers, so the prototype always runs the real rule set.
"""
import pathlib, re, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RULES_RE = re.compile(r"/\* rules:start.*?/\* rules:end \*/", re.S)


def rules():
    return RULES_RE.search((ROOT / "learning/ai-for-rotarians/index.html").read_text(encoding="utf-8")).group(0)


def build(fonts):
    t = (HERE / "template.html").read_text(encoding="utf-8")
    qr = (ROOT / "learning/ai-for-rotarians/qr.svg").read_text(encoding="utf-8")
    qr = re.sub(r'\swidth="[^"]*"\sheight="[^"]*"', "", qr, count=1)
    return t.replace("/*RULES*/", rules()).replace("%%QR%%", qr).replace("%%FONTS%%", fonts)


def _font_version():
    """The site's one shared ?v= cache version (scripts/test-publish-contract.py checks it), read from the checker."""
    m = re.search(r"fonts/fonts\.css\?v=([\w.-]+)", (ROOT / "learning/ai-for-rotarians/index.html").read_text(encoding="utf-8"))
    return m.group(1) if m else "1"


SELF = f'<link rel="stylesheet" href="../../fonts/fonts.css?v={_font_version()}">'
GOOGLE = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600'
          '&family=IBM+Plex+Mono:wght@500;600&family=Source+Sans+3:wght@400;500;600;700&display=swap">')

if __name__ == "__main__":
    if "--check" in sys.argv:
        built = (HERE / "index.html").read_text(encoding="utf-8")
        ok = RULES_RE.search(built) and RULES_RE.search(built).group(0) == rules()
        print("prototype rules match the checker" if ok else "prototype rules are stale: run python3 design/app-prototype/build.py")
        sys.exit(0 if ok else 1)
    (HERE / "index.html").write_text(build(SELF), encoding="utf-8")
    print("wrote", (HERE / "index.html").relative_to(ROOT))
    if "--artifact" in sys.argv:
        out = pathlib.Path(sys.argv[sys.argv.index("--artifact") + 1])
        out.write_text(build(GOOGLE), encoding="utf-8")
        print("wrote", out)
