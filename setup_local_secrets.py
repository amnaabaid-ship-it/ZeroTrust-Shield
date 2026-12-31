
from pathlib import Path
import json
import secrets

root = Path(__file__).resolve().parent

def generate(kind, length):
    if kind == "hex":
        return secrets.token_hex((length + 1)//2)[:length]
    return secrets.token_urlsafe(length)[:length]

schema = {'support': ('hex', 64), 'inventory': ('hex', 64), 'database': ('hex', 64)}

key_file = root / ".agent_service_keys.json"

if not key_file.exists():
    key_file.write_text(
        json.dumps({
            k: generate(kind, length)
            for k, (kind, length) in schema.items()
        }),
        encoding="utf-8"
    )

courier = root / ".courier_token"

if not courier.exists():
    courier.write_text(
        secrets.token_urlsafe(32),
        encoding="utf-8"
    )

print("LOCAL API SECURITY KEYS READY")
