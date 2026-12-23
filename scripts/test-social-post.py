#!/usr/bin/env python3
"""Offline tests for scripts/social_post.py and scripts/post_linkedin.py. No network: Postiz is faked."""
import datetime as dt, io, json, os, subprocess, sys, tempfile, contextlib, urllib.request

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

# ---- review and schedule: one approved post, one channel, one time. Postiz is faked with a calendar. ----
FOOT = "\n\nCreated by the author with the help of AI. https://www.aigovops-foundation.com https://luma.com/aigovops"
NOW = dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc)
AT = "2027-01-04T08:00-08:00"
calendar, writes, broken = [], [], []

def fake_postiz(req, timeout=0):
    url, method = req.full_url, req.get_method()
    if method == "GET" and "/posts?" in url:
        return Resp(json.dumps({"error": "x"} if broken else {"posts": calendar}).encode())
    writes.append((method, url, req.data))
    if url.endswith("/upload"):
        return Resp(json.dumps({"id": "up1", "path": "https://social.example/p.jpg"}).encode())
    b = json.loads(req.data)
    calendar.append({"id": "new1", "state": "QUEUE", "publishDate": b["date"],
                     "content": "<p>" + b["posts"][0]["value"][0]["content"].replace("\n\n", "</p><p>") + "</p>",
                     "integration": {"id": b["posts"][0]["integration"]["id"]}})
    return Resp(b'[{"postId": "new1"}]')

def put(text, story=SLUG, image="/images/blog/holiday-poster-2026-linkedin.jpg", network="linkedin"):
    with open(os.path.join(sp.SOCIAL, f"w1-case.{network}.md"), "w", encoding="utf-8") as f:
        f.write(f"---\nstory: {story}\nimage: {image}\nalt: A poster\n---\n{text}")

def run(approved="", channel="li1", at=AT, channels=CH):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        try:
            rc = sp.schedule("k", channels, "w1-case", channel, sp.parse_at(at), approved, now=NOW)
        except SystemExit as e:
            print(e); rc = 1
    return rc, out.getvalue()

def refused(name, says, **kw):
    n = len(writes)
    rc, out = run(**kw)
    check(name, rc == 1 and says in out and len(writes) == n)

real_social, real_api, real_main = sp.SOCIAL, sp.API, sp.main_story
on_main = {SLUG: meta}
sp.main_story = lambda slug: on_main.get(slug)
urllib.request.urlopen = fake_postiz
with tempfile.TemporaryDirectory() as tmp:
    sp.SOCIAL, sp.API = tmp, "https://social.aigovops-foundation.com/api/public/v1"
    try:
        put("A quiet alarm & a test." + FOOT)
        code = sp.approval_code(sp.load_post("w1-case", "linkedin"), sp.parse_at(AT))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = sp.main(["review", "--slug", "w1-case", "--at", AT])
        check("review shows the full text and the code, and calls nothing",
              rc == 0 and "A quiet alarm & a test." in out.getvalue() and code in out.getvalue() and not writes)
        rc, out = run()
        check("schedule without approval sends nothing and shows the code", rc == 0 and code in out and not writes)
        refused("a wrong approval code is refused", "not the one that was approved", approved="0" * 12)
        refused("another time needs a new approval", "not the one that was approved", approved=code,
                at="2027-01-05T08:00-08:00")
        put("A quiet alarm & a changed test." + FOOT)
        refused("a post edited after approval is refused", "not the one that was approved", approved=code)
        put("No footer here.")
        refused("a post without the footer is refused", "footer is missing", approved="x")
        put("Read it: [link, added once the story is public]" + FOOT)
        refused("a placeholder is refused", "placeholder", approved="x")
        put("Too early." + FOOT, story="no-such-story")
        refused("an unknown story is refused", "story", approved="x")
        put("A quiet alarm & a test." + FOOT)
        on_main.clear()
        refused("a story that is only on this branch is refused", "was not found", approved=code)
        on_main[SLUG] = {**meta, "hold": "true"}
        refused("a story held on main is refused, whatever the branch says", "would not be live", approved=code)
        on_main[SLUG] = meta
        early = sp.problems(sp.load_post("w1-case", "linkedin"), sp.parse_at("2026-12-01T08:00-08:00"))
        check("a story dated later than the post is a problem", any("would not be live" in e for e in early))
        refused("a time without an offset is refused", "offset", approved=code, at="2027-01-04T08:00")
        refused("a time in the past is refused", "ten minutes", approved=code, at="2027-01-01T08:00-08:00")
        refused("two channels are refused", "exactly one", approved=code, channel="li1,x1")
        refused("a network with no text of its own is refused", "w1-case.x.md", approved=code, channel="x1")
        refused("a channel that needs reconnecting is refused", "reconnected", approved=code,
                channels=[{**CH[0], "refreshNeeded": True}])
        broken.append(1)
        refused("an unreadable calendar is refused", "could not read", approved=code)
        broken.clear()
        sp.API = "https://api.postiz.com/public/v1"
        refused("the old paid Postiz is refused", "own Postiz", approved=code)
        sp.API = "https://social.aigovops-foundation.com/api/public/v1"

        calendar.append({"id": "old", "state": "QUEUE", "publishDate": "2027-01-04T16:00:00.000Z",
                         "content": "Something else", "integration": {"id": "li1"}})
        refused("a slot that is taken is left alone", "another post at that time", approved=code)
        calendar[0]["integration"]["id"] = "x1"          # same time on another channel is fine
        calendar.append({"id": "d", "state": "DRAFT", "publishDate": "2027-01-04T16:00:00.000Z",
                         "content": "A draft", "integration": {"id": "li1"}})
        before = json.dumps(calendar)
        rc, out = run(approved=code)
        body = json.loads(writes[-1][2])
        check("an approved post is scheduled once, on one channel, at the time in UTC",
              rc == 0 and "read back" in out and [w[1].rsplit("/", 1)[-1] for w in writes] == ["upload", "posts"]
              and body["type"] == "schedule" and body["date"] == "2027-01-04T16:00:00.000Z"
              and [p["integration"]["id"] for p in body["posts"]] == ["li1"])
        check("the picture goes with its description", body["posts"][0]["value"][0]["image"][0]["alt"] == "A poster")
        check("nothing already on the calendar changed", json.dumps(calendar[:2]) == before
              and all(w[0] == "POST" for w in writes))
        n = len(writes)
        refused("running it twice adds nothing", "already there", approved=code)
        put("A quiet alarm & a test." + FOOT, image="/images/blog/holiday-poster-2026-card.jpg")
        code2 = sp.approval_code(sp.load_post("w1-case", "linkedin"), sp.parse_at(AT))
        refused("a new picture with the same words is not reported as scheduled", "OLD version", approved=code2)
        check("the second picture has its own approval code, and the calendar still holds one copy",
              code2 != code and len(writes) == n and len(calendar) == 3)
        put("A quiet alarm & a test." + FOOT)
        calendar[2]["state"] = "ERROR"
        refused("a failed copy is reported, not sent again", "already there", approved=code)
    finally:
        sp.SOCIAL, sp.API, sp.main_story = real_social, real_api, real_main
        urllib.request.urlopen = real

# ---- main_story reads origin/main, not the branch: a real little git repo ----
with tempfile.TemporaryDirectory() as tmp:
    def git(*a):
        subprocess.run(["git", "-C", tmp, "-c", "user.name=t", "-c", "user.email=t@example.org", *a], check=True, capture_output=True)
    def story(name):
        with open(os.path.join(tmp, "content", "stories", f"2026-12-01-{name}.md"), "w") as f:
            f.write("---\ndate: 2026-12-01\n---\ntext")
        git("add", "-A"); git("commit", "-qm", name)
    os.makedirs(os.path.join(tmp, "content", "stories"))
    git("init", "-q"); story("on-main"); git("update-ref", "refs/remotes/origin/main", "HEAD"); story("branch-only")
    real_root, sp.ROOT = sp.ROOT, tmp
    try:
        check("main_story finds a story on main", (sp.main_story("on-main") or {}).get("date") == "2026-12-01")
        check("main_story ignores a story that is only on the branch", sp.main_story("branch-only") is None)
    finally:
        sp.ROOT = real_root

# ---- the Tuesday story waits for approval ----
with open(os.path.join(sp.ROOT, ".github", "workflows", "linkedin-tuesday.yml"), encoding="utf-8") as f:
    tuesday = f.read()
check("Tuesday job: no timer, and drafts only", "cron" not in tuesday and "schedule:" not in tuesday
      and "ARGS=(--draft)" in tuesday)

print(f"\n{'ALL PASS' if not fails else f'{fails} FAILED'}")
sys.exit(1 if fails else 0)
