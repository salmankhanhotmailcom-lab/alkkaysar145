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
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
}


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", (text or "").strip().lower())
    return s.strip("_") or "game"


def download_bytes(url: str, timeout: int = 10) -> bytes | None:
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                data = resp.read()
                if len(data) > 1024:
                    return data
    except Exception:
        return None
    return None


def extract_appid(game: dict) -> str | None:
    m = re.search(r"steam://rungameid/(\d+)", str(game.get("target") or ""), re.I)
    return m.group(1) if m else None


def search_steam_appid(name: str) -> str | None:
    clean = re.sub(r"\b(goty|edition|remastered|definitive|online|64-bit|32-bit)\b", "", name or "", flags=re.I)
    clean = re.sub(r"\s+", " ", clean).strip()
    if len(clean) < 2:
        return None
    url = "https://store.steampowered.com/api/storesearch/?term=" + urllib.parse.quote(clean) + "&l=english&cc=US"
    raw = download_bytes(url, timeout=8)
    if not raw:
        return None
    try:
        payload = json.loads(raw.decode("utf-8", errors="ignore"))
        items = payload.get("items") or []
        if items:
            return str(items[0].get("id"))
    except Exception:
        return None
    return None


def sync_covers() -> dict:
    COVERS_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        return {"error": "launcher_items.json not found"}

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    games = data.get("games") or []

    downloaded = reused = 0
    missed = []
    for g in games:
        name = str(g.get("name") or "game")
        appid = extract_appid(g) or search_steam_appid(name)
        urls = []
        if appid:
            urls = [
                f"https://cdn.akamai.steamstatic.com/steam/apps/{appid}/header.jpg",
                f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg",
                f"https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/header.jpg",
                f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900_2x.jpg",
            ]
            fname = f"steam_{appid}.jpg"
        else:
            fname = f"{slugify(name)}.jpg"

        out = COVERS_DIR / fname
        if out.exists() and out.stat().st_size > 1024:
            g["cover"] = str(out.relative_to(BASE_DIR))
            if urls:
                g["cover_url"] = urls[0]
            reused += 1
            continue

        saved = False
        for u in urls:
            blob = download_bytes(u)
            if blob:
                out.write_bytes(blob)
                g["cover"] = str(out.relative_to(BASE_DIR))
                g["cover_url"] = u
                downloaded += 1
                saved = True
                break
        if not saved:
            missed.append(name)

    TMP_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(TMP_FILE, DATA_FILE)
    return {
        "total_games": len(games),
        "downloaded": downloaded,
        "reused": reused,
        "missed_count": len(missed),
        "missed_sample": missed[:10],
    }


if __name__ == "__main__":
    print(json.dumps(sync_covers(), ensure_ascii=False, indent=2))
