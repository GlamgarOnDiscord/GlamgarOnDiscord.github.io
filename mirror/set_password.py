import getpass
import hashlib
import json
import secrets
from pathlib import Path

first = getpass.getpass("New site password: ")
second = getpass.getpass("Repeat: ")
if not first or first != second:
    raise SystemExit("Passwords do not match")
iterations = 600_000
salt = secrets.token_hex(16)
digest = hashlib.pbkdf2_hmac("sha256", first.encode("utf-8"), bytes.fromhex(salt), iterations).hex()
gate = {"salt": salt, "hash": digest, "iterations": iterations}
(Path(__file__).parent / "gate.json").write_text(json.dumps(gate) + "\n", encoding="utf-8")
print("gate.json written")
