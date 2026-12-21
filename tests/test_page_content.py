"""Offline checks for the site's hand-written pages."""

from html import unescape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]


def page(route):
    return (ROOT / route.lstrip("/") / "index.html").read_text(encoding="utf-8")


def schema(html, kind):
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    matches = [obj for obj in map(json.loads, blocks) if obj.get("@type") == kind]
    assert len(matches) == 1
    return matches[0]


def test_faq_matches_the_visible_questions_and_answers():
    for route in ("/", "/post-desk/", "/security/"):
        html = page(route)
        main = html.split('<main id="main">')[1].split("</main>")[0]
        visible = " ".join(unescape(re.sub(r"<[^>]+>", " ", main)).split())
        questions = schema(html, "FAQPage")["mainEntity"]
        assert questions
        for question in questions:
            assert question["@type"] == "Question"
            answer = question["acceptedAnswer"]
            assert answer["@type"] == "Answer"
            assert question["name"] + " " + answer["text"] in visible, route


def test_breadcrumbs_lead_from_home_to_the_canonical_page():
    for route in ("/about/compare/", "/post-desk/", "/security/"):
        html = page(route)
        items = schema(html, "BreadcrumbList")["itemListElement"]
        assert len(items) >= 2
        assert urlsplit(items[0]["item"]).path == "/"
        assert urlsplit(items[-1]["item"]).path == route
        for position, item in enumerate(items, 1):
            assert item["position"] == position
            target = page(urlsplit(item["item"]).path)
            assert f'<link rel="canonical" href="{item["item"]}">' in target


def test_app_guide_and_static_actions_reach_the_portfolio():
    home = page("/")
    assert 'href="/about/compare/"' in home
    for html in (home, page("/about/compare/")):
        assert '<a class="btn btn-primary" href="/#products">' in html
        for target in re.findall(r'href="/#([^"]+)"', html):
            assert f'id="{target}"' in home
