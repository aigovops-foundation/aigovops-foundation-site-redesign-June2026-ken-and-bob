#!/usr/bin/env python3
"""Build the claude.ai review copy of a page under learning/.

The site page is the source of truth. This lifts its three marked blocks (art:css, art:app,
art:js) and wraps them for the artifact viewer: Google Fonts in place of the self-hosted faces,
the Wren Café token values inline (the viewer can't load the site's CSS), and a one-line footer
in place of the site header and footer. Nothing here is served by the site.

Usage: python3 scripts/build_learning_artifact.py learning/<page>/index.html OUT.html
"""
import pathlib
import re
import sys

HEAD = """<title>{title}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400..700;1,9..144,400..700&family=IBM+Plex+Mono:wght@500;600&family=Source+Sans+3:wght@400;600;700&display=swap">
<style>
/* Wren Café token values, inlined because the artifact viewer can't load the site's CSS.
   One light theme on purpose, exactly as the Foundation site renders. */
:root{{color-scheme:light;
  --wc-cream:#FAF7F0;--wc-deep-cream:#F1EAD8;--wc-charcoal:#2B2B28;--wc-ink-soft:#4C4A42;
  --wc-green:#2E7D4F;--wc-green-ink:#1F5E3A;--wc-green-deep:#0F4A2C;
  --wc-orange:#E07A2A;--wc-orange-ink:#9C4E12;--wc-gold:#E8B54A;--wc-coffee:#6B4A35;
  --wc-line:rgba(43,43,40,.14);--wc-card-line:rgba(43,43,40,.08);
  --wc-shadow-sm:0 10px 26px -14px rgba(78,60,32,.3);
  --wc-serif:"Fraunces",Georgia,"Times New Roman",serif;
  --wc-sans:"Source Sans 3","Segoe UI",system-ui,-apple-system,sans-serif;
  --wc-mono:"IBM Plex Mono",SFMono-Regular,Menlo,Consolas,monospace;
  --wc-focus:2px solid #E8B54A;--wc-focus-offset:3px}}
body{{background:var(--wc-cream);color:var(--wc-charcoal)}}
body::before{{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);z-index:60;background:var(--wc-cream)}}
.art-foot{{border-top:1px solid var(--wc-line);background:var(--wc-cream);color:var(--wc-ink-soft);font-family:var(--wc-sans);font-size:14.5px}}
.art-foot p{{max-width:1100px;margin:0 auto;padding-block:18px 26px;padding-left:max(20px,env(safe-area-inset-left,0px));padding-right:max(20px,env(safe-area-inset-right,0px))}}
.art-foot a{{color:var(--wc-green-ink)}}
</style>
"""

FOOT = (
    '<footer class="art-foot"><p>© 2026 AiGovOps Foundation. All rights reserved. · '
    '<a href="https://www.aigovops-foundation.com/privacy.html" target="_blank" rel="noopener">Privacy</a> · '
    '<a href="https://www.aigovops-foundation.com/terms.html" target="_blank" rel="noopener">Terms</a> · '
    '<a href="https://www.aigovops-foundation.com/" target="_blank" rel="noopener">aigovops-foundation.com</a></p></footer>'
)


def block(html: str, name: str, src: pathlib.Path) -> str:
    m = re.search(r"<!-- art:%s:start -->(.*?)<!-- art:%s:end -->" % (name, name), html, re.S)
    if not m:
        sys.exit("missing art:%s block in %s" % (name, src))
    return m.group(1).strip()


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src = pathlib.Path(sys.argv[1])
    html = src.read_text(encoding="utf-8")
    title = re.search(r"<title>(.*?)</title>", html, re.S).group(1).split(" | ")[0].strip()
    main_tag = re.search(r'<main id="main-content"[^>]*>', html).group(0)
    out = "\n".join([
        HEAD.format(title=title),
        block(html, "css", src),
        main_tag,
        block(html, "app", src),
        "</main>",
        FOOT,
        block(html, "js", src),
        "",
    ])
    pathlib.Path(sys.argv[2]).write_text(out, encoding="utf-8")
    print("wrote", sys.argv[2], len(out), "bytes")


if __name__ == "__main__":
    main()
