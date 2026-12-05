# GEO + SEO Audit skill

An agent skill that audits a website for classic SEO **and** for AI answer engines (ChatGPT Search, Perplexity, Google AI Overviews, Claude), then writes a white-label client report (HTML + PDF) with a prioritized action plan and ready-to-paste fixes.

Works with any agent that reads `SKILL.md` (Claude Code, Codex CLI, Gemini CLI, GitHub Copilot, Cursor…). The core needs **Python 3.10+ and nothing else**: no API key, no paid SEO tool.

![Report preview](examples/highlands-coffee/preview.png)

## What it checks

36 checks: 26 on every sampled page, 10 site-wide. Full list in [`references/checks.md`](references/checks.md).

| Area | Examples |
|---|---|
| Crawl & index | status, noindex (meta + `X-Robots-Tag`), canonical, HTTPS, `lang` |
| On-page | title/description length, single H1, heading order, alt text, Open Graph, internal links, content depth |
| AI answer readiness | answer-first lead paragraph, quotable passage length, Q&A headings, lists/tables, sourced figures, entity schema |
| Trust | author, dates, About/Contact, phone + address |
| Structured data | JSON-LD validity, required properties per type (Organization, LocalBusiness, Article, Product, FAQPage…) |
| Site-wide & AI crawlers | sitemap, robots.txt per AI bot (search vs training), **firewall probe**, `llms.txt`, http→https, soft 404, duplicate titles, **raw vs JavaScript-rendered content**, mobile speed (PageSpeed Insights) |

## What makes it different

- **Multi-page**: samples pages across URL templates (from the sitemap, or from links and hub pages when there is none) instead of auditing one URL.
- **Evidence for every result**, and six honest states: pass, improve, fail, not applicable, **not measured**, **needs review**. Only measured checks count, and the report always shows the denominator.
- **Script counts, agent judges**: checks that need reading (is the lead paragraph a real answer?) go to the agent, who records each decision with a note in `review.json`.
- **Knows which bot decides what**: blocking `GPTBot` doesn't remove a site from ChatGPT Search (`OAI-SearchBot` does), and blocking `Google-Extended` doesn't affect Google Search.
- **Firewall-aware**: robots.txt "allow" isn't enough when Cloudflare or another WAF blocks bots. A spoofed-UA 403 is reported as *not measured*, never as "the site blocks ChatGPT".
- **Ready-to-paste fixes** in `fixes/`: an AI-crawler robots.txt block, an `llms.txt` draft, an Organization JSON-LD built from facts on the site, and a title/description sheet.
- **Competitors** (`--competitor`, up to 3) and **before/after** comparison (`compare.py`).
- Vietnamese or English report with your agency's logo and colour.
- It never claims to measure AI visibility. Instead it prints a prompt sheet so the client can check ChatGPT, Perplexity and Gemini themselves.

## Install

Free and open source (MIT).

```bash
# Codex CLI, Gemini CLI, GitHub Copilot and other Agent Skills tools
git clone https://github.com/kalzen/geo-seo-audit-skill ~/.agents/skills/geo-seo-audit
# Claude Code
git clone https://github.com/kalzen/geo-seo-audit-skill ~/.claude/skills/geo-seo-audit
# Windows PowerShell
git clone https://github.com/kalzen/geo-seo-audit-skill "$env:USERPROFILE\.agents\skills\geo-seo-audit"
```
No git? Download the ZIP from the green **Code** button and unzip it into one of those folders. It is also listed on [Agensi](https://www.agensi.io/creators/magentic).
If your agent doesn't support skills, tell it: *"Read SKILL.md in this folder and follow it."*

Optional extras:
- Chrome, Edge or Playwright to compare JavaScript-rendered content and to print PDFs.
- `PSI_API_KEY` to measure speed (free Google key; without one the API rate-limits).

## Use

Ask your agent: *"Audit SEO và GEO cho https://example.vn, so với https://rival.vn, báo cáo tiếng Việt có logo agency của tôi"*. Or run the scripts yourself:

```bash
python scripts/audit.py https://example.vn --max-pages 12 --render --out audit-example
python scripts/report.py audit-example --pdf          # uses audit-example/review.json if present
python scripts/compare.py old/audit.json new/audit.json
python scripts/audit.py saved.html --offline --url-context https://example.vn/   # no network
```

Tests: `python -m unittest discover -s tests`

## Example

A real audit of highlandscoffee.com.vn (Dec 2026) is in [`examples/highlands-coffee/`](examples/highlands-coffee/) and includes the PDF report, the agent's review and the fix files. The biggest finding: the store-locator page's raw HTML says *"0 stores found"* because the list loads by JavaScript, so crawlers that don't run scripts see no stores.

## Limits

- It does not measure rankings, traffic, backlinks or AI citations.
- It reads raw HTML. The rendered check covers the home page only, and a bot-protected site can block it.
- Schema validation is a screen for required properties, not a replacement for Google's Rich Results Test.
- Page sampling is capped (default 12) to stay polite to the audited site.

## Credits / inspired by

- [claude-seo](https://github.com/AgriciDaniel/claude-seo) by AgriciDaniel (MIT): the AI-crawler roles (search vs training bots), schema and E-E-A-T criteria. Rewritten here, no code copied.
- The evidence-per-check and "unknowns stay separate" principles are common practice in professional audits. Our implementation and wording are original.
- Bot documentation from OpenAI, Anthropic, Google, Apple and Perplexity.

## License

MIT © Magentic ([magentic.vn](https://magentic.vn))
