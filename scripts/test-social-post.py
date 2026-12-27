#!/usr/bin/env python3
"""Offline tests for scripts/social_post.py. No network: Postiz is faked."""
import datetime as dt, io, json, os, subprocess, sys, tempfile, contextlib, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import social_post as sp  # noqa: E402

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

# ---- a whole week under one code. Same faked Postiz calendar. ----
TAG = ("\n\nPlease join our events each month, in person or remote: https://luma.com/aigovops\n"
       "Library: https://www.aigovops-foundation.com/library.html\nMade with the help of AI and checked by a person.")
SAMPLE = {"hi": "एआई को किसने जाँचा और क्या मिला", "ja": "だれがたしかめましたか、なにがわかりましたか", "zh": "谁检查了这个系统，他们发现了什么问题",
          "ar": "من فحص هذا النظام وماذا وجد فيه", "fr": "Demandez qui a mesuré votre outil et ce qui est dans les résultats pour vous"}
CASE = "/cases/vh-001.html"

def weekly(slug, lang="hi", body=None, network="linkedin", source=CASE, checked="2027-01-03", extra="", tag=TAG):
    text = body or f"A case for {slug}. [1]\n\n{SAMPLE[lang]}\n\n[1] The ruling, 2024: https://example.org/ruling"
    with open(os.path.join(sp.SOCIAL, f"{slug}.{network}.md"), "w", encoding="utf-8") as f:
        f.write(f"---\nsource: {source}\nlang: {lang}\nchecked: {checked}\n{extra}---\n{text}{tag}")

def week_file(*rows):
    with open(os.path.join(sp.SOCIAL, "w9.week.json"), "w") as f:
        json.dump({"posts": [{"slug": s, "at": at, "networks": nets} for s, at, nets in rows]}, f)

def week(approved="", now=NOW):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        try:
            rc = sp.schedule_week("k", WCH, "w9", approved, now=now)
        except SystemExit as e:
            print(e); rc = 1
    return rc, out.getvalue()

def stopped(name, says, approved="", now=NOW):
    n = len(writes)
    rc, out = week(approved, now)
    check(name, rc == 1 and says in out and "nothing was scheduled" in out and len(writes) == n)

WCH = [CH[0], {"id": "bs1", "identifier": "bluesky", "name": "Bluesky"}]
MON, TUE = ("mon", AT, ["linkedin", "bluesky"]), ("tue", "2027-01-05T08:00-08:00", ["linkedin"])
THREAD = f"Short. [1]\n<!-- next -->\n{SAMPLE['hi']}\n<!-- next -->\n[1] The ruling: https://example.org/r"
WHOLE = THREAD.replace("\n<!-- next -->\n", "\n\n")
real_page, real_event = sp.main_page, sp.next_event
pages = {CASE}
sp.main_page = lambda p: p in pages
sp.main_story = lambda slug: None
sp.next_event = lambda: dt.datetime(2027, 1, 13, tzinfo=dt.timezone.utc)
urllib.request.urlopen = fake_postiz
calendar.clear(); writes.clear()
with tempfile.TemporaryDirectory() as tmp:
    sp.SOCIAL, sp.API = tmp, "https://social.aigovops-foundation.com/api/public/v1"
    try:
        def good():
            weekly("mon", body=WHOLE); weekly("mon", network="bluesky", body=THREAD, tag="\n<!-- next -->" + TAG); weekly("tue", "fr")
            week_file(MON, TUE)
        good()
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = sp.review_week("w9", now=NOW)
        code = sp.week_code(sp.load_week("w9"))
        check("review-week shows every post and one code, and calls nothing",
              rc == 0 and code in out.getvalue() and out.getvalue().count("===") == 3 and not writes)
        for lang in SAMPLE:
            weekly("tue", lang)
            check(f"second language is recognised: {lang}", not sp.week_problems(sp.load_post("tue", "linkedin")))
        weekly("tue", "ja", body=f"Only English here. [1]\n\n[1] Source: https://example.org/a")
        stopped("a post without its second language stops the week", "no Japanese text")
        weekly("tue", "zh", body=f"Mixed. [1]\n{SAMPLE['zh']}{SAMPLE['ja']}\n[1] Source: https://example.org/a")
        stopped("Japanese marked as Chinese is refused", "Japanese letters")
        weekly("tue", body=f"A claim. [2]\n{SAMPLE['hi']}\n[1] Source: https://example.org/a")
        rc, out = week()
        check("a missing source and an uncited one are both named", "link for [2]" in out and "[1] is listed but never" in out)
        weekly("tue", body=f"A claim with nothing behind it.\n{SAMPLE['hi']}")
        stopped("a post with no source is refused", "no numbered source")
        weekly("tue", body=f"What would you ask?\n{SAMPLE['hi']}", extra="facts: none\n")
        check("a post marked as stating no facts needs no source", week()[0] == 0)
        weekly("tue", tag=FOOT)
        stopped("the closing tag needs the invitation and the library", "library.html")
        weekly("tue", checked="2026-12-28")
        stopped("a fact check older than seven days is refused", "within 7 days")
        weekly("tue", checked="soon")
        stopped("a fact check without a date is refused", "YYYY-MM-DD")
        weekly("tue", source="/cases/../secret.html")
        stopped("a source outside the site's pages is refused", "has to be a page")
        weekly("tue", source="/cases/vh-002.html")
        stopped("a page that is not on main is refused", "not found on main")
        weekly("tue", body=THREAD)
        stopped("a LinkedIn post can't be a thread", "can't be split")
        good()
        weekly("mon", network="bluesky", body=THREAD + "x" * 300)
        stopped("a thread part over the limit is refused", "part 3 is")
        good()
        weekly("mon", network="bluesky", body=THREAD.replace("Short", "Brief"), tag="\n<!-- next -->" + TAG)
        stopped("a Bluesky copy with other words than LinkedIn is refused", "not the same post as on LinkedIn")
        long = "First point here. " * 30 + "It ends. [1]"
        weekly("tue", "zh", body=f"{long}\n\n中文\n{'这是一个很长的句子，用来检查。' * 30}\n\n[1] Source: https://example.org/a")
        with contextlib.redirect_stdout(io.StringIO()):
            sp.split("tue")
        for net in sp.COPIES:
            post = sp.load_post("tue", net)
            pieces = sp.parts(post["text"])
            check(f"split keeps every word and fits {net}", not sp.week_problems(post) and len(pieces) > 3
                  and all(0 < len(p) <= sp.LIMITS[net] for p in pieces))
            check(f"split starts the second language and the closing tag on new parts: {net}",
                  any(p.startswith("中文") for p in pieces) and any(sp.INVITE.search(p.split("\n")[0]) for p in pieces))
            check(f"split keeps a source number with its sentence: {net}", not any(p.startswith("[1]\n") or p == "[1]" for p in pieces))
        good()
        week_file(MON, ("tue", AT, ["linkedin"]))
        stopped("two posts for one time are refused", "same network and time")
        week_file(MON, ("tue", "2027-01-06T08:00-08:00", ["linkedin"]))
        check("a day with no LinkedIn post is pointed out", "no LinkedIn post on 2027-01-05" in week()[1])
        good()
        sp.next_event = lambda: None
        stopped("no upcoming event stops the week", "no upcoming event")
        sp.next_event = lambda: dt.datetime(2027, 1, 13, tzinfo=dt.timezone.utc)
        rc, out = week()
        check("a week without approval sends nothing and shows the code", rc == 0 and code in out and not writes)
        stopped("a wrong week code is refused", "not the ones that were approved", approved="0" * 12)
        calendar.append({"id": "old", "state": "QUEUE", "publishDate": "2027-01-05T16:00:00.000Z",
                         "content": "Something else", "integration": {"id": "li1"}})
        stopped("a taken time stops the whole week before anything is sent", "already has that time", approved=code)
        calendar.clear()
        rc, out = week(code)
        sent = [json.loads(w[2]) for w in writes]
        check("an approved week is scheduled, each post once at its own time",
              rc == 0 and sorted((b["posts"][0]["integration"]["id"], b["date"]) for b in sent) ==
              [("bs1", "2027-01-04T16:00:00.000Z"), ("li1", "2027-01-04T16:00:00.000Z"), ("li1", "2027-01-05T16:00:00.000Z")])
        thread = next(b for b in sent if b["posts"][0]["integration"]["id"] == "bs1")["posts"][0]["value"]
        check("a thread goes out as separate parts without the marker",
              len(thread) == 4 and thread[0]["content"] == "Short. [1]" and "next" not in json.dumps(thread))
        n = len(writes)
        calendar[:] = [p for p in calendar if p["publishDate"].startswith("2027-01-04")]
        rc, out = week(code)
        check("after a partial run, only the missing post is added", len(writes) == n + 1 and "1 scheduled, 2 already" in out)

        # Monday is out by the time the run is repeated: it is recognised, and only Tuesday is added
        calendar[:] = [{**p, "state": "PUBLISHED"} for p in calendar if p["publishDate"].startswith("2027-01-04")]
        n = len(writes)
        late = dt.datetime(2027, 1, 4, 18, tzinfo=dt.timezone.utc)
        rc, out = week(code, now=late)
        check("a repeat run after Monday went out still adds Tuesday", len(writes) == n + 1 and "1 scheduled, 2 already" in out)
        calendar.clear()
        stopped("a past post that never reached Postiz stops the week", "Postiz has no copy", approved=code, now=late)
        week_file(MON, TUE, ("wed", "2027-01-06T08:00-08:00", ["linkedin"]))
        with open(os.path.join(tmp, "tue.linkedin.md")) as a, open(os.path.join(tmp, "wed.linkedin.md"), "w") as b:
            b.write(a.read())
        stopped("the same text twice in one week is refused before anything is sent", "same text on this network")
        week_file(MON, TUE)
        calendar.append({"id": "far", "state": "PUBLISHED", "publishDate": "2026-12-20T16:00:00.000Z", "content":
                         sp.load_post("tue", "linkedin")["text"], "integration": {"id": "li1"}})
        stopped("a text that already went out on another day is refused", "already has this text", approved=code)
        calendar[:] = [{"id": "opener", "state": "PUBLISHED", "publishDate": "2026-12-28T16:00:00.000Z",
                        "content": "Short. [1]", "integration": {"id": "bs1"}}]
        rc, out = week(code)
        check("an older thread with the same opening does not block a new one", rc == 0 and "3 scheduled, 0 already" in out)
        calendar[0]["state"] = "ERROR"; calendar[1:] = []; calendar[0]["publishDate"] = "2027-01-04T16:00:00.000Z"
        stopped("a failed copy at the same time is reported, not sent again", "ERROR", approved=code)

        def daily(*rows, at="2027-01-05T18:07:00+00:00"):
            calendar[:] = [{"id": str(i), "state": st, "publishDate": d, "content": "", "integration": {"id": ch}}
                           for i, (st, d, ch) in enumerate(rows)]
            with contextlib.redirect_stdout(io.StringIO()) as out:
                rc = sp.check("k", [*WCH, {"id": "ma1", "identifier": "mastodon"}], now=dt.datetime.fromisoformat(at))
            return rc, out.getvalue()
        T1, T2 = "2027-01-05T16:00:00.000Z", "2027-01-06T16:00:00.000Z"
        n = len(writes)
        OTHERS = [(st, d, ch) for ch in ("bs1", "ma1") for st, d in (("PUBLISHED", T1), ("QUEUE", T2))]
        check("daily check passes when today is out and tomorrow is queued on all three networks",
              daily(("PUBLISHED", T1, "li1"), ("QUEUE", T2, "li1"), *OTHERS)[0] == 0)
        check("daily check: another network's post doesn't count for LinkedIn",
              "no linkedin post went out" in daily(("QUEUE", T2, "li1"), *OTHERS)[1])
        check("daily check: a missing Mastodon post is a problem",
              "no mastodon post went out" in daily(("PUBLISHED", T1, "li1"), ("QUEUE", T2, "li1"), *OTHERS[:2])[1])
        rc, out = daily(("PUBLISHED", T1, "li1"), ("QUEUE", T2, "li1"), ("ERROR", T1, "li1"), *OTHERS)
        check("daily check: a failed post is a problem", rc == 1 and out.count("failed") == 1)
        check("daily check: an overdue post is a problem", "overdue" in daily(("QUEUE", T1, "li1"), ("QUEUE", T2, "li1"), *OTHERS)[1])
        check("daily check: an empty tomorrow is a problem",
              "nothing is scheduled on linkedin for tomorrow" in daily(("PUBLISHED", T1, "li1"), *OTHERS)[1])
        check("daily check never writes", len(writes) == n)
    finally:
        sp.SOCIAL, sp.API, sp.main_story = real_social, real_api, real_main
        sp.main_page, sp.next_event = real_page, real_event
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

# ---- a push makes drafts for stories, also ones that cite a `source:`, but not for approved-post files ----
with open(os.path.join(sp.ROOT, ".github", "workflows", "social-post.yml"), encoding="utf-8") as f:
    loop = next(line for line in f if "while read -r f" in line)
loop = loop[loop.index("while read"):loop.index("; done") + 6]
with tempfile.TemporaryDirectory() as tmp:
    names = ["content/stories/2027-01-05-a-story.md", "content/social/a-story.linkedin.md", "content/social/w1-mon.linkedin.md"]
    for name, head in zip(names, ["source: https://example.org/r", "image: /a.jpg", "source: /cases/vh-001.html"]):
        os.makedirs(os.path.dirname(os.path.join(tmp, name)), exist_ok=True)
        with open(os.path.join(tmp, name), "w") as f:
            f.write(f"---\n{head}\n---\ntext\n")
    kept = subprocess.run(["bash", "-c", loop], input="\n".join(names) + "\n", capture_output=True, text=True, cwd=tmp)
check("a push drafts a story that cites a source, and skips an approved-post file", kept.stdout.split() == names[:2])

print(f"\n{'ALL PASS' if not fails else f'{fails} FAILED'}")
sys.exit(1 if fails else 0)
