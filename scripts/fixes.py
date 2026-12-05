"""Draft fix files built from what the audit saw. Every draft must be checked by a
person before it goes live: the script can only copy facts that are on the pages."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from urllib.parse import urlparse

SOCIAL = re.compile(r"facebook\.com|instagram\.com|youtube\.com|tiktok\.com|linkedin\.com|zalo\.me|x\.com|twitter\.com", re.I)


def _site_name(home: dict) -> str:
    og = home["og"].get("title") or ""
    title = home["title"] or og
    for sep in (" | ", " - ", " – ", " — ", ": "):
        if sep in title:
            return title.split(sep)[0].strip()
    return title.strip() or urlparse(home["url"]).netloc


def write_fixes(folder: Path, rep: dict, parsed: list[dict]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    home = parsed[0]
    name = _site_name(home)
    base = rep["target"].rstrip("/")

    # 1. robots.txt block for AI crawlers
    (folder / "robots-ai.txt").write_text(
        "# Add to robots.txt. Search/answer crawlers decide whether the site can be cited.\n"
        "# Training crawlers are a business choice: Allow or Disallow, both are valid.\n"
        "User-agent: OAI-SearchBot\nAllow: /\n\n"
        "User-agent: Claude-SearchBot\nAllow: /\n\n"
        "User-agent: PerplexityBot\nAllow: /\n\n"
        "# Training (choose):\n"
        "User-agent: GPTBot\nAllow: /\n\n"
        "User-agent: ClaudeBot\nAllow: /\n\n"
        "User-agent: Google-Extended\nAllow: /\n\n"
        f"Sitemap: {base}/sitemap.xml\n"
        "\n# If a CDN/WAF (Cloudflare, etc.) blocks bots, robots.txt alone is not enough:\n"
        "# allow verified search/answer bots in the firewall's bot settings too.\n",
        encoding="utf-8")

    # 2. llms.txt draft
    lines = [f"# {name}", "", f"> {home['description'] or 'VERIFY: one-sentence description of the business'}", ""]
    lines.append("## Main pages")
    for p in parsed:
        desc = (p["description"] or "").strip()
        lines.append(f"- [{p['title'] or p['url']}]({p['url']})" + (f": {desc}" if desc else ""))
    lines += ["", "## Contact", "- VERIFY: hotline, email, address"]
    (folder / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 3. Organization JSON-LD skeleton
    # keep only links to a real profile (a bare "tiktok.com" is a placeholder, not a profile)
    social = sorted({l["url"].split("?")[0] for l in home["external_links"]
                     if SOCIAL.search(l["url"]) and urlparse(l["url"]).path.strip("/")})
    logo = next((i["src"] for i in home["images"] if i["src"] and re.search(r"logo", i["src"], re.I)), None) \
        or home["og"].get("image")
    tel = home["tel_links"][0][4:] if home["tel_links"] else None
    if not tel:
        m = re.search(r"\b1[89]00[\s.]?\d{4}\b|(?:\+84|\b0)\d{9}\b", home["title"] + " " + home["text"])
        tel = m.group(0) if m else None
    org = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": name,
        "url": base + "/",
        "logo": (logo if (logo or "").startswith("http") else (base + "/" + (logo or "VERIFY-logo.png").lstrip("/"))),
        "description": home["description"] or "VERIFY",
        "telephone": tel or "VERIFY",
        "sameAs": social or ["VERIFY: official social profile URLs"],
    }
    (folder / "organization.jsonld").write_text(
        '<script type="application/ld+json">\n' + json.dumps(org, ensure_ascii=False, indent=2) + "\n</script>\n",
        encoding="utf-8")

    # 4. Title / description sheet for rewriting
    with open(folder / "titles-descriptions.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["url", "type", "current_title", "title_len", "current_description", "desc_len", "h1",
                    "proposed_title", "proposed_description"])
        for pg in rep["pages"]:
            w.writerow([pg["url"], pg["type"], pg["title"], len(pg["title"] or ""), pg["description"] or "",
                        len(pg["description"] or ""), " | ".join(pg["h1"]), "", ""])
