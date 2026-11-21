# kerrandcompanyholdings.com

The company site of **Kerr & Company LLC**, a Michigan limited liability
company in Grand Rapids. ("Holdings" is only the domain; the legal name is
Kerr & Company LLC.) It says what the company builds and owns (three apps on
sale, more in development, and the Built by Kerr trading name), and it carries
the company record: the section a customer, a payment processor or a regulator
reads to establish who they are dealing with, and to reach the document that
governs whichever product they bought.

## What lives where

| path | what it is |
|---|---|
| `index.html` | the homepage (rebuilt 21 Nov 2026 as a company page): hero with an at-a-glance card, the **portfolio** (`#portfolio`; on sale `#products`, in development `#in-development`), **how we operate** (`#operate`), **company facts** (`#company`: the record, *What it publishes*, *How purchases are processed*, *A note on the software*), **press** (`#press`) and **contact** (`#contact`) |
| `assets/portfolio/` | 96px copies of each product's own app icon, served from this domain (the site loads no images from other domains) |
| `affiliates/index.html` | the affiliate programme page. Policy from `~/ops/playbook/PLAYBOOK.md` Part 2 item 3; prices only as each app's own pricing page shows them that day |
| `privacy/index.html` | this site's own privacy page: one analytics tool (Plausible), no cookies, no forms. Linked from "Privacy (this site)" in every footer. Update it in the same commit as any change to what the site loads |
| `404.html` | the not-found page (noindex) |
| `assets/site.css` | the one stylesheet all three pages share |
| `favicon.svg`, `scripts/og-card.html` | the sources of every icon and the share card. Edit these, then run `python3 scripts/make_brand_assets.py` |
| `services/`, `articles/`, `case-studies/`, `legal/`, `studio.html` | redirect stubs to builtbykerr.com, written by `scripts/build-redirects.py`. Leave them alone |

builtbykerr.com is the services business and lives in the `kerr-and-company`
repo. Two GitHub Pages sites need two repositories, because a Pages repo serves
exactly one custom domain via its `CNAME`.

Every hand-built page shares its header, icon sprite, footer and closing script
as copies, not includes: there is no build step. Change one, change them all,
then run `python3 scripts/legal_mirror.py`, which rebuilds `/legal/` and the
three product mirrors from `privacy/index.html`'s shell (their mirrored text
does not change). Sale lines carry `data-until` and `data-after`, so a reader
sees the later price once a sale ends even before the page is edited; edit the
page anyway when it does.

## Rules for this repository

- **It is public.** Nothing internal goes in it. Never add an ops board, a
  readiness table, a scores file, or anything else that describes the state of
  the business. That has already happened once on the sibling repo, where
  `robots.txt` was advertising the path.
- **The company record stays on the homepage** and is not softened: legal name,
  Michigan LLC, Grand Rapids, the owner, the contact address, every product's
  Terms/Privacy/Refunds links, Dodo Payments as merchant of record, and the
  note on the software.
- **No invented facts.** No street address, no registration number, no client
  names, reviews, sales figures or user counts. Prices and requirements come
  from the payment system and the shipped product, never from memory.
- **Link to policies, never restate them.** Each product's own refund policy
  or terms is authoritative (all three apps on sale say 30 days, read
  21 Nov 2026). A summary that drifts from the document it
  summarises is worse than a link.
- **Mind the three URL shapes.** Crisp and Check Engine use `/legal/<doc>/`,
  AdPlaybook uses flat `/terms/` and `/privacy/`, Outlier uses flat files
  `/privacy.html` and `/terms.html`. Assuming one shape produces dead links.
- **The ops gates read this site's CSS tokens by name.** `--ink` and `--ink-2`
  on `--paper`, `--card` and `--sink` are held to 4.5:1 by `contrast-gate.py`;
  the icon must share a colour with `--mark` for `favicon-gate.py`; the homepage
  may render at most 14 font sizes (`type-scale-gate.py`) and its h1 must sit
  between 38 and 64px at 1440 (`hero-scale-gate.py`). Rename a token and a gate
  goes blind.
- **An SVG comment may not contain a double hyphen.** XML forbids it, and the
  browser then refuses the whole file. The previous `favicon.svg` named CSS
  tokens in a comment and no browser could draw it.

## Checking it

Every outbound link should return 200:

```bash
python3 -c "import re;print('\n'.join(sorted(set(re.findall(r'href=\"(https?://[^\"]+)\"', open('index.html').read()))))) " \
  | while read -r u; do printf '%s %s\n' "$(curl -sL -o /dev/null -w '%{http_code}' "$u")" "$u"; done
```
