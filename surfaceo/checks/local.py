"""Local SEO: NAP consistency, LocalBusiness schema, Google Business Profile, maps, service-area pages."""
from __future__ import annotations

import re

from ..findings import Finding
from .schema import LOCAL_SUBTYPES


def _digits(p: str) -> str:
    d = re.sub(r"\D", "", p or "")
    return d[-10:] if len(d) >= 10 else d


def _local_nodes(pages: dict) -> list:
    return [(u, o) for u, pd in pages.items() for o in pd.jsonld
            if any(str(t) in LOCAL_SUBTYPES for t in (o.get("@type") if isinstance(o.get("@type"), list) else [o.get("@type")]))]


def is_local(site, local: bool | None = None, business: dict | None = None) -> bool:
    """`local=True` forces local checks; `None` auto-detects (LocalBusiness schema, or tel link + address)."""
    if local is not None:
        return local
    pages = {u: pd for u, pd in site.pages.items() if pd.status == 200}
    has_tel = any(pd.tel_links for pd in pages.values())
    has_addr = any(pd.address_text for pd in pages.values())
    return bool(_local_nodes(pages) or business or (has_tel and has_addr))


def run(site, local: bool | None = None, business: dict | None = None, **_) -> list[Finding]:
    business = business or {}
    F: list[Finding] = []
    pages = {u: pd for u, pd in site.pages.items() if pd.status == 200}
    if not pages or not is_local(site, local, business):
        return F
    home_url = next(iter(site.pages))
    local_nodes = _local_nodes(pages)
    has_tel = any(pd.tel_links for pd in pages.values())
    has_addr = any(pd.address_text for pd in pages.values())

    if not local_nodes:
        F.append(Finding("no-localbusiness-schema", "local", "high", "No LocalBusiness schema", home_url, "",
                         "Add the most specific LocalBusiness subtype (e.g. Plumber, Dentist) with name, address, phone, "
                         "hours, geo and areaServed. Use `surfaceo schema generate`.", fixable=True, source="schema"))

    # NAP consistency
    schema_phones = {_digits(o.get("telephone", "")) for _, o in local_nodes if o.get("telephone")}
    site_phones = set()
    for pd in pages.values():
        site_phones.update(_digits(t) for t in pd.tel_links)
    site_phones.discard("")
    expected = _digits(business.get("phone", "")) if business.get("phone") else None
    all_phones = (schema_phones | site_phones) - {""}
    if expected and all_phones and expected not in all_phones:
        F.append(Finding("nap-phone-mismatch", "local", "high", "Website phone differs from your business phone", home_url,
                         f"expected {expected}, found {', '.join(sorted(all_phones))}",
                         "Use one canonical phone number everywhere (site, schema, GBP, citations)."))
    elif len(all_phones) > 1:
        F.append(Finding("nap-multiple-phones", "local", "medium", f"{len(all_phones)} different phone numbers on the site",
                         home_url, ", ".join(sorted(all_phones)),
                         "Confirm each number is intentional (e.g. per location). Inconsistent NAP weakens local trust."))
    if not has_tel:
        F.append(Finding("no-click-to-call", "local", "medium", "No click-to-call (tel:) link", home_url, "",
                         "Add a tel: link in the header so mobile searchers can call in one tap."))
    if business.get("name"):
        bn = business["name"].lower()
        names = {str(o.get("name", "")).lower() for _, o in local_nodes}
        if names and bn not in names:
            F.append(Finding("nap-name-mismatch", "local", "medium", "Business name in schema differs from your GBP name",
                             home_url, f"expected '{business['name']}', found {sorted(names)}",
                             "Use the exact Google Business Profile name in schema and citations."))

    for u, o in local_nodes:
        if not o.get("geo"):
            F.append(Finding("local-no-geo", "local", "low", "LocalBusiness schema without geo coordinates", u, "",
                             "Add GeoCoordinates matching your map pin.", fixable=True, source="schema"))
        if not (o.get("openingHoursSpecification") or o.get("openingHours")):
            F.append(Finding("local-no-hours", "local", "medium", "LocalBusiness schema without opening hours", u, "",
                             "Add openingHoursSpecification matching your Google Business Profile.", fixable=True, source="schema"))
        if not o.get("areaServed") and not o.get("address"):
            F.append(Finding("local-no-area", "local", "medium", "No areaServed or address in LocalBusiness schema", u, "",
                             "Service-area businesses should list the cities they serve in areaServed.", fixable=True, source="schema"))
        same = o.get("sameAs") or []
        same = same if isinstance(same, list) else [same]
        if not any(re.search(r"google\.|g\.page|goo\.gl", s or "") for s in same):
            F.append(Finding("local-no-gbp-sameas", "local", "medium", "Google Business Profile not linked in schema sameAs", u, "",
                             "Add your GBP/Maps URL to sameAs to tie the site to your profile.", fixable=True, source="schema"))
        break  # one location node is enough for these checks

    if not any(pd.gbp_links for pd in pages.values()):
        F.append(Finding("no-gbp-link", "local", "medium", "No link to your Google Business Profile / Maps listing", home_url, "",
                         "Link your Maps listing (e.g. 'Find us on Google' / 'Leave a review')."))
    if not any(pd.map_embed for pd in pages.values()):
        F.append(Finding("no-map-embed", "local", "low", "No embedded Google Map", home_url, "",
                         "Embed your Maps listing on the contact/location page."))
    if not has_addr and not any(o.get("address") for _, o in local_nodes):
        F.append(Finding("no-visible-address", "local", "medium", "No visible address found", home_url, "",
                         "Show your address (or 'Serving <cities>' for service-area businesses) in the footer/contact page."))

    areas = business.get("areas") or []
    if areas:
        urls_text = " ".join(list(pages) + [pd.title.lower() for pd in pages.values()]).lower()
        missing = [a for a in areas if a.lower().replace(" ", "-") not in urls_text and a.lower() not in urls_text]
        if missing:
            F.append(Finding("missing-location-pages", "local", "medium", f"No pages for {len(missing)} service areas",
                             site.base, ", ".join(missing[:10]),
                             "Create a genuinely useful page per service area (local proof, projects, reviews, FAQs) — not doorway copies."))
    if not any(re.search(r"review|testimonial", u, re.I) for u in pages) and not any(
            "review" in pd.text_sample.lower() for pd in pages.values()):
        F.append(Finding("no-reviews-shown", "local", "low", "No reviews or testimonials found", home_url, "",
                         "Show real customer reviews and link to your Google reviews."))
    return F
