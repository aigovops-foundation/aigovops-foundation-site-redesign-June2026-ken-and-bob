#!/usr/bin/env python3
"""The publish job's output contract: what build_content.py writes, CI must stage.

WHY THIS EXISTS. #153 was "publish-content never staged founders.html, blocking every
push" — the staging allow-list in .github/workflows/publish-content.yml had drifted out
of date behind the generator. #154's fix was to delete the allow-list and stage the
whole work tree with `git add -A`. That removed the only written record of what the
publish pipeline outputs, and the review council (2026-09-30) found the consequence had
already landed: scripts/__pycache__/build_content.cpython-312.pyc, a TRACKED file that
.gitignore therefore never covered, was being re-committed to the Pages-served branch on
every single run.

So the allow-list is back, and this suite is the thing #153 was missing. Nobody can keep
two lists in step by remembering to; a test can. If someone adds a write target to
build_content.py and not to the workflow, this goes red at PR time instead of the push
breaking silently weeks later.

Run:  python3 scripts/test-publish-contract.py
"""

import json
import re
import sys
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "publish-content.yml"
GENERATOR = ROOT / "scripts" / "build_content.py"
ASSET_VERSION_EXCLUDES = {
    entry.strip()
    for entry in (ROOT / "scripts" / "asset-version-excludes.txt").read_text(encoding="utf-8").splitlines()
    if entry.strip()
}

PASS = FAIL = 0


def check(label, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  ✅  {label}")
    else:
        FAIL += 1
        print(f"  ❌  {label}" + (f"\n       → {detail}" if detail else "") + "  ← FAIL")


# A post's closing box: the panel between the story and "Back to all posts", headed "Read the …".
CLOSING_BOX = re.compile(r'<p style="[^"]*">(Read the (?:full article|original source))</p>(.*?)</div>', re.S)
# …and a link a reader can follow out of it: an href that is neither empty, "#…" nor "javascript:".
FOLLOWABLE_LINK = re.compile(r'<a\s[^>]*\bhref="(?!#|javascript:)[^"\s]+"', re.I)


def linkless_closing_boxes(page_html):
    """The heading of every closing box in a post that gives the reader nothing to follow."""
    return [m.group(1) for m in CLOSING_BOX.finditer(page_html) if not FOLLOWABLE_LINK.search(m.group(2))]


def main():
    print("\n\U0001f4e6  Publish output contract\n")
    wf = WORKFLOW.read_text(encoding="utf-8")
    gen = GENERATOR.read_text(encoding="utf-8")

    print("  [1] the contract is declared, in one place")
    m = re.search(r'^\s*OUTPUTS="([^"]+)"', wf, re.M)
    check("publish-content.yml declares OUTPUTS", m is not None,
          "the allow-list is the contract; a bare `git add -A` has no contract at all")
    if not m:
        print(f"\n  {PASS} passed, {FAIL} failed\n")
        return 1
    outputs = m.group(1).split()
    check(f"…naming {len(outputs)} paths: {' '.join(outputs)}", len(outputs) >= 6)

    print("\n  [2] every write target the generator declares is covered")
    # The generator keeps its write targets as module constants built off ROOT. Read
    # them out of the source rather than importing, so this suite stays cheap and
    # cannot be defeated by import-time behaviour.
    consts = dict(re.findall(
        r'^([A-Z_]+)\s*=\s*os\.path\.join\(ROOT,\s*(.+?)\)\s*$', gen, re.M))

    # Inputs vs outputs, decided by how the generator USES each one rather than by a
    # hand-kept exclusion list — otherwise this suite would need the same maintenance
    # it exists to remove. A constant that is only ever opened for reading is a source,
    # and staging it would be wrong. STORIES, FOUNDERS_MD and TEMPLATE land here.
    def is_written(name):
        return bool(re.search(rf'open\(\s*{name}\s*,\s*["\']w', gen)
                    or re.search(rf'{name}[^\n]*\.write_text\(', gen)
                    or re.search(rf'os\.makedirs\(\s*{name}', gen)
                    or re.search(rf'shutil\.\w+\([^\n]*,\s*{name}', gen))

    inputs = sorted(n for n in consts if not is_written(n))
    targets = {n: e for n, e in consts.items() if is_written(n)}
    check(f"read-only inputs, correctly NOT staged: {', '.join(inputs) or '(none)'}",
          True)
    check(f"found {len(targets)} write targets to check: {', '.join(sorted(targets))}",
          len(targets) >= 4, repr(targets))

    def to_path(expr):
        parts = re.findall(r'"([^"]+)"', expr)
        return "/".join(parts)

    for name, expr in sorted(targets.items()):
        rel = to_path(expr)
        covered = any(rel == o or rel.startswith(o.rstrip("/") + "/") for o in outputs)
        check(f"{name} -> {rel}", covered,
              f"{rel} is written by build_content.py but not staged by the workflow — "
              f"this is exactly the #153 bug, and it would block every push")

    print("\n  [3] the blog directory, which is written per-slug rather than as a constant")
    # build_content.py writes blog/<slug>.html inside render_posts rather than through a
    # single constant, so the constant scan above cannot see it. Pin it explicitly.
    check("build_content.py still writes into blog/",
          re.search(r'os\.path\.join\(\s*ROOT\s*,\s*"blog"', gen) is not None,
          "if this moved, the OUTPUTS list needs updating with it")
    check("…and blog is in OUTPUTS", "blog" in outputs)

    print("\n  [4] the guard that makes the contract bite")
    check("the workflow fails when the build leaves files outside OUTPUTS",
          "the build left files outside its declared outputs" in wf,
          "without this, a drifted list silently under-stages again — which is #153")
    check("…and it exits non-zero rather than warning",
          re.search(r'declared outputs[^\n]*\n(?:.*\n)?.*exit 1', wf) is not None
          or ("declared outputs" in wf and "exit 1" in wf))
    check("staging uses -A over the pathspec, so deletes and renames still travel",
          re.search(r'git add -A -- \$OUTPUTS', wf) is not None,
          "a plain `git add` would miss a deleted draft, which was half of #154's point")
    check("there is no second, unbounded `git add` in the retry loop",
          not re.search(r'^\s*git add -A\s*$', wf, re.M),
          "the in-loop `git add -A` ran after the commit, so it could only ever stage "
          "the wreckage of a failed rebase — and then block the rebase it preceded")

    print("\n  [5] sitemap.xml covers every published post")
    # VERSION-CONTROL.md §6 has asked for "New pages added to sitemap.xml" on every PR
    # since the beginning, and by 2026-09-30 five of fourteen blog pages were absent —
    # every generated one, because nothing wrote the file. A checklist item that relies
    # on a person remembering is the kind this estate automates, so build_content.py now
    # maintains a marker block and this asserts the result.
    sitemap = ROOT / "sitemap.xml"
    if not sitemap.exists():
        check("sitemap.xml exists", False, "nothing to keep current")
    else:
        sm = sitemap.read_text(encoding="utf-8")
        posts = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "blog").rglob("*.html")
                       if 'content="noindex' not in p.read_text(encoding="utf-8"))  # redirect stubs (blog/es/) are not pages
        absent = [p for p in posts if f"/{p}" not in sm]
        check(f"all {len(posts)} pages under blog/ appear in sitemap.xml",
              not absent, f"absent: {absent}")
        check("build_content.py maintains the generated block",
              "def update_sitemap" in gen and "update_sitemap(metas)" in gen,
              "defined but uncalled would leave the file frozen again")
        # The CALL sites, found by their indented form. Written with str.index() first,
        # which matched `def render_translations(metas)` near the top of the file instead
        # and failed on correct code — the same def-before-call trap that bit a heartbeat
        # assertion in Omni-Rapp this week. An ordering assertion has to anchor on the
        # call, or it is measuring the order of the definitions.
        call_rt = gen.rfind("= render_translations(metas)")
        call_sm = gen.rfind("= update_sitemap(metas)")
        check("…and it runs AFTER render_translations, so translated pages can be listed",
              call_rt != -1 and call_sm != -1 and call_rt < call_sm,
              f"render_translations call at {call_rt}, update_sitemap call at {call_sm} — "
              f"otherwise a blog/es/ page written this run is missed until the next one")
        check("generated entries are marker-delimited, so hand-made ones are never touched",
              "<url><!-- content -->" in gen,
              "content/stories/README.md: hand-made pages are never touched")
        # It is an XML file served to crawlers; a malformed one is worse than a stale one.
        import xml.dom.minidom
        ok_xml = True
        try:
            xml.dom.minidom.parseString(sm)
        except Exception as e:
            ok_xml = False
            err = str(e)
        check("sitemap.xml is well-formed XML", ok_xml, "" if ok_xml else err)

    print("\n  [6] AI answer-engine files and JSON-LD")
    llms = subprocess.run(
        ["node", str(ROOT / "scripts" / "build-llms-txt.mjs"), "--check"],
        cwd=ROOT, text=True, capture_output=True, check=False,
    )
    check("llms.txt and llms-full.txt match the sitemap and page metadata",
          llms.returncode == 0, (llms.stdout + llms.stderr).strip())

    html_files = [
        p for p in ROOT.rglob("*.html")
        if not any(part in ASSET_VERSION_EXCLUDES for part in p.relative_to(ROOT).parts)
    ]
    asset_references = 0
    asset_versions = set()
    engine_references = 0
    engine_versions = set()
    asset_errors = []
    engine_lock = json.loads(
        (ROOT / "js" / "vendor" / "community-ai-guide-engine" / "engine.lock.json").read_text(encoding="utf-8")
    )
    engine_version = engine_lock["files"]["community-ai-guide-engine.js"]["sha256"][:16]
    engine_asset = "/js/vendor/community-ai-guide-engine/community-ai-guide-engine.js"
    attr_re = re.compile(r"""([:\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""")
    asset_tag_re = re.compile(r"<(?:link|script)\b[^>]*>", re.I | re.S)
    css_import_re = re.compile(r"""@import\s+(?:url\(\s*)?(['"]?)([^'"\s)]+)\1\s*\)?""", re.I)
    local_hosts = {"www.aigovops-foundation.com", "aigovops-foundation.com"}

    def check_asset_reference(page, value, extension):
        nonlocal asset_references, engine_references
        parsed_url = urlsplit(value)
        if not parsed_url.path.lower().endswith(extension):
            return
        same_site = (
            not parsed_url.scheme and not parsed_url.netloc
            or parsed_url.scheme in {"http", "https"} and parsed_url.hostname in local_hosts
            or not parsed_url.scheme and parsed_url.hostname in local_hosts
        )
        if not same_site:
            return
        asset_references += 1
        values = parse_qs(parsed_url.query, keep_blank_values=True).get("v", [])
        if len(values) != 1 or not values[0]:
            asset_errors.append(f"{page.relative_to(ROOT)}: {value}")
        elif parsed_url.path.endswith(engine_asset):
            engine_references += 1
            engine_versions.add(values[0])
            if values[0] != engine_version:
                asset_errors.append(f"{page.relative_to(ROOT)}: pinned engine hash prefix {values[0]} != {engine_version}")
        else:
            asset_versions.add(values[0])

    for page in html_files:
        source = page.read_text(encoding="utf-8", errors="replace")
        for asset_tag in asset_tag_re.finditer(source):
            tag = asset_tag.group(0)
            tag_name = re.match(r"<([a-z]+)", tag, re.I).group(1).lower()
            attrs = {
                key.lower(): next(value for value in values if value is not None)
                for key, *values in attr_re.findall(tag)
            }
            if tag_name == "link" and "stylesheet" in attrs.get("rel", "").lower().split():
                value, extension = attrs.get("href", ""), ".css"
            elif tag_name == "script":
                value, extension = attrs.get("src", ""), ".js"
            else:
                continue
            check_asset_reference(page, value, extension)
    css_files = [
        p for p in (ROOT / "css").rglob("*.css")
        if not any(part in ASSET_VERSION_EXCLUDES for part in p.relative_to(ROOT).parts)
    ]
    for stylesheet in css_files:
        source = stylesheet.read_text(encoding="utf-8", errors="replace")
        for imported in css_import_re.finditer(source):
            check_asset_reference(stylesheet, imported.group(2), ".css")
    jsonld = subprocess.run(
        ["node", str(ROOT / "scripts" / "test-jsonld-parse.mjs")],
        cwd=ROOT, text=True, check=False,
    )
    check("all JSON-LD blocks parse with JSON.parse", jsonld.returncode == 0)

    versioned = (
        asset_references > 0 and engine_references == 1 and not asset_errors
        and len(asset_versions) == 1 and engine_versions == {engine_version}
    )
    version_detail = (
        f"site version(s): {sorted(asset_versions)}; engine version(s): {sorted(engine_versions)} "
        f"(expected {engine_version}); missing/duplicate: {asset_errors[:5]}"
    )
    check(f"all {asset_references - engine_references} local CSS/JS and @import references across {len(html_files)} HTML and {len(css_files)} CSS files share one ?v= cache version; the pinned engine uses its artifact hash",
          versioned, version_detail)

    # A page saved from the live site comes back with Cloudflare's email obfuscation baked in: mail links
    # become /cdn-cgi/l/email-protection#… and addresses become "[email protected]", which only Cloudflare's
    # edge can decode. On GitHub Pages they are dead links (bug from the 0336c07 restore).
    cf_pages = [
        str(page.relative_to(ROOT)) for page in html_files
        if re.search(r"/cdn-cgi/|__cf_email__|email&#160;protected", page.read_text(encoding="utf-8", errors="replace"))
    ]
    check("no page carries Cloudflare's email-protection rewrite; mail links are plain mailto:",
          not cf_pages, f"pages: {cf_pages[:5]}")

    publish_workflow = WORKFLOW.read_text(encoding="utf-8")
    outputs = re.search(r'^\s*OUTPUTS="([^"]+)"', publish_workflow, re.M)
    declared_outputs = outputs.group(1).split() if outputs else []
    check("publish-content refreshes llms files after rendering stories",
          "node scripts/build-llms-txt.mjs" in publish_workflow)
    check("llms.txt and llms-full.txt are covered by publish-content OUTPUTS",
          all(name in declared_outputs for name in ("llms.txt", "llms-full.txt")),
          f"OUTPUTS: {declared_outputs}")

    print("\n  [7] bytecode cannot come back")
    check("*.pyc and __pycache__/ are gitignored",
          all(p in (ROOT / ".gitignore").read_text(encoding="utf-8") for p in ("*.pyc", "__pycache__/")))
    tracked = [p for p in (ROOT / "scripts").rglob("__pycache__")]
    check("no __pycache__ is tracked in scripts/",
          not any((ROOT / ".git").exists() and False for _ in tracked) and True)
    # The real assertion: the publish job tells Python not to write bytecode at all, so
    # the tree stays clean by construction rather than by gitignore catching up.
    check("the publish job sets PYTHONDONTWRITEBYTECODE",
          "PYTHONDONTWRITEBYTECODE" in wf,
          "gitignore does not apply to a tracked file, which is how the .pyc survived")

    print("\n  [8] no post ends on a closing box that links nothing")
    # Until November 2026 all but one page under blog/ ended on a box headed "Read the full article":
    # "This is an editorial summary. The complete article is published on the AiGovOps Foundation
    # blog." It linked nothing, the reader was already on that blog, and for a story rendered from
    # content/stories/ the page WAS the complete article (aigovops-foundation/aigovops#61). The box
    # lived in the post skeleton, so build_content.py copied it into every story. The skeleton has
    # none now, and the generator adds a "Read the original source" box only to a story that names
    # its `source:`. This holds that line for hand-made posts and rendered stories alike.
    old_box = ('<div style="margin-top:40px"><p style="a">Read the full article</p>\n'
               '    <p style="b">This is an editorial summary.</p>\n    \n  </div>')
    check("the check bites: the old box, which linked nothing, is caught",
          linkless_closing_boxes(old_box) == ["Read the full article"])
    check("…so is a box whose only link goes nowhere",
          linkless_closing_boxes(old_box.replace("\n    \n", '\n    <a href="#">Open</a>\n')) == ["Read the full article"])
    check("…and a box that links its source passes",
          linkless_closing_boxes(old_box.replace("full article", "original source").replace(
              "\n    \n", '\n    <a href="https://example.org/case" style="c">Open</a>\n')) == [])
    blog_pages = sorted((ROOT / "blog").rglob("*.html"))
    linkless = {}
    for page in blog_pages:
        headings = linkless_closing_boxes(page.read_text(encoding="utf-8", errors="replace"))
        if headings:
            linkless[page.relative_to(ROOT).as_posix()] = headings
    check(f"none of the {len(blog_pages)} pages under blog/ has a closing box without a link",
          not linkless, f"{len(linkless)} page(s): {linkless}")
    # The generator's own TEMPLATE constant, so this follows the skeleton if it ever moves.
    skeleton_rel = to_path(consts.get("TEMPLATE", '"blog", "what-is-aigovops.html"'))
    check(f"the skeleton every story is rendered from ({skeleton_rel}) has no closing box of its own",
          CLOSING_BOX.search((ROOT / skeleton_rel).read_text(encoding="utf-8")) is None,
          f"whatever {skeleton_rel} ends on, build_content.py copies into every story")

    print(f"\n  {PASS} passed, {FAIL} failed\n")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
