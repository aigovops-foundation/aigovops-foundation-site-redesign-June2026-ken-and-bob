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
- project pages (One Receipt, Beacon, the How AI Works course, OVERT) carry one entity each with a stable
  @id and a How to cite line; OVERT is not claimed as the Foundation's own work;
- cite.html shows the Organization's own name, alternate names and description word for word; partners.html
  lists only organizations another page already names, with an ItemList that matches what is shown;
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

# ── project entities, Cite us, Partners (2026-12-20) ───────────────────────
print("\n  [project entities, cite and partner pages]")
ORG_ID = {"@id": f"{SITE}/#organization"}


def by_id(rel, node_id):
    return next((n for n in nodes(ld_blocks(read(rel))) if n.get("@id") == node_id), None)


def hrefs(text):
    return {html.unescape(h) for h in re.findall(r'<a\b[^>]*\bhref="([^"]+)"', text)}


def visible_text(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


projects = [("one-receipt.html", "software", "SoftwareSourceCode"), ("beacon.html", "software", "SoftwareSourceCode"),
            ("academy.html", "how-ai-works", "Course")]
for rel, frag, kind in projects:
    node = by_id(rel, f"{SITE}/{rel}#{frag}")
    check(f"{rel} carries a {kind} with a stable @id and the Foundation as publisher",
          node is not None and kind in types(node) and node.get("publisher") == ORG_ID, str(node)[:200])
    if node and node.get("codeRepository"):
        check(f"{rel}: the code repository in its JSON-LD is linked on the page",
              node["codeRepository"] in hrefs(read(rel)))
overt = by_id("overt.html", f"{SITE}/overt.html#standard")
check("overt.html names OVERT as a CreativeWork at overt.is, maintained by the organization its page names",
      overt is not None and overt.get("url") == "https://overt.is/"
      and overt.get("maintainer", {}).get("name", "") in visible_text(read("overt.html")))
check("OVERT is not claimed as the Foundation's own work (it is Glacis's standard, co-stewarded)",
      overt is not None and not {"publisher", "author", "creator"} & set(overt))
for rel, about in (("one-receipt.html", "#software"), ("beacon.html", "#software"), ("overt.html", "#standard")):
    text = read(rel)
    page_node = by_id(rel, f"{SITE}/{rel}")
    check(f"{rel}: its WebPage is about the project entity, and it has a How to cite line that links cite.html",
          page_node is not None and page_node.get("about") == {"@id": f"{SITE}/{rel}{about}"}
          and 'class="cite-box answer-cite"' in text and "cite.html" in hrefs(text))

cite = read("cite.html")
cite_page = by_id("cite.html", f"{SITE}/cite.html")
check("cite.html is an AboutPage whose about and mainEntity are the Organization",
      cite_page is not None and "AboutPage" in types(cite_page)
      and cite_page.get("about") == ORG_ID and cite_page.get("mainEntity") == ORG_ID)
shown_name = [visible_text(x) for x in re.findall(r'<span class="entity-name">(.*?)</span>', cite)]
shown_alt = [visible_text(x) for x in re.findall(r'<span class="entity-alt">(.*?)</span>', cite)]
shown_desc = [visible_text(x) for x in re.findall(r'<span class="entity-description">(.*?)</span>', cite)]
check("cite.html shows the Organization's own name, alternate names and description, word for word",
      shown_name == [org.get("name")] and shown_alt == org.get("alternateName") and shown_desc == [org.get("description")],
      f"{shown_name} {shown_alt} {shown_desc}")
check("cite.html links every sameAs profile of the Organization", set(org.get("sameAs", [])) <= hrefs(cite))
logo_list = re.search(r'<ul class="answer-links logo-files">(.*?)</ul>', cite, re.S)
logos = re.findall(r'href="([^"]+)"', logo_list.group(1)) if logo_list else []
check("every logo file cite.html lists exists", logos and all(os.path.isfile(os.path.join(ROOT, p)) for p in logos),
      ", ".join(logos))
snippet_ok = True
for rel in ("cite.html", "partners.html"):
    code = re.findall(r'<code class="link-snippet">(.*?)</code>', read(rel), re.S)
    snippet_ok &= (len(code) == 1 and "<" not in code[0]
                   and html.unescape(code[0]).startswith(f'<a href="{SITE}/">{org.get("name")}</a>'))
check("the link-to-us snippet is escaped and names the Foundation's canonical URL and name", snippet_ok)
check("cite.html links each project page", {"one-receipt.html", "beacon.html", "overt.html", "academy.html"} <= hrefs(cite))

partners = read("partners.html")
plist = by_id("partners.html", f"{SITE}/partners.html#partners")
structured_names = [e["item"]["name"] for e in (plist or {}).get("itemListElement", [])]
shown_partners = [visible_text(x) for x in re.findall(r'<span class="partner-name">(.*?)</span>', partners)]
check("partners.html ItemList matches the visible partner list", structured_names and structured_names == shown_partners,
      f"{structured_names} vs {shown_partners}")
elsewhere = " ".join(visible_text(read(os.path.relpath(p, ROOT))) for p in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)
                     if os.path.basename(p) not in {"partners.html", "cite.html"} and "/.backups/" not in p and "/mockups/" not in p)
unnamed = [n for n in structured_names if n.split(" (")[0] not in elsewhere]
check("every partner listed is already named on another page of the site", not unnamed, ", ".join(unnamed))
ld_urls = set(re.findall(r"https?://[^\"\s]+", json.dumps(plist or {})))
check("partners.html JSON-LD carries no organization URL (none is published elsewhere on the site)",
      not [u for u in ld_urls if not u.startswith(SITE)])
sources = [h for h in hrefs(partners) if not h.startswith(("http", "mailto:", "#"))]
check("every partner source link on partners.html resolves to a page in the repo",
      all(os.path.exists(os.path.join(ROOT, h, "index.html") if h.endswith("/") else os.path.join(ROOT, h)) for h in sources),
      ", ".join(sources))
llms_text = read("llms.txt")
check("one-receipt.html, cite.html and partners.html are in sitemap.xml and llms.txt",
      all(f"{SITE}/{p}" in dict(locs) and f"{SITE}/{p}" in llms_text for p in ("one-receipt.html", "cite.html", "partners.html")))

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
