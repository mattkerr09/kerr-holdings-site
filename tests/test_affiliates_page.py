import re
from html import unescape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "affiliates/index.html").read_text(encoding="utf-8")
HOME = (ROOT / "index.html").read_text(encoding="utf-8")
MAIN = PAGE[PAGE.index("<main"):PAGE.index("</main>")]
TEXT = " ".join(unescape(re.sub(r"<[^>]+>", " ", MAIN)).split())
# app name: (home page card id, name used in the price line)
APPS = {
    "Crisp": ("crisp", "Crisp Pro"),
    "Outlier": ("outlier", "Outlier Pro"),
    "Check Engine SEO": ("check-engine", "Check Engine SEO"),
    "Card Lifeboat": ("card-lifeboat", "Card Lifeboat"),
    "Grid Hound": ("grid-hound", "Grid Hound Pro"),
}
PRICE = re.compile(
    r'class="(?:port-)?price" data-until="([^"]+)" data-after="([^"]+)" data-until-2="([^"]+)" '
    r'data-after-2="([^"]+)">([^<]+)<')


def rows():
    listing = MAIN[MAIN.index('<ul class="pubs"'):]
    listing = listing[:listing.index("</ul>")]
    return {re.search(r'class="name"[^>]*>([^<]+)<', item)[1]: item for item in listing.split("<li>")[1:]}


def home_card(card_id):
    start = HOME.index(f'<li class="port-card" id="{card_id}">')
    return HOME[start:HOME.index("</li>", start)]


def test_all_five_apps_with_the_home_page_prices_and_dates():
    found = rows()
    assert set(found) == set(APPS)
    for name, (card_id, label) in APPS.items():
        card = home_card(card_id)
        here, home = PRICE.search(found[name]).groups(), PRICE.search(card).groups()
        assert (here[0], here[2]) == (home[0], home[2])
        for i in (1, 3, 4):
            assert here[i] == f"{label}: " + home[i].replace("Pro: ", "", 1)
        url = re.search(r'class="port-link" href="([^"]+)"', card)[1]
        assert f'class="name" href="{url}" rel="nofollow noopener"' in found[name]


def test_no_claim_left_from_the_three_app_code_only_page():
    for old in ("three", "Apple Silicon Macs only", "There is no tracking link", "the code is the only record"):
        assert old not in TEXT


def test_the_page_explains_the_link_and_which_record_wins():
    for line in ("/buy/crisp?partner=yourname", "The link sets no cookie", "pays the same price as anyone else that day",
                 "One sale is credited once.", "the code decides", "One code per affiliate , valid on all five apps",
                 "That is the refund window for all five apps", "50% of each sale", "60%", "minimum payout is $50"):
        assert line in TEXT, line


def test_no_price_comparison_or_live_partner_link():
    assert not re.search(r"\bwas\s+\$|\b(save|saves|savings)\b", TEXT, re.I)
    assert not re.search(r"<(s|del|strike)\b", MAIN)
    assert not re.search(r'href="[^"]*partner=', PAGE)
