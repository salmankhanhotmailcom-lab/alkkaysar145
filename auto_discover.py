import json
import os
import re
import string
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "launcher_items.json"
TMP_FILE = BASE_DIR / "launcher_items.json.tmp"

FILE_EXTS = {".pdf", ".docx", ".xlsx", ".pptx", ".txt", ".md", ".csv", ".zip"}
GAME_FOLDER_NAMES = {
    "games", "game", "riot games", "ubisoft", "ubisoft game launcher",
    "ea games", "gog games", "xboxgames", "battle.net", "epic games", "steamlibrary",
}
SKIP_DIRS = {
    "windows", "program files", "program files (x86)", "programdata",
    "appdata", "$recycle.bin", "system volume information", "node_modules", ".git",
}
BAD_EXE_WORDS = (
    "unins", "uninstall", "setup", "installer", "redist", "vcredist",
    "dxsetup", "crash", "report", "cef", "helper", "launcher_helper", "eac", "battleye",
)


def get_drives():
    return [Path(f"{c}:\\") for c in string.ascii_uppercase if Path(f"{c}:\\").exists()]


def load_library():
    data = {}
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    for key in ("games", "files", "windows_tools"):
        data.setdefault(key, [])
    return data


def save_library(data):
    TMP_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(TMP_FILE, DATA_FILE)


def discover_steam_games():
    games, seen_ids, libs = [], set(), []
    for drive in get_drives():
        for candidate in (drive / "Program Files (x86)" / "Steam", drive / "Program Files" / "Steam", drive / "Steam"):
            sa = candidate / "steamapps"
            if sa.exists() and sa not in libs:
                libs.append(sa)
                vdf = sa / "libraryfolders.vdf"
                if vdf.exists():
                    for m in re.finditer(r'"path"\s+"([^"]+)"', vdf.read_text(encoding="utf-8", errors="ignore")):
                        extra = Path(m.group(1).replace("\\\\", "\\")) / "steamapps"
                        if extra.exists() and extra not in libs:
                            libs.append(extra)
    for lib in libs:
        for acf in lib.glob("appmanifest_*.acf"):
            raw = acf.read_text(encoding="utf-8", errors="ignore")
            m_id = re.search(r'"appid"\s+"(\d+)"', raw)
            m_name = re.search(r'"name"\s+"([^"]+)"', raw)
            if not m_id or not m_name:
                continue
            appid = m_id.group(1)
            if appid in seen_ids or appid == "228980":
                continue
            seen_ids.add(appid)
            games.append({"name": m_name.group(1).strip(), "target": f"steam://rungameid/{appid}", "kind": "uri", "source": "steam", "plays": 0, "last_played": "", "favorite": False})
    return games


def discover_epic_games():
    games = []
    for drive in get_drives():
        manifests = drive / "ProgramData" / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"
        if not manifests.exists():
            continue
        for item_file in manifests.glob("*.item"):
            try:
                meta = json.loads(item_file.read_text(encoding="utf-8", errors="ignore"))
                name = (meta.get("DisplayName") or "").strip()
                loc = (meta.get("InstallLocation") or "").strip()
                exe = (meta.get("LaunchExecutable") or "").strip()
                if name and loc and exe:
                    games.append({"name": name, "target": str(Path(loc) / exe), "kind": "path", "source": "epic", "plays": 0, "last_played": "", "favorite": False})
            except Exception:
                continue
    return games


def discover_shortcuts():
    home = Path.home()
    roots = [home / "Desktop", home / "OneDrive" / "Desktop", home / "OneDrive" / "سطح المكتب", Path(r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs")]
    hints = ("game", "steam", "epic", "riot", "ubisoft", "ea", "gog", "battle.net", "launcher")
    items = []
    for root in roots:
        if not root.exists():
            continue
        for lnk in root.rglob("*.lnk"):
            if any(h in str(lnk).lower() for h in hints):
                items.append({"name": lnk.stem, "target": str(lnk), "kind": "path", "source": "shortcut", "plays": 0, "last_played": "", "favorite": False})
    return items


def discover_all_drive_games(max_seconds=25):
    start = time.time()
    games, seen_folders = [], set()
    for drive in get_drives():
        if time.time() - start > max_seconds:
            break
        try:
            entries = list(drive.iterdir())
        except Exception:
            continue
        for entry in entries:
            if time.time() - start > max_seconds:
                break
            if not entry.is_dir():
                continue
            low = entry.name.lower()
            if low in SKIP_DIRS or low.startswith(".") or (low not in GAME_FOLDER_NAMES and "game" not in low):
                continue
            base_depth = len(entry.parts)
            for root, dirs, files in os.walk(entry):
                if time.time() - start > max_seconds:
                    break
                cur = Path(root)
                depth = len(cur.parts) - base_depth
                dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS and not d.startswith(".")]
                if depth > 3:
                    dirs[:] = []
                    continue
                exes = [cur / f for f in files if f.lower().endswith(".exe") and not any(w in f.lower() for w in BAD_EXE_WORDS)]
                key = str(cur).lower()
                if not exes or key in seen_folders:
                    continue
                exes.sort(key=lambda p: p.stat().st_size if p.exists() else 0, reverse=True)
                seen_folders.add(key)
                games.append({"name": cur.name if depth >= 1 else exes[0].stem, "target": str(exes[0]), "kind": "path", "source": "drive_scan", "plays": 0, "last_played": "", "favorite": False})
    return games


def discover_files(max_depth=2, limit=300):
    home = Path.home()
    roots = [home / "Desktop", home / "OneDrive" / "سطح المكتب", home / "Documents", home / "Downloads"]
    found = []
    for root in roots:
        if not root.exists():
            continue
        base_depth = len(root.parts)
        for current, dirs, files in os.walk(root):
            cur = Path(current)
            depth = len(cur.parts) - base_depth
            dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS and not d.startswith(".")]
            if depth >= max_depth:
                dirs[:] = []
            for fname in files:
                p = cur / fname
                if p.suffix.lower() in FILE_EXTS:
                    found.append({"name": p.stem, "target": str(p), "kind": "path", "source": "auto_scan", "plays": 0, "last_played": "", "favorite": False})
                    if len(found) >= limit:
                        return found
    return found


def sync_all():
    data = load_library()
    existing_games = {x.get("target", "").lower() for x in data["games"]}
    existing_files = {x.get("target", "").lower() for x in data["files"]}
    added_games = added_files = 0
    for g in discover_steam_games() + discover_epic_games() + discover_shortcuts() + discover_all_drive_games():
        k = g["target"].lower()
        if k not in existing_games:
            data["games"].append(g)
            existing_games.add(k)
            added_games += 1
    for f in discover_files():
        k = f["target"].lower()
        if k not in existing_files:
            data["files"].append(f)
            existing_files.add(k)
            added_files += 1
    save_library(data)
    return {"drives_scanned": [str(d) for d in get_drives()], "added_games": added_games, "added_files": added_files, "total_games": len(data["games"]), "total_files": len(data["files"])}


if __name__ == "__main__":
    print(json.dumps(sync_all(), ensure_ascii=False, indent=2))
