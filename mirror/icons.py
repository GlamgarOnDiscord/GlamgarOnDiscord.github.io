import re
import sys
import urllib.request
from pathlib import Path

from mirror import OUT, UA, BASE, rewrite, ABS_RE, local_path

SITES = OUT / "_ext" / "fuc" / "sites"
ICON_DIR = OUT / "_ext" / "framerm" / "m" / "iconoir-icons"


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read().decode("utf-8")


def main():
    lib = None
    names = set()
    for f in SITES.rglob("*.mjs"):
        text = f.read_text(encoding="utf-8")
        if "iconoir-icons/.mjs" in text or "iconoir-icons/`" in text:
            lib = f
    lib_text = lib.read_text(encoding="utf-8")
    m = re.search(r"`([A-Za-z0-9.]+)`\.split\(`\.`\),Ot=", lib_text)
    all_names = set(m.group(1).split("."))
    lower = {n.lower(): n for n in all_names}
    for tok in re.findall(r"`([A-Za-z0-9]+)`", lib_text.replace(m.group(0), "")):
        if tok.lower() in lower:
            names.add(lower[tok.lower()])
    for f in list(OUT.rglob("*.mjs")) + list(OUT.rglob("*.js")):
        if f == lib or "iconoir-icons" in str(f):
            continue
        for tok in re.findall(r"`([A-Za-z0-9 ]+)`", f.read_text(encoding="utf-8")):
            key = tok.replace(" ", "").lower()
            if key in lower:
                names.add(lower[key])
    lib_text = lib_text.replace("iconoir-icons/.mjs`", "iconoir-icons/`").replace("`${Ot}${_}.js@0.0.11`", "`${Ot}${_}.mjs`")
    lib.write_text(lib_text, encoding="utf-8")
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    for name in sorted(names):
        stub = fetch(f"https://framer.com/m/iconoir-icons/{name}.js@0.0.11")
        for am in ABS_RE.finditer(stub):
            url = "https://" + am.group(1) + am.group(2)
            dest = OUT / local_path(am.group(1), am.group(2))
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(rewrite(fetch(url)), encoding="utf-8")
        (ICON_DIR / f"{name}.mjs").write_text(rewrite(stub), encoding="utf-8")
    print("icons", len(names), sorted(names))


if __name__ == "__main__":
    main()
