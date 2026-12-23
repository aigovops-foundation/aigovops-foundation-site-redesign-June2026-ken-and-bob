# content/social — hand-written social posts

One file per story and network, read by `scripts/social_post.py` (and
`scripts/post_linkedin.py`). Nothing here is generated, so nothing here is pruned.

    content/social/<slug>.linkedin.md   used for LinkedIn, and for any other channel it fits
    content/social/<slug>.x.md          a short version for X (280 characters), .bluesky.md (300) …

Without a file here, the generated `content/drafts/<slug>.linkedin.md` is used.

Optional front matter picks the picture (a file in this repo, by its site path):

    ---
    image: /images/blog/holiday-poster-2026-linkedin.jpg
    ---
    The post text…

Without it, the story's own `image:` goes with the post. A file here never publishes anything by
itself: a new story makes Postiz drafts, and a post goes public only when someone runs the
`social-post` workflow with mode `publish` and the exact channel ids.

## Posts that wait for approval, one at a time

A post that is one angle of a story has its own name, one file per network, and names its story:

    content/social/2027w01-case.linkedin.md
    ---
    story: the-test-that-came-back-clean
    image: /images/social/2027w01-case.jpg
    alt: Hands on laptops around a shared table.
    ---
    The post text, with its footer…

1. `python3 scripts/social_post.py review --slug 2027w01-case --at 2027-01-04T08:00-08:00` prints the full
   text, the picture, anything that stops it, and an approval code for each network. It calls nothing and
   reads uncommitted files. **This repo is public, so commit a post only after Bob has approved it.**
2. Bob approves that one post, for that network and time.
3. Run the `social-post` workflow on the branch that holds the file: mode `schedule`, the slug, one channel
   id, the same time, and the code. Without the code it shows the plan and sends nothing.

The code covers the text, picture, picture description, network and time. Change any of them and the post
needs a new approval. Scheduling only adds: it refuses a time that is taken and reads the calendar back.
If the same text is already there it adds nothing and stops with an error, because the calendar can't show
whether that copy has the approved picture. The story has to be on `main`, dated no later than the post.

**If a story is held or moved after its posts are scheduled, remove those posts in Postiz in the same step.**
Postiz publishes on its own clock and does not see `hold: true`. `schedule` prints the id of each post it adds
and never removes one, so this is a person's step.

The Tuesday LinkedIn post follows the same steps. Start from the story's generated
`content/drafts/<slug>.linkedin.md`, save it under its own name with `story:` and the footer, and review it.
No timer posts it.

Every post ends with the footer Bob set on 22 December 2026: made with the help of AI,
aigovops-foundation.com and luma.com/aigovops. `schedule` refuses a post without it.
