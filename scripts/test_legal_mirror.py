#!/usr/bin/env python3
"""Offline checks with a streaming text oracle independent of the builder tree."""

import difflib
from collections import Counter
from contextlib import redirect_stderr
import hashlib
from html.parser import HTMLParser
import io
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
import legal_mirror as mirror


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "data/legal-sources-2026-11-11"
HASHES = {
    "checkengine-legal-index.html": "51b059552c9bf6010c00b4c0ff1acdb312455b6cee14cd20f7077d1a35928012",
    "checkengine-privacy.html": "90ecec5962d3ff79b5174aee5070154432369fb7b7ef0397db6a9dc02e9e1011",
    "checkengine-refunds.html": "8b5f48dfc5de440bd4220413cb95c049f9acb24eb668e619e4605fdf8503ff74",
    "checkengine-terms.html": "0eaa38f0910eef7f1a26de262a71787b5c0d1b8243db2d94aad39fe109eb21e8",
    "crisp-legal-index.html": "5ebeb8579e75c6b7fdac390ccb1f329808542536caf6da8baa86a80f76da0e04",
    "crisp-privacy.html": "35bcc945087f14f60c3ee721cae66bb3354407fdfa76a5495a4ea3d8a52f1527",
    "crisp-refunds.html": "a48fc22436bdf9f94213390e9475d79e6f38ceef3f1ceb2fbfab595eaf6b0431",
    "crisp-terms.html": "c725d1b2df4a649da4e4a63172ca7850266d97ec4f3ef1f8710b2b27d6128d57",
    "outlier-privacy.html": "b4f0f5d606463260288d1eeb2ab27a7c5b35c1f55f535581a62806c90b4d9b15",
    "outlier-terms.html": "caea72ef8361baea109d26343dc707acfda96cc2c718d2bb87a2f1a4a28bfaca",
    "read-at.txt": "5896384a4043850987a238f917e5ef44a602273c894052bf340295428326ab7e",
}
# 21 Nov 2026: every mirrored document was read again (the 11 Nov copies stay as evidence).
EVIDENCE_21 = ROOT / "data/legal-sources-2026-11-21"
HASHES_21 = {
    "checkengine-privacy.html": "53e8c04f99475c02778505ceaf1461f3d5ffa1cffc334f9b77ac9bf43dbddb30",
    "checkengine-refunds.html": "23fef2f7994e7b1cac9d7b268893fabb6ae5162b9aa4abe3ef3170eb7b49cc8b",
    "checkengine-terms.html": "519d2c8bad9bde5d76b4f80d3224c15ff8ea1a315c2b8c7e68e1cbdd269aadfd",
    "crisp-privacy.html": "861a60ed8199955828cecb08ba38b9ad142bffd714a3c9b01ecff4f4e6ec4cbe",
    "crisp-refunds.html": "26d5abfd56d911a9cab80ec1f5ddbaf52280184b3a5f55c5e82043c5089a044f",
    "crisp-terms.html": "cb813c1c9fc6eb41043207bb1f1538607a907f88e9ab8e747d4161e4c4e5b520",
    "outlier-privacy.html": "6f3651b96986195ec963208c52d441f769858667aa7f37745e8364723d8f494f",
    "outlier-terms.html": "5ae279fbe5c894ab42aa8acb6bed6b2987c433b9d9fadf3297e0c008b2752b7f",
    "read-at.txt": "beef6163d5417fbec9d395fb2c9fd79e994e9dc3ffff4ad199035943b36a3202",
}
# 21 Nov 2026 22:58Z: outlier.host's privacy page changed (Research and web search), read again on its own.
EVIDENCE_21B = ROOT / "data/legal-sources-2026-11-21b"
HASHES_21B = {
    "outlier-privacy.html": "22224ffdf293861497f6ca2ff65dd431a55d3b536e12de5ce0499459ff5def7e",
    "read-at.txt": "114907e296e995a2981872173870e44126d2d707103d50d3a1f238f5175ad5a5",
}
# 22 Nov 2026 22:15Z: crispvideo.app's privacy page changed (offline line, the anonymous counts), read again on its own.
EVIDENCE_22 = ROOT / "data/legal-sources-2026-11-22"
HASHES_22 = {
    "crisp-privacy.html": "76cd6c7b8cdd09f592643de6f350d80ca4f52b83de82944d4ad1d9ca59dd68d4",
    "read-at.txt": "991b63e600caa8f1913cc6bbd61299324c50f129bb7f02beea841ee195c08c7b",
}
# 22 Nov 2026 23:27Z: checkengineseo.com's terms, privacy and refunds changed (support@checkengineseo.com), read again.
EVIDENCE_22B = ROOT / "data/legal-sources-2026-11-22b"
HASHES_22B = {
    "checkengine-privacy.html": "63764617eb7256a24f3d5896cf9b2d45dec693defb2e685ba55588da5c717ec3",
    "checkengine-refunds.html": "45293b0702b3fb63af7e2334602e639d390a4633382503a235b79fdbe8053b8f",
    "checkengine-terms.html": "6341c96c2e1f7d8fa0a41000c8618a4a69fc2b40df238c234639895708003329",
    "read-at.txt": "272465b60e11e1c6c2f320f5bdde16c1bcc3aca03fe28c7dd5f9aff2ec58e0ed",
}
# 3 Dec 2026 09:11Z: checkengineseo.com's terms, privacy and refunds changed (the sale line ended, US spelling), read again.
EVIDENCE_1203 = ROOT / "data/legal-sources-2026-12-03"
HASHES_1203 = {
    "checkengine-privacy.html": "fdf90e0f602f8a4b945291dcbd44ad38b74c95dc017ffd3a6c0566ef72d67aa5",
    "checkengine-refunds.html": "f8b7b92ff5ff520ce474c11eb70a899bebb2bfc412500bccbd0eda98b5282405",
    "checkengine-terms.html": "674769258449fcde6d7b384284896b7cdd76d679fa1873fbb898f6c8620f97c4",
    "read-at.txt": "4400b97313a9382f60e7b482941bc296d8d97fe067a0239be54831f73fe51882",
}
# 22 Dec 2026 08:06Z: all eight pages had changed; read again (the older copies stay as evidence).
EVIDENCE_1222 = ROOT / "data/legal-sources-2026-12-22"
HASHES_1222 = {
    "checkengine-privacy.html": "499ebb69fbbfe2e5c528dc4dcfadab2c4a6b76ce89d9cbe6a66c3bbd11b1f8e1",
    "checkengine-refunds.html": "047572efc96dcf8b8308673772acd1b0dd070a2b4361f0fa2a3ec454ebb5801c",
    "checkengine-terms.html": "a1c849f82f7bd4fef1e5ab9f6f23b3dfecfb797a5cf50663e8b999395ac6d54f",
    "crisp-privacy.html": "e5e4a03317a8b2586fb456208e4fb80eb215b60e48433463eb074c6bb32e106f",
    "crisp-refunds.html": "eb79d0e8f4cc41f6684db54f84fd3325f2153ae8483d605bda3211782c221546",
    "crisp-terms.html": "751a8e061d44138912d6032b45d7656b58865685dde39e5fd9fca85c5c562233",
    "outlier-privacy.html": "9fa5a9e883affb82ff93e3b59b8d000d6f3b68e8b24b84fc0374fb9072ccd125",
    "outlier-terms.html": "17640a330426bcf7d24b5ee4a6c7f5f0fe3f0b0a5a822cc697fe55ea8f010166",
    "read-at.txt": "98fcceb35fd1f34fb8f0748c7cd6311ad01da21bb136c3ec2036579b32f9714d",
}
# 2026-12-22T11:14:57Z: Outlier's terms and privacy, Check Engine's terms and refunds changed again.
EVIDENCE_1222B = ROOT / "data/legal-sources-2026-12-22b"
HASHES_1222B = {
    "checkengine-refunds.html": "31226c34c80995c0c470428417de55635815371240b8a0bef3a3428a8059fcae",
    "checkengine-terms.html": "586aaf5ce1f21bec7095402c3a9f930e82ad777f1f5ca71e70d451062a8a69f4",
    "outlier-privacy.html": "2601109feb99ea63a6857ccc59d57ddbf5703088409f4497b04df6fa55ea457e",
    "outlier-terms.html": "e6e2be0a36d643407cbf272b70f516e3ab7e244f85c6fc6045bb96bbbffeefd5",
    "read-at.txt": "5ece2bfaa212900f00819fd94ecfaac5f1f4a6703f7fcac8a24a23568fb2d5ec",
}
WINDOWS = {
    EVIDENCE: "read between 11 November 2026 at 13:59:48 UTC and 11 November 2026 at 14:00:17 UTC",
    EVIDENCE_21: "read between 21 November 2026 at 21:05:12 UTC and 21 November 2026 at 21:05:14 UTC",
    EVIDENCE_21B: "read between 21 November 2026 at 22:58:52 UTC and 21 November 2026 at 22:58:53 UTC",
    EVIDENCE_22: "read between 22 November 2026 at 22:15:22 UTC and 22 November 2026 at 22:15:22 UTC",
    EVIDENCE_22B: "read between 22 November 2026 at 23:27:49 UTC and 22 November 2026 at 23:27:49 UTC",
    EVIDENCE_1203: "read between 3 December 2026 at 09:11:35 UTC and 3 December 2026 at 09:11:35 UTC",
    EVIDENCE_1222: "read between 22 December 2026 at 08:06:11 UTC and 22 December 2026 at 08:06:12 UTC",
    EVIDENCE_1222B: "read between 22 December 2026 at 11:14:57 UTC and 22 December 2026 at 11:14:59 UTC",
}


def evidence(filename):
    if filename in HASHES_1222B:
        return EVIDENCE_1222B
    if filename in HASHES_1222:
        return EVIDENCE_1222
    if filename == "outlier-privacy.html":
        return EVIDENCE_21B
    if filename == "crisp-privacy.html":
        return EVIDENCE_22
    if filename in HASHES_1203:
        return EVIDENCE_1203
    if filename in HASHES_22B:
        return EVIDENCE_22B
    return EVIDENCE_21 if filename in HASHES_21 else EVIDENCE
# Independent domain list: other Kerr sites and worker hosts require nofollow.
DOMAINS = {
    "crispvideo.app", "outlier.host", "checkengineseo.com", "docketseo.app",
    "matthewkerr.dev", "builtbykerr.com",
    "adplaybook.app", "kerrco.workers.dev", "bedsidereader.com", "studytin.com", "gridhound.app",
    "grammarnest.com", "cardlifeboat.com", "counttwice.app", "mindtheminutes.com", "stitchograph.com",
    "bookbreaker.bet", "cookbookgoat.com", "pictureoutliner.com", "neverexpireqr.app", "chatterjabber.com",
    "cuelantern.com", "billloft.com", "filetranslator.app", "voicesweep.com",
}
SOURCE_FILES = {
    "crisp": ["crisp-terms.html", "crisp-privacy.html", "crisp-refunds.html"],
    "outlier": ["outlier-terms.html", "outlier-privacy.html"],
    "check-engine": ["checkengine-terms.html", "checkengine-privacy.html", "checkengine-refunds.html"],
}
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
BLOCK = set((
    "html body main article section div p h1 h2 h3 h4 h5 h6 ul ol li dl dt dd "
    "table caption thead tbody tfoot tr th td pre blockquote br hr header footer nav aside"
).split())
STRUCTURE = set("h1 h2 h3 h4 h5 h6 p ul ol li dl dt dd table caption colgroup col thead tbody tfoot tr th td".split())


class Audit(HTMLParser):
    """Read visible text, links and structure, optionally within one saved section."""

    def __init__(self, html, source=False, filename=None, authored=False, attribution=False):
        super().__init__(convert_charrefs=True)
        self.source = source
        self.filename = filename
        self.authored = authored
        self.attribution = attribution
        self.stack = []
        self.parts = []
        self.links = []
        self.structure = []
        self.elements = []
        self.feed(html)
        self.close()
        self.text = " ".join("".join(self.parts).split())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set(attrs.get("class", "").split())
        parent = self.stack[-1] if self.stack else None
        skipped = bool(parent and parent[2])
        skipped |= tag in {"head", "script", "style", "svg", "form", "button", "img", "picture", "input", "select", "textarea", "iframe"}
        skipped |= "hidden" in attrs or attrs.get("aria-hidden") == "true"
        if self.source:
            skipped |= tag in {"header", "footer", "nav"}
            # Only the identified product navigation and sales/subscription chrome.
            skipped |= bool(classes & {"crumb", "back", "pbox", "cta", "sublist", "foot", "offer-slot"})
            skipped |= "data-founding" in attrs
        if self.authored:
            skipped |= "mirrored-text" in classes
        section = attrs.get("data-source") or (parent[4] if parent else None)
        selected = bool(parent and parent[3])
        if self.filename:
            marker = "source" if self.attribution else "mirrored-text"
            selected |= marker in classes and section == self.filename
        else:
            selected = True
        state = (tag, attrs, skipped, selected, section)
        if tag not in VOID:
            self.stack.append(state)
        if not skipped and selected:
            self.elements.append((tag, attrs))
            if tag in BLOCK:
                self.parts.append(" ")
            if tag in STRUCTURE:
                self.structure.append(tag)
            if tag == "a":
                self.links.append(attrs)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                _, _, skipped, selected, _ = self.stack[index]
                if not skipped and selected and tag in BLOCK:
                    self.parts.append(" ")
                del self.stack[index:]
                break

    def handle_data(self, data):
        if self.stack and not self.stack[-1][2] and self.stack[-1][3]:
            self.parts.append(data)


def is_kerr(href, base=mirror.SITE):
    if href.lower().startswith("mailto:"):
        return False
    host = (urlsplit(urljoin(base, href)).hostname or "").lower().rstrip(".")
    return any(host == domain or host.endswith("." + domain) for domain in DOMAINS)


def assert_words(case, expected, actual, label):
    if expected != actual:
        diff = "\n".join(difflib.unified_diff(
            expected.split(), actual.split(), fromfile=label + " source",
            tofile=label + " mirror", lineterm="",
        ))
        case.fail("Visible text differs:\n" + diff)


class LegalMirrors(unittest.TestCase):
    def test_evidence_unchanged(self):
        for folder, hashes in [(EVIDENCE, HASHES), (EVIDENCE_21, HASHES_21), (EVIDENCE_21B, HASHES_21B), (EVIDENCE_22, HASHES_22), (EVIDENCE_22B, HASHES_22B), (EVIDENCE_1203, HASHES_1203), (EVIDENCE_1222, HASHES_1222), (EVIDENCE_1222B, HASHES_1222B)]:
            self.assertEqual({p.name for p in folder.iterdir()}, set(hashes))
            for filename, digest in hashes.items():
                with self.subTest(folder=folder.name, source=filename):
                    self.assertEqual(hashlib.sha256((folder / filename).read_bytes()).hexdigest(), digest)

    def test_words_structure_links_and_provenance(self):
        for slug, filenames in SOURCE_FILES.items():
            html = (ROOT / f"legal/{slug}/index.html").read_text(encoding="utf-8")
            self.assertEqual(re.findall(r'<section id="[^"]+" data-source="([^"]+)"', html), filenames)
            page_en = page_em = 0
            for filename in filenames:
                with self.subTest(page=slug, source=filename):
                    raw = (evidence(filename) / filename).read_text(encoding="utf-8")
                    expected = Audit(raw, source=True)
                    actual = Audit(html, filename=filename)
                    assert_words(self, expected.text, actual.text, filename)
                    demoted = [f"h{int(tag[1]) + 1}" if re.fullmatch("h[1-6]", tag) else tag
                               for tag in expected.structure]
                    self.assertEqual(actual.structure, demoted)
                    source_url, start, end = re.search(
                        r"source: (\S+) ; read \S+ between (\S+) and (\S+) ;", raw.splitlines()[0],
                    ).groups()
                    source_links = [link["href"] if link["href"].startswith("mailto:")
                                    else urljoin(source_url, link["href"]) for link in expected.links]
                    # Our sites may link to one another once per page (22 Dec 2026), and the source line has that link.
                    # So a link to a policy copied on this page goes to its copy, and other links to our sites are text.
                    copies = {re.search(r"source: (\S+) ;", (evidence(f) / f).read_text(encoding="utf-8"))[1].rstrip("/"):
                              "#copy-" + f[:-5].split("-")[1] for f in filenames}
                    expected_links = [copies.get(href.split("#")[0].rstrip("/")) if is_kerr(href) else href
                                      for href in source_links]
                    self.assertEqual([a["href"] for a in actual.links], [href for href in expected_links if href])
                    attribution = Audit(html, filename=filename, attribution=True)
                    self.assertIn("Mirrored from " + source_url, attribution.text)
                    self.assertIn(WINDOWS[evidence(filename)], attribution.text)
                    self.assertIn("If this copy and the product's own page ever differ, the product's page governs.", attribution.text)
                    self.assertEqual([attrs["datetime"] for tag, attrs in attribution.elements if tag == "time"], [start, end])
                    self.assertLess(html.index('class="source"', html.index(f'data-source="{filename}"')),
                                    html.index('<h2>', html.index(f'data-source="{filename}"')))
                    words = len(actual.text.split())
                    self.assertGreater(words, 0)
                    print(f"/{'legal/' + slug}/ {filename}: source {len(expected.text.split())} words; mirror {words} words; {source_url}")
                    page_en += actual.text.count("\u2013")
                    page_em += actual.text.count("\u2014")
                    self.assertFalse(any(tag in {"script", "form", "button", "img"} for tag, _ in actual.elements))
            print(f"/legal/{slug}/ source dashes: en={page_en}, em={page_em}")
            if slug == "outlier":
                self.assertIn('Outlier has no separate refund page. Its refund wording is in the "Payment + refunds" section of its terms above.', Audit(html, authored=True).text)
                self.assertIn("Payment + refunds", Audit(html, filename="outlier-terms.html").text)

    def test_pages_links_metadata_and_authored_copy(self):
        def shell_anchors(html):
            before, rest = html.split('<main id="main">', 1)
            _, after = rest.split('</main>', 1)
            # Legal pages already omit the offer bar, outside the header and menu.
            before = re.sub(r'<div class="offer">.*?</div>\n', "", before)
            return re.findall(r'<a\b[^>]*>.*?</a>', before + after, flags=re.S)

        shell = (ROOT / "privacy/index.html").read_text(encoding="utf-8")
        for slug in [None, *SOURCE_FILES]:
            route = "/legal/" + (slug + "/" if slug else "")
            html = (ROOT / (route.strip("/") + "/index.html")).read_text(encoding="utf-8")
            audit = Audit(html)
            pairs = Counter()
            for link in audit.links:
                url = urlsplit(urljoin(mirror.SITE + route, link["href"]))
                host = (url.hostname or url.scheme).lower().rstrip(".")
                nofollow = "nofollow" in link.get("rel", "").lower().split()
                pairs[host, nofollow] += 1
                if host == "kerrandcompanyholdings.com":
                    self.assertFalse(nofollow, (route, link))
                if is_kerr(link["href"]):
                    self.assertTrue(nofollow, (route, link))
            print(f"{route} link pairs (host, nofollow):")
            for (host, nofollow), count in sorted(pairs.items()):
                print(f"  ({host}, {nofollow}): {count}")
            sisters = [link["href"] for link in audit.links if is_kerr(link["href"])]
            anchors = shell_anchors(shell)
            if slug:
                self.assertEqual(len(sisters), 1, (route, sisters))
                anchors = [a for a in anchors if "https://matthewkerr.dev/" not in a]
            self.assertEqual(shell_anchors(html), anchors, route)
            for target in re.findall(r'href="#(copy-[^"]+)"', html):
                self.assertEqual(html.count(f'id="{target}"'), 1, (route, target))
            robots = re.findall(r'<meta name="robots" content="([^"]+)">', html)
            self.assertEqual(robots, ["index,follow"])
            self.assertIn(f'<link rel="canonical" href="{mirror.SITE + route}">', html)
            self.assertEqual(sum(tag == "h1" for tag, _ in audit.elements), 1)
            self.assertIn('src="https://stats.kerrandcompanyholdings.com/js/pa-WQu8XYRyTpfNR8RTvxIZv.js"', html)  # own Plausible since 8193665
            self.assertIn('<link rel="stylesheet" href="/assets/site.css">', html)
            authored = Audit(html, authored=True).text
            self.assertNotRegex(authored, "[\u2013\u2014]")
            self.assertNotRegex(authored, r"(?i)Black Friday|% off|half price")
            self.assertIn("Kerr & Company LLC is a small software company in Grand Rapids, Michigan.", authored)
            self.assertNotIn('class="offer"', html)
            main = html.split('<main id="main">')[1].split('</main>')[0]
            self.assertNotRegex(Audit(main, authored=True).text, r"(?i)\bbuy\b|\$\d")
            self.assertNotIn("<button", main)
            # Metadata is also written copy and must not inherit a sales description.
            head = html.split("</head>")[0]
            self.assertNotRegex(head, "[\u2013\u2014]")
            self.assertNotRegex(head, r"(?i)Black Friday|% off|half price|\bbuy\b|\$\d")

    def test_one_product_link(self):
        first = '<a href="https://crispvideo.app/legal/terms/">https://crispvideo.app/legal/terms/</a>'
        cases = {
            '<a href="https://crispvideo.app/legal/privacy/"><b>privacy</b></a>': '<a href="#copy-privacy"><b>privacy</b></a>',
            '<a href="https://crispvideo.app/legal/refunds/#x">refunds</a>': '<a href="#copy-refunds">refunds</a>',
            '<a href="https://crispvideo.app/contact/">contact</a>': "contact",
            '<a href="https://billloft.com/">Bill Loft</a>': "Bill Loft",
        }
        same = ('<a href="https://dodopayments.com/">Dodo</a>', '<a href="mailto:a@b.co">mail</a>', '<a href="/terms/">t</a>',
                '<abbr title="x">y</abbr>', '<a id="top"></a>', '<a data-href="https://outlier.host/" href="/a/">a</a>')
        for before, after in [*cases.items(), *((text, text) for text in same)]:
            self.assertEqual(mirror.one_product_link(first + before, "crisp"), first + after)

    def test_check_engine_copies_give_the_contact_address(self):
        html = (ROOT / "legal/check-engine/index.html").read_text(encoding="utf-8")
        notes = re.findall(r'<p class="source">.*?</p>', html)
        self.assertEqual(["checkengineseo.com/contact/" in note for note in notes], [True] * 3)

    def test_index_text(self):
        html = (ROOT / "legal/index.html").read_text(encoding="utf-8")
        body = html.split('<div class="wrap doc">')[1].split("</main>")[0]
        expected = [
            ("/legal/site-terms/", "Site terms: Terms for using this company website."),
            ("/privacy/", "Site privacy: What the company website collects and who sees it."),
            ("/security/", "Security: How to report a security problem with our websites or apps."),
            ("/terms/", "Post Desk terms: Terms for using Post Desk."),
            ("/about/", "Company details: Who Kerr & Company LLC is and how to contact us."),
            ("/legal/crisp/", "Crisp legal mirror: Crisp's terms, privacy policy and refund policy."),
            ("/legal/outlier/", "Outlier legal mirror: Outlier's terms and privacy policy, with refunds in its terms."),
            ("/legal/check-engine/", "Check Engine legal mirror: Check Engine's terms, privacy policy and refund policy."),
        ]
        self.assertEqual([a["href"] for a in Audit(body).links], [route for route, _ in expected])
        self.assertEqual(Audit(body).text, " ".join(line for _, line in expected))
        print("/legal/ index lines:")
        for route, line in expected:
            print(f"  {line} [{route}]")

    def test_sitemap_only_adds_approved_legal_pages(self):
        raw = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        entries = ET.fromstring(raw).findall("s:url", ns)
        legal = [entry for entry in entries if entry.findtext("s:loc", namespaces=ns) == mirror.SITE + "/legal/"]
        self.assertEqual(len(legal), 1)
        self.assertEqual(legal[0].findtext("s:lastmod", namespaces=ns), "2026-11-11")
        for slug in SOURCE_FILES:
            self.assertEqual(raw.count(f"<loc>{mirror.SITE}/legal/{slug}/</loc>"), 1)
        # The hash pins the sitemap as the mirror job shipped it (5777055); later lastmod updates are not its business.
        shipped = subprocess.run(["git", "show", "5777055:sitemap.xml"], cwd=ROOT,
                                 capture_output=True, text=True, check=True).stdout
        baseline, removed = re.subn(
            r"  <url>\n    <loc>https://kerrandcompanyholdings.com/(?:legal/|legal/site-terms/|security/)</loc>\n.*?  </url>\n",
            "", shipped, flags=re.S,
        )
        self.assertEqual(removed, 3)
        # SHA-256 of sitemap.xml at job base 2a716c9, including whitespace.
        self.assertEqual(hashlib.sha256(baseline.encode()).hexdigest(),
                         "a773a657a1c3f6e919f11ab72e3c8e6ef7e2a23647cfce53b8c2dde4200ce1c5")

    def test_preserves_tables_and_resolves_links(self):
        source = '''<article><h1>Terms</h1><p>A<strong>bold</strong> word.</p>
<h2>Details</h2><table><caption>Seats</caption><thead><tr><th scope="col">App</th></tr></thead>
<tbody><tr><td colspan="2">Crisp &amp; Outlier</td></tr></tbody></table><ol start="2"><li>Keep this</li></ol>
<p><a href="../privacy/">Privacy</a><a href="//mcp.outlier.host/">Helper</a>
<a href="https://kerr-affiliate-hub.kerrco.workers.dev/">Worker</a>
<a href="https://crispvideo.app.example.org/">Other</a><a href="mailto:a@crispvideo.app">Email</a>
<a href="#details">Details</a></p><aside class="pbox"><p>Sales</p></aside>
<script>no()</script><form><p>Subscribe</p></form><button>Go</button><img src="x"></article>'''
        base = "https://crispvideo.app/legal/terms/"
        html = mirror.mirror_node(mirror.Tree(source).root, base)
        assert_words(self, Audit(source, source=True).text, Audit(html).text, "table fixture")
        self.assertIn('<th scope="col">', html)
        self.assertIn('<td colspan="2">', html)
        self.assertIn('<ol start="2">', html)
        self.assertIn('<h2>Terms</h2>', html)
        self.assertIn('<h3>Details</h3>', html)
        self.assertEqual([a["href"] for a in Audit(html).links], [
            "https://crispvideo.app/legal/privacy/", "https://mcp.outlier.host/",
            "https://kerr-affiliate-hub.kerrco.workers.dev/", "https://crispvideo.app.example.org/",
            "mailto:a@crispvideo.app", base + "#details",
        ])
        for a in Audit(html).links:
            self.assertEqual("nofollow" in a.get("rel", "").split(), is_kerr(a["href"]))
        self.assertNotRegex(html, r"<(script|form|button|img)\b")

    def test_leaves_out_the_sale_price_slot(self):
        source = ('<main><nav><a href="/">Menu</a></nav><article><h2>What it costs</h2><p><span class="offer-slot">'
                  '<span data-offer-copy="sentence">50% off, only $19.50 until December 24.</span></span> Not a '
                  'subscription.</p></article><footer>Foot</footer><script>no()</script></main>')
        html = mirror.mirror_node(mirror.Tree(source).root, "https://checkengineseo.com/legal/terms/")
        self.assertEqual(Audit(html).text, "What it costs Not a subscription.")
        page = (ROOT / "legal/check-engine/index.html").read_text(encoding="utf-8")
        self.assertNotRegex(page, r"(?i)% off|until December|\$\d+\.\d\d")

    def test_company_links_and_other_rel_tokens(self):
        for href in ["/privacy/", "#main", "https://kerrandcompanyholdings.com/legal/"]:
            with self.subTest(href=href):
                attrs = mirror.link_attrs({"href": href, "rel": "noopener nofollow"}, mirror.SITE)
                self.assertEqual(attrs["rel"], "noopener")
                attrs = mirror.link_attrs({"href": href, "rel": "nofollow"}, mirror.SITE)
                self.assertNotIn("rel", attrs)
        for host in sorted(DOMAINS):
            attrs = mirror.link_attrs({"href": f"https://{host}/", "rel": "noopener"}, mirror.SITE)
            self.assertEqual(attrs["rel"], "noopener nofollow")
        for host in ["dodopayments.com", "polar.sh", "cloudflare.com"]:
            attrs = {"href": f"https://{host}/", "rel": "noopener"}
            self.assertEqual(mirror.link_attrs(attrs, mirror.SITE), attrs)

    def test_check_and_drift_detection(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/legal_mirror.py"), "--check"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        # Confirm --check fails on a changed page and never repairs it.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "legal/index.html"
            target.parent.mkdir()
            target.write_text("hand edit", encoding="utf-8")
            error = io.StringIO()
            with patch.object(mirror, "ROOT", root), patch.object(mirror, "build_pages", return_value={"legal/index.html": "expected"}), redirect_stderr(error):
                self.assertEqual(mirror.main(["--check"]), 1)
            self.assertIn("DRIFT: legal/index.html", error.getvalue())
            self.assertEqual(target.read_text(encoding="utf-8"), "hand edit")


if __name__ == "__main__":
    unittest.main(verbosity=2)
