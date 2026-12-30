import json
import os
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "launcher_items.json"
TMP = BASE / "launcher_items.json.tmp"
COVERS = BASE / "assets" / "covers"

data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {}
for k in ("games", "files", "windows_tools", "store_catalog", "cart", "wishlist", "orders"):
    data.setdefault(k, [])
data.setdefault("wallet", {"balance_usd": 0.0, "steam_linked_usd": 0.0, "epic_linked_usd": 0.0, "currencies": {"hub": "USD", "steam": "USD", "epic": "USD"}, "transactions": []})

cover_rel = ""
for cand in COVERS.glob("*elden*"):
    if cand.is_file():
        cover_rel = str(cand.relative_to(BASE))
        break
if not cover_rel and (COVERS / "steam_1245620.jpg").exists():
    cover_rel = "assets/covers/steam_1245620.jpg"

entry = {
    "name": "ELDEN RING",
    "store": "Steam",
    "appid": "1245620",
    "path": "",
    "cover": cover_rel,
    "source": "local_library_entry",
    "notes": "إدخال محلي في المكتبة — يتطلب ترخيصاً رسمياً على المتجر للتشغيل عبر المنصة",
    "added_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "play_count": 0,
}

existing = [g for g in data["games"] if str(g.get("name", "")).lower() == "elden ring"]
if not existing:
    data["games"].append(entry)

TMP.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
os.replace(TMP, DATA)
print("LOCAL_GAME_REGISTERED:", entry["name"], "| cover:", cover_rel or "none")