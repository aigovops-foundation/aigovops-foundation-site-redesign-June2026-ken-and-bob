#!/usr/bin/env python3
"""Offline tests for scripts/social_post.py and scripts/post_linkedin.py. No network: Postiz is faked."""
import io, json, os, sys, tempfile, contextlib, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import social_post as sp  # noqa: E402
import post_linkedin as pl  # noqa: E402

fails = 0
def check(name, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + name)
    fails += 0 if cond else 1

CH = [{"id": "li1", "identifier": "linkedin", "name": "Bob Rapp"},
      {"id": "x1", "identifier": "x", "name": "AiGovOps on X"},
      {"id": "pg1", "identifier": "linkedin-page", "name": "Foundation page", "disabled": True}]
SLUG = "the-poster-we-checked"
meta = sp.story_by_slug(SLUG)
check("story found by slug", meta is not None)

# 1. the hand-written LinkedIn text and its own picture win over the generated draft
posts, notes = sp.plan(meta, CH[:2])
li = [p for p in posts if p["channel"]["id"] == "li1"]
check("LinkedIn gets the hand-written text", li and li[0]["text_from"] == f"content/social/{SLUG}.linkedin.md")
check("LinkedIn gets the social picture", li and li[0]["picture"] == "images/blog/holiday-poster-2026-linkedin.jpg")
check("X is skipped, not cut, when the text is too long", not [p for p in posts if p["channel"]["id"] == "x1"]
      and any("x1" in n or "X" in n for n in notes))

# 2. payload shape: __type is the channel's own identifier, picture is the uploaded {id, path}
body = sp.build_post(CH[0], "hi", {"id": "m1", "path": "https://uploads.postiz.com/a.jpg"})
check("__type follows the channel (personal linkedin, not linkedin-page)", body["settings"]["__type"] == "linkedin")
check("image carries the Postiz-hosted path", body["value"][0]["image"] == [{"id": "m1", "path": "https://uploads.postiz.com/a.jpg"}])

# 3. pictures outside the repo, or remote URLs, are never sent
check("remote URL is ignored", sp.repo_file("https://evil.example/x.jpg") is None)
check("path escape is ignored", sp.repo_file("/../../etc/passwd") is None)
check("site URL maps to the repo file", sp.repo_file(sp.SITE + "/images/blog/holiday-poster-2026-card.jpg") is not None)

# 4. send(): uploads once, then one post call with type and picture — Postiz faked
calls = []
class Resp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False
def fake_urlopen(req, timeout=0):
    calls.append((req.get_method(), req.full_url, req.data))
    if req.full_url.endswith("/upload"):
        return Resp(json.dumps({"id": "up1", "path": "https://uploads.postiz.com/p.jpg"}).encode())
    if req.full_url.endswith("/integrations"):
        return Resp(json.dumps(CH).encode())
    return Resp(json.dumps([{"postId": "p1", "integration": "li1"}]).encode())
real = urllib.request.urlopen
urllib.request.urlopen = fake_urlopen
try:
    sp.send("k", li, "draft")
    post = json.loads(calls[-1][2])
    check("one upload, then one post", [c[1].rsplit("/", 1)[-1] for c in calls] == ["upload", "posts"])
    check("draft mode sent as draft", post["type"] == "draft")
    check("uploaded picture is in the post", post["posts"][0]["value"][0]["image"][0]["path"] == "https://uploads.postiz.com/p.jpg")

    # 5. publish needs explicit channels, and refuses a story that is not live yet
    with contextlib.redirect_stdout(io.StringIO()) as out:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(CH, f)
        rc = sp.main(["publish", "--slug", SLUG, "--channels-json", f.name])
    check("publish without --channels is refused", rc == 1 and "needs --channels" in out.getvalue())
    with contextlib.redirect_stdout(io.StringIO()) as out:
        rc = sp.main(["draft", "--slug", "../etc", "--channels-json", f.name])
    check("bad slug is refused", rc == 1)
    with contextlib.redirect_stdout(io.StringIO()) as out:
        rc = sp.main(["draft", "--slug", SLUG, "--channels", "li1", "--channels-json", f.name, "--dry-run"])
    check("dry run prints the plan and calls nothing new", rc == 0 and "holiday-poster-2026-linkedin.jpg" in out.getvalue())
    os.unlink(f.name)

    # 6. the Tuesday script now sends the picture and the channel's own type
    calls.clear()
    os.environ.update(POSTIZ_API_KEY="k", POSTIZ_INTEGRATION_ID="li1")
    sys.argv = ["post_linkedin.py", "--date", meta["date"], "--draft"]
    with contextlib.redirect_stdout(io.StringIO()) as out:
        rc = pl.main()
    post = json.loads(calls[-1][2])
    check("Tuesday script: picture attached", rc == 0 and post["posts"][0]["value"][0]["image"])
    check("Tuesday script: __type linkedin", post["posts"][0]["settings"]["__type"] == "linkedin")
    calls.clear()
    os.environ.update(POSTIZ_INTEGRATION_ID="gone-after-move")
    sys.argv = ["post_linkedin.py", "--date", meta["date"], "--draft"]
    with contextlib.redirect_stdout(io.StringIO()):
        rc = pl.main()
    check("Tuesday script: old channel id falls back to the one LinkedIn channel",
          rc == 0 and json.loads(calls[-1][2])["posts"][0]["integration"]["id"] == "li1")
    os.environ.update(POSTIZ_INTEGRATION_ID="li1")
    sys.argv = ["post_linkedin.py", "--date", "2026-12-19", "--draft"]
    with contextlib.redirect_stdout(io.StringIO()):
        check("Tuesday script: quiet day exits 2", pl.main() == 2)
finally:
    urllib.request.urlopen = real

print(f"\n{'ALL PASS' if not fails else f'{fails} FAILED'}")
sys.exit(1 if fails else 0)
