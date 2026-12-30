import json
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "launcher_items.json"
TMP_FILE = BASE_DIR / "launcher_items.json.tmp"
LOG_FILE = BASE_DIR / "assets" / "sync_log.json"
COVERS_DIR = BASE_DIR / "assets" / "covers"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

TERMS = [
    "action", "rpg", "shooter", "strategy", "horror", "racing", "survival",
    "adventure", "open world", "simulation", "sports", "indie", "fighting",
    "stealth", "co-op", "zombie", "sci-fi", "fantasy", "anime", "vr", "card"
]

def fetch_json(url: str, method: str = "GET", body: bytes | None = None):
    try:
        req = urllib.request.Request(url, data=body, headers=HEADERS, method=method)
        if body is not None:
            req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=12) as r:
            if r.status == 200:
                return json.loads(r.read().decode("utf-8", errors="ignore"))
    except Exception:
        return None
    return None

def download_cover(url: str, dest: Path) -> str:
    if not url:
        return ""
    if dest.exists() and dest.stat().st_size > 1024:
        return str(dest.relative_to(BASE_DIR))
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=8) as r:
            if r.status == 200:
                data = r.read()
                if len(data) > 1024:
                    dest.write_bytes(data)
                    return str(dest.relative_to(BASE_DIR))
    except Exception:
        pass
    return ""

def collect_steam() -> list[dict]:
    found = {}
    feat = fetch_json("https://store.steampowered.com/api/featuredcategories?cc=us&l=english") or {}
    for bucket in ("specials", "top_sellers", "new_releases", "coming_soon"):
        for it in (feat.get(bucket) or {}).get("items") or []:
            appid = str(it.get("id") or "").strip()
            if not appid:
                continue
            final_cents = it.get("final_price")
            usd = round(final_cents / 100.0, 2) if isinstance(final_cents, (int, float)) else 0.0
            disc = int(it.get("discount_percent") or 0)
            found[appid] = {
                "name": it.get("name") or f"Steam App {appid}",
                "store": "Steam",
                "appid": appid,
                "price_usd": usd,
                "price": f"{usd:.2f} USD" if usd > 0 else "Free",
                "discount_pct": disc,
                "is_paid": usd > 0,
                "cover_url": f"https://cdn.akamai.steamstatic.com/steam/apps/{appid}/header.jpg",
            }
    for term in TERMS:
        q = urllib.parse.quote(term)
        res = fetch_json(f"https://store.steampowered.com/api/storesearch/?term={q}&l=english&cc=US") or {}
        for it in res.get("items") or []:
            appid = str(it.get("id") or "").strip()
            if not appid or appid in found:
                continue
            p_info = it.get("price") or {}
            final_cents = p_info.get("final")
            usd = round(final_cents / 100.0, 2) if isinstance(final_cents, (int, float)) else 0.0
            found[appid] = {
                "name": it.get("name") or f"Steam App {appid}",
                "store": "Steam",
                "appid": appid,
                "price_usd": usd,
                "price": f"{usd:.2f} USD" if usd > 0 else "Free",
                "discount_pct": 0,
                "is_paid": usd > 0,
                "cover_url": f"https://cdn.akamai.steamstatic.com/steam/apps/{appid}/header.jpg",
            }
        time.sleep(0.1)
    return list(found.values())

def collect_epic() -> list[dict]:
    query = """
    query searchStoreQuery($count: Int) {
      Catalog {
        searchStore(count: $count, sortBy: "releaseDate", sortDir: "DESC", category: "games/edition/base|software/game") {
          elements {
            title
            price { totalPrice { discountPrice originalPrice } }
            keyImages { type url }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"count": 100}}).encode("utf-8")
    data = fetch_json("https://store.epicgames.com/graphql", method="POST", body=payload) or {}
    elements = (((data.get("data") or {}).get("Catalog") or {}).get("searchStore") or {}).get("elements") or []
    out = []
    for el in elements:
        title = (el.get("title") or "").strip()
        if not title:
            continue
        tp = ((el.get("price") or {}).get("totalPrice")) or {}
        orig = float(tp.get("originalPrice") or 0) / 100.0
        disc_p = float(tp.get("discountPrice") or orig * 100) / 100.0
        disc_pct = int(round((1 - disc_p / orig) * 100)) if orig > 0 and disc_p < orig else 0
        cover_url = ""
        for img in el.get("keyImages") or []:
            if img.get("type") in ("DieselGameBoxWide", "OfferImageWide", "Thumbnail"):
                cover_url = img.get("url") or ""
                break
        out.append({
            "name": title,
            "store": "Epic Games",
            "price_usd": round(disc_p, 2),
            "price": f"{disc_p:.2f} USD" if disc_p > 0 else "Free",
            "discount_pct": max(0, disc_pct),
            "is_paid": disc_p > 0,
            "cover_url": cover_url,
        })
    return out

def main():
    COVERS_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else {}
    for k in ("games", "files", "windows_tools", "store_catalog", "cart", "wishlist", "orders"):
        data.setdefault(k, [])
    data.setdefault("wallet", {"balance_usd": 0.0, "steam_linked_usd": 0.0, "epic_linked_usd": 0.0, "transactions": []})

    old_catalog = data.get("store_catalog", [])
    by_key = {f"{str(x.get('store','')).lower()}::{str(x.get('name','')).lower()}": x for x in old_catalog}
    before_count = len(by_key)

    added_names = []
    price_changes = []
    covers_downloaded = 0

    for it in collect_steam() + collect_epic():
        key = f"{it['store'].lower()}::{it['name'].lower()}"
        slug = re.sub(r"[^a-z0-9_-]+", "_", key).strip("_")[:60]
        local_cov = download_cover(it.get("cover_url", ""), COVERS_DIR / f"{slug}.jpg")
        if local_cov:
            it["cover"] = local_cov

        if key not in by_key:
            by_key[key] = it
            added_names.append(f"{it['store']}: {it['name']}")
        else:
            prev = by_key[key]
            if float(prev.get("price_usd", -1)) != float(it.get("price_usd", -1)):
                price_changes.append(f"{it['name']}: {prev.get('price_usd')} -> {it.get('price_usd')} USD")
            prev.update({k: v for k, v in it.items() if v not in ("", None)})

        if local_cov:
            covers_downloaded += 1

    merged = list(by_key.values())
    data["store_catalog"] = merged
    TMP_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(TMP_FILE, DATA_FILE)

    report = {
        "synced_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "before_count": before_count,
        "after_count": len(merged),
        "new_added_count": len(added_names),
        "price_changes_count": len(price_changes),
        "covers_ready": covers_downloaded,
        "sample_new": added_names[:15],
        "sample_price_changes": price_changes[:15],
    }
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOG_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()