import json
import os
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "launcher_items.json"
TMP = BASE / "launcher_items.json.tmp"
COVERS = BASE / "assets" / "covers"
COVERS.mkdir(parents=True, exist_ok=True)

ITEMS = [
    ("1086940", "Baldur's Gate 3", "Steam", 59.99, 0),
    ("1245620", "ELDEN RING", "Steam", 59.99, 35),
    ("1091500", "Cyberpunk 2077", "Steam", 59.99, 50),
    ("1174180", "Red Dead Redemption 2", "Steam", 59.99, 60),
    ("271590", "Grand Theft Auto V", "Steam", 29.99, 50),
    ("2358720", "Black Myth: Wukong", "Steam", 59.99, 20),
    ("292030", "The Witcher 3: Wild Hunt", "Steam", 39.99, 75),
    ("1817070", "Marvel's Spider-Man Remastered", "Steam", 59.99, 40),
    ("epic-aw2", "Alan Wake 2", "Epic Games", 49.99, 0),
    ("epic-h2", "Hades II", "Epic Games", 29.99, 10),
    ("epic-gowr", "God of War Ragnarök", "Epic Games", 59.99, 20),
    ("epic-fc25", "EA SPORTS FC 25", "Epic Games", 69.99, 40),
]

def dl_cover(appid: str, name: str) -> str:
    if not appid.isdigit():
        return ""
    out = COVERS / f"steam_{appid}.jpg"
    if out.exists() and out.stat().st_size > 1024:
        return str(out.relative_to(BASE))
    try:
        url = f"https://cdn.akamai.steamstatic.com/steam/apps/{appid}/header.jpg"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = r.read()
            if len(data) > 1024:
                out.write_bytes(data)
                return str(out.relative_to(BASE))
    except Exception:
        pass
    return ""

data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {}
for k in ("games", "files", "windows_tools", "store_catalog", "cart", "wishlist", "orders"):
    data.setdefault(k, [])
data.setdefault("wallet", {"balance_usd": 0.0, "steam_linked_usd": 0.0, "epic_linked_usd": 0.0, "transactions": []})

existing = {str(x.get("name", "")).lower() for x in data["store_catalog"]}
added = 0
for appid, name, store, usd, disc in ITEMS:
    if name.lower() in existing:
        continue
    data["store_catalog"].append({
        "name": name,
        "store": store,
        "appid": appid,
        "price_usd": usd,
        "price": f"{usd:.2f} USD",
        "discount_pct": disc,
        "is_paid": usd > 0,
        "cover": dl_cover(appid, name),
    })
    added += 1

TMP.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
os.replace(TMP, DATA)
print(f"STORE_CATALOG_READY: total={len(data['store_catalog'])}, added={added}")