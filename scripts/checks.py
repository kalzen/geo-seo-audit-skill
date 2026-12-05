"""Page-level and site-level checks.

Every check returns a dict:
    {id, group, severity, status, evidence}
status is one of: pass, warn, fail, na (not applicable), unknown (not
measured), review (needs a human/agent judgement before it counts).
Only pass/warn/fail count towards a score; the denominator is always shown.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

GROUPS = ["crawl", "onpage", "geo", "trust", "schema", "site"]

AI_BOTS = [
    # (user agent token, owner, what it decides)
    ("OAI-SearchBot", "OpenAI", "search"),
    ("GPTBot", "OpenAI", "training"),
    ("ChatGPT-User", "OpenAI", "user"),
    ("Claude-SearchBot", "Anthropic", "search"),
    ("ClaudeBot", "Anthropic", "training"),
    ("Claude-User", "Anthropic", "user"),
    ("PerplexityBot", "Perplexity", "search"),
    ("Google-Extended", "Google", "training"),
    ("Googlebot", "Google", "search"),
    ("Bingbot", "Microsoft", "search"),
    ("Applebot-Extended", "Apple", "training"),
    ("CCBot", "Common Crawl", "training"),
    ("Bytespider", "ByteDance", "training"),
]

QUESTION_RE = re.compile(
    r"\?\s*$|\b(là gì|như thế nào|thế nào|bao nhiêu|tại sao|vì sao|có nên|cách nào|ở đâu|"
    r"khi nào|bao lâu|có phải|what|how|why|when|where|which|who|can i|should)\b", re.I)
PHONE_RE = re.compile(r"(?:\+84|\b0)(?:[\s.\-]?\d){8,10}\b|\b1[89]00[\s.\-]?\d{2,4}[\s.\-]?\d{0,4}\b")
ADDRESS_RE = re.compile(r"\b\d{1,4}[A-Za-z]?\s*(?:/\d+)?\s*,?\s*(?:đường|phố|street|st\.|road)\b|"
                        r"\b(?:phường|quận|huyện|tp\.|thành phố|district|ward)\b", re.I)
ABOUT_RE = re.compile(r"gioi-thieu|ve-chung-toi|about|cau-chuyen|our-story", re.I)
CONTACT_RE = re.compile(r"lien-he|contact", re.I)
NEWS_PATH = re.compile(r"/(tin-tuc|tintuc|blog|news|bai-viet|kien-thuc|cam-nang|article|posts?)(/|-|\.|$)", re.I)
BOILER_RE = re.compile(r"cookie|chính sách bảo mật|privacy policy|đăng ký nhận tin|newsletter|bản quyền|copyright", re.I)

SCHEMA_RULES = {
    # type: (required, recommended)
    "Organization": (["name", "url"], ["logo", "sameAs", "contactPoint"]),
    "LocalBusiness": (["name", "address"], ["telephone", "url", "openingHoursSpecification", "geo", "image"]),
    "Article": (["headline"], ["author", "datePublished", "dateModified", "image"]),
    "Product": (["name"], ["image", "description", "offers", "brand"]),
    "FAQPage": (["mainEntity"], []),
    "BreadcrumbList": (["itemListElement"], []),
    "WebSite": (["name", "url"], []),
    "Recipe": (["name", "image"], ["recipeIngredient", "recipeInstructions"]),
    "Event": (["name", "startDate", "location"], ["image", "offers"]),
}
SUBTYPES = {
    "LocalBusiness": {"CafeOrCoffeeShop", "Restaurant", "Store", "FoodEstablishment", "Bakery",
                      "ProfessionalService", "HomeAndConstructionBusiness", "MedicalBusiness",
                      "RealEstateAgent", "AutoDealer", "BeautySalon", "HealthAndBeautyBusiness"},
    "Article": {"NewsArticle", "BlogPosting", "TechArticle", "Report"},
    "Organization": {"Corporation", "NGO", "EducationalOrganization", "OnlineStore"},
}


def _r(cid, group, severity, status, evidence):
    return {"id": cid, "group": group, "severity": severity, "status": status, "evidence": evidence}


def _types(item) -> list[str]:
    t = item.get("@type", [])
    return [t] if isinstance(t, str) else [x for x in t if isinstance(x, str)]


def _base_type(t: str) -> str | None:
    if t in SCHEMA_RULES:
        return t
    for base, subs in SUBTYPES.items():
        if t in subs:
            return base
    return None


def page_type(p: dict, home_url: str) -> str:
    path = urlparse(p["url"]).path.rstrip("/")
    if p["url"].rstrip("/") == home_url.rstrip("/") or path in ("", "/index", "/index.html"):
        return "home"
    types = {t for it in p["ld_items"] for t in _types(it)}
    if types & ({"Article"} | SUBTYPES["Article"]) or (p["og"].get("type") == "article"):
        return "article"
    if "Product" in types or p["og"].get("type") == "product":
        return "product"
    if NEWS_PATH.search(path):
        hub = len(p["internal_links"]) > 30 and p["word_count"] < 400
        return "listing" if hub or re.search(r"/(tin-tuc|blog|news)(\.html?)?$", path) else "article"
    long_paras = [b for tag, b in p["blocks"] if tag == "p" and len(b.split()) >= 40]
    if p["counts"]["article"] == 1 and len(long_paras) >= 4 and p["time_tags"]:
        return "article"
    if len(p["internal_links"]) > 40 and len(long_paras) < 2:
        return "listing"
    return "page"


def page_checks(p: dict, status_code: int, headers: dict, ptype: str) -> list[dict]:
    out: list[dict] = []
    add = out.append
    is_article = ptype == "article"

    # ---------- crawl / index ----------
    add(_r("C1", "crawl", "high", "pass" if status_code == 200 else "fail", f"HTTP {status_code}"))
    xrobots = headers.get("x-robots-tag", "")
    robots_all = (p["robots_meta"] + " " + xrobots).lower()
    noindex = "noindex" in robots_all or re.search(r"\bnone\b", robots_all)
    add(_r("C2", "crawl", "high", "fail" if noindex else "pass",
           f"meta robots='{p['robots_meta'].strip() or '-'}', X-Robots-Tag='{xrobots or '-'}'"))
    can = p["canonical"]
    if not can:
        add(_r("C3", "crawl", "medium", "warn", "no rel=canonical"))
    else:
        same = can.rstrip("/") == p["url"].rstrip("/")
        add(_r("C3", "crawl", "medium", "pass" if same else "review",
               f"canonical={can}" + ("" if same else " (points elsewhere: confirm intended)")))
    add(_r("C4", "crawl", "high", "pass" if p["url"].startswith("https://") else "fail", p["url"][:60]))
    add(_r("C5", "crawl", "low", "pass" if p["lang"] else "warn", f"<html lang='{p['lang'] or '-'}'>"))

    # ---------- on-page ----------
    t = p["title"]
    tl = len(t)
    add(_r("O1", "onpage", "high", "fail" if tl == 0 else ("pass" if 15 <= tl <= 65 else "warn"),
           f"'{t}' ({tl} chars)"))
    d = p["description"] or ""
    dl = len(d)
    add(_r("O2", "onpage", "medium", "fail" if dl == 0 else ("pass" if 50 <= dl <= 165 else "warn"),
           f"'{d[:120]}' ({dl} chars)" if d else "no meta description"))
    h1 = [h for lvl, h in p["headings"] if lvl == 1]
    add(_r("O3", "onpage", "high", "pass" if len(h1) == 1 else ("fail" if not h1 else "warn"),
           f"{len(h1)} H1: " + " | ".join(h[:60] for h in h1[:3]) if h1 else "0 H1"))
    levels = [lvl for lvl, _ in p["headings"]]
    skips = [f"H{a}->H{b}" for a, b in zip(levels, levels[1:]) if b > a + 1]
    add(_r("O4", "onpage", "low",
           "na" if len(levels) < 2 else ("pass" if not skips else "warn"),
           f"order {levels[:12]}" + (f"; skips {skips[:4]}" if skips else "")))
    imgs = p["images"]
    missing = [i["src"] for i in imgs if i["alt"] is None]
    add(_r("O5", "onpage", "medium",
           "na" if not imgs else ("pass" if not missing else ("warn" if len(missing) / len(imgs) < .3 else "fail")),
           f"{len(imgs) - len(missing)}/{len(imgs)} images have an alt attribute"
           + (f"; e.g. {missing[0][-60:]}" if missing else "")))
    add(_r("O6", "onpage", "medium", "pass" if p["viewport"] else "fail", p["viewport"] or "no viewport"))
    og = p["og"]
    og_have = [k for k in ("title", "description", "image") if og.get(k)]
    add(_r("O7", "onpage", "low", "pass" if len(og_have) == 3 else ("warn" if og_have else "fail"),
           f"og: {', '.join(og_have) or 'none'}; missing {', '.join(k for k in ('title', 'description', 'image') if k not in og_have) or '-'}"))
    n_int = len({l["url"] for l in p["internal_links"]})
    add(_r("O8", "onpage", "medium", "pass" if n_int >= 5 else "warn", f"{n_int} distinct internal links"))
    floor = 600 if is_article else 150
    wc = p["word_count"]
    add(_r("O9", "onpage", "medium", "pass" if wc >= floor else "warn",
           f"{wc} words visible without JavaScript (floor {floor} for {ptype})"))

    # ---------- GEO: answer readiness ----------
    paras = [b for tag, b in p["blocks"] if tag == "p" and len(b.split()) >= 8 and not BOILER_RE.search(b)]
    if ptype == "listing":
        add(_r("G1", "geo", "high", "na", "listing page"))
    else:
        lead = next((b for b in paras[:4] if len(b.split()) >= 20), None)
        add(_r("G1", "geo", "high", "review" if lead else "fail",
               f"lead paragraph: '{lead[:220]}'" if lead else
               "no paragraph of 20+ words near the top: nothing an AI engine can quote as a direct answer"))
    long_p = [b for b in paras if len(b.split()) > 150]
    add(_r("G2", "geo", "medium",
           "na" if not paras else ("pass" if not long_p else "warn"),
           f"{len(paras)} paragraphs; {len(long_p)} longer than 150 words"))
    qh = [h for lvl, h in p["headings"] if lvl >= 2 and QUESTION_RE.search(h)]
    faq_ld = any("FAQPage" in _types(i) for i in p["ld_items"])
    if ptype in ("article", "page", "product") or qh or faq_ld:
        add(_r("G3", "geo", "medium", "pass" if (qh or faq_ld) else "warn",
               f"{len(qh)} question headings" + (", FAQPage schema" if faq_ld else "")
               + (f": '{qh[0][:80]}'" if qh else "")))
    else:
        add(_r("G3", "geo", "medium", "na", f"{ptype} page"))
    struct = p["counts"]["ul"] + p["counts"]["ol"] + p["counts"]["table"]
    add(_r("G4", "geo", "low", "pass" if struct else ("warn" if is_article else "na"),
           f"{p['counts']['ul'] + p['counts']['ol']} lists, {p['counts']['table']} tables"))
    if is_article:
        nums = len(re.findall(r"\b\d+(?:[.,]\d+)?\s*(?:%|triệu|tỷ|nghìn|million|billion)", p["text"], re.I))
        root = ".".join(urlparse(p["url"]).netloc.lower().split(".")[-3:]).removeprefix("www.")
        ext = [l for l in p["external_links"] if "nofollow" not in l["rel"]
               and not urlparse(l["url"]).netloc.lower().endswith(root)
               and not re.search(r"facebook|instagram|youtube|tiktok|zalo|twitter|x\.com|linkedin", l["url"])]
        add(_r("G5", "geo", "medium",
               "pass" if ext else ("fail" if nums else "warn"),
               f"{nums} figures in text, {len(ext)} outbound source links"
               + (f" (e.g. {ext[0]['url'][:70]})" if ext else "")
               + "; credibility of sources is not verified"))
    else:
        add(_r("G5", "geo", "medium", "na", f"{ptype} page"))
    ent_types = {(_base_type(t) or t) for it in p["ld_items"] for t in _types(it)}
    has_ent = bool(ent_types & {"Organization", "LocalBusiness"})
    if ptype == "home":
        add(_r("G6", "geo", "high", "pass" if has_ent else "fail",
               "Organization/LocalBusiness schema found" if has_ent else
               "no Organization/LocalBusiness schema: engines must guess who the business is"))
    else:
        add(_r("G6", "geo", "high", "na" if not has_ent else "pass",
               "entity schema checked on the home page" if not has_ent else "entity schema present"))

    # ---------- trust (E-E-A-T signals) ----------
    if is_article:
        authors = [it.get("author") for it in p["ld_items"] if it.get("author")]
        byline = re.search(r"\b(tác giả|bởi|viết bởi|by)\s*[:\-]?\s*[A-ZĐ][\wÀ-ỹ]+", p["text"])
        add(_r("T1", "trust", "medium", "pass" if (authors or p["author_meta"] or byline) else "fail",
               f"author: {str(authors[0])[:60] if authors else p['author_meta'] or (byline.group(0) if byline else 'none found')}"))
        dates = [it.get("datePublished") for it in p["ld_items"] if it.get("datePublished")]
        dates += [p["published_meta"]] if p["published_meta"] else []
        dates += p["time_tags"]
        visible = re.search(r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b", p["text"])
        add(_r("T2", "trust", "medium", "pass" if dates else ("warn" if visible else "fail"),
               f"machine-readable date: {dates[0] if dates else 'none'}"
               + (f"; visible date '{visible.group(0)}'" if visible and not dates else "")))
    else:
        add(_r("T1", "trust", "medium", "na", f"{ptype} page"))
        add(_r("T2", "trust", "medium", "na", f"{ptype} page"))
    urls = " ".join(l["url"] for l in p["internal_links"])
    texts = " ".join(l["text"].lower() for l in p["internal_links"])
    about = bool(ABOUT_RE.search(urls) or re.search(r"giới thiệu|về chúng tôi|about", texts))
    contact = bool(CONTACT_RE.search(urls) or re.search(r"liên hệ|contact", texts))
    add(_r("T3", "trust", "medium", "pass" if about and contact else "warn",
           f"about link: {'yes' if about else 'no'}, contact link: {'yes' if contact else 'no'}"))
    if ptype == "home" or CONTACT_RE.search(p["url"]):
        hay = p["title"] + " " + p["text"]
        phone = PHONE_RE.search(hay)
        ph = phone.group(0) if phone else (p["tel_links"][0][4:] if p["tel_links"] else None)
        addr = ADDRESS_RE.search(p["text"])
        add(_r("T4", "trust", "low", "pass" if ph and addr else ("warn" if ph or addr else "fail"),
               f"phone: {ph or 'none'}; address-like text: {addr.group(0) if addr else 'none'}"))
    else:
        add(_r("T4", "trust", "low", "na", "checked on home and contact pages"))

    # ---------- schema ----------
    if p["ld_errors"]:
        add(_r("S1", "schema", "high", "fail", "invalid JSON-LD: " + "; ".join(p["ld_errors"][:2])))
    elif p["ld_blocks"]:
        add(_r("S1", "schema", "high", "pass", f"{p['ld_blocks']} JSON-LD blocks parse"))
    else:
        add(_r("S1", "schema", "high", "warn", "no JSON-LD"))
    problems, checked = [], []
    for it in p["ld_items"]:
        for t in _types(it):
            base = _base_type(t)
            if not base:
                continue
            req, rec = SCHEMA_RULES[base]
            miss = [k for k in req if not it.get(k)]
            soft = [k for k in rec if not it.get(k)]
            checked.append(t)
            if miss:
                problems.append(f"{t} missing required {miss}")
            elif soft:
                problems.append(f"{t} missing recommended {soft}")
    if not checked:
        add(_r("S2", "schema", "medium", "na", "no supported schema type to validate"))
    else:
        hard = [x for x in problems if "required" in x]
        add(_r("S2", "schema", "medium", "fail" if hard else ("warn" if problems else "pass"),
               f"types {sorted(set(checked))}" + (f"; {'; '.join(problems[:3])}" if problems else "")))
    return out


def site_checks(site: dict, pages: list[dict]) -> list[dict]:
    """site: facts gathered by crawl.py (robots, sitemap, llms, probes...)."""
    out: list[dict] = []
    add = out.append
    rb = site["robots"]
    add(_r("X1", "site", "medium", "pass" if rb["status"] == 200 else "warn",
           f"robots.txt HTTP {rb['status']}"))
    sm = site["sitemap"]
    add(_r("X2", "site", "high", "pass" if sm["urls"] else "fail",
           f"sitemap: {sm['source'] or 'not found'} ({sm['urls']} URLs); tried {', '.join(sm['tried'])}"))
    blocked_search = [b for b, info in rb["bots"].items() if info["purpose"] == "search" and not info["allowed"]]
    blocked_train = [b for b, info in rb["bots"].items() if info["purpose"] == "training" and not info["allowed"]]
    add(_r("X3", "site", "high", "fail" if blocked_search else "pass",
           "robots.txt blocks search/answer crawlers: " + (", ".join(blocked_search) or "none")
           + "; training-only crawlers blocked: " + (", ".join(blocked_train) or "none")))
    pr = site["probe"]
    if pr:
        blocked = [b for b, code in pr["codes"].items() if code in (401, 403, 429, 503)]
        add(_r("X4", "site", "high", "unknown" if blocked else "pass",
               f"spoofed user-agent fetches: {pr['codes']} (normal browser: {pr['browser']}). "
               + ("A firewall answers bot user-agents differently. Real crawlers verified by IP may still "
                  "pass, so check the CDN/WAF bot settings (e.g. Cloudflare AI Crawl Control) before concluding."
                  if blocked else "no difference between browser and bot user-agents")))
    else:
        add(_r("X4", "site", "high", "unknown", "probe skipped (offline mode)"))
    ll = site["llms"]
    add(_r("X5", "site", "low", "pass" if ll["status"] == 200 and ll["looks_valid"] else "warn",
           f"/llms.txt HTTP {ll['status']}" + ("" if ll["status"] != 200 else f", markdown-like: {ll['looks_valid']}")
           + ". Optional: no major engine has confirmed using it; Google ignores it."))
    hr = site["https_redirect"]
    add(_r("X6", "site", "medium", "pass" if hr["ok"] else ("unknown" if hr["ok"] is None else "fail"),
           hr["evidence"]))
    nf = site["not_found"]
    add(_r("X7", "site", "low", "pass" if nf == 404 or nf == 410 else ("unknown" if nf is None else "fail"),
           f"random missing URL returns HTTP {nf}" + ("" if nf in (404, 410, None) else " (soft 404)")))
    titles: dict[str, list[str]] = {}
    descs: dict[str, list[str]] = {}
    for p in pages:
        if p.get("title"):
            titles.setdefault(p["title"], []).append(p["url"])
        if p.get("description"):
            descs.setdefault(p["description"], []).append(p["url"])
    dup_t = {k: v for k, v in titles.items() if len(v) > 1}
    dup_d = {k: v for k, v in descs.items() if len(v) > 1}
    n = len(pages)
    add(_r("X8", "site", "medium",
           "na" if n < 2 else ("pass" if not dup_t and not dup_d else "warn"),
           f"{n} pages: {sum(len(v) for v in dup_t.values())} share a title, "
           f"{sum(len(v) for v in dup_d.values())} share a description"
           + (f"; e.g. '{next(iter(dup_t))[:60]}'" if dup_t else "")))
    js = site.get("render")
    if js and js["rendered_words"] < 0.6 * js["raw_words"]:
        add(_r("X9", "site", "high", "unknown",
               f"headless browser saw fewer words ({js['rendered_words']}) than raw HTML ({js['raw_words']}): "
               "it was probably served a bot check or a cookie wall, so the comparison is not reliable"))
    elif js:
        add(_r("X9", "site", "high", "fail" if js["hidden_ratio"] > .5 else ("warn" if js["hidden_ratio"] > .2 else "pass"),
               f"{js['raw_words']} words in raw HTML vs {js['rendered_words']} after JavaScript on {js['url']}"))
    else:
        why = site.get("render_error") or "skipped (run with --render)"
        add(_r("X9", "site", "high", "unknown", f"JavaScript rendering not compared: {why}"))
    return out


POINTS = {"pass": 1.0, "warn": 0.5, "fail": 0.0}
WEIGHT = {"high": 3, "medium": 2, "low": 1}


def score(results: list[dict]) -> dict:
    """Severity-weighted share of points. na/unknown/review are left out of the
    denominator, and the counts are returned so a report can show them."""
    scored = [r for r in results if r["status"] in POINTS]
    if not scored:
        return {"score": None, "counted": 0, "total": len(results)}
    w = sum(WEIGHT[r["severity"]] for r in scored)
    s = sum(WEIGHT[r["severity"]] * POINTS[r["status"]] for r in scored) / w
    return {"score": round(100 * s), "counted": len(scored), "total": len(results)}
