import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "launcher_items.json"
TMP_FILE = BASE_DIR / "launcher_items.json.tmp"
COVERS_DIR = BASE_DIR / "assets" / "covers"
HEADERS = {"User-Agent": "Mozilla/5.0"}

STEAM_QUERIES = [
    "Counter-Strike 2",
    "PUBG: BATTLEGROUNDS",
    "Cyberpunk 2077",
    "Red Dead Redemption 2",
    "Elden Ring",
    "Baldur's Gate 3",
    "EA SPORTS FC",
    "Grand Theft Auto V",
]

EPIC_CURATED = [
    {
        "name": "Alan Wake 2",
        "store": "Epic Games",
        "price": "Check Epic Store",
        "cover_url": "https://cdn2.unrealengine.com/aw2-keyart-1920x1080-1920x1080-d7e0c6b2f6c2.jpg",
        "store_url": "https://store.epicgames.com/en-US/p/alan-wake-2",
    },
    {
        "name": "Fortnite",
        "store": "Epic Games",
        "price": "Free",
        "cover_url": "https://cdn2.unrealengine.com/fnbr-keyart-1920x1080-1920x1080.jpg",
        "store_url": "https://store.epicgames.com/en-US/p/fortnite",
    },
    {
        "name": "Rocket League",
        "store": "Epic Games",
        "price": "Free",
        "cover_url": "https://cdn2.unrealengine.com/rl-keyart-1920x1080-1920x1080.jpg",
        "store_url": "https://store.epicgames.com/en-US/p/rocket-league",
    },
]


def fetch_json(url: str, timeout: int = 12) -> dict | None:
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="ignore"))
    except Exception:
        return None


def download_image(url: str, dest: Path, timeout: int = 12) -> str:
    if not url:
        return ""
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                data = resp.read()
                if len(data) > 1024:
                    dest.write_bytes(data)
                    return str(dest.relative_to(BASE_DIR))
    except Exception:
        pass
    return ""


def steam_search(term: str, cc: str = "us") -> dict | None:
    url = f"https://store.steampowered.com/api/storesearch/?term={urllib.parse.quote(term)}&l=english&cc={cc}"
    payload = fetch_json(url) or {}
    items = payload.get("items") or []
    if not items:
        return None
    top = items[0]
    appid = str(top.get("id") or "")
    if not appid:
        return None

    price_info = top.get("price") or {}
    final_cents = price_info.get("final")
    currency = price_info.get("currency") or cc.upper()
    price_str = f"{final_cents / 100:.2f} {currency}" if isinstance(final_cents, (int, float)) else "Free / Store"

    cover_url = f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900_2x.jpg"
    header_url = f"
@'
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "launcher_items.json"
TMP_FILE = BASE_DIR / "launcher_items.json.tmp"
COVERS_DIR = BASE_DIR / "assets" / "covers"
HEADERS = {"User-Agent": "Mozilla/5.0"}

STEAM_QUERIES = [
    "Counter-Strike 2",
    "PUBG: BATTLEGROUNDS",
    "Cyberpunk 2077",
    "Red Dead Redemption 2",
    "Elden Ring",
    "Baldur's Gate 3",
    "EA SPORTS FC",
    "Grand Theft Auto V",
]

EPIC_CURATED = [
    {
        "name": "Alan Wake 2",
        "store": "Epic Games",
        "price": "Check Epic Store",
        "cover_url": "https://cdn2.unrealengine.com/aw2-keyart-1920x1080-1920x1080-d7e0c6b2f6c2.jpg",
        "store_url": "https://store.epicgames.com/en-US/p/alan-wake-2",
    },
    {
        "name": "Fortnite",
        "store": "Epic Games",
        "price": "Free",
        "cover_url": "https://cdn2.unrealengine.com/fnbr-keyart-1920x1080-1920x1080.jpg",
        "store_url": "https://store.epicgames.com/en-US/p/fortnite",
    },
    {
        "name": "Rocket League",
        "store": "Epic Games",
        "price": "Free",
        "cover_url": "https://cdn2.unrealengine.com/rl-keyart-1920x1080-1920x1080.jpg",
        "store_url": "https://store.epicgames.com/en-US/p/rocket-league",
    },
]


def fetch_json(url: str, timeout: int = 12) -> dict | None:
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="ignore"))
    except Exception:
        return None


def download_image(url: str, dest: Path, timeout: int = 12) -> str:
    if not url:
        return ""
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                data = resp.read()
                if len(data) > 1024:
                    dest.write_bytes(data)
                    return str(dest.relative_to(BASE_DIR))
    except Exception:
        pass
    return ""


def steam_search(term: str, cc: str = "us") -> dict | None:
    url = f"https://store.steampowered.com/api/storesearch/?term={urllib.parse.quote(term)}&l=english&cc={cc}"
    payload = fetch_json(url) or {}
    items = payload.get("items") or []
    if not items:
        return None
    top = items[0]
    appid = str(top.get("id") or "")
    if not appid:
        return None

    price_info = top.get("price") or {}
    final_cents = price_info.get("final")
    currency = price_info.get("currency") or cc.upper()
    price_str = f"{final_cents / 100:.2f} {currency}" if isinstance(final_cents, (int, float)) else "Free / Store"

    cover_url = f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900_2x.jpg"
    header_url = f"
C:\Users\salma\AppData\Local\Python\bin\python.exe "C:\Users\salma\OneDrive\سطح المكتب\DesktopHub\store_catalog.py"
C:\Users\salma\AppData\Local\Python\bin\python.exe -m pip show Pillow
@'
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "launcher_items.json"
TMP_FILE = BASE_DIR / "launcher_items.json.tmp"
COVERS_DIR = BASE_DIR / "assets" / "covers"
HEADERS = {"User-Agent": "Mozilla/5.0"}

STEAM_QUERIES = [
    "Counter-Strike 2",
    "PUBG: BATTLEGROUNDS",
    "Cyberpunk 2077",
    "Red Dead Redemption 2",
    "Elden Ring",
    "Baldur's Gate 3",
    "Grand Theft Auto V",
]

EPIC_CURATED = [
    {
        "name": "Alan Wake 2",
        "store": "Epic Games",
        "price": "Store / Regional",
        "cover_url": "https://cdn2.unrealengine.com/aw2-keyart-1920x1080-1920x1080-d7e0c6b2f6c2.jpg",
        "store_url": "https://store.epicgames.com/en-US/p/alan-wake-2",
    },
    {
        "name": "Fortnite",
        "store": "Epic Games",
        "price": "Free",
        "cover_url": "https://cdn2.unrealengine.com/fnbr-keyart-1920x1080-1920x1080.jpg",
        "store_url": "https://store.epicgames.com/en-US/p/fortnite",
    },
    {
        "name": "Rocket League",
        "store": "Epic Games",
        "price": "Free",
        "cover_url": "https://cdn2.unrealengine.com/rl-keyart-1920x1080-1920x1080.jpg",
        "store_url": "https://store.epicgames.com/en-US/p/rocket-league",
    },
]


def fetch_json(url: str, timeout: int = 12) -> dict | None:
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="ignore"))
    except Exception:
        return None


def download_image(url: str, dest: Path, timeout: int = 12) -> str:
    if not url:
        return ""
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                data = resp.read()
                if len(data) > 1024:
                    dest.write_bytes(data)
                    return str(dest.relative_to(BASE_DIR))
    except Exception:
        pass
    return ""


def steam_search(term: str, cc: str = "us") -> dict | None:
    url = f"https://store.steampowered.com/api/storesearch/?term={urllib.parse.quote(term)}&l=english&cc={cc}"
    payload = fetch_json(url) or {}
    items = payload.get("items") or []
    if not items:
        return None
    top = items[0]
    appid = str(top.get("id") or "")
    if not appid:
        return None

    price_info = top.get("price") or {}
    final_cents = price_info.get("final")
    currency = price_info.get("currency") or cc.upper()
    price_str = f"{final_cents / 100:.2f} {currency}" if isinstance(final_cents, (int, float)) else "Free / Store"

    cover_url = f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900_2x.jpg"
    header_url = f"https://cdn.akamai.steamstatic.com/steam/apps/{appid}/header.jpg"

    local_cover = download_image(cover_url, COVERS_DIR / f"steam_{appid}.jpg")
    if not local_cover:
        local_cover = download_image(header_url, COVERS_DIR / f"steam_{appid}_hdr.jpg")

    return {
        "name": top.get("name") or term,
        "store": "Steam",
        "appid": appid,
        "price": price_str,
        "cover_url": cover_url,
        "header_url": header_url,
        "cover": local_cover,
        "store_url": f"https://store.steampowered.com/app/{appid}/",
    }


def sync_catalog(cc: str = "us") -> dict:
    COVERS_DIR.mkdir(parents=True, exist_ok=True)
    data = {}
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    for k in ("games", "files", "windows_tools", "store_catalog"):
        data.setdefault(k, [])

    catalog = []
    seen_names = set()

    for g in data.get("games", []):
        m = re.search(r"steam://rungameid/(\d+)", str(g.get("target") or ""), re.I)
        if m:
            entry = steam_search(g.get("name") or m.group(1), cc=cc)
            if entry and entry["name"].lower() not in seen_names:
                seen_names.add(entry["name"].lower())
                catalog.append(entry)

    for q in STEAM_QUERIES:
        entry = steam_search(q, cc=cc)
        if entry and entry["name"].lower() not in seen_names:
            seen_names.add(entry["name"].lower())
            catalog.append(entry)

    for ep in EPIC_CURATED:
        key = ep["name"].lower()
        if key in seen_names:
            continue
        seen_names.add(key)
        slug = re.sub(r"[^a-z0-9_-]+", "_", key).strip("_")
        local_cover = download_image(ep["cover_url"], COVERS_DIR / f"epic_{slug}.jpg")
        item = dict(ep)
        item["cover"] = local_cover
        catalog.append(item)

    data["store_catalog"] = catalog
    TMP_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(TMP_FILE, DATA_FILE)
    return {"catalog_count": len(catalog), "covers_dir": str(COVERS_DIR)}


if __name__ == "__main__":
    print(json.dumps(sync_catalog(), ensure_ascii=False, indent=2))
