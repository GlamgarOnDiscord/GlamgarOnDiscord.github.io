import os
import re
import sys
import urllib.parse
import urllib.request
from collections import deque
from pathlib import Path

SITE = "https://tom-coudrieau-portfolio.framer.website"
OUT = Path(os.environ.get("OUT_DIR", Path(__file__).parent / "site"))
BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://glamgarondiscord.github.io").rstrip("/")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"}
TEXT_EXT = (".html", ".mjs", ".js", ".css", ".json", ".svg")
HOSTS = {
    "framerusercontent.com": "_ext/fuc",
    "fonts.gstatic.com": "_ext/gstatic",
    "cdn.simpleicons.org": "_ext/simpleicons",
    "framer.com": "_ext/framerm",
}
ABS_RE = re.compile(r"https://(framerusercontent\.com|fonts\.gstatic\.com|cdn\.simpleicons\.org|framer\.com(?=/m/))(/[^\s\"'`()<>\\,]*)")
REL_IMPORT_RE = re.compile(r"""(?:from|import)\s*\(?\s*["'`](\.{1,2}/[^"'`]+\.m?js)["'`]""")


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(), r.headers.get("Content-Type", "")


def local_path(host, path):
    path = path.split("#")[0]
    clean, _, query = path.partition("?")
    clean = urllib.parse.unquote(clean)
    if host == "cdn.simpleicons.org":
        clean = clean.rstrip("/") + ".svg"
    if host == "framer.com" and not clean.endswith(".mjs"):
        clean += ".mjs"
    if clean.endswith("/") or clean == "":
        clean += "index"
    if ".." in clean.split("/") or "\\" in clean:
        raise ValueError("unsafe path " + clean)
    return HOSTS[host] + clean


def rewrite(text):
    def repl(m):
        host, path = m.group(1), m.group(2)
        try:
            lp = local_path(host, path)
        except ValueError:
            return m.group(0)
        query = ""
        if "?" in path and host != "cdn.simpleicons.org":
            query = "?" + path.split("?", 1)[1]
        return BASE + "/" + lp + query

    text = ABS_RE.sub(repl, text)
    text = text.replace(SITE, BASE)
    return text


def main():
    OUT.mkdir(exist_ok=True)
    pages = deque(["/", "/work/see", "/work/plouf-plouf", "/work/projet-python-2026"])
    seen_pages = set()
    assets = deque()
    seen_assets = set()

    def queue_assets(text, base_url=None):
        for m in ABS_RE.finditer(text):
            url = "https://" + m.group(1) + m.group(2)
            try:
                key = local_path(m.group(1), m.group(2))
            except ValueError:
                continue
            if key not in seen_assets:
                seen_assets.add(key)
                assets.append((url, m.group(1), m.group(2)))
        if base_url:
            for rel in REL_IMPORT_RE.findall(text):
                full = urllib.parse.urljoin(base_url, rel)
                p = urllib.parse.urlparse(full)
                if p.netloc in HOSTS:
                    try:
                        key = local_path(p.netloc, p.path)
                    except ValueError:
                        continue
                    if key not in seen_assets:
                        seen_assets.add(key)
                        assets.append((full, p.netloc, p.path))

    while pages:
        page = pages.popleft()
        if page in seen_pages:
            continue
        seen_pages.add(page)
        try:
            data, _ = fetch(SITE + page)
        except Exception as e:
            print("PAGE FAIL", page, e)
            continue
        html = data.decode("utf-8")
        queue_assets(html)
        for href in re.findall(r'href="([^"]+)"', html):
            target = urllib.parse.urljoin(SITE + page, href)
            p = urllib.parse.urlparse(target)
            if p.netloc == urllib.parse.urlparse(SITE).netloc:
                path = p.path or "/"
                if not re.search(r"\.[a-z0-9]{2,5}$", path) and path not in seen_pages:
                    pages.append(path)
        dest = OUT / "index.html" if page == "/" else OUT / (page.strip("/") + ".html")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(rewrite(html), encoding="utf-8")
        print("page", page)

    count = 0
    while assets:
        url, host, path = assets.popleft()
        lp = OUT / local_path(host, path)
        try:
            data, ctype = fetch(url.split("?")[0])
        except Exception as e:
            print("ASSET FAIL", url, e)
            continue
        lp.parent.mkdir(parents=True, exist_ok=True)
        is_text = lp.suffix in TEXT_EXT or "javascript" in ctype or "css" in ctype
        if is_text:
            text = data.decode("utf-8", errors="replace")
            queue_assets(text, url)
            lp.write_text(rewrite(text), encoding="utf-8")
        else:
            lp.write_bytes(data)
        count += 1
    print("pages", len(seen_pages), "assets", count)


if __name__ == "__main__":
    main()
