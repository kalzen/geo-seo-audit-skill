#!/usr/bin/env python3
"""Turn audit.json (+ the agent's review.json) into a white-label HTML report, and PDF.

Usage:
  python report.py AUDIT_DIR [--review AUDIT_DIR/review.json] [--lang vi|en] [--pdf]

review.json is written by the agent after reading audit.json (see templates/review.example.json):
summary, top actions, status overrides for checks that need judgement, agency branding.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import html
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import aggregate  # noqa: E402
from catalog import CHECKS, GROUP_NAMES, STATUS_NAMES  # noqa: E402
from checks import GROUPS, score  # noqa: E402

T = {
    "vi": {
        "title": "Báo cáo audit SEO + GEO", "prepared": "Thực hiện bởi", "date": "Ngày audit",
        "summary": "Tóm tắt", "overall": "Điểm tổng", "counted": "tính trên {c}/{t} mục đo được",
        "groups": "Điểm theo nhóm", "actions": "Việc nên làm trước", "effort": "Công sức", "impact": "Tác động",
        "owner": "Người làm", "bots": "Bot AI có vào được site không?", "bot": "Bot", "owner_col": "Của",
        "purpose": "Vai trò", "robots": "robots.txt", "probe": "Thử truy cập",
        "purposes": {"search": "Tìm kiếm / trả lời", "training": "Huấn luyện mô hình", "user": "Đọc theo yêu cầu người dùng"},
        "allowed": "Cho phép", "blocked": "Chặn", "issues": "Tất cả vấn đề tìm thấy", "check": "Mục kiểm tra",
        "level": "Mức", "pages": "Số trang", "evidence": "Bằng chứng", "fix": "Cách sửa",
        "sev": {"high": "Cao", "medium": "Vừa", "low": "Thấp"},
        "pagetable": "Các trang đã audit", "type": "Loại", "score": "Điểm", "words": "Số chữ",
        "unknown": "Những gì báo cáo này KHÔNG đo", "fixes": "File sửa lỗi kèm theo",
        "fixes_note": "Các file nháp dưới đây lấy dữ kiện từ chính trang web. Kiểm tra lại từng dữ kiện trước khi đưa lên site.",
        "competitors": "So với đối thủ", "site": "Site", "method": "Phương pháp",
        "honesty": ("Điểm số là điểm của bộ kiểm tra này: tỷ lệ mục đạt, có trọng số theo mức độ, chỉ tính các mục đo được. "
                    "Điểm không đo thứ hạng Google, lượng truy cập, hay việc ChatGPT, Perplexity, Google AI có nhắc tới "
                    "doanh nghiệp hay không. Những kết quả đó cần quan sát riêng."),
        "method_text": ("Công cụ tải {n} trang mẫu (lấy từ {disc}), đọc HTML gốc như một bot không chạy JavaScript, "
                        "và chấm {k} mục trên mỗi trang cùng {s} mục toàn site. Mục cần phán đoán nội dung đã được "
                        "người/agent đọc lại trước khi tính điểm."),
        "types": {"home": "Trang chủ", "article": "Bài viết", "product": "Sản phẩm", "listing": "Danh mục", "page": "Trang"},
        "none": "Không có", "fix_files": {
            "robots-ai.txt": "Khối robots.txt cho bot AI",
            "llms.txt": "Bản nháp llms.txt",
            "organization.jsonld": "JSON-LD Organization để chèn vào trang chủ",
            "titles-descriptions.csv": "Bảng tiêu đề và mô tả hiện tại, có cột để viết lại"},
        "observed": "Bộ câu hỏi để tự kiểm tra trên AI",
        "observed_note": ("Hỏi nguyên văn các câu dưới đây trên ChatGPT, Perplexity, Gemini và ghi lại doanh nghiệp có được "
                          "nhắc hoặc dẫn link không. Đây là quan sát mẫu tại một thời điểm, không phải chỉ số."),
    },
    "en": {
        "title": "SEO + GEO audit report", "prepared": "Prepared by", "date": "Audit date",
        "summary": "Summary", "overall": "Overall score", "counted": "based on {c}/{t} measured checks",
        "groups": "Scores by area", "actions": "Do these first", "effort": "Effort", "impact": "Impact",
        "owner": "Owner", "bots": "Can AI crawlers reach the site?", "bot": "Bot", "owner_col": "Owner",
        "purpose": "Role", "robots": "robots.txt", "probe": "Probe",
        "purposes": {"search": "Search / answers", "training": "Model training", "user": "User-triggered fetch"},
        "allowed": "Allowed", "blocked": "Blocked", "issues": "All issues found", "check": "Check",
        "level": "Severity", "pages": "Pages", "evidence": "Evidence", "fix": "Fix",
        "sev": {"high": "High", "medium": "Medium", "low": "Low"},
        "pagetable": "Pages audited", "type": "Type", "score": "Score", "words": "Words",
        "unknown": "What this report does NOT measure", "fixes": "Fix files included",
        "fixes_note": "These drafts copy facts from the site itself. Verify every fact before publishing.",
        "competitors": "Competitor comparison", "site": "Site", "method": "Method",
        "honesty": ("Scores are this checklist's scores: severity-weighted share of passed checks, counting measured checks only. "
                    "They do not measure Google rankings, traffic, or whether ChatGPT, Perplexity or Google AI mention the "
                    "business. Those outcomes need separate observation."),
        "method_text": ("The tool fetched {n} sample pages ({disc}), read the raw HTML the way a non-JavaScript crawler does, "
                        "and ran {k} checks per page plus {s} site-wide checks. Checks that need judgement were reviewed "
                        "by a person/agent before scoring."),
        "types": {"home": "Home", "article": "Article", "product": "Product", "listing": "Listing", "page": "Page"},
        "none": "None", "fix_files": {
            "robots-ai.txt": "robots.txt block for AI crawlers", "llms.txt": "llms.txt draft",
            "organization.jsonld": "Organization JSON-LD for the home page",
            "titles-descriptions.csv": "Current titles/descriptions with columns for rewrites"},
        "observed": "Prompt sheet for checking AI answers yourself",
        "observed_note": ("Ask these exact questions in ChatGPT, Perplexity and Gemini and note whether the business is "
                          "mentioned or linked. This is a point-in-time sample, not a metric."),
    },
}

CSS = """
@page { size: A4; margin: 14mm 12mm; }
* { box-sizing: border-box; }
body { font-family: 'Be Vietnam Pro', 'Segoe UI', Roboto, Arial, sans-serif; color: #1d2430; margin: 0;
       font-size: 13px; line-height: 1.55; background: #fff; }
.wrap { max-width: 980px; margin: 0 auto; padding: 28px; }
.cover { background: var(--brand); color: #fff; border-radius: 18px; padding: 34px 36px; display: flex;
         justify-content: space-between; align-items: flex-end; gap: 24px; }
.cover h1 { margin: 0 0 6px; font-size: 30px; line-height: 1.2; }
.cover .site { font-size: 17px; opacity: .92; }
.cover .meta { font-size: 12px; opacity: .85; text-align: right; }
.cover img { max-height: 46px; max-width: 160px; background: #fff; border-radius: 8px; padding: 6px; display: block;
             margin: 0 0 10px auto; }
h2 { font-size: 19px; margin: 34px 0 12px; padding-bottom: 6px; border-bottom: 2px solid var(--brand); break-after: avoid; }
.grid { display: grid; grid-template-columns: 220px 1fr; gap: 26px; align-items: center; margin-top: 26px; }
.gauge { text-align: center; }
.gauge .lbl { font-weight: 600; margin-top: 4px; }
.gauge .sub { font-size: 11px; color: #667085; }
.bars .row { display: grid; grid-template-columns: 190px 1fr 74px; gap: 10px; align-items: center; margin: 7px 0; }
.bar { height: 12px; background: #eef0f4; border-radius: 6px; overflow: hidden; }
.bar i { display: block; height: 100%; border-radius: 6px; }
.bars .n { font-weight: 700; text-align: right; }
.bars .n small { font-weight: 400; color: #8a94a6; font-size: 10px; display: block; }
.summary { background: #f6f7f9; border-left: 4px solid var(--brand); padding: 14px 18px; border-radius: 8px; font-size: 14px; }
.action { border: 1px solid #e3e6ec; border-radius: 12px; padding: 14px 16px; margin: 10px 0; break-inside: avoid; }
.action h3 { margin: 0 0 6px; font-size: 15px; }
.action .num { display: inline-block; width: 24px; height: 24px; border-radius: 50%; background: var(--brand); color: #fff;
               text-align: center; line-height: 24px; font-size: 12px; margin-right: 8px; }
.tags span { display: inline-block; font-size: 11px; background: #f0f2f5; border-radius: 20px; padding: 2px 10px; margin: 6px 6px 0 0; }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th { text-align: left; background: #f3f4f7; font-weight: 600; padding: 7px 8px; }
td { padding: 7px 8px; border-bottom: 1px solid #eceef2; vertical-align: top; }
tr { break-inside: avoid; }
.pill { display: inline-block; padding: 1px 9px; border-radius: 20px; font-size: 11px; font-weight: 600; white-space: nowrap; }
.fail { background: #fde8e8; color: #b42318; } .warn { background: #fff4e0; color: #a35c00; }
.pass { background: #e6f6ec; color: #18794e; } .unknown, .na, .review { background: #eef0f4; color: #4b5565; }
.ev { color: #5b6474; font-size: 11px; word-break: break-word; }
.muted { color: #667085; font-size: 12px; }
ul.unk li { margin: 4px 0; }
code { background: #f3f4f7; padding: 1px 5px; border-radius: 4px; font-size: 11px; }
.footer { margin-top: 40px; font-size: 11px; color: #8a94a6; border-top: 1px solid #eceef2; padding-top: 10px; }
"""


def esc(x) -> str:
    return html.escape(str(x if x is not None else ""))


def color_for(s):
    if s is None:
        return "#9aa3b2"
    return "#18794e" if s >= 80 else ("#d98a00" if s >= 55 else "#c0392b")


def gauge(s, size=180) -> str:
    r, c = 70, 2 * 3.14159 * 70
    frac = (s or 0) / 100
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 180 180"><circle cx="90" cy="90" r="{r}" fill="none" '
            f'stroke="#eef0f4" stroke-width="16"/><circle cx="90" cy="90" r="{r}" fill="none" stroke="{color_for(s)}" '
            f'stroke-width="16" stroke-linecap="round" stroke-dasharray="{c * frac:.1f} {c:.1f}" transform="rotate(-90 90 90)"/>'
            f'<text x="90" y="100" text-anchor="middle" font-size="44" font-weight="700" fill="#1d2430">'
            f'{"–" if s is None else s}</text><text x="90" y="124" text-anchor="middle" font-size="12" fill="#8a94a6">/100</text></svg>')


def apply_review(rep: dict, review: dict) -> dict:
    rep = copy.deepcopy(rep)
    for o in review.get("overrides", []):
        targets = []
        if o.get("page") in (None, "site"):
            targets.append(rep["site_checks"])
        if o.get("page") != "site":
            targets += [p["checks"] for p in rep["pages"] if o.get("page") in (None, "*", p["url"])]
        for lst in targets:
            for r in lst:
                if r["id"] == o["id"]:
                    r["status"] = o["status"]
                    if o.get("note"):
                        r["evidence"] = f"{o['note']} — {r['evidence']}"
    for p in rep["pages"]:
        p["score"] = score(p["checks"])
    all_res = rep["site_checks"] + [r for p in rep["pages"] for r in p["checks"]]
    rep["scores"] = {"overall": score(all_res), "groups": {g: score([r for r in all_res if r["group"] == g]) for g in GROUPS}}
    rep["issues"] = aggregate(rep["pages"], rep["site_checks"])
    rep["still_review"] = [(p["url"], r["id"]) for p in rep["pages"] for r in p["checks"] if r["status"] == "review"]
    return rep


def auto_actions(rep: dict, li: int) -> list[dict]:
    out = []
    for i in rep["issues"][:5]:
        c = CHECKS.get(i["id"], (i["id"],) * 4)
        out.append({"title": c[li], "why": i["evidence"][0], "how": c[2 + li], "checks": [i["id"]],
                    "impact": {"high": "high", "medium": "medium", "low": "low"}[i["severity"]]})
    return out


def build(audit_dir: Path, review: dict, lang: str) -> str:
    rep = json.loads((audit_dir / "audit.json").read_text(encoding="utf-8"))
    rep = apply_review(rep, review)
    t = T[lang]
    li = 0 if lang == "vi" else 1
    brand = review.get("agency", {}).get("color", "#1f3a5f")
    agency = review.get("agency", {})
    client = review.get("client") or rep["target"]
    ov = rep["scores"]["overall"]
    date = rep["date"][:10]

    h = [f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>{esc(t["title"])} – {esc(client)}</title>'
         f'<meta name="viewport" content="width=device-width, initial-scale=1"><style>:root{{--brand:{esc(brand)}}}{CSS}</style>'
         '</head><body><div class="wrap">']
    logo = f'<img src="{esc(agency["logo"])}" alt="{esc(agency.get("name", ""))}">' if agency.get("logo") else ""
    h.append(f'<div class="cover"><div><div class="muted" style="color:#fff;opacity:.8">{esc(t["title"])}</div>'
             f'<h1>{esc(client)}</h1><div class="site">{esc(rep["target"])}</div></div>'
             f'<div class="meta">{logo}{esc(t["prepared"])}: <b>{esc(agency.get("name", "—"))}</b><br>'
             f'{esc(t["date"])}: {esc(date)}<br>{esc(agency.get("contact", ""))}</div></div>')

    # score + groups
    bars = []
    for g in GROUPS:
        s = rep["scores"]["groups"][g]
        w = s["score"] or 0
        bars.append(f'<div class="row"><div>{esc(GROUP_NAMES[g][li])}</div><div class="bar"><i style="width:{w}%;'
                    f'background:{color_for(s["score"])}"></i></div><div class="n">{"–" if s["score"] is None else s["score"]}'
                    f'<small>{s["counted"]}/{s["total"]}</small></div></div>')
    h.append(f'<div class="grid"><div class="gauge">{gauge(ov["score"])}<div class="lbl">{esc(t["overall"])}</div>'
             f'<div class="sub">{esc(t["counted"].format(c=ov["counted"], t=ov["total"]))}</div></div>'
             f'<div class="bars">{"".join(bars)}</div></div>')
    if review.get("summary"):
        h.append(f'<h2>{esc(t["summary"])}</h2><div class="summary">{esc(review["summary"])}</div>')

    # actions
    acts = review.get("top_actions") or auto_actions(rep, li)
    h.append(f'<h2>{esc(t["actions"])}</h2>')
    for n, a in enumerate(acts, 1):
        tags = []
        for k in ("impact", "effort", "owner"):
            if a.get(k):
                tags.append(f'<span>{esc(t[k])}: {esc(a[k])}</span>')
        if a.get("checks"):
            tags.append(f'<span>{esc(", ".join(a["checks"]))}</span>')
        h.append(f'<div class="action"><h3><span class="num">{n}</span>{esc(a["title"])}</h3>'
                 f'<div>{esc(a.get("why", ""))}</div><div style="margin-top:6px"><b>{esc(t["fix"])}:</b> {esc(a.get("how", ""))}</div>'
                 f'<div class="tags">{"".join(tags)}</div></div>')

    # bots
    site = rep["site"]
    if site.get("robots"):
        probe = (site.get("probe") or {}).get("codes", {})
        rows = []
        for bot, info in site["robots"]["bots"].items():
            pc = probe.get(bot)
            pcell = "" if pc is None else '<span class="pill %s">HTTP %s</span>' % ("pass" if pc == 200 else "warn", pc)
            rows.append(f'<tr><td><b>{esc(bot)}</b></td><td>{esc(info["owner"])}</td><td>{esc(t["purposes"][info["purpose"]])}</td>'
                        f'<td><span class="pill {"pass" if info["allowed"] else "fail"}">{esc(t["allowed"] if info["allowed"] else t["blocked"])}</span></td>'
                        f'<td>{pcell}</td></tr>')
        x4 = next((c for c in rep["site_checks"] if c["id"] == "X4"), None)
        h.append(f'<h2>{esc(t["bots"])}</h2><table><tr><th>{esc(t["bot"])}</th><th>{esc(t["owner_col"])}</th>'
                 f'<th>{esc(t["purpose"])}</th><th>{esc(t["robots"])}</th><th>{esc(t["probe"])}</th></tr>{"".join(rows)}</table>'
                 + (f'<p class="ev">{esc(x4["evidence"])}</p>' if x4 else ""))

    # issues
    rows = []
    for i in rep["issues"]:
        c = CHECKS.get(i["id"], (i["id"],) * 4)
        npg = "site" if i["pages"] == ["(site)"] else f'{len(i["pages"])}/{len(rep["pages"])}'
        rows.append(f'<tr><td><b>{esc(i["id"])}</b> {esc(c[li])}</td><td><span class="pill {i["status"]}">'
                    f'{esc(STATUS_NAMES[i["status"]][li])}</span><br><span class="muted">{esc(t["sev"][i["severity"]])}</span></td>'
                    f'<td>{esc(npg)}</td><td class="ev">{"<br>".join(esc(e[:220]) for e in i["evidence"][:2])}</td>'
                    f'<td>{esc(c[2 + li])}</td></tr>')
    h.append(f'<h2>{esc(t["issues"])} ({len(rep["issues"])})</h2><table><tr><th style="width:24%">{esc(t["check"])}</th>'
             f'<th>{esc(t["level"])}</th><th>{esc(t["pages"])}</th><th style="width:30%">{esc(t["evidence"])}</th>'
             f'<th style="width:28%">{esc(t["fix"])}</th></tr>{"".join(rows) or "<tr><td colspan=5>" + esc(t["none"]) + "</td></tr>"}</table>')

    # pages
    rows = []
    for p in rep["pages"]:
        s = p["score"]["score"]
        rows.append(f'<tr><td class="ev" style="max-width:300px">{esc(p["url"])}<br><b style="color:#1d2430">{esc(p["title"])}</b></td>'
                    f'<td>{esc(t["types"].get(p["type"], p["type"]))}</td><td><b style="color:{color_for(s)}">{"–" if s is None else s}</b></td>'
                    f'<td>{len(p["h1"])}</td><td>{p["word_count"]}</td><td class="ev">{esc(", ".join(p["schema_types"]) or "—")}</td></tr>')
    h.append(f'<h2>{esc(t["pagetable"])} ({len(rep["pages"])})</h2><table><tr><th>URL</th><th>{esc(t["type"])}</th>'
             f'<th>{esc(t["score"])}</th><th>H1</th><th>{esc(t["words"])}</th><th>Schema</th></tr>{"".join(rows)}</table>')

    # competitors
    if rep.get("competitors"):
        rows = [f'<tr><td><b>{esc(client)}</b></td><td><b>{ov["score"]}</b></td>'
                + "".join(f'<td>{rep["scores"]["groups"][g]["score"] if rep["scores"]["groups"][g]["score"] is not None else "–"}</td>' for g in GROUPS) + "</tr>"]
        for c in rep["competitors"]:
            rows.append(f'<tr><td>{esc(c["target"])}</td><td>{c["scores"]["overall"]["score"]}</td>'
                        + "".join(f'<td>{c["scores"]["groups"][g]["score"] if c["scores"]["groups"][g]["score"] is not None else "–"}</td>' for g in GROUPS) + "</tr>")
        h.append(f'<h2>{esc(t["competitors"])}</h2><table><tr><th>{esc(t["site"])}</th><th>{esc(t["overall"])}</th>'
                 + "".join(f'<th>{esc(GROUP_NAMES[g][li])}</th>' for g in GROUPS) + f'</tr>{"".join(rows)}</table>')

    # prompt sheet
    if review.get("ai_prompts"):
        h.append(f'<h2>{esc(t["observed"])}</h2><p class="muted">{esc(t["observed_note"])}</p><table><tr><th>#</th><th>Prompt</th>'
                 '<th>ChatGPT</th><th>Perplexity</th><th>Gemini</th></tr>'
                 + "".join(f'<tr><td>{n}</td><td>{esc(q)}</td><td></td><td></td><td></td></tr>' for n, q in enumerate(review["ai_prompts"], 1))
                 + "</table>")

    # unknowns + honesty
    unk = [f"{u}" for u in rep["unknown"]] + review.get("extra_unknowns", [])
    unk += [f"{pid} ({url}): {esc(STATUS_NAMES['review'][li])}" for url, pid in rep.get("still_review", [])]
    h.append(f'<h2>{esc(t["unknown"])}</h2><ul class="unk">' + "".join(f"<li>{esc(u)}</li>" for u in unk)
             + f'</ul><p class="summary" style="font-size:12px">{esc(t["honesty"])}</p>')

    # fixes
    fx = audit_dir / "fixes"
    if fx.exists():
        items = "".join(f'<li><code>fixes/{esc(f.name)}</code> — {esc(t["fix_files"].get(f.name, ""))}</li>'
                        for f in sorted(fx.iterdir()))
        h.append(f'<h2>{esc(t["fixes"])}</h2><p class="muted">{esc(t["fixes_note"])}</p><ul>{items}</ul>')

    n_page_checks = len(rep["pages"][0]["checks"]) if rep["pages"] else 0
    disc = site.get("discovery", "saved HTML") if not site.get("offline") else "saved HTML"
    h.append(f'<h2>{esc(t["method"])}</h2><p class="muted">{esc(t["method_text"].format(n=len(rep["pages"]), disc=disc, k=n_page_checks, s=len(rep["site_checks"])))}'
             f' geo-seo-audit {esc(rep["tool"]["version"])}.</p>')
    h.append(f'<div class="footer">{esc(agency.get("name", ""))} · {esc(rep["target"])} · {esc(date)}</div></div></body></html>')
    return "".join(h)


def to_pdf(html_path: Path) -> Path | None:
    from render_check import find_browser
    exe = find_browser()
    if not exe:
        print("no Chrome/Edge found: open report.html and print to PDF", file=sys.stderr)
        return None
    pdf = html_path.resolve().with_suffix(".pdf")
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", "--virtual-time-budget=3000", html_path.resolve().as_uri()],
                   capture_output=True, timeout=120)
    return pdf if pdf.exists() else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("audit_dir")
    ap.add_argument("--review", help="review.json (default AUDIT_DIR/review.json if present)")
    ap.add_argument("--lang", choices=["vi", "en"])
    ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args()
    d = Path(a.audit_dir)
    rv = Path(a.review) if a.review else d / "review.json"
    review = json.loads(rv.read_text(encoding="utf-8")) if rv.exists() else {}
    lang = a.lang or review.get("lang", "vi")
    out = d / "report.html"
    out.write_text(build(d, review, lang), encoding="utf-8")
    print(out)
    if a.pdf:
        p = to_pdf(out)
        print(p or "PDF not created")


if __name__ == "__main__":
    main()
