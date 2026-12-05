#!/usr/bin/env python3
"""GEO + SEO site audit: crawl a sample of pages, run the checks, write audit.json.

Usage:
  python audit.py https://example.com [--max-pages 12] [--out DIR] [--render] [--psi]
                  [--competitor https://rival.com ...]
  python audit.py page.html [more.html ...] --offline     # saved HTML, no network

Standard library only. --render needs Playwright (optional); --psi calls the free
PageSpeed Insights API (optional, rate limited without a key: set PSI_API_KEY).
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import uuid
import xml.etree.ElementTree as ET
from collections import OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks import AI_BOTS, GROUPS, page_checks, page_type, score, site_checks  # noqa: E402
from fixes import write_fixes  # noqa: E402
from parse import parse_page  # noqa: E402

VERSION = "1.0.0"
UA = "Mozilla/5.0 (compatible; geo-seo-audit/1.0; +https://github.com/kalzen/geo-seo-audit-skill)"
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/131.0 Safari/537.36")
SKIP_PATH = re.compile(r"/cdn-cgi/|/wp-admin/|/wp-json/|/cart|/gio-hang|/login|/dang-nhap|/search|/tim-kiem|\?", re.I)
SKIP_EXT = re.compile(r"\.(jpe?g|png|gif|webp|svg|pdf|zip|rar|mp4|mp3|docx?|xlsx?|pptx?|css|js|ico|xml|txt)(\?|$)", re.I)


# ----------------------------------------------------------------- network
def fetch(url: str, ua: str = UA, timeout: int = 20, follow: bool = True) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "text/html,*/*;q=0.8",
                                               "Accept-Language": "vi,en;q=0.8"})
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(req, timeout=timeout) as r:
            body = r.read(3_000_000)
            if r.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            return {"status": r.status, "url": r.geturl(), "headers": {k.lower(): v for k, v in r.headers.items()},
                    "body": _decode(body, r.headers.get_content_charset())}
    except urllib.error.HTTPError as e:
        body = e.read(200_000) if hasattr(e, "read") else b""
        return {"status": e.code, "url": url, "headers": {k.lower(): v for k, v in (e.headers or {}).items()},
                "body": _decode(body, None)}
    except Exception as e:  # DNS, TLS, timeout
        return {"status": 0, "url": url, "headers": {}, "body": "", "error": str(e)[:200]}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _decode(b: bytes, cs: str | None) -> str:
    for enc in filter(None, [cs, "utf-8", "cp1258", "latin-1"]):
        try:
            return b.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return b.decode("utf-8", "replace")


def norm_host(u: str) -> str:
    return urllib.parse.urlparse(u).netloc.lower().removeprefix("www.")


# ----------------------------------------------------------------- site facts
def robots_facts(base: str) -> tuple[dict, urllib.robotparser.RobotFileParser]:
    r = fetch(urllib.parse.urljoin(base, "/robots.txt"))
    rp = urllib.robotparser.RobotFileParser()
    text = r["body"] if r["status"] == 200 else ""
    rp.parse(text.splitlines())
    bots = OrderedDict()
    for token, owner, purpose in AI_BOTS:
        bots[token] = {"owner": owner, "purpose": purpose,
                       "allowed": rp.can_fetch(token, base) if text else True}
    sitemaps = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", text)
    return {"status": r["status"], "text": text[:4000], "bots": bots, "sitemaps": sitemaps}, rp


def sitemap_urls(base: str, declared: list[str], limit: int = 2000) -> dict:
    tried, found, source = [], [], None
    queue = declared + [urllib.parse.urljoin(base, p) for p in
                        ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml", "/sitemap")]
    seen = set()
    children = 0
    while queue and len(found) < limit:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        tried.append(urllib.parse.urlparse(sm).path or sm)
        r = fetch(sm)
        if r["status"] != 200 or "<" not in r["body"][:200]:
            continue
        try:
            root = ET.fromstring(r["body"].encode("utf-8", "replace"))
        except ET.ParseError:
            continue
        locs = [e.text.strip() for e in root.iter() if e.tag.endswith("loc") and e.text]
        if root.tag.endswith("sitemapindex"):
            source = source or sm
            for c in locs:
                if children < 5:
                    queue.insert(0, c)
                    children += 1
        else:
            source = source or sm
            found += locs
    return {"source": source, "urls": len(found), "list": found[:limit], "tried": tried[:6]}


NEWS_RE = re.compile(r"tin-tuc|tintuc|blog|news|bai-viet|kien-thuc|cam-nang", re.I)
HUB_RE = re.compile(r"tin-tuc|tintuc|blog|news|bai-viet|kien-thuc|cam-nang|san-pham|product|danh-muc|category|dich-vu|service", re.I)


def template_key(u: str) -> str:
    path = urllib.parse.urlparse(u).path.lower()
    segs = [s for s in path.split("/") if s]
    if not segs:
        return "/"
    if len(segs) == 1:
        return "/<page>"
    tail = re.sub(r"\d+", "#", segs[-1])
    return f"/{segs[0]}/" + ("<id>" if "#" in tail or len(segs) > 2 else "<slug>")


def discover_links(home_parsed: dict, base: str, rp, delay: float) -> list[tuple[str, str]]:
    """No sitemap: links on the home page, plus links found on up to 3 hub pages
    (news, products, services) so deeper templates such as articles get sampled."""
    host = norm_host(base)
    seen: set[str] = {base.rstrip("/")}
    out: list[tuple[str, str]] = []

    def take(links, key_fn):
        new = []
        for l in links:
            u = l["url"].split("#")[0]
            if u.rstrip("/") in seen or SKIP_EXT.search(u) or SKIP_PATH.search(u) or norm_host(u) != host:
                continue
            seen.add(u.rstrip("/"))
            out.append((u, key_fn(u)))
            new.append(u)
        return new

    level1 = take(home_parsed["internal_links"], template_key)
    firsts = [urllib.parse.urlparse(u).path.strip("/").split("/")[0] for u in level1]
    lang_prefix = "/" + max(set(firsts), key=firsts.count) if firsts else "/"
    hubs = [u for u in level1 if HUB_RE.search(urllib.parse.urlparse(u).path)]
    # news hubs first (they lead to articles), then the home page's own language
    hubs.sort(key=lambda u: (not NEWS_RE.search(u), not urllib.parse.urlparse(u).path.startswith(lang_prefix)))
    hubs = hubs[:3]
    out[:] = [(u, "hub" if u in hubs else k) for u, k in out]  # make sure hubs get sampled
    for hub in hubs:
        if not rp.can_fetch(UA, hub):
            continue
        time.sleep(delay)
        r = fetch(hub)
        if r["status"] != 200:
            continue
        hub_path = urllib.parse.urlparse(hub).path
        take(parse_page(r["body"], r["url"])["internal_links"], lambda u, h=hub_path: f"via {h}")
    return out


def pick_pages(home: str, candidates: list[tuple[str, str]], max_pages: int) -> list[str]:
    """Home first, then round-robin across buckets so one audit sees every page type."""
    buckets: OrderedDict[str, list[str]] = OrderedDict()
    for u, key in candidates:
        if u.rstrip("/") != home.rstrip("/"):
            buckets.setdefault(key, []).append(u)
    picked = [home]
    while len(picked) < max_pages and any(buckets.values()):
        for k in list(buckets):
            if buckets[k] and len(picked) < max_pages:
                picked.append(buckets[k].pop(0))
    return picked


def probe_bots(url: str) -> dict:
    codes = {}
    browser = fetch(url, BROWSER_UA)["status"]
    for token in ("OAI-SearchBot", "GPTBot", "ClaudeBot", "PerplexityBot", "Googlebot"):
        ua = f"Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; {token}/1.0)"
        codes[token] = fetch(url, ua)["status"]
        time.sleep(0.3)
    return {"browser": browser, "codes": codes}


def https_redirect(base: str) -> dict:
    p = urllib.parse.urlparse(base)
    http_url = urllib.parse.urlunparse(("http", p.netloc, "/", "", "", ""))
    r = fetch(http_url, follow=False)
    loc = r["headers"].get("location", "")
    if r["status"] == 0:
        return {"ok": None, "evidence": f"http:// not reachable ({r.get('error', '')[:60]})"}
    ok = r["status"] in (301, 308, 302, 307) and loc.startswith("https://")
    return {"ok": ok, "evidence": f"http:// -> HTTP {r['status']} {loc or ''}".strip()
            + ("" if r["status"] in (301, 308) or not ok else " (temporary redirect: prefer 301)")}


def llms_facts(base: str) -> dict:
    r = fetch(urllib.parse.urljoin(base, "/llms.txt"))
    body = r["body"] if r["status"] == 200 else ""
    looks = bool(re.match(r"\s*#\s+\S", body)) and "<html" not in body[:500].lower()
    return {"status": r["status"], "looks_valid": looks}


def psi(url: str) -> dict | None:
    q = {"url": url, "strategy": "mobile", "category": "performance"}
    if os.environ.get("PSI_API_KEY"):
        q["key"] = os.environ["PSI_API_KEY"]
    api = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?" + urllib.parse.urlencode(q)
    r = fetch(api, timeout=90)
    if r["status"] != 200:
        return {"error": f"PageSpeed API HTTP {r['status']}"}
    d = json.loads(r["body"])
    lh = d.get("lighthouseResult", {})
    a = lh.get("audits", {})
    field = d.get("loadingExperience", {}).get("metrics", {})
    return {
        "lab_score": round(100 * (lh.get("categories", {}).get("performance", {}).get("score") or 0)),
        "lcp": a.get("largest-contentful-paint", {}).get("displayValue"),
        "cls": a.get("cumulative-layout-shift", {}).get("displayValue"),
        "tbt": a.get("total-blocking-time", {}).get("displayValue"),
        "field": {k: v.get("category") for k, v in field.items()} or None,
    }


# ----------------------------------------------------------------- audit
def audit_page(url: str, raw: dict, home: str) -> dict:
    p = parse_page(raw["body"], raw["url"])
    p["url"] = raw["url"]
    ptype = page_type(p, home)
    res = page_checks(p, raw["status"], raw["headers"], ptype)
    h1 = [h for lvl, h in p["headings"] if lvl == 1]
    return {
        "url": raw["url"], "requested": url, "type": ptype, "status": raw["status"],
        "title": p["title"], "description": p["description"], "h1": h1[:3],
        "word_count": p["word_count"], "schema_types": sorted({t for it in p["ld_items"]
                                                               for t in ([it["@type"]] if isinstance(it.get("@type"), str) else it.get("@type", []))}),
        "checks": res, "score": score(res),
        "_parsed": p,
    }


def group_scores(all_results: list[dict]) -> dict:
    return {g: score([r for r in all_results if r["group"] == g]) for g in GROUPS}


def run_site(target: str, args, label: str = "client") -> dict:
    base = target if target.endswith("/") else target + "/"
    home = fetch(base)
    if home["status"] == 0:
        sys.exit(f"cannot reach {base}: {home.get('error')}")
    base = home["url"]
    rb, rp = robots_facts(base)
    sm = sitemap_urls(base, rb["sitemaps"])
    home_page = audit_page(base, home, base)
    candidates = [(u, template_key(u)) for u in sm["list"] if norm_host(u) == norm_host(base)] or \
        discover_links(home_page["_parsed"], base, rp, args.delay)
    candidates = [(u, k) for u, k in candidates if rp.can_fetch(UA, u) and not SKIP_EXT.search(u)]
    urls = pick_pages(base, candidates, args.max_pages)
    pages = [home_page]
    for u in urls[1:]:
        time.sleep(args.delay)
        raw = fetch(u)
        if raw["status"] == 0:
            continue
        pages.append(audit_page(u, raw, base))
        print(f"  [{label}] {raw['status']} {pages[-1]['type']:8} {u}", file=sys.stderr)
    site = {
        "robots": rb, "sitemap": {k: v for k, v in sm.items() if k != "list"},
        "llms": llms_facts(base), "https_redirect": https_redirect(base),
        "not_found": fetch(urllib.parse.urljoin(base, f"/zz-missing-{uuid.uuid4().hex[:8]}"))["status"] or None,
        "probe": None if args.no_probe else probe_bots(base),
        "render": None, "psi": None, "candidates_seen": len(candidates),
        "discovery": "sitemap" if sm["list"] else "links from home page",
    }
    if args.render:
        try:
            from render_check import compare_render
            site["render"] = compare_render(base, home["body"])
        except Exception as e:  # Playwright missing or browser not installed
            site["render_error"] = str(e)[:200]
    if args.psi:
        site["psi"] = psi(base)
    sres = site_checks(site, pages)
    if site.get("psi") and "lab_score" in site["psi"]:
        s = site["psi"]["lab_score"]
        sres.append({"id": "X10", "group": "site", "severity": "medium",
                     "status": "pass" if s >= 90 else ("warn" if s >= 50 else "fail"),
                     "evidence": f"mobile lab score {s}, LCP {site['psi']['lcp']}, CLS {site['psi']['cls']}, "
                                 f"TBT {site['psi']['tbt']}; field data: {site['psi']['field'] or 'not enough Chrome users'}"})
    else:
        sres.append({"id": "X10", "group": "site", "severity": "medium", "status": "unknown",
                     "evidence": "speed not measured" + (f" ({site['psi']['error']})" if site.get("psi") else " (run with --psi)")})
    return finish(base, pages, site, sres, args)


def run_offline(files: list[str], args) -> dict:
    pages = []
    home = args.url_context or "https://example.invalid/"
    for i, f in enumerate(files):
        html = Path(f).read_text(encoding="utf-8", errors="replace")
        url = home if i == 0 else urllib.parse.urljoin(home, Path(f).stem + ".html")
        pages.append(audit_page(url, {"status": 200, "url": url, "headers": {}, "body": html}, home))
    sres = [{"id": x, "group": "site", "severity": "medium", "status": "unknown",
             "evidence": "offline mode: site files, headers and crawler access not measured"}
            for x in ("X1", "X2", "X3", "X4", "X5", "X6", "X7", "X9", "X10")]
    site = {"offline": True, "files": files}
    return finish(home, pages, site, sres, args)


def finish(base, pages, site, sres, args) -> dict:
    all_res = sres + [r for p in pages for r in p["checks"]]
    # page checks are averaged per group across pages, site checks count once
    report = {
        "tool": {"name": "geo-seo-audit", "version": VERSION},
        "target": base, "date": dt.datetime.now().astimezone().isoformat(timespec="minutes"),
        "options": {"max_pages": args.max_pages, "render": args.render, "psi": args.psi},
        "site": site, "site_checks": sres,
        "pages": [{k: v for k, v in p.items() if k != "_parsed"} for p in pages],
        "scores": {"overall": score(all_res), "groups": group_scores(all_res)},
        "issues": aggregate(pages, sres),
        "unknown": [f"{r['id']}: {r['evidence']}" for r in all_res if r["status"] == "unknown"],
        "needs_review": [{"page": p["url"], "id": r["id"], "evidence": r["evidence"]}
                         for p in pages for r in p["checks"] if r["status"] == "review"],
    }
    report["_pages_parsed"] = [p["_parsed"] for p in pages]
    return report


def aggregate(pages, sres) -> list[dict]:
    """One row per failing check, with how many pages it hits: the base of the action plan."""
    rows: OrderedDict[str, dict] = OrderedDict()
    for r in sres:
        if r["status"] in ("fail", "warn"):
            rows[r["id"]] = {"id": r["id"], "group": r["group"], "severity": r["severity"],
                             "status": r["status"], "pages": ["(site)"], "evidence": [r["evidence"]]}
    for p in pages:
        for r in p["checks"]:
            if r["status"] not in ("fail", "warn"):
                continue
            row = rows.setdefault(r["id"], {"id": r["id"], "group": r["group"], "severity": r["severity"],
                                            "status": r["status"], "pages": [], "evidence": []})
            if r["status"] == "fail":
                row["status"] = "fail"
            row["pages"].append(p["url"])
            if len(row["evidence"]) < 3 and r["evidence"] not in row["evidence"]:
                row["evidence"].append(r["evidence"])
    rank = {"high": 0, "medium": 1, "low": 2}
    return sorted(rows.values(), key=lambda x: (x["status"] != "fail", rank[x["severity"]], -len(x["pages"])))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", nargs="+", help="site URL, or saved .html files with --offline")
    ap.add_argument("--max-pages", type=int, default=12)
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between page requests")
    ap.add_argument("--out", help="output folder (default audit-<host>-<date>)")
    ap.add_argument("--offline", action="store_true", help="audit saved HTML files, no network")
    ap.add_argument("--url-context", help="original URL of the saved HTML (offline mode)")
    ap.add_argument("--render", action="store_true", help="compare raw vs JavaScript-rendered HTML (Playwright)")
    ap.add_argument("--psi", action="store_true", help="measure speed with PageSpeed Insights")
    ap.add_argument("--no-probe", action="store_true", help="skip the bot user-agent probe")
    ap.add_argument("--competitor", action="append", default=[], help="competitor URL (max 3)")
    args = ap.parse_args()

    if args.offline:
        rep = run_offline(args.target, args)
        host = norm_host(rep["target"]) or "offline"
    else:
        rep = run_site(args.target[0], args)
        host = norm_host(rep["target"])
        comp = []
        for c in args.competitor[:3]:
            print(f"competitor {c}", file=sys.stderr)
            sub = argparse.Namespace(**{**vars(args), "max_pages": min(5, args.max_pages), "render": False, "psi": False})
            r = run_site(c, sub, label="competitor")
            comp.append({"target": r["target"], "scores": r["scores"],
                         "site_checks": r["site_checks"], "pages": len(r["pages"])})
        rep["competitors"] = comp
    out = Path(args.out or f"audit-{host}-{dt.date.today():%Y%m%d}")
    out.mkdir(parents=True, exist_ok=True)
    parsed = rep.pop("_pages_parsed")
    (out / "audit.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    write_fixes(out / "fixes", rep, parsed)
    s = rep["scores"]
    print(json.dumps({"out": str(out), "overall": s["overall"], "groups": {g: v["score"] for g, v in s["groups"].items()},
                      "pages": len(rep["pages"]), "issues": len(rep["issues"]), "unknown": len(rep["unknown"]),
                      "needs_review": len(rep["needs_review"])}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
