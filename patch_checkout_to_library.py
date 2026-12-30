import json
import os
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
CHECKOUT = BASE / "store_checkout.py"

if not CHECKOUT.exists():
    raise SystemExit("store_checkout.py not found")

src = CHECKOUT.read_text(encoding="utf-8")

helper = '''
def add_item_to_library(item: dict, order_id: str, status: str = "owned") -> None:
    if not DATA_FILE.exists():
        return
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        return
    games = data.setdefault("games", [])
    name = str(item.get("name") or "").strip()
    if not name:
        return
    store = str(item.get("store") or "Store").strip()
    for g in games:
        if str(g.get("name", "")).strip().lower() == name.lower() and str(g.get("store", "")).strip().lower() == store.lower():
            g["status"] = status
            g["order_id"] = order_id
            if item.get("cover") and not g.get("cover"):
                g["cover"] = item["cover"]
            break
    else:
        games.append({
            "name": name,
            "store": store,
            "appid": str(item.get("appid") or ""),
            "path": str(item.get("path") or ""),
            "cover": str(item.get("cover") or ""),
            "status": status,
            "order_id": order_id,
            "play_count": 0,
        })
    tmp = DATA_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, DATA_FILE)
'''

if "def add_item_to_library(" not in src:
    src = src.replace("def claim_free_item(", helper + "\n\ndef claim_free_item(", 1)

if "add_item_to_library(item, order_id, \"free_claimed\")" not in src:
    src = re.sub(
        r'(def claim_free_item\([^\n]+\):.*?)(\n\s*return order)',
        r'\1\n    add_item_to_library(item, order_id, "free_claimed")\2',
        src,
        flags=re.DOTALL,
    )

if "add_item_to_library(" in src and "order[\"name\"]" in src and "add_item_to_library(item, order_id, \"owned\")" not in src:
    src = src.replace(
        'data["orders"].append(order)',
        'data["orders"].append(order)\n    add_item_to_library(item, order_id, "owned")',
        1,
    )

CHECKOUT.write_text(src, encoding="utf-8")
print("CHECKOUT_LIBRARY_SYNC_OK")