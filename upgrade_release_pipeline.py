import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
PORTAL = BASE / "release_portal"
ZIP_NAME = "DesktopHub-Windows.zip"
ZIP_PATH = PORTAL / ZIP_NAME

if not ZIP_PATH.exists():
    raise SystemExit(f"Missing {ZIP_PATH}. Run prepare_download_portal.py first.")

sha256 = hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest()
size_bytes = ZIP_PATH.stat().st_size
released_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

manifest = {
    "name": "DesktopHub",
    "version": "1.1.0",
    "channel": "stable",
    "file": ZIP_NAME,
    "size_bytes": size_bytes,
    "sha256": sha256,
    "released_at": released_at,
    "download_url": f"./{ZIP_NAME}",
    "checksum_url": "./SHA256SUMS.txt",
}
(PORTAL / "release.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

# تحديث index.html بإضافة شارة الإصدار وزر نسخ SHA-256
index_path = PORTAL / "index.html"
if index_path.exists():
    html = index_path.read_text(encoding="utf-8")
    if "copyHash()" not in html:
        extra_ui = f"""
    <div style="margin-top:10px;color:#8f98a0;font-size:13px;">الإصدار: <strong style="color:#fff;">v1.1.0</strong> • الحجم: <strong>{size_bytes:,}</strong> بايت</div>
    <button onclick="copyHash()" style="margin-top:10px;background:#2a475e;color:#fff;border:none;padding:8px 14px;border-radius:6px;cursor:pointer;">نسخ SHA-256</button>
    <script>
      function copyHash() {{
        navigator.clipboard?.writeText("{sha256}");
      }}
    </script>
"""
        html = html.replace("</div>\n</body>", extra_ui + "  </div>\n</body>")
        index_path.write_text(html, encoding="utf-8")

print("MANIFEST_UPDATED:", PORTAL / "release.json")
print("VERSION:", manifest["version"], "| SIZE:", size_bytes)