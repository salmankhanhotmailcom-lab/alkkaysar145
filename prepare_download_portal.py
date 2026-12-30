import hashlib
import json
import shutil
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE / "release_portal"
STAGE = OUT / "DesktopHub"

if STAGE.exists():
    shutil.rmtree(STAGE)
OUT.mkdir(parents=True, exist_ok=True)
STAGE.mkdir(parents=True, exist_ok=True)

# نسخ الملفات البرمجية فقط (بدون بيانات أو جلسات شخصية)
files_to_copy = [
    "launcher.py",
    "wallet_manager.py",
    "store_checkout.py",
    "auth_manager.py",
    "auto_sync_catalog.py",
    "run_desktop_hub.bat",
]
for name in files_to_copy:
    src = BASE / name
    if src.exists():
        shutil.copy2(src, STAGE / name)

# هوية عامة افتراضية للمستخدمين
(STAGE / "hub_branding.json").write_text(
    json.dumps({"app_name": "Game Hub", "tagline": "Unified Library • Wallet • Store"}, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

# نسخة نظيفة أولية للبيانات
empty_data = {
    "games": [],
    "files": [],
    "windows_tools": [],
    "store_catalog": [],
    "cart": [],
    "wishlist": [],
    "orders": [],
    "wallet": {
        "balance_usd": 0.0,
        "steam_linked_usd": 0.0,
        "epic_linked_usd": 0.0,
        "currencies": {"hub": "USD", "steam": "USD", "epic": "USD"},
        "transactions": [],
    },
}
(STAGE / "launcher_items.json").write_text(json.dumps(empty_data, ensure_ascii=False, indent=2), encoding="utf-8")

# نسخ الأغلفة إن وجدت
covers = BASE / "assets" / "covers"
if covers.exists():
    shutil.copytree(covers, STAGE / "assets" / "covers", dirs_exist_ok=True)

zip_name = "DesktopHub-Windows.zip"
zip_path = OUT / zip_name
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for p in STAGE.rglob("*"):
        if p.is_file():
            zf.write(p, p.relative_to(OUT))

# حساب SHA-256 للتحقق من سلامة التحميل
sha256 = hashlib.sha256(zip_path.read_bytes()).hexdigest()
(OUT / "SHA256SUMS.txt").write_text(f"{sha256}  {zip_name}\n", encoding="utf-8")

# ملفات فهرسة جاهزة (عدّل SITE_URL بعد الرفع على GitHub Pages أو دومينك)
site_url = "https://USERNAME.github.io/REPO_NAME/"
(OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site_url}sitemap.xml\n", encoding="utf-8")
(OUT / "sitemap.xml").write_text(
    f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    f'  <url><loc>{site_url}</loc></url>\n</urlset>\n',
    encoding="utf-8",
)

# صفحة تحميل محلية / قابلة للرفع
html = f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>DesktopHub — تحميل النسخة</title>
  <style>
    body {{ font-family: Segoe UI, Tahoma, sans-serif; background:#171a21; color:#c7d5e0; margin:0; padding:48px 18px; text-align:center; }}
    .card {{ max-width:680px; margin:0 auto; background:#1b2838; border:1px solid #2a475e; border-radius:10px; padding:32px; }}
    h1 {{ color:#fff; margin:0 0 10px; }}
    .btn {{ display:inline-block; background:#1a9fff; color:#fff; text-decoration:none; padding:12px 24px; border-radius:6px; font-weight:bold; margin-top:16px; }}
    .hash {{ background:#171a21; color:#66c0f4; padding:10px; border-radius:6px; font-family:Consolas,monospace; font-size:12px; word-break:break-all; margin-top:18px; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>DesktopHub</h1>
    <p>حزمة سطح مكتب للمكتبة والمحفظة والمتجر مع إمكانية اختيار اسم البرنامج من الداخل.</p>
    <a class="btn" href="./{zip_name}" download>تحميل {zip_name}</a>
    <div class="hash">SHA-256: {sha256}</div>
  </div>
</body>
</html>
"""
(OUT / "index.html").write_text(html, encoding="utf-8")
print("READY_PORTAL:", OUT)
print("ZIP_FILE:", zip_path)
print("SHA256:", sha256)