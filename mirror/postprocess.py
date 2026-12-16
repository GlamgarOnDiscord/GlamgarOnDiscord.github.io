import re
import urllib.request
from pathlib import Path

from mirror import OUT, UA

CMS_RE = re.compile(r"new URL\(`\./([A-Za-z0-9_-]+\.framercms)`,`[^`]*?/_ext/fuc/modules/([^`]+)/[^/`]+\.js`\)")
RANGE_OLD = re.compile(
    r"let c=await s\.arrayBuffer\(\),l=new Uint8Array\(c\);if\(l\.length!==i\)throw Error\(`Request failed: Unexpected response length`\);"
)
RANGE_NEW = (
    "let c=await s.arrayBuffer(),F=new Uint8Array(c),l=new Uint8Array(i),q=0;"
    "for(let e of n){l.set(F.subarray(e.from,e.to),q);q+=e.to-e.from}"
)


def main():
    wanted = set()
    patched = 0
    for f in OUT.rglob("*.mjs"):
        text = f.read_text(encoding="utf-8")
        for name, mod_dir in CMS_RE.findall(text):
            wanted.add((mod_dir, name))
        new, n = RANGE_OLD.subn(RANGE_NEW, text)
        if n:
            f.write_text(new, encoding="utf-8")
            patched += n
    for mod_dir, name in sorted(wanted):
        if not re.fullmatch(r"[A-Za-z0-9_-]+(/[A-Za-z0-9_-]+)*", mod_dir):
            continue
        url = f"https://framerusercontent.com/cms/{mod_dir}/{name}"
        dest = OUT / "_ext" / "fuc" / "cms" / mod_dir / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            dest.write_bytes(r.read())
        print("cms", mod_dir, name, dest.stat().st_size)
    print("range patches", patched, "cms files", len(wanted))


if __name__ == "__main__":
    main()
