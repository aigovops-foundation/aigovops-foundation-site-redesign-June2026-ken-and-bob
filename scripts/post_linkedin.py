#!/usr/bin/env python3
"""Post the Tuesday story's LinkedIn text through Postiz. Run by hand: no timer calls this any more.

Since 22 Dec 2026 the Tuesday LinkedIn post waits for Bob's approval and is scheduled with
scripts/social_post.py. The linkedin-tuesday workflow only makes a private draft.

    python3 scripts/post_linkedin.py            # PUBLISHES today's story now; needs Bob's yes
    python3 scripts/post_linkedin.py --draft    # creates a Postiz DRAFT instead (nothing reaches LinkedIn)
    python3 scripts/post_linkedin.py --date 2026-09-22 --draft

Reads: content/stories/*.md (front matter `date`, optional `hold: true`, optional `slug`), and the
text and picture rules of scripts/social_post.py (content/social/<slug>.linkedin.md wins over
content/drafts/<slug>.linkedin.md; the story's `image:` goes with it).
Needs: POSTIZ_API_KEY (repo secret) and POSTIZ_INTEGRATION_ID (repo variable or env; the channel
"Bob Rapp" on Postiz). Exit 2 when there is no story dated today — a quiet Tuesday, not a failure.
"""
import argparse, datetime as dt, json, os, sys, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import social_post  # noqa: E402  (shared Postiz code: picture upload, channel type)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None, help="YYYY-MM-DD (default: today, Pacific)")
    ap.add_argument("--draft", action="store_true", help="create a Postiz draft; never publishes")
    a = ap.parse_args()
    if a.date:
        day = dt.date.fromisoformat(a.date)
    else:
        # Pacific 'today' from UTC without a tz database: subtract 7h in summer, 8h in winter (close enough at 07:00)
        now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
        day = (now - dt.timedelta(hours=7)).date()
    meta = social_post.story_for_day(day)
    if not meta:
        print(f"post_linkedin: no story dated {day} (or it is held) — nothing to post")
        return 2
    key = os.environ.get("POSTIZ_API_KEY")
    integ = os.environ.get("POSTIZ_INTEGRATION_ID")
    if not key:
        print("post_linkedin: POSTIZ_API_KEY not set")
        return 1
    # the channel's own identifier (linkedin or linkedin-page) sets __type; the old fixed
    # "linkedin-page" was wrong for a personal channel, and the old empty image list sent no picture
    all_channels = social_post.list_channels(key)
    channels = [c for c in all_channels if integ and c["id"] == integ]
    if not channels:
        # after a move to another Postiz the saved id is gone: use the one LinkedIn channel there
        li = [c for c in all_channels if str(c.get("identifier", "")).startswith("linkedin")
              and not c.get("disabled")]
        if len(li) != 1:
            print(f"post_linkedin: no channel {integ or '(none set)'} and {len(li)} LinkedIn channels"
                  " in Postiz; set POSTIZ_INTEGRATION_ID")
            return 1
        channels = li
    posts, notes = social_post.plan(meta, channels)
    for n in notes:
        print("post_linkedin: note:", n)
    if not posts:
        return 1
    try:
        out = social_post.send(key, posts, "draft" if a.draft else "now")
    except urllib.error.HTTPError as e:
        print("post_linkedin: Postiz refused:", e.code, e.read().decode()[:500])
        return 1
    print(f"post_linkedin: {'draft created' if a.draft else 'posted'} — {meta['slug']} — "
          f"picture {posts[0]['picture'] or 'none'} — {json.dumps(out)[:300]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
