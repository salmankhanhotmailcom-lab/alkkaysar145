import json
import shutil
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE / "release_pack"
STAGE = OUT / "GameHub"

if OUT.exists():
    shutil.rmtree(OUT)
STAGE.mkdir(parents=True, exist_ok=True)

# نسخ الملفات البرمجية فقط (بدون بيانات أو جلسات شخصية)
include_files = [
    "launcher.py",
    "wallet_manager.py",
    "store_checkout.py",
    "auth_manager.py",
    "auto_sync_catalog.py",
    "run_desktop_hub.bat",
]
for name in include_files:
    src = BASE / name
    if src.exists():
        shutil.copy2(src, STAGE / name)

# إعداد هوية افتراضية عامة للمستخدمين
branding = {
    "app_name": "Game Hub",
    "tagline": "Unified Library • Wallet • Store",
}
(STAGE / "hub_branding.json").write_text(
    json.dumps(branding, ensure_ascii=False, indent=2), encoding="utf-8"
)

# نسخة أولية فارغة لبيانات المستخدم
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
(STAGE / "launcher_items.json").write_text(
    json.dumps(empty_data, ensure_ascii=False, indent=2), encoding="utf-8"
)

# نسخ الأغلفة إن وجدت
covers = BASE / "assets" / "covers"
if covers.exists():
    shutil.copytree(covers, STAGE / "assets" / "covers", dirs_exist_ok=True)

zip_path = OUT / "GameHub-Windows.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for p in STAGE.rglob("*"):
        if p.is_file():
            zf.write(p, p.relative_to(OUT))

# صفحة هبوط بسيطة (استبدل REPLACE_WITH_RELEASE_URL برابط الإصدار بعد الرفع)
html = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Game Hub — تحميل البرنامج</title>
  <style>
    body { font-family: Segoe UI, Tahoma, sans-serif; background:#171a21; color:#c7d5e0; margin:0; padding:48px 20px; text-align:center; }
    .box { max-width:640px; margin:0 auto; background:#1b2838; padding:32px; border-radius:10px; border:1px solid #2a475e; }
    h1 { color:#fff; margin-top:0; }
    a.btn { display:inline-block; margin-top:18px; background:#1a9fff; color:#fff; text-decoration:none; padding:12px 24px; border-radius:6px; font-weight:bold; }
    code { background:#171a21; padding:2px 6px; border-radius:4px; color:#66c0f4; }
  </style>
</head>
<body>
  <div class="box">
    <h1>Game Hub</h1>
    <p>واجهة سطح مكتب موحدة للمكتبة والمحفظة والمتجر مع إمكانية اختيار اسم البرنامج من الداخل.</p>
    <a class="btn" href="REPLACE_WITH_RELEASE_URL">تحميل GameHub-Windows.zip</a>
    <p style="font-size:13px;color:#8f98a0;margin-top:20px;">تأكد من حذف أي ملفات شخصية مثل <code>users_local.json</code> أو <code>session_local.json</code> قبل النشر.</p>
  </div>
</body>
</html>
"""
(OUT / "index.html").write_text(html, encoding="utf-8")
print("RELEASE_PACK_READY:", zip_path)