# content/social — hand-written social posts

One file per story and network, read by `scripts/social_post.py` (and the Tuesday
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
