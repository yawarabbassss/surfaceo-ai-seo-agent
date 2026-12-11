"""Structured data: parse errors, required/recommended properties, and JSON-LD generation."""
from __future__ import annotations

import json

from ..findings import Finding

# Properties Google's rich results / knowledge systems rely on. "required" -> high, "recommended" -> low.
RULES: dict[str, dict[str, list[str]]] = {
    "Organization": {"required": ["name", "url"], "recommended": ["logo", "sameAs", "contactPoint"]},
    "LocalBusiness": {"required": ["name", "address"], "recommended": ["telephone", "openingHoursSpecification", "geo", "url", "image", "priceRange", "areaServed"]},
    "WebSite": {"required": ["name", "url"], "recommended": []},
    "Article": {"required": ["headline"], "recommended": ["author", "datePublished", "dateModified", "image", "publisher"]},
    "BlogPosting": {"required": ["headline"], "recommended": ["author", "datePublished", "dateModified", "image"]},
    "NewsArticle": {"required": ["headline"], "recommended": ["author", "datePublished", "dateModified", "image"]},
    "Product": {"required": ["name"], "recommended": ["offers", "image", "description", "brand", "sku"]},
    "Offer": {"required": ["price", "priceCurrency"], "recommended": ["availability", "url"]},
    "FAQPage": {"required": ["mainEntity"], "recommended": []},
    "BreadcrumbList": {"required": ["itemListElement"], "recommended": []},
    "Person": {"required": ["name"], "recommended": ["url", "sameAs", "jobTitle"]},
    "Service": {"required": ["name"], "recommended": ["provider", "areaServed", "serviceType", "description"]},
    "Event": {"required": ["name", "startDate", "location"], "recommended": ["endDate", "offers", "image"]},
    "Review": {"required": ["itemReviewed", "reviewRating", "author"], "recommended": []},
    "VideoObject": {"required": ["name", "thumbnailUrl", "uploadDate"], "recommended": ["description", "duration", "contentUrl"]},
    "Recipe": {"required": ["name", "image"], "recommended": ["recipeIngredient", "recipeInstructions", "author"]},
}
LOCAL_SUBTYPES = {
    "LocalBusiness", "ProfessionalService", "HomeAndConstructionBusiness", "Plumber", "Electrician", "HVACBusiness",
    "RoofingContractor", "LegalService", "Attorney", "Dentist", "MedicalBusiness", "Restaurant", "AutoRepair",
    "RealEstateAgent", "Store", "FinancialService", "AccountingService", "MovingCompany", "HousePainter",
    "Locksmith", "GeneralContractor", "BeautySalon", "HealthAndBeautyBusiness", "LodgingBusiness", "FoodEstablishment",
    "AutomotiveBusiness", "EntertainmentBusiness", "SportsActivityLocation", "ChildCare", "EmploymentAgency",
    "TravelAgency", "InsuranceAgency", "CleaningService" ,
}
# Rich-result types Google restricted or retired — markup is harmless but won't produce rich results.
LIMITED = {
    "HowTo": "Google no longer shows HowTo rich results.",
    "FAQPage": "Google shows FAQ rich results only for well-known government and health sites; still useful for AI answer extraction.",
}


def rule_for(t: str) -> dict | None:
    if t in RULES:
        return RULES[t]
    if t in LOCAL_SUBTYPES:
        return RULES["LocalBusiness"]
    return None


def validate_object(obj: dict) -> list[tuple[str, str]]:
    """Return [(severity, message)] for a single JSON-LD node."""
    out = []
    types = obj.get("@type")
    types = types if isinstance(types, list) else [types]
    for t in types:
        r = rule_for(str(t))
        if not r:
            continue
        for p in r["required"]:
            if obj.get(p) in (None, "", [], {}):
                out.append(("high", f"{t}: missing required property '{p}'"))
        for p in r["recommended"]:
            if obj.get(p) in (None, "", [], {}):
                out.append(("low", f"{t}: missing recommended property '{p}'"))
        if t == "FAQPage":
            for q in (obj.get("mainEntity") or []) if isinstance(obj.get("mainEntity"), list) else []:
                if not isinstance(q, dict) or not q.get("acceptedAnswer"):
                    out.append(("high", "FAQPage: a Question has no acceptedAnswer"))
                    break
        if t in RULES or t in LOCAL_SUBTYPES:
            addr = obj.get("address")
            if t in LOCAL_SUBTYPES and isinstance(addr, dict):
                for p in ("streetAddress", "addressLocality", "postalCode"):
                    if not addr.get(p):
                        out.append(("medium", f"{t}: address missing '{p}'"))
    ctx = obj.get("@context")
    if ctx is not None and "schema.org" not in json.dumps(ctx):
        out.append(("medium", "@context is not schema.org"))
    return out


def run(site, **_) -> list[Finding]:
    F: list[Finding] = []
    home = next(iter(site.pages), None)
    any_schema = False
    for url, pd in site.pages.items():
        if pd.status >= 300 or not pd.status:
            continue
        for e in pd.jsonld_errors:
            F.append(Finding("jsonld-invalid", "schema", "high", "Invalid JSON-LD block", url, e,
                             "Fix the JSON syntax — invalid blocks are ignored entirely.", source="schema"))
        if pd.jsonld or pd.microdata:
            any_schema = True
        seen = set()
        for obj in pd.jsonld:
            for sev, msg in validate_object(obj):
                if msg in seen:
                    continue
                seen.add(msg)
                F.append(Finding("schema-property", "schema", sev, msg, url, "",
                                 "Add the missing property with accurate values.", fixable=True, source="schema"))
        for t in set(pd.types):
            if t in LIMITED:
                F.append(Finding("schema-limited", "schema", "info", f"{t} markup: limited rich-result support", url,
                                 LIMITED[t], "Keep it only if it matches visible content.", source="schema"))
    if home and home in site.pages:
        types = set(site.pages[home].types)
        if not types & ({"Organization", "LocalBusiness", "Person", "Corporation"} | LOCAL_SUBTYPES):
            F.append(Finding("no-entity-schema", "schema", "high", "Homepage has no Organization/LocalBusiness schema", home, "",
                             "Add Organization (or a LocalBusiness subtype) JSON-LD with name, url, logo and sameAs profiles. "
                             "This defines your brand entity for Google and AI engines.", fixable=True, source="schema"))
        if "WebSite" not in types:
            F.append(Finding("no-website-schema", "schema", "low", "Homepage has no WebSite schema", home, "",
                             "Add WebSite JSON-LD with name and url (helps site-name display).", fixable=True, source="schema"))
    if not any_schema:
        F.append(Finding("no-schema", "schema", "medium", "No valid structured data on any crawled page", site.base, "",
                         "Add JSON-LD for your entity, breadcrumbs, articles, products or services.", fixable=True, source="schema"))
    deep = [u for u, pd in site.pages.items()
            if u != home and pd.status == 200 and u.rstrip("/").count("/") > 3 and "BreadcrumbList" not in pd.types]
    if deep:
        F.append(Finding("no-breadcrumb-schema", "schema", "low", f"{len(deep)} deep pages without BreadcrumbList schema",
                         deep[0], ", ".join(deep[:5]), "Add BreadcrumbList JSON-LD mirroring the visible breadcrumb.",
                         fixable=True, source="schema"))
    return F


# ---------------- generation ----------------

def generate(schema_type: str, data: dict) -> dict:
    """Build a JSON-LD object from plain data. Only fields you provide are emitted — nothing is invented."""
    t = schema_type
    obj: dict = {"@context": "https://schema.org", "@type": t}
    if t in LOCAL_SUBTYPES or t == "LocalBusiness":
        for k in ("name", "url", "telephone", "email", "image", "logo", "priceRange", "description"):
            if data.get(k):
                obj[k] = data[k]
        addr = {k: data[k] for k in ("streetAddress", "addressLocality", "addressRegion", "postalCode", "addressCountry") if data.get(k)}
        if addr:
            obj["address"] = {"@type": "PostalAddress", **addr}
        if data.get("latitude") and data.get("longitude"):
            obj["geo"] = {"@type": "GeoCoordinates", "latitude": data["latitude"], "longitude": data["longitude"]}
        if data.get("areaServed"):
            areas = data["areaServed"] if isinstance(data["areaServed"], list) else [data["areaServed"]]
            obj["areaServed"] = [{"@type": "City", "name": a} for a in areas]
        if data.get("hours"):  # [{"days": ["Monday",...], "opens": "09:00", "closes": "17:00"}]
            obj["openingHoursSpecification"] = [
                {"@type": "OpeningHoursSpecification", "dayOfWeek": h["days"], "opens": h["opens"], "closes": h["closes"]}
                for h in data["hours"]]
        if data.get("sameAs"):
            obj["sameAs"] = data["sameAs"]
    elif t == "FAQPage":
        obj["mainEntity"] = [{"@type": "Question", "name": q["question"],
                              "acceptedAnswer": {"@type": "Answer", "text": q["answer"]}} for q in data.get("faqs", [])]
    elif t == "BreadcrumbList":
        obj["itemListElement"] = [{"@type": "ListItem", "position": i + 1, "name": c["name"], "item": c["url"]}
                                  for i, c in enumerate(data.get("crumbs", []))]
    elif t in ("Article", "BlogPosting", "NewsArticle"):
        for k in ("headline", "description", "image", "datePublished", "dateModified", "url"):
            if data.get(k):
                obj[k] = data[k]
        if data.get("author"):
            obj["author"] = {"@type": "Person", "name": data["author"], **({"url": data["authorUrl"]} if data.get("authorUrl") else {})}
        if data.get("publisher"):
            obj["publisher"] = {"@type": "Organization", "name": data["publisher"],
                                **({"logo": {"@type": "ImageObject", "url": data["publisherLogo"]}} if data.get("publisherLogo") else {})}
    elif t == "Service":
        for k in ("name", "description", "serviceType", "url"):
            if data.get(k):
                obj[k] = data[k]
        if data.get("provider"):
            obj["provider"] = {"@type": "Organization", "name": data["provider"]}
        if data.get("areaServed"):
            obj["areaServed"] = data["areaServed"]
    else:  # Organization, WebSite, Person, Product and anything else: pass through given fields
        obj.update({k: v for k, v in data.items() if v not in (None, "", [])})
    return obj
