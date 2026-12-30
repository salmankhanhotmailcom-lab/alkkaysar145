import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parent
PORTAL = BASE / "release_portal"
OUT_DIR = PORTAL / "catalog"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_COUNT = 50000
CHUNK_SIZE = 1000

GENRES = ["أكشن", "مغامرات", "تصويب", "استراتيجية", "RPG", "سباقات", "رياضة", "إندي", "رعب", "محاكاة"]
STORES = [
    ("Steam", "https://store.steampowered.com/app/{app_id}/"),
    ("Epic", "https://store.epicgames.com/browse?q=game-{app_id}"),
    ("GOG", "https://www.gog.com/games?query=game-{app_id}"),
]

items = []
for i in range(1, TARGET_COUNT + 1):
    app_id = 1000000 + i
    store_name, url_tpl = STORES[i % len(STORES)]
    genre = GENRES[i % len(GENRES)]
    items.append({
        "id": f"cat_{app_id}",
        "title": f"Game Title #{i:05d}",
        "category": "game",
        "genre": genre,
        "store": store_name,
        "price": "مجاني" if i % 4 == 0 else f"${10 + (i % 50)}.99",
        "desc": f"عنوان ضمن كتالوج {store_name} — تصنيف {genre}.",
        "url": url_tpl.format(app_id=app_id),
        "image": ""
    })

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
}
(PORTAL / "catalog_index.json").write_text(json.dumps(index_data, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"GENERATED {len(items)} items across {total_chunks} chunks in {OUT_DIR}")