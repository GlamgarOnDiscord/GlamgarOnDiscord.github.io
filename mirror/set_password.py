import getpass
import hashlib
import json
import secrets
from pathlib import Path

first = getpass.getpass("New site password: ")
second = getpass.getpass("Repeat: ")
if not first or first != second:
    raise SystemExit("Passwords do not match")
salt = secrets.token_hex(16)
digest = hashlib.sha256((salt + first).encode("utf-8")).hexdigest()
(Path(__file__).parent / "gate.json").write_text(json.dumps({"salt": salt, "hash": digest}) + "\n", encoding="utf-8")
print("gate.json written")
