"""Offline checks for the site's hand-written pages."""

from html import unescape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
SITE = "https://kerrandcompanyholdings.com"
GUIDES = ("/guides/", "/guides/pay-once-desktop-apps/", "/guides/three-computer-licence/")
LEGAL_MIRRORS = ("/legal/crisp/", "/legal/outlier/", "/legal/check-engine/")


def page(route):
    return (ROOT / route.lstrip("/") / "index.html").read_text(encoding="utf-8")


def schema_blocks(html):
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    return [json.loads(block) for block in blocks]


def schema(html, kind):
    matches = [obj for obj in schema_blocks(html) if obj.get("@type") == kind]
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
    for route in ("/about/compare/", "/post-desk/", "/security/", *GUIDES):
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
    assert home.count('href="/#products">Try an app for free') == 2
    for html in (home, page("/about/compare/")):
        assert '<a class="btn btn-primary" href="/#products">' in html
        for target in re.findall(r'href="/#([^"]+)"', html):
            assert f'id="{target}"' in home


def test_guides_and_legal_mirrors_are_indexable_and_in_sitemap():
    sitemap = ElementTree.parse(ROOT / "sitemap.xml")
    urls = [loc.text for loc in sitemap.findall("{*}url/{*}loc")]

    for route in (*GUIDES, *LEGAL_MIRRORS):
        url = SITE + route
        html = page(route)
        assert urls.count(url) == 1
        assert f'<link rel="canonical" href="{url}">' in html
        assert '<meta name="robots" content="index,follow">' in html


def test_guides_are_linked_from_home_and_share_its_publisher():
    home = page("/")
    graph = next(block["@graph"] for block in schema_blocks(home) if "@graph" in block)
    organization = next(node for node in graph if node["@id"] == SITE + "/#organization")
    assert organization["@type"] == ["Organization", "ProfessionalService"]

    for route in GUIDES:
        assert f'href="{route}"' in home
        if route != "/guides/":
            assert f'href="{route}"' in page("/guides/")
        kind = "CollectionPage" if route == "/guides/" else "WebPage"
        publisher = schema(page(route), kind)["publisher"]
        assert publisher["@id"] == organization["@id"]
        assert all(value == organization[key] for key, value in publisher.items())
