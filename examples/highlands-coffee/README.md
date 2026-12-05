# Example: highlandscoffee.com.vn (audited 2026-12-05)

A real run, kept as a worked example. Magentic has no relationship with Highlands Coffee; the site may have changed since.

```bash
python scripts/audit.py https://www.highlandscoffee.com.vn/ --max-pages 14 --render --out highlands
# agent reads audit.json, writes review.json (overrides + summary + actions), fills fixes/
python scripts/report.py highlands --pdf
```

What the run found, and why the agent had to step in:

| Finding | Raw script result | Agent's call |
|---|---|---|
| Store locator raw HTML says "Tìm được 0 quán" (stores load by JavaScript) | O9 pass (433 words: province/district menus) | Override O9 → fail; top action #1 |
| Every bot user-agent gets HTTP 403, browser gets 200 | X4 unknown | Kept unknown: Cloudflare may still admit verified bots. Action: check bot settings |
| Headless Chrome gets Cloudflare "Attention Required" | X9 unknown | Kept unknown, never assumed "pass" |
| Three coffee pages open with the same paragraph | G1 review | warn |
| Packaged-coffee page's first long paragraph is about bánh mì que | G1 review | fail |
| No page linked "Liên hệ" | T3 warn | pass: the "Hỗ trợ" page plays that role |
| Footer TikTok icon links to tiktok.com home | — | Dropped from sameAs, flagged in action #3 |
| News page has no article links in raw HTML | sample has no article | Listed under "not measured" (T1, T2) |

Checklist score 83/100 (271 of 374 checks measured). That is a checklist score, not a measure of rankings or AI citations.
