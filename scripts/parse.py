"""Parse one HTML page into plain facts the checks can read.

Standard library only. The parser never runs JavaScript: it sees what a
non-rendering crawler (most AI crawlers) sees.
"""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

BLOCK_TAGS = {"p", "li", "td", "th", "dd", "dt", "blockquote", "figcaption"}
SKIP_TAGS = {"script", "style", "noscript", "template", "svg"}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
             "meta", "param", "source", "track", "wbr"}


class _Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.title = ""
        self.metas: list[dict[str, str]] = []
        self.links: list[dict[str, str]] = []      # <link>
        self.anchors: list[dict[str, str]] = []    # <a>
        self.headings: list[tuple[int, str]] = []
        self.images: list[dict[str, str | None]] = []
        self.blocks: list[tuple[str, str]] = []    # (tag, text) for p/li/...
        self.ldjson_raw: list[str] = []
        self.time_tags: list[str] = []
        self.counts = {"ul": 0, "ol": 0, "table": 0, "article": 0, "main": 0, "nav": 0}
        self._stack: list[str] = []
        self._skip = 0
        self._buf: list[str] | None = None
        self._buf_tag = ""
        self._head_buf: list[str] | None = None
        self._head_level = 0
        self._a: dict[str, str] | None = None
        self._title_on = False
        self._ld_on = False
        self._ld_buf: list[str] = []
        self.text_parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang", "").strip()
        elif tag == "title":
            self._title_on = True
        elif tag == "meta":
            self.metas.append(a)
        elif tag == "link":
            self.links.append(a)
        elif tag == "img":
            self.images.append({"src": a.get("src") or a.get("data-src", ""),
                                "alt": a["alt"] if "alt" in a else None})
        elif tag == "time":
            self.time_tags.append(a.get("datetime", ""))
        elif tag == "script":
            if "ld+json" in a.get("type", "").lower():
                self._ld_on, self._ld_buf = True, []
            self._skip += 1
        elif tag in SKIP_TAGS:
            self._skip += 1
        if tag in self.counts:
            self.counts[tag] += 1
        if re.fullmatch(r"h[1-6]", tag):
            self._head_buf, self._head_level = [], int(tag[1])
        if tag == "a":
            self._a = {"href": a.get("href", ""), "rel": a.get("rel", ""), "text": ""}
        if tag in BLOCK_TAGS and self._buf is None:
            self._buf, self._buf_tag = [], tag
        if tag not in VOID_TAGS:
            self._stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "title":
            self._title_on = False
        if tag == "script":
            if self._ld_on:
                self.ldjson_raw.append("".join(self._ld_buf))
                self._ld_on = False
            self._skip = max(0, self._skip - 1)
        elif tag in SKIP_TAGS:
            self._skip = max(0, self._skip - 1)
        if re.fullmatch(r"h[1-6]", tag) and self._head_buf is not None:
            self.headings.append((self._head_level, _clean(" ".join(self._head_buf))))
            self._head_buf = None
        if tag == "a" and self._a is not None:
            self._a["text"] = _clean(self._a["text"])
            self.anchors.append(self._a)
            self._a = None
        if tag == self._buf_tag and self._buf is not None:
            text = _clean(" ".join(self._buf))
            if text:
                self.blocks.append((self._buf_tag, text))
            self._buf = None
        if tag in self._stack:
            while self._stack and self._stack.pop() != tag:
                pass

    def handle_data(self, data):
        if self._ld_on:
            self._ld_buf.append(data)
            return
        if self._title_on:
            self.title += data
            return
        if self._skip:
            return
        self.text_parts.append(data)
        if self._buf is not None:
            self._buf.append(data)
        if self._head_buf is not None:
            self._head_buf.append(data)
        if self._a is not None:
            self._a["text"] += data


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def _flatten_ld(node, out: list[dict]) -> None:
    if isinstance(node, list):
        for n in node:
            _flatten_ld(n, out)
    elif isinstance(node, dict):
        if "@graph" in node:
            _flatten_ld(node["@graph"], out)
        if "@type" in node:
            out.append(node)
        for v in node.values():
            if isinstance(v, (dict, list)) and v is not node.get("@graph"):
                for child in (v if isinstance(v, list) else [v]):
                    if isinstance(child, dict) and "@type" in child and child not in out:
                        out.append(child)


def parse_page(html: str, url: str) -> dict:
    c = _Collector()
    try:
        c.feed(html)
        c.close()
    except Exception:  # malformed HTML: keep whatever was collected
        pass

    def meta(name: str) -> str | None:
        for m in c.metas:
            if m.get("name", "").lower() == name or m.get("property", "").lower() == name:
                return _clean(m.get("content", ""))
        return None

    canonical = next((urljoin(url, l.get("href", "")) for l in c.links
                      if "canonical" in l.get("rel", "").lower().split()), None)
    alternates = [l for l in c.links if "alternate" in l.get("rel", "").lower().split()
                  and l.get("hreflang")]

    host = urlparse(url).netloc.lower().removeprefix("www.")
    internal, external = [], []
    for a in c.anchors:
        href = a["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        absu = urljoin(url, href).split("#")[0]
        if not absu.startswith("http"):
            continue
        h = urlparse(absu).netloc.lower().removeprefix("www.")
        (internal if h == host else external).append({"url": absu, "text": a["text"], "rel": a["rel"]})

    ld_items: list[dict] = []
    ld_errors: list[str] = []
    for raw in c.ldjson_raw:
        try:
            _flatten_ld(json.loads(raw), ld_items)
        except json.JSONDecodeError as e:
            ld_errors.append(f"{e.msg} (line {e.lineno})")

    text = _clean(" ".join(c.text_parts))
    tel = [a["href"] for a in c.anchors if a["href"].lower().startswith("tel:")]
    return {
        "url": url,
        "lang": c.lang,
        "title": _clean(c.title),
        "description": meta("description"),
        "robots_meta": (meta("robots") or "") + " " + (meta("googlebot") or ""),
        "viewport": meta("viewport"),
        "author_meta": meta("author") or meta("article:author"),
        "published_meta": meta("article:published_time"),
        "modified_meta": meta("article:modified_time") or meta("og:updated_time"),
        "og": {k: meta(f"og:{k}") for k in ("title", "description", "image", "url", "type")},
        "twitter_card": meta("twitter:card"),
        "canonical": canonical,
        "hreflang_count": len(alternates),
        "headings": c.headings,
        "images": c.images,
        "blocks": c.blocks,
        "internal_links": internal,
        "external_links": external,
        "ld_items": ld_items,
        "ld_errors": ld_errors,
        "ld_blocks": len(c.ldjson_raw),
        "time_tags": [t for t in c.time_tags if t],
        "counts": c.counts,
        "text": text,
        "word_count": len(text.split()),
        "tel_links": tel,
    }
