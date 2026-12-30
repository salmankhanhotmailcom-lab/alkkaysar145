import concurrent.futures
import json
import math
import time
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT_DIR = BASE / "catalog"
OUT_DIR.mkdir(parents=True, exist_ok=True)
CHUNK_SIZE = 1000
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "application/json"}


def fetch_json(url: str, timeout: int = 20):
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as response:
            if response.status == 200:
                return json.loads(response.read().decode("utf-8", errors="replace"))
    except Exception:
        return None
    return None


def steam_catalog() -> list[dict]:
    items = {}
    featured = fetch_json("https://store.steampowered.com/api/featuredcategories?cc=us&l=english")
    if featured:
        for bucket_name, bucket in featured.items():
            if not isinstance(bucket, dict):
                continue
            for game in bucket.get("items") or []:
                appid = str(game.get("id") or "").strip()
                if not appid:
                    continue
                cents = game.get("final_price")
                original = game.get("original_price")
                discount = int(game.get("discount_percent") or 0)
                items[appid] = {
                    "id": f"steam_{appid}",
                    "title": game.get("name") or f"Steam App {appid}",
                    "category": "game",
                    "genre": "Steam",
                    "store": "Steam",
                    "price": "مجاني" if cents == 0 else (f"${cents / 100:.2f}" if isinstance(cents, (int, float)) else "السعر على Steam"),
                    "original_price": (f"${original / 100:.2f}" if isinstance(original, (int, float)) else ""),
                    "discount_pct": discount,
                    "desc": f"لعبة رسمية من Steam. {bucket_name.replace('_', ' ')}",
                    "url": f"https://store.steampowered.com/app/{appid}/",
                    "steam_appid": appid,
                    "image": game.get("header_image") or f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg",
                }

    for page in range(100):
        data = fetch_json(f"https://steamspy.com/api.php?request=top100in2weeks&page={page}", timeout=12)
        if not isinstance(data, dict) or not data:
            break
        for appid, game in data.items():
            appid = str(appid)
            if appid in items:
                continue
            cents = int(game.get("price") or 0)
            original = int(game.get("initialprice") or cents)
            discount = int(game.get("discount") or 0)
            items[appid] = {
                "id": f"steam_{appid}",
                "title": game.get("name") or f"Steam App {appid}",
                "category": "game",
                "genre": game.get("genre") or "Steam",
                "store": "Steam",
                "price": "مجاني" if cents == 0 else f"${cents / 100:.2f}",
                "original_price": f"${original / 100:.2f}" if original else "",
                "discount_pct": discount,
                "desc": f"{game.get('developer') or 'مطور غير متاح'} — {game.get('publisher') or 'ناشر غير متاح'}",
                "url": f"https://store.steampowered.com/app/{appid}/",
                "steam_appid": appid,
                "image": f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg",
            }
        time.sleep(0.05)
    return list(items.values())


def gog_page(page: int):
    url = f"https://www.gog.com/games/ajax/filtered?mediaType=game&page={page}&sort=popularity&currency=USD"
    data = fetch_json(url)
    if not isinstance(data, dict):
        return page, []
    output = []
    for game in data.get("products") or []:
        price = game.get("price") or {}
        if price.get("isFree"):
            price_text = "مجاني"
        elif price.get("finalAmount") is not None:
            amount = price.get("finalAmount")
            currency = str(price.get("currency") or "USD")
            price_text = f"{currency} {amount}"
        else:
            price_text = "السعر على GOG"
        currency = str(price.get("currency") or "USD")
        original_text = f"{currency} {price.get('baseAmount')}" if price.get("baseAmount") else ""
        image = str(game.get("image") or game.get("boxImage") or "")
        if image.startswith("//"):
            image = "https:" + image
        elif image and not image.startswith("http"):
            image = "https://images.gog-statics.com/" + image
        if image:
            image = image + ("_product_card_v2_mobile_slider_639.jpg" if "_product_card" not in image else "")
        output.append({
            "id": f"gog_{game.get('id')}",
            "title": str(game.get("title") or "").strip(),
            "category": "game",
            "genre": str(game.get("category") or game.get("originalCategory") or "GOG"),
            "store": "GOG",
            "price": price_text,
            "original_price": original_text,
            "discount_pct": int(price.get("discountPercentage") or 0),
            "desc": f"{game.get('developer') or 'مطور غير متاح'} — {game.get('publisher') or 'ناشر غير متاح'}",
            "url": "https://www.gog.com" + str(game.get("url") or ""),
            "image": image,
        })
    return page, output


def gog_catalog() -> list[dict]:
    items = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as executor:
        futures = {executor.submit(gog_page, page): page for page in range(1, 432)}
        for done_number, future in enumerate(concurrent.futures.as_completed(futures), 1):
            _, page_items = future.result()
            for item in page_items:
                items[item["id"]] = item
            if done_number % 50 == 0:
                print(f"GOG: {done_number}/431 pages")
    return list(items.values())


def epic_catalog() -> list[dict]:
    data = fetch_json(
        "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=en-US&country=US&allowCountries=US",
        timeout=30,
    )
    elements = ((((data or {}).get("data") or {}).get("Catalog") or {}).get("searchStore") or {}).get("elements") or []
    output = []
    for game in elements:
        title = str(game.get("title") or "").strip()
        if not title:
            continue
        total = ((game.get("price") or {}).get("totalPrice") or {})
        original = int(total.get("originalPrice") or 0) / 100
        final = int(total.get("discountPrice") or original * 100) / 100
        discount = int(round((1 - final / original) * 100)) if original > 0 and final < original else 0
        image = ""
        for key_image in game.get("keyImages") or []:
            if key_image.get("type") in ("DieselGameBoxWide", "OfferImageWide", "DieselStoreFrontWide", "Thumbnail"):
                image = key_image.get("url") or ""
                if image:
                    break
        slug = game.get("urlSlug") or urllib.parse.quote(title.lower().replace(" ", "-"))
        output.append({
            "id": f"epic_{slug}",
            "title": title,
            "category": "game",
            "genre": "Epic Games",
            "store": "Epic",
            "price": "مجاني" if final <= 0 else f"${final:.2f}",
            "original_price": f"${original:.2f}" if original > 0 else "",
            "discount_pct": discount,
            "desc": f"{game.get('developerDisplayName') or game.get('publisherDisplayName') or 'مطور غير متاح'}",
            "url": f"https://store.epicgames.com/en-US/p/{slug}",
            "image": image,
        })
    return output


items_by_id = {}
for catalog in (steam_catalog(), gog_catalog(), epic_catalog()):
    for item in catalog:
        if item.get("title") and item.get("store"):
            items_by_id[item["id"]] = item

items = list(items_by_id.values())
items.sort(key=lambda item: (item["store"], item["title"].lower()))

for old_chunk in OUT_DIR.glob("part_*.json"):
    old_chunk.unlink()

parts = []
total_chunks = math.ceil(len(items) / CHUNK_SIZE)
for idx in range(total_chunks):
    chunk = items[idx * CHUNK_SIZE : (idx + 1) * CHUNK_SIZE]
    fname = f"part_{idx + 1:03d}.json"
    (OUT_DIR / fname).write_text(json.dumps(chunk, ensure_ascii=False), encoding="utf-8")
    parts.append({
        "part": idx + 1,
        "file": f"./catalog/{fname}",
        "count": len(chunk),
        "first_title": chunk[0]["title"],
        "last_title": chunk[-1]["title"],
    })

index_data = {
    "total_items": len(items),
    "chunk_size": CHUNK_SIZE,
    "total_chunks": total_chunks,
    "parts": parts,
    "sources": ["Steam", "GOG", "Epic Games"],
    "generated_from": "Official/live store APIs",
}
(BASE / "catalog_index.json").write_text(json.dumps(index_data, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"items": len(items), "chunks": total_chunks, "stores": {store: sum(1 for item in items if item["store"] == store) for store in ("Steam", "GOG", "Epic")}}, ensure_ascii=False))