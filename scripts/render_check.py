"""Optional: compare raw HTML with the JavaScript-rendered DOM.

Many AI crawlers fetch raw HTML only, so text that appears only after JavaScript
runs is likely invisible to them.

Tries, in order: Playwright (if installed), then a Chrome/Edge/Chromium already on
the machine in headless mode (`--dump-dom`). Raises RuntimeError if neither works.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse import parse_page  # noqa: E402

CANDIDATES = [
    os.environ.get("CHROME_PATH", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]


def find_browser() -> str | None:
    for c in CANDIDATES:
        if c and Path(c).exists():
            return c
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge", "microsoft-edge"):
        p = shutil.which(name)
        if p:
            return p
    return None


def rendered_html(url: str) -> tuple[str, str]:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            pg = b.new_page()
            pg.goto(url, wait_until="networkidle", timeout=45_000)
            html = pg.content()
            b.close()
            return html, "playwright"
    except Exception:
        pass
    exe = find_browser()
    if not exe:
        raise RuntimeError("no Playwright and no Chrome/Edge found (set CHROME_PATH)")
    out = subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run",
                          "--virtual-time-budget=10000", "--dump-dom", url],
                         capture_output=True, timeout=90)
    html = out.stdout.decode("utf-8", "replace")
    if re.search(r"Attention Required|Just a moment\.\.\.|cf-chl|captcha", html[:6000], re.I):
        raise RuntimeError("the headless browser was served a bot check (e.g. Cloudflare), not the page")
    if len(html) < 200:
        raise RuntimeError(f"headless browser returned no DOM ({out.stderr.decode('utf-8', 'replace')[:120]})")
    return html, Path(exe).stem


def compare_render(url: str, raw_html: str) -> dict:
    html, engine = rendered_html(url)
    raw_words = parse_page(raw_html, url)["word_count"]
    ren_words = parse_page(html, url)["word_count"]
    hidden = max(0, ren_words - raw_words) / ren_words if ren_words else 0
    return {"url": url, "raw_words": raw_words, "rendered_words": ren_words,
            "hidden_ratio": round(hidden, 2), "engine": engine}


if __name__ == "__main__":
    import urllib.request
    u = sys.argv[1]
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (compatible; geo-seo-audit/1.0)"})
    raw = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    print(compare_render(u, raw))
