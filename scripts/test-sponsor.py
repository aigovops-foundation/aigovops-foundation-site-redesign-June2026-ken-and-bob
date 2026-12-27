#!/usr/bin/env python3
"""Sponsor page contract against Bob's three-slide sponsorship deck."""
import html
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "sponsor.html").read_text()


def text(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


class SponsorPage(unittest.TestCase):
    def test_tiers_match_slide_three_in_order(self):
        expected = [
            ("Community", "$1,500", ["Placement at the event", "Placement on the livestream",
             "3-5 minutes to introduce company", "Three months in the weekly newsletter"]),
            ("Supporter", "$3,000", ["Everything in Community", "Branding on event page and materials",
             "Tagged in event posts", "Shout-out from the stage"]),
            ("Leader", "$5,000", ["Everything in Supporter", "Company representation on the panel."]),
            ("Title", "$10,000", ["Everything in Leader", "Keynote or moderator slot",
             '"Presented by" branding', "Curated dinner with select attendees after event"]),
        ]
        cards = re.findall(r'<article class="sponsor-tier".*?</article>', PAGE, re.S)
        self.assertEqual(len(cards), 4)
        for card, (name, price, benefits) in zip(cards, expected):
            self.assertEqual(text(re.search(r"<h3>(.*?)</h3>", card).group(1)), name)
            self.assertEqual(re.search(r'class="sponsor-price">(.*?)</p>', card).group(1), price)
            self.assertIn('<p class="sponsor-period">per event</p>', card)
            self.assertEqual([text(li) for li in re.findall(r"<li>(.*?)</li>", card)], benefits)
        self.assertNotIn("draft", text(PAGE).lower())

    def test_slide_one_and_reach_copy_is_verbatim(self):
        for copy in [
            "Sponsor the AIGovOps Foundation", "Reach the people building and buying AI governance",
            "Shipping trust without sacrificing velocity",
            "Founders in the room, enterprise leaders in the inbox",
            "Events average 15-200 registrations", "Nearly 500 unique attendees so far",
            "Substack Newsletter goes to 5,000+ unique subscribers",
            "LinkedIn Newsletter goes to 2,000+ Unique subscribers",
            "Luma calendar ~500 unique subscribers",
            "Self-reported title at registration, September to November 2026 events",
            "Mailing list contacts with a known title",
            "sourced and outreach contacts; Substack-only subscribers have no title recorded",
        ]:
            self.assertIn(copy, text(PAGE))

    def test_audience_charts_keep_categories_values_and_order(self):
        cards = re.findall(r'<article class="sponsor-audience">.*?</article>', PAGE, re.S)
        self.assertEqual(len(cards), 2)
        categories = ["Founder / C-suite / partner", "VP / director / head",
                      "Manager / lead / senior specialist", "Other"]
        for card, percentages in zip(cards, [[43, 10, 25, 22], [14, 25, 41, 20]]):
            self.assertEqual(re.findall(r"<dt>(.*?)</dt>", card), categories)
            self.assertEqual(re.findall(r"<dd>(.*?)</dd>", card), [f"{n}%" for n in percentages])

    def test_template_navigation_contact_and_sitemap(self):
        # Dec 2026: Sponsor left the front menu; the What we do page is the way in.
        self.assertRegex((ROOT / "what-we-do.html").read_text(),
                         r'<a class="wwd-link" href="sponsor\.html"[^>]*>Sponsor an event</a>')
        self.assertIn('<a href="what-we-do.html">What we do</a>', PAGE)
        self.assertIn('href="mailto:bob.rapp@aigovops.community?subject=Foundation%20sponsorship"', PAGE)
        self.assertIn("Sponsor: Contact", PAGE)
        for asset in ["css/style.css", "css/garden.css", "css/wren-cafe.css", "/fonts/fonts.css", "js/main.js"]:
            self.assertIn(asset + "?v=20261119a", PAGE)
        self.assertEqual(PAGE.count('<main id="main-content">'), 1)
        self.assertEqual(len(re.findall(r"<h1[ >]", PAGE)), 1)
        self.assertIn('href="#main-content" class="skip-link"', PAGE)
        footer = re.search(r"<footer.*?</footer>", PAGE, re.S).group(0)
        self.assertEqual(footer, re.search(r"<footer.*?</footer>", (ROOT / "beacon.html").read_text(), re.S).group(0))
        urls = [n.text for n in ET.parse(ROOT / "sitemap.xml").iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        self.assertEqual(urls.count("https://www.aigovops-foundation.com/sponsor.html"), 1)

    def test_links_assets_and_fragment_targets_exist(self):
        ids = re.findall(r'\bid="([^"]+)"', PAGE)
        self.assertEqual(len(ids), len(set(ids)))
        for value in re.findall(r'(?:href|src)="([^"]+)"', PAGE):
            target = urlsplit(html.unescape(value))
            if target.scheme or target.netloc:
                continue
            if target.path:
                self.assertTrue((ROOT / unquote(target.path).lstrip("/")).is_file(), value)
            if target.fragment and not target.path:
                self.assertIn(target.fragment, ids)
        self.assertNotRegex(text(PAGE), r"\b(?:TODO|TBD|Lorem ipsum|placeholder)\b")


if __name__ == "__main__":
    unittest.main()
