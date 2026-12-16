import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
OUT = ROOT / "_build"
BASE = os.environ.get("MIRROR_BASE", "https://glamgarondiscord.github.io")
SITE = "https://tom-coudrieau-portfolio.framer.website"
MIN_PAGES = 14

GATE = """<meta name="robots" content="noindex, nofollow">
<style id="gate-style">body>*:not(#gate){visibility:hidden}</style>
<script>(()=>{const S="__SALT__",H="__HASH__",N=__ITER__,K="gate-ok";
const unlock=()=>{const s=document.getElementById("gate-style");if(s)s.remove();const g=document.getElementById("gate");if(g)g.remove()};
if(localStorage.getItem(K)===H){unlock();return}
addEventListener("DOMContentLoaded",()=>{const d=document.createElement("div");d.id="gate";
d.style.cssText="position:fixed;inset:0;z-index:2147483647;display:flex;align-items:center;justify-content:center;background:#0e0f12;font-family:system-ui,sans-serif";
d.innerHTML='<form style="display:flex;flex-direction:column;gap:12px;width:280px"><label style="color:#eee;font-size:18px">Portfolio</label><input type="password" autocomplete="current-password" placeholder="Password" style="padding:10px;border-radius:8px;border:1px solid #333;background:#16181d;color:#eee"><button style="padding:10px;border:0;border-radius:8px;background:#f2552c;color:#fff;cursor:pointer">Enter</button><p style="color:#f88;margin:0;min-height:1em;font-size:14px"></p></form>';
document.body.appendChild(d);const i=d.querySelector("input");i.focus();
d.querySelector("form").onsubmit=async e=>{e.preventDefault();
const k=await crypto.subtle.importKey("raw",new TextEncoder().encode(i.value),"PBKDF2",false,["deriveBits"]);
const b=await crypto.subtle.deriveBits({name:"PBKDF2",hash:"SHA-256",salt:new Uint8Array(S.match(/../g).map(x=>parseInt(x,16))),iterations:N},k,256);
const h=[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("");
if(h===H){localStorage.setItem(K,H);unlock()}else{d.querySelector("p").textContent="Wrong password";i.value=""}}})})()</script>
"""
NOINDEX = '<meta name="robots" content="noindex, nofollow">\n'


def run(script, log):
    env = dict(os.environ, OUT_DIR=str(OUT))
    res = subprocess.run([sys.executable, str(HERE / script), BASE], env=env, capture_output=True, text=True)
    (ROOT / log).write_text(res.stdout + res.stderr, encoding="utf-8")
    if res.returncode != 0:
        sys.exit(f"{script} failed:\n{res.stderr[-2000:]}")
    return res.stdout


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    crawl = run("mirror.py", "crawl.log")
    if "PAGE FAIL" in crawl:
        sys.exit("a page failed to download, keeping the previous deployment")
    pages = int(re.search(r"pages (\d+)", crawl).group(1))
    if pages < MIN_PAGES:
        sys.exit(f"only {pages} pages crawled, keeping the previous deployment")
    run("postprocess.py", "post.log")
    run("icons.py", "icons.log")

    sys.path.insert(0, str(HERE))
    os.environ["OUT_DIR"] = str(OUT)
    sys.argv = [sys.argv[0], BASE]
    import mirror

    req = urllib.request.Request(SITE + "/404", headers=mirror.UA)
    try:
        urllib.request.urlopen(req, timeout=60)
    except urllib.error.HTTPError as e:
        (OUT / "404.html").write_text(mirror.rewrite(e.read().decode("utf-8")), encoding="utf-8")

    for section in ("work", "veille-techno"):
        for page in (OUT / section).glob("*.html"):
            target = OUT / section / page.stem / "index.html"
            target.parent.mkdir(exist_ok=True)
            shutil.copy(page, target)

    gate_file = HERE / "gate.json"
    head = NOINDEX
    if gate_file.exists():
        gate = json.loads(gate_file.read_text(encoding="utf-8"))
        head = GATE.replace("__SALT__", gate["salt"]).replace("__HASH__", gate["hash"]).replace("__ITER__", str(int(gate["iterations"])))
    for html in OUT.rglob("*.html"):
        text = html.read_text(encoding="utf-8")
        html.write_text(re.sub(r"<head([^>]*)>", lambda m: m.group(0) + "\n" + head, text, count=1), encoding="utf-8")

    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nDisallow: /_ext/\n", encoding="utf-8")
    print("built", pages, "pages, gate", gate_file.exists())


if __name__ == "__main__":
    main()
