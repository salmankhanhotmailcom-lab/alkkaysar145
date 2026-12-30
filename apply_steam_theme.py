import re
from pathlib import Path

LAUNCHER = Path(__file__).resolve().parent / "launcher.py"
if not LAUNCHER.exists():
    raise SystemExit("launcher.py not found")

src = LAUNCHER.read_text(encoding="utf-8")

replacements = {
    "#0b1220": "#171a21",
    "#0f1722": "#171a21",
    "#111d33": "#1b2838",
    "#162238": "#1e2936",
    "#1e2d40": "#2a475e",
    "#38bdf8": "#1a9fff",
    "#7dd3fc": "#66c0f4",
    "#e2e8f0": "#c7d5e0",
}
for old, new in replacements.items():
    src = src.replace(old, new)

if "from auth_manager import SteamAuthDialog, get_active_session" not in src:
    src = "from auth_manager import SteamAuthDialog, get_active_session\n" + src

LAUNCHER.write_text(src, encoding="utf-8")
print("STEAM_THEME_AND_AUTH_WIRED")