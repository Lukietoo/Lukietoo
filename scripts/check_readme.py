#!/usr/bin/env python3
"""Check the profile README: local files exist, images have alt text, SVGs parse.

Stdlib only:  python3 scripts/check_readme.py [README.md]
Exits 1 on a missing local file, an <img> or ![]() with no alt text, or an
SVG in the repo that isn't well-formed XML (GitHub shows a broken image).
External links are not fetched, so the check never flakes on a badge host.
"""
import html.parser
import os
import re
import sys
import xml.etree.ElementTree as ET
from urllib.parse import unquote, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Refs(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found = []  # (line, tag, attrs)

    def handle_starttag(self, tag, attrs):
        self.found.append((self.getpos()[0], tag, dict(attrs)))

    handle_startendtag = handle_starttag


def local(ref):
    return ref and not re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", ref, re.I)


def main(readme):
    with open(readme, encoding="utf-8") as f:
        text = f.read()
    base = os.path.dirname(os.path.abspath(readme))
    problems, refs = [], []
    p = Refs()
    p.feed(text)
    for line, tag, a in p.found:
        if tag == "img" and not (a.get("alt") is not None):
            problems.append(f"{readme}:{line}: <img> has no alt attribute")
        for k in ("src", "href"):
            if a.get(k):
                refs.append((line, a[k]))
    for m in re.finditer(r"(!?)\[([^\]]*)\]\(([^)\s]+)", text):
        line = text.count("\n", 0, m.start()) + 1
        if m.group(1) and not m.group(2).strip():
            problems.append(f"{readme}:{line}: image {m.group(3)} has no alt text")
        refs.append((line, m.group(3)))
    for line, ref in refs:
        if local(ref):
            path = os.path.normpath(os.path.join(base, unquote(urlsplit(ref).path)))
            if not os.path.exists(path):
                problems.append(f"{readme}:{line}: {ref} not found")
    svgs = 0
    for dirpath, dirnames, names in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for n in names:
            if n.endswith(".svg"):
                svgs += 1
                try:
                    ET.parse(os.path.join(dirpath, n))
                except ET.ParseError as e:
                    problems.append(f"{os.path.relpath(os.path.join(dirpath, n), ROOT)}: not valid SVG ({e})")
    for pr in problems:
        print("PROBLEM: " + pr)
    print(f"{len(refs)} links/images, {svgs} SVGs checked: {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "README.md")))
