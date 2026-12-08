#!/usr/bin/env python3
"""Search and AI-answer-engine contract: structured data, social cards, sitemap, case pages, IndexNow.

Added 2026-12-07 with the search-visibility work. Offline; no network, no third-party packages.
Each check names the fault it keeps from coming back:

- every page in sitemap.xml has a canonical, an og:image, a Twitter card and JSON-LD;
- every sitemap entry carries a lastmod (Bing reads it to decide what to recrawl);
- blog JSON-LD has a plain headline (it once carried &#x27;), an absolute image (it once carried
  the skeleton's own picture) and a description; generated posts match build_content.post_jsonld;
- Ken's Person data matches his visible title; the Organization's sameAs names only the
  Organization (a personal LinkedIn is not the Foundation);
- the glossary's DefinedTermSet matches the visible list;
- the 100 case pages match the corpus in f-ai-friday.html, and hostile corpus text cannot break out;
- the nav logo stays small, and the IndexNow key file and ping script stay consistent.
"""
import glob
import html
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import contextlib
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://www.aigovops-foundation.com"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"

passed = 0
failed = 0


def check(label, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  ✅  {label}")
    else:
        failed += 1
        print(f"  ❌  {label}" + (f" — {detail}" if detail else ""))


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(ROOT, "scripts", f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return handle.read()


def ld_blocks(text):
    return [json.loads(m.group(1)) for m in
            re.finditer(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)]


def nodes(blocks):
    for block in blocks:
        for node in (block.get("@graph", [block]) if isinstance(block, dict) else block):
            yield node


def types(node):
    t = node.get("@type", [])
    return t if isinstance(t, list) else [t]


def page_path(loc):
    rel = loc[len(SITE) + 1:] or "index.html"
    return rel + "index.html" if rel.endswith("/") else rel


build_cases = load("build_cases")
build_content = load("build_content")
indexnow = load("indexnow")

# ── sitemap.xml: every page complete, every entry dated ─────────────────────
print("\n  [sitemap.xml pages]")
sitemap = ET.parse(os.path.join(ROOT, "sitemap.xml")).getroot()
locs = [(u.findtext(f"{NS}loc").strip(), (u.findtext(f"{NS}lastmod") or "").strip()) for u in sitemap.iter(f"{NS}url")]
check("sitemap.xml lists the case index and 100 case pages",
      sum(1 for loc, _ in locs if loc.startswith(f"{SITE}/cases/")) == 100 and f"{SITE}/cases.html" in dict(locs))
undated = [loc for loc, lastmod in locs if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", lastmod)]
check("every sitemap entry has a YYYY-MM-DD lastmod", not undated, ", ".join(undated[:5]))
missing = {"canonical": [], "og:image": [], "twitter:card": [], "JSON-LD": []}
for loc, _ in locs:
    text = read(page_path(loc))
    canonical = re.search(r'<link rel="canonical" href="([^"]+)"', text)
    if not canonical or canonical.group(1) != loc:
        missing["canonical"].append(loc)
    if 'property="og:image"' not in text:
        missing["og:image"].append(loc)
    if 'name="twitter:card"' not in text:
        missing["twitter:card"].append(loc)
    if 'type="application/ld+json"' not in text:
        missing["JSON-LD"].append(loc)
for what, pages in missing.items():
    check(f"every sitemap page has {'a matching canonical' if what == 'canonical' else what}", not pages,
          ", ".join(p.replace(SITE, "") for p in pages[:6]))

# ── blog posts ──────────────────────────────────────────────────────────────
print("\n  [blog JSON-LD]")
stories = {}
for path in glob.glob(os.path.join(build_content.STORIES, "*.md")):
    base = os.path.basename(path)
    if base.startswith("_") or base.upper() == "README.MD":
        continue
    meta = build_content.parse(path)
    stories[meta["slug"]] = meta
bad = []
for path in sorted(glob.glob(os.path.join(ROOT, "blog", "*.html"))):
    slug = os.path.basename(path)[:-5]
    text = read(os.path.relpath(path, ROOT))
    posts = [n for n in nodes(ld_blocks(text)) if "BlogPosting" in types(n)]
    if len(posts) != 1:
        bad.append(f"{slug}: {len(posts)} BlogPosting blocks")
        continue
    post = posts[0]
    if re.search(r"&(#x?[0-9a-f]+|amp|quot|lt|gt|apos);", json.dumps(post, ensure_ascii=False), re.I):
        bad.append(f"{slug}: HTML entity inside JSON-LD")
    if not str(post.get("image", "")).startswith("https://"):
        bad.append(f"{slug}: image is not absolute")
    if not post.get("description"):
        bad.append(f"{slug}: no description")
    author = post.get("author", {})
    if author.get("name") in build_content.FOUNDER_IDS and author.get("@id") != build_content.FOUNDER_IDS[author["name"]][0]:
        bad.append(f"{slug}: founder author without @id")
    if slug in stories:
        expected = json.loads(build_content.post_jsonld(stories[slug]))
        if post != expected:
            bad.append(f"{slug}: differs from build_content.post_jsonld (the next publish would rewrite it)")
check("every blog post has one clean BlogPosting (plain headline, absolute image, description, linked author)",
      not bad, "; ".join(bad[:4]))
hostile = dict(next(iter(stories.values())), title='</script><script>alert(1)</script> & "quotes"',
               summary="<img src=x onerror=alert(1)>", image="javascript:alert(1)")
rendered = build_content.post_jsonld(hostile)
check("post JSON-LD escapes a hostile title and refuses a javascript: image",
      "<" not in rendered and json.loads(rendered)["headline"].startswith("</script>")
      and json.loads(rendered)["image"] == build_content.DEFAULT_IMAGE)

# ── founders and the Organization ──────────────────────────────────────────
print("\n  [entities]")
founders = read("founders.html")
people = {n.get("name"): n for n in nodes(ld_blocks(founders)) if "Person" in types(n)}
ken = people.get("Ken Johnston", {})
visible = html.unescape(re.search(r'<section class="founder-section" id="ken">.*?<p class="founder-title">(.*?)</p>',
                                  founders, re.S).group(1))
check("Ken's Person data matches his visible title",
      ken.get("jobTitle", "") in visible and ken.get("worksFor", {}).get("name", "") in visible,
      f"jobTitle={ken.get('jobTitle')!r} worksFor={ken.get('worksFor', {}).get('name')!r} visible={visible!r}")
org = next((n for n in nodes(ld_blocks(read("index.html"))) if "Organization" in types(n)), {})
check("the Organization's sameAs holds no personal profile", not [s for s in org.get("sameAs", []) if "/in/" in s])
site_links = set(re.findall(r"""href:? *=? *["'](https://[^"']+)["']""",
                            "".join(read(f) for f in ("index.html", "community.html", "estate-footer.js"))))
check("the Organization's sameAs names its LinkedIn page and Luma calendar, each linked on the site or its footer",
      {"https://www.linkedin.com/company/aigovops-foundation", "https://luma.com/aigovops"} <= set(org.get("sameAs", []))
      and not [s for s in org.get("sameAs", []) if ("linkedin.com" in s or "luma.com" in s) and s not in site_links])
founder_ids = {f.get("@id") for f in org.get("founder", [])}
check("the Organization's founders point at the founders page entities",
      founder_ids == {v[0] for v in build_content.FOUNDER_IDS.values()} and
      founder_ids <= {n.get("@id") for n in people.values()})

# ── glossary ────────────────────────────────────────────────────────────────
glossary = read("glossary.html")
visible_terms = [(i, html.unescape(n), html.unescape(d)) for i, n, d in
                 re.findall(r'<div id="([^"]+)"><dt>(.*?)</dt><dd>(.*?)</dd></div>', glossary)]
term_set = next((n for n in nodes(ld_blocks(glossary)) if "DefinedTermSet" in types(n)), {})
structured = [(t["@id"].split("#")[1], t["name"], t["description"]) for t in term_set.get("hasDefinedTerm", [])]
check("glossary DefinedTermSet matches the visible terms", visible_terms and structured == visible_terms,
      f"{len(structured)} structured vs {len(visible_terms)} visible")

# ── case pages ──────────────────────────────────────────────────────────────
print("\n  [case pages]")
with contextlib.redirect_stdout(io.StringIO()) as out:
    code = build_cases.main(["--check"])
check("cases.html, cases/*.html and their sitemap entries match the f-ai-friday.html corpus", code == 0,
      out.getvalue().strip()[:300])
cases = build_cases.load_cases()
# The blog publisher re-appends its own <!-- content --> block before </urlset> on every run.
# Run it and the case writer in turn on a copy: neither may move the other's block, or
# --check fails on main after every publish (it did, the day the case pages merged).
sitemap_now = read("sitemap.xml")
content_metas = [{"slug": slug, "date": date} for slug, date in re.findall(
    r"<url><!-- content --><loc>[^<]*/blog/([a-z0-9-]+)\.html</loc><lastmod>([0-9-]+)</lastmod>", sitemap_now)]
with tempfile.TemporaryDirectory() as tmp:
    copy = os.path.join(tmp, "sitemap.xml")
    open(copy, "w", encoding="utf-8").write(sitemap_now)
    real_sitemap = build_content.SITEMAP
    build_content.SITEMAP = copy
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            build_content.update_sitemap(content_metas)
            after_publish = open(copy, encoding="utf-8").read()
            after_cases = build_cases.sitemap_text(cases, after_publish)
            open(copy, "w", encoding="utf-8").write(after_cases)
            build_content.update_sitemap(content_metas)
            after_both = open(copy, encoding="utf-8").read()
    finally:
        build_content.SITEMAP = real_sitemap
check("the blog publisher and the case writer leave each other's sitemap entries where they are",
      content_metas and after_cases == after_publish and after_both == after_cases)
check("one page per case", sorted(os.listdir(os.path.join(ROOT, "cases"))) ==
      sorted(f"{c['id'].lower()}.html" for c in cases))
sample = read("cases/vh-001.html")
article = next(n for n in nodes(ld_blocks(sample)) if "Article" in types(n))
check("a case page carries its sources as citations", article.get("citation") == cases[0]["source"])
check("f-ai-friday.html links to the case index and to each case page",
      'href="cases.html"' in read("f-ai-friday.html") and "cases/${String(c.id).toLowerCase()}.html" in read("f-ai-friday.html"))
evil = dict(cases[0], id="VH-999", org='</script><script>alert(1)</script>', incident='<img src=x onerror=alert(1)>. More.',
            gate='"><b>gate</b>', source=["javascript:alert(1)", "https://example.org/ok?a=1&b=2", 'https://x.test/"onmouseover="a'])
page = build_cases.render_case(evil, None, None)
check("hostile corpus text is escaped in the page", "<script>alert" not in page and "<img src=x" not in page
      and "<b>gate</b>" not in page)
check("only plain http(s) sources become links",
      "javascript:" not in page and "onmouseover" not in page and 'href="https://example.org/ok?a=1&amp;b=2"' in page)
check("hostile corpus text cannot break out of the JSON-LD block",
      all(isinstance(b, dict) for b in ld_blocks(page)) and page.count("</script>") == page.count("<script"))

# ── performance and IndexNow ───────────────────────────────────────────────
print("\n  [nav logo and IndexNow]")
heavy = [os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)
         if "/mockups/" not in p and "/.backups/" not in p and re.search(r'<img[^>]*logo-infinity-512\.png', read(os.path.relpath(p, ROOT)))]
check("no page shows the 264 KB logo as a 38px nav icon", not heavy, ", ".join(heavy[:5]))
check("the nav logo file stays under 25 KB", os.path.getsize(os.path.join(ROOT, "images", "logo-nav-114.png")) < 25_000)
key = indexnow.key_file()
check("one IndexNow key file whose content is its name", bool(re.fullmatch(r"[0-9a-f]{32}", key)))
before = {f"{SITE}/a.html": "2026-01-01", f"{SITE}/b.html": "2026-01-01"}
after = {f"{SITE}/a.html": "2026-01-01", f"{SITE}/b.html": "2026-02-01", f"{SITE}/c.html": "2026-02-01"}
check("IndexNow sends only new or re-dated URLs", indexnow.changed(before, after) == [f"{SITE}/b.html", f"{SITE}/c.html"])
body = indexnow.payload(sorted(indexnow.entries(read("sitemap.xml"))), key)
check("IndexNow payload names this host and its key file, and only this site's URLs",
      body["host"] == "www.aigovops-foundation.com" and body["keyLocation"] == f"{SITE}/{key}.txt"
      and all(u.startswith(SITE + "/") for u in body["urlList"]) and len(body["urlList"]) == len(locs))
workflow = read(".github/workflows/indexnow.yml")
check("the IndexNow workflow runs unless INDEXNOW_ENABLED is 'false'",
      "vars.INDEXNOW_ENABLED != 'false'" in workflow and "vars.INDEXNOW_ENABLED == 'true'" not in workflow)
check("a change to the IndexNow workflow starts it and resubmits every URL once",
      '".github/workflows/indexnow.yml"' in workflow.split("paths:", 1)[1].split("\n", 1)[0]
      and "grep -qx '.github/workflows/indexnow.yml'" in workflow and "indexnow.py --all" in workflow)

print(f"\nStructured data and search contract: {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
