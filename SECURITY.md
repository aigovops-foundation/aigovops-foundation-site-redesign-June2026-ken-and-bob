# Security

## Reporting a problem

Email both founders, and please don't open a public issue or pull request for it:

- Bob Rapp: `bob.rapp@aigovops.community`
- Ken Johnston: `ken.johnston@aigovops.community`

Say what you found, where (a URL or a file), and how to reproduce it. We acknowledge within
48 hours and aim to patch high-severity issues within 14 days. The same contacts and timings
are in [docs/security/SECURITY.md](docs/security/SECURITY.md) §8.

## What this repository covers

The public site at <https://www.aigovops-foundation.com>: static HTML, CSS and vanilla JS on
GitHub Pages, the content pipeline (`scripts/build_content.py`, `.github/workflows/publish-content.yml`),
and the learning pages under `learning/`.

Two things on those pages touch personal data, and both run **outside** this repository:

- **Wren's chat and voice memos** are served by the Foundation's Omni API at
  `community.aigovops-foundation.com`, a separate repository. Voice memos are deleted after
  14 days, and a visitor can delete theirs at once. See [privacy.html](privacy.html).
- **Donations** go through a Stripe Payment Link. Card data never reaches the Foundation.

Report problems with either to the same two addresses.

## What is already in place

- **Content Security Policy** on the site's pages, apart from redirect stubs and design mockups.
  `scripts/test-csp.sh` checks that each page's policy allows every external script it loads.
- **Hostile third-party text:** feed text is stripped of markup in `scripts/fetch_posts.py`
  and escaped (`esc()`, `safeHref()`) in `js/main.js`. Guards: `scripts/test-fetch-sanitise.py`
  and `scripts/test-xss.js`.
- **A bounded publish job:** the unattended job that commits to `main` declares its outputs and
  fails on anything else. Guard: `scripts/test-publish-contract.py`.
- **Pinned actions:** workflow actions are pinned to commit SHAs.
- **No secrets in the repository.** They live in GitHub Actions secrets. See the rotation table in
  [docs/security/SECURITY.md](docs/security/SECURITY.md) §2.
- **Cookieless analytics** (Plausible), with no consent banner needed.
