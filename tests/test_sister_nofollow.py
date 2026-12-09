from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
SISTER_DOMAINS = (
    "outlier.host", "crispvideo.app", "checkengineseo.com", "docketseo.app",
    "adplaybook.app", "builtbykerr.com", "bedsidereader.com", "studytin.com",
    "gridhound.app", "grammarnest.com", "cardlifeboat.com", "counttwice.app",
    "mindtheminutes.com", "stitchograph.com", "matthewkerr.dev",
    "bookbreaker.bet", "kerrco.workers.dev",
)


class SisterLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag not in {"a", "area"}:
            return
        attrs = dict(attrs)
        href = attrs.get("href") or ""
        host = (urlsplit(href).hostname or "").rstrip(".")
        if any(host == domain or host.endswith("." + domain) for domain in SISTER_DOMAINS):
            rel = (attrs.get("rel") or "").lower().split()
            self.links.append((self.getpos()[0], href, rel))


def test_sister_links_have_nofollow():
    missing = []
    for path in sorted(ROOT.rglob("*.html")):
        relative = path.relative_to(ROOT)
        if (len(relative.parts) > 2 and relative.parts[0] == "data"
                and relative.parts[1].startswith("legal-sources-")):
            continue  # Saved source copies are excluded from the site in _config.yml.
        parser = SisterLinks()
        parser.feed(path.read_text(encoding="utf-8"))
        parser.close()
        missing.extend(f"{relative}:{line}: {href}" for line, href, rel in parser.links
                       if "nofollow" not in rel)

    assert not missing, f"{len(missing)} sister links missing nofollow:\n" + "\n".join(missing)
