#!/usr/bin/env python3
"""Render the 100 #F-AI-Friday cases as plain, crawlable pages.

WHY (2026-12-07): the 100 source-cited AI-harm cases are the Foundation's most citable
content, but they only exist inside a JavaScript array on f-ai-friday.html. A search or AI
crawler that does not run scripts sees a page with no cases on it. This writes one static
page per case (cases/vh-001.html ... cases/vh-100.html) and one index (cases.html), so each
case has its own address, title, description and structured data.

The corpus stays where it is. f-ai-friday.html's `const CASES = [...]` is the single source
of truth; these pages are generated from it and must not be edited by hand.

    python3 scripts/build_cases.py           # write cases.html, cases/*.html, sitemap entries
    python3 scripts/build_cases.py --check   # exit 1 if anything on disk differs (CI)

Every string from the corpus is escaped before it reaches HTML (CLAUDE.md: "every third-party
string is hostile until escaped"), and a source link is only rendered when it is a plain
http(s) address. Sitemap entries live between `<url><!-- case -->` markers, the same marker
discipline as build_content.py's `<!-- content -->` entries; hand-made entries are untouched.
"""
import argparse
import html
import json
import os
import re
import sys
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://www.aigovops-foundation.com"
CORPUS_PAGE = os.path.join(ROOT, "f-ai-friday.html")
HUB = "cases.html"
CASE_DIR = "cases"
SITEMAP = os.path.join(ROOT, "sitemap.xml")
ASSET_VERSION = "20261119a"
SOCIAL_IMAGE = f"{SITE}/images/wren/cafe-og.jpg"
ORG_ID = f"{SITE}/#organization"

CSP = ("default-src 'self' https:; script-src 'self' 'unsafe-inline' https://plausible.io "
       "https://www.aigovops-foundation.com https://community.aigovops-foundation.com https://wajo.ai; "
       "style-src 'self' 'unsafe-inline' https://wajo.ai; font-src 'self' https://wajo.ai; "
       "img-src 'self' data: https:; frame-src https://aigovops-foundation.github.io https://buy.stripe.com "
       "https://wajo.ai; connect-src 'self' https://plausible.io https://community.aigovops-foundation.com "
       "https://raw.githubusercontent.com https://wajo.ai; object-src 'none'; base-uri 'self'")

# The corpus uses short domain slugs; readers and search engines need words.
DOMAINS = {
    "chatbots-llm": "Chatbots and large language models",
    "biometrics-face": "Biometrics and face recognition",
    "content-data-provenance": "Content and data provenance",
    "public-benefits": "Public benefits",
    "healthcare": "Healthcare",
    "deepfakes-fraud": "Deepfakes and fraud",
    "autonomous-vehicles": "Autonomous vehicles",
    "hiring": "Hiring",
    "finance": "Finance",
    "content-moderation": "Content moderation",
    "education": "Education",
    "justice": "Justice",
    "safety-physical": "Physical safety",
    "non-ai": "Not AI, included for the lesson",
}
# A short noun for each domain, for page titles ("Air Canada (2022): chatbot failure").
DOMAIN_NOUNS = {
    "chatbots-llm": "chatbot",
    "biometrics-face": "face recognition",
    "content-data-provenance": "AI content and data",
    "public-benefits": "public benefits algorithm",
    "healthcare": "healthcare AI",
    "deepfakes-fraud": "deepfake",
    "autonomous-vehicles": "self-driving",
    "hiring": "hiring AI",
    "finance": "financial AI",
    "content-moderation": "content moderation",
    "education": "education algorithm",
    "justice": "justice algorithm",
    "safety-physical": "physical AI safety",
    "non-ai": "non-AI system",
}
# Same labels as f-ai-friday.html's VERDICT_LABEL.
VERDICTS = {0: "No, stop", 1: "Yes, earned", "?": "Maybe, needs an owner and a date"}
TIERS = {"primary": "Primary sources", "strong-secondary": "Strong secondary sources"}
REQUIRED = ("id", "org", "year", "country", "domain", "incident", "outcome", "harm", "gate",
            "frameworks", "source", "verdict", "verification", "last_verified")


def esc(value):
    return html.escape(str(value), quote=True)


def http_url(url):
    """A plain absolute http(s) address with a host and nothing an href cannot hold."""
    if not isinstance(url, str) or re.search(r'[\s"<>\x00-\x1f\x7f]', url):
        return False
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return parts.scheme in ("http", "https") and bool(parts.hostname)


def jsonld(data):
    """JSON for a <script type="application/ld+json"> block that no corpus string can break out of."""
    text = json.dumps(data, ensure_ascii=False, indent=2)
    text = text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return "\n".join("  " + line for line in text.splitlines())


def load_cases(path=CORPUS_PAGE):
    source = open(path, encoding="utf-8").read()
    match = re.search(r"const CASES = (\[.*?\]);\n", source, re.S)
    if not match:
        raise SystemExit(f"build_cases: no `const CASES = [...]` in {os.path.relpath(path, ROOT)}")
    cases = json.loads(match.group(1))
    seen = set()
    for case in cases:
        missing = [key for key in REQUIRED if key not in case]
        if missing:
            raise SystemExit(f"build_cases: {case.get('id', '?')} is missing {', '.join(missing)}")
        if not re.fullmatch(r"VH-\d{3}", str(case["id"])):
            raise SystemExit(f"build_cases: unexpected case id {case['id']!r}")
        if case["id"] in seen:
            raise SystemExit(f"build_cases: duplicate case id {case['id']}")
        seen.add(case["id"])
        if case["domain"] not in DOMAINS or case["domain"] not in DOMAIN_NOUNS:
            raise SystemExit(f"build_cases: {case['id']} has domain {case['domain']!r}; add a label to DOMAINS")
        if case["verdict"] not in VERDICTS:
            raise SystemExit(f"build_cases: {case['id']} has verdict {case['verdict']!r}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(case["last_verified"])):
            raise SystemExit(f"build_cases: {case['id']} last_verified is not a date")
        if "modified" in case and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(case["modified"])):
            raise SystemExit(f"build_cases: {case['id']} modified is not a date")
    return cases


def slug(case):
    return case["id"].lower()


def case_url(case):
    return f"{SITE}/{CASE_DIR}/{slug(case)}.html"


def first_sentence(text, limit=158):
    text = " ".join(str(text).split())
    match = re.match(r"(.+?[.!?])(\s|$)", text)
    sentence = match.group(1) if match else text
    if len(sentence) <= limit:
        return sentence
    cut = sentence[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:")
    return cut + "…"


def page_head(*, title, description, url, og_type, depth, ld_blocks, extra_style="", extra_head=""):
    prefix = "../" * depth
    blocks = "\n".join(f'  <script type="application/ld+json">\n{block}\n  </script>' for block in ld_blocks)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta http-equiv="Content-Security-Policy" content="{CSP}">
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <!-- Generated by scripts/build_cases.py from f-ai-friday.html. Do not edit by hand. -->
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <link rel="canonical" href="{esc(url)}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
  <meta property="og:type" content="{og_type}" />
  <meta property="og:site_name" content="AiGovOps Foundation" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:url" content="{esc(url)}" />
  <meta property="og:image" content="{SOCIAL_IMAGE}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <meta name="twitter:image" content="{SOCIAL_IMAGE}" />
  <link rel="icon" type="image/png" sizes="32x32" href="{prefix}images/favicon-32.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="{prefix}images/apple-touch-icon.png" />
  <link rel="stylesheet" href="{prefix}css/style.css?v={ASSET_VERSION}" />
  <link rel="stylesheet" href="/fonts/fonts.css?v={ASSET_VERSION}" />
  <link rel="stylesheet" href="{prefix}css/garden.css?v={ASSET_VERSION}" />
  <link rel="stylesheet" href="{prefix}css/wren-cafe.css?v={ASSET_VERSION}" />{extra_head}
  <script defer data-domain="aigovops-foundation.com" src="https://plausible.io/js/script.js"></script>
{blocks}
  <style>
    .support-hero {{ padding: 24px 0 32px; text-align: left; }}
    .answer-content {{ max-width: 820px; margin: 0 auto; text-align: left; }}
    .crumbs {{ font-size: .9rem; margin: 0 0 1rem; }}
    .crumbs a {{ color: var(--garden-green-ink, #1F5E3A); }}
    .case-gate {{ border-left: 4px solid var(--garden-green-deep, #1F5E3A); background: var(--garden-deep-cream, #F3EEE2); padding: 1rem 1.25rem; margin: 1.5rem 0; font-size: 1.05rem; line-height: 1.6; }}
    .case-facts {{ display: grid; grid-template-columns: max-content 1fr; gap: .35rem 1rem; margin: 1rem 0 0; }}
    .case-facts dt {{ font-weight: 600; }}
    .case-facts dd {{ margin: 0; }}
    .case-body h2 {{ font: 600 1.25rem/1.35 Fraunces, Georgia, serif; margin: 2rem 0 .5rem; }}
    .case-body p, .case-body li {{ line-height: 1.7; max-width: 68ch; }}
    .case-body ol li, .case-body ul li {{ margin: .25rem 0; overflow-wrap: anywhere; }}
    .case-pager {{ display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap; margin: 2.5rem 0 0; padding-top: 1rem; border-top: 1px solid rgba(43,43,40,.12); }}
    .case-index h2 {{ font: 600 1.3rem/1.35 Fraunces, Georgia, serif; margin: 2rem 0 .5rem; scroll-margin-top: 5rem; }}
    .case-index ul {{ margin: 0; padding-left: 1.2rem; }}
    .case-index li {{ line-height: 1.6; margin: .4rem 0; }}{extra_style}
  </style>
<script defer src="https://wajo.ai/widget/loader.js" data-wajo-widget="29bf697e-e4df-45fa-9b6f-1445de323fbf"></script>
</head>
<body>
<a href="#main-content" class="skip-link">Skip to main content</a>
<header class="site-header">
  <div class="container nav-inner">
    <a href="{prefix}index.html" class="logo-link">
      <img src="{prefix}images/logo-nav-114.png" alt="AiGovOps Foundation logo" width="38" height="38" style="height:38px;width:38px;flex-shrink:0">
    </a>
    <nav class="main-nav">
      <a href="{prefix}index.html">Home</a>
      <a href="{prefix}library.html">Library</a>
      <a href="{prefix}academy.html#learn">Courses</a>
      <a href="{prefix}open-source.html">Open source</a>
      <a href="{prefix}blog.html">Blog</a>
      <a href="https://community.aigovops-foundation.com/signin.html" class="nav-join">Become a member</a>
    </nav>
    <button class="nav-toggle" aria-label="Toggle menu" aria-expanded="false">&#9776;</button>
  </div>
</header>
"""


def page_foot(depth, scripts=""):
    prefix = "../" * depth
    return f"""<footer class="site-footer site-footer--line">
  <div class="footer-bottom">
    <div class="container">
      <p>© 2026 AiGovOps Foundation. All rights reserved. · <a href="{prefix}privacy.html">Privacy</a> · <a href="{prefix}terms.html">Terms</a> · <a href="{prefix}glossary.html">Glossary</a> · <a href="mailto:bob.rapp@aigovops.community">Contact</a></p>
    </div>
  </div>
</footer>
<script src="{prefix}js/main.js?v={ASSET_VERSION}"></script>
{scripts}</body>
</html>
"""


def breadcrumbs(items):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": url}
            for i, (name, url) in enumerate(items, start=1)
        ],
    }


def case_title(case):
    return f"{case['org']} ({case['year']}): {DOMAIN_NOUNS[case['domain']]} failure, AI-harm case {case['id']}"


def modified(case):
    """When the page text last changed: the optional `modified`, or the evidence check if later."""
    return max(str(case.get("modified", "")), str(case["last_verified"]))


def render_case(case, previous, following):
    url = case_url(case)
    domain = DOMAINS[case["domain"]]
    verdict = VERDICTS[case["verdict"]]
    tier = TIERS.get(case["verification"], str(case["verification"]))
    title = f"{case_title(case)} | AiGovOps Foundation"
    description = first_sentence(case["incident"])
    sources = [s for s in case["source"] if http_url(s)]
    frameworks = [str(f) for f in case["frameworks"]]

    article = {
        "@context": "https://schema.org",
        "@type": "Article",
        "@id": f"{url}#case",
        "headline": case_title(case),
        "description": description,
        "url": url,
        "mainEntityOfPage": url,
        "inLanguage": "en",
        "dateModified": modified(case),
        "image": SOCIAL_IMAGE,
        "author": {"@id": ORG_ID, "@type": "Organization", "name": "AiGovOps Foundation"},
        "publisher": {"@id": ORG_ID, "@type": "Organization", "name": "AiGovOps Foundation",
                      "logo": {"@type": "ImageObject", "url": f"{SITE}/images/logo.png"}},
        "isPartOf": {"@type": "CollectionPage", "@id": f"{SITE}/{HUB}", "name": "100 verified AI-harm cases"},
        "about": [{"@type": "Thing", "name": str(case["org"])}, domain, "AI governance"],
        "spatialCoverage": str(case["country"]),
        "keywords": frameworks,
        "citation": sources,
        "isAccessibleForFree": True,
    }
    crumbs = breadcrumbs([("Home", f"{SITE}/"), ("Library", f"{SITE}/library.html"),
                          ("100 AI-harm cases", f"{SITE}/{HUB}"), (case["id"], url)])

    source_items = "\n".join(
        f'        <li><a href="{esc(s)}" rel="noopener" target="_blank">{esc(s)}</a></li>' for s in sources)
    framework_items = "\n".join(f"        <li>{esc(f)}</li>" for f in frameworks)
    pager = []
    if previous:
        pager.append(f'<a href="{slug(previous)}.html" rel="prev">← {esc(previous["id"])}: {esc(previous["org"])}</a>')
    pager.append(f'<a href="../{HUB}">All 100 cases</a>')
    if following:
        pager.append(f'<a href="{slug(following)}.html" rel="next">{esc(following["id"])}: {esc(following["org"])} →</a>')
    pager_html = "\n        ".join(pager)

    body = f"""<main id="main-content">
  <section class="support-hero">
    <div class="container answer-content">
      <nav class="crumbs" aria-label="Breadcrumb"><a href="../index.html">Home</a> › <a href="../library.html">Library</a> › <a href="../{HUB}">100 AI-harm cases</a> › {esc(case["id"])}</nav>
      <p class="hero-eyebrow">AI-harm case {esc(case["id"])} · {esc(domain)} · {esc(case["country"])}</p>
      <h1>{esc(case["org"])} ({esc(case["year"])})</h1>
      <p class="answer">{esc(case["incident"])}</p>
    </div>
  </section>
  <section class="section">
    <div class="container answer-content case-body">
      <h2>The gate that would have caught it</h2>
      <p class="case-gate">{esc(case["gate"])}</p>
      <dl class="case-facts">
        <dt>Verdict</dt><dd>{esc(verdict)}</dd>
        <dt>Domain</dt><dd>{esc(domain)}</dd>
        <dt>Where</dt><dd>{esc(case["country"])}</dd>
        <dt>Year</dt><dd>{esc(case["year"])}</dd>
        <dt>Evidence</dt><dd>{esc(tier)}, last checked <time datetime="{esc(case["last_verified"])}">{esc(case["last_verified"])}</time></dd>
      </dl>
      <h2>What happened</h2>
      <p>{esc(case["incident"])}</p>
      <h2>Outcome</h2>
      <p>{esc(case["outcome"])}</p>
      <h2>Harm</h2>
      <p>{esc(case["harm"])}</p>
      <h2>Frameworks that apply</h2>
      <ul>
{framework_items}
      </ul>
      <h2>Sources</h2>
      <ol>
{source_items}
      </ol>
      <p>Run this gate on your own system: <a href="https://community.aigovops-foundation.com/gate-check.html?src=case-{esc(slug(case))}">the ten-minute Gate Check</a>, no account needed. See this case in the <a href="../f-ai-friday.html?id={esc(case["id"])}">#F-AI-Friday daily view</a>.</p>
      <nav class="case-pager" aria-label="More cases">
        {pager_html}
      </nav>
    </div>
  </section>
</main>
"""
    return (page_head(title=title, description=description, url=url, og_type="article", depth=1,
                      ld_blocks=[jsonld(article), jsonld(crumbs)])
            + body + page_foot(1))


def search_words(case):
    """What a reader may type that the one-line summary leaves out: the topic, the place, the frameworks and the gate."""
    return " ".join([DOMAINS[case["domain"]], str(case["country"]), *(str(f) for f in case["frameworks"]), str(case["gate"])])


def render_hub(cases):
    url = f"{SITE}/{HUB}"
    count = len(cases)
    by_domain = {}
    for case in cases:
        by_domain.setdefault(case["domain"], []).append(case)
    order = sorted(by_domain, key=lambda d: (-len(by_domain[d]), DOMAINS[d]))
    stops = sum(1 for c in cases if c["verdict"] == 0)
    primary = sum(1 for c in cases if c["verification"] == "primary")
    title = f"{count} verified AI-harm cases, each with the gate that would have caught it | AiGovOps Foundation"
    description = (f"{count} real AI failures from {min(c['year'] for c in cases)} to {max(c['year'] for c in cases)}, "
                   f"each with primary or strong secondary sources, the frameworks that apply and the governance "
                   f"gate that would have caught it.")

    collection = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "@id": url,
        "name": f"{count} verified AI-harm cases",
        "description": description,
        "url": url,
        "inLanguage": "en",
        "isPartOf": {"@id": f"{SITE}/#website"},
        "publisher": {"@id": ORG_ID},
        "about": ["AI incidents", "AI governance", "AI risk management"],
        "dateModified": max(modified(c) for c in cases),
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": count,
            "itemListElement": [
                {"@type": "ListItem", "position": i, "url": case_url(c), "name": case_title(c)}
                for i, c in enumerate(cases, start=1)
            ],
        },
    }
    crumbs = breadcrumbs([("Home", f"{SITE}/"), ("Library", f"{SITE}/library.html"), ("100 AI-harm cases", url)])

    sections = []
    for domain in order:
        items = "\n".join(
            f'        <li data-topic="{esc(domain)}" data-search="{esc(search_words(c))}"><a href="{CASE_DIR}/{slug(c)}.html">{esc(c["id"])}: {esc(c["org"])} ({esc(c["year"])})</a>. '
            f'{esc(first_sentence(c["incident"], 200))}</li>'
            for c in by_domain[domain])
        anchor = esc(domain)
        sections.append(f'      <h2 id="{anchor}" data-filter-group="{anchor}">{esc(DOMAINS[domain])} ({len(by_domain[domain])})</h2>\n'
                        f'      <ul data-filter-group="{anchor}">\n{items}\n      </ul>')
    jump = " · ".join(f'<a href="#{esc(d)}">{esc(DOMAINS[d])}</a>' for d in order)
    sections_html = "\n".join(sections)
    options = "\n".join(f'            <option value="{esc(d)}">{esc(DOMAINS[d])} ({len(by_domain[d])})</option>' for d in order)

    body = f"""<main id="main-content">
  <section class="support-hero">
    <div class="container answer-content">
      <nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Home</a> › <a href="library.html">Library</a> › 100 AI-harm cases</nav>
      <p class="hero-eyebrow">AiGovOps Foundation · Library</p>
      <h1>{count} verified AI-harm cases</h1>
      <p class="answer">Real AI failures, each checked against its sources and paired with the governance gate that would have caught it. {primary} of the {count} rest on primary sources and the rest on strong secondary reporting. In {stops} of them the answer at the gate is “No, stop.”</p>
      <p>Each case lists the frameworks that apply, drawn from the NIST AI RMF, the EU AI Act, ISO/IEC 42001, OWASP and others. Browse by domain below, or take one a day in the <a href="f-ai-friday.html">#F-AI-Friday daily view</a>.</p>
    </div>
  </section>
  <section class="section">
    <div class="container answer-content case-index">
      <form class="page-filter" data-filter=".case-index" data-filter-item="li[data-topic]" data-filter-noun="cases" role="search" hidden>
        <div class="page-filter-field">
          <label for="caseSearch">Search the cases</label>
          <input type="search" id="caseSearch" placeholder="Air Canada, hiring, EU AI Act" autocomplete="off" />
        </div>
        <div class="page-filter-field">
          <label for="caseTopic">Topic</label>
          <select id="caseTopic">
            <option value="">All topics</option>
{options}
          </select>
        </div>
        <p role="status"></p>
      </form>
      <p data-filter-hide>Jump to: {jump}</p>
{sections_html}
      <p style="margin-top:2rem">Want to check your own system against these gates? <a href="https://community.aigovops-foundation.com/gate-check.html?src=cases-index">Run the ten-minute Gate Check</a>, no account needed.</p>
    </div>
  </section>
</main>
"""
    return (page_head(title=title, description=description, url=url, og_type="website", depth=0,
                      ld_blocks=[jsonld(collection), jsonld(crumbs)],
                      extra_head=f'\n  <link rel="stylesheet" href="css/page-filter.css?v={ASSET_VERSION}" />')
            + body + page_foot(0, scripts=f'<script src="js/page-filter.js?v={ASSET_VERSION}"></script>\n'))


CASE_ENTRY = re.compile(r"(\s*)<url><!-- case -->(?:(?!</url>).)*?</url>", re.S)


def sitemap_text(cases, current):
    """sitemap.xml with the `<!-- case -->` entries rewritten and everything else left exactly alone.

    The block is rewritten where it already stands. build_content.py also rewrites its own
    `<!-- content -->` block by appending it before </urlset>, so a writer that always appended
    would swap places with it on every run and `--check` would fail after each publish.
    Only a sitemap with no case entries yet gets the block appended before </urlset>.
    """
    first = CASE_ENTRY.search(current)
    text = CASE_ENTRY.sub("", current)
    entries = [f'\n  <url><!-- case --><loc>{SITE}/{HUB}</loc><lastmod>{max(modified(c) for c in cases)}</lastmod>'
               f'<changefreq>monthly</changefreq><priority>0.8</priority></url>']
    entries += [f'\n  <url><!-- case --><loc>{case_url(c)}</loc><lastmod>{modified(c)}</lastmod>'
                f'<changefreq>yearly</changefreq><priority>0.6</priority></url>' for c in cases]
    block = "".join(entries)
    if first:
        # Keep the blank lines that stood before the first entry; each entry brings its own "\n  ".
        gap = "\n" * max(first.group(1).count("\n") - 1, 0)
        return text[:first.start()] + gap + block + text[first.start():]
    if "</urlset>" not in text:
        raise SystemExit("build_cases: sitemap.xml has no </urlset>")
    return text.replace("</urlset>", block + "\n</urlset>", 1)


def expected_files(cases):
    files = {HUB: render_hub(cases)}
    for i, case in enumerate(cases):
        previous = cases[i - 1] if i > 0 else None
        following = cases[i + 1] if i + 1 < len(cases) else None
        files[f"{CASE_DIR}/{slug(case)}.html"] = render_case(case, previous, following)
    files["sitemap.xml"] = sitemap_text(cases, open(SITEMAP, encoding="utf-8").read())
    return files


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if generated files are out of date")
    args = parser.parse_args(argv)

    cases = load_cases()
    files = expected_files(cases)
    stale = []
    case_dir = os.path.join(ROOT, CASE_DIR)
    on_disk = ({f"{CASE_DIR}/{name}" for name in os.listdir(case_dir) if name.endswith(".html")}
               if os.path.isdir(case_dir) else set())
    leftovers = sorted(on_disk - set(files))
    for rel, content in files.items():
        path = os.path.join(ROOT, rel)
        current = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if current != content:
            stale.append(rel)
            if not args.check:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(content)
    if args.check:
        if stale or leftovers:
            for rel in stale:
                print(f"build_cases: {rel} is out of date; run python3 scripts/build_cases.py")
            for rel in leftovers:
                print(f"build_cases: {rel} is not generated from the corpus; remove it")
            return 1
        print(f"build_cases: {len(cases)} case pages, {HUB} and sitemap entries are current")
        return 0
    for rel in leftovers:
        os.remove(os.path.join(ROOT, rel))
        print(f"build_cases: removed {rel} (no longer in the corpus)")
    print(f"build_cases: {len(cases)} cases; wrote {len(stale)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
