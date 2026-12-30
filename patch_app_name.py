import json
import os
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
BRAND_FILE = BASE / "hub_branding.json"
LAUNCHER = BASE / "launcher.py"

def ensure_branding_file():
    if not BRAND_FILE.exists():
        default_cfg = {
            "app_name": "Game Hub",
            "tagline": "Unified Library • Wallet • Store"
        }
        BRAND_FILE.write_text(json.dumps(default_cfg, ensure_ascii=False, indent=2), encoding="utf-8")

def patch_launcher():
    if not LAUNCHER.exists():
        return
    src = LAUNCHER.read_text(encoding="utf-8")

    helper = '''
BRAND_FILE = BASE_DIR / "hub_branding.json"

def load_app_branding() -> dict:
    default = {"app_name": "Game Hub", "tagline": "Unified Library • Wallet • Store"}
    if not BRAND_FILE.exists():
        return default
    try:
        data = json.loads(BRAND_FILE.read_text(encoding="utf-8"))
        name = str(data.get("app_name") or "").strip() or default["app_name"]
        tag = str(data.get("tagline") or "").strip() or default["tagline"]
        return {"app_name": name, "tagline": tag}
    except Exception:
        return default

def save_app_branding(app_name: str, tagline: str = "") -> dict:
    clean_name = (app_name or "").strip() or "Game Hub"
    clean_tag = (tagline or "").strip() or "Unified Library • Wallet • Store"
    payload = {"app_name": clean_name, "tagline": clean_tag}
    tmp = BRAND_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, BRAND_FILE)
    return payload
'''

    if "def load_app_branding(" not in src:
        anchor = "class DesktopHubPro"
        if anchor in src:
            src = src.replace(anchor, helper + "\n\n" + anchor, 1)

    dialog_method = '''
    def _open_rename_app_dialog(self):
        cfg = load_app_branding()
        win = tk.Toplevel(self.root)
        win.title("تسمية البرنامج")
        win.geometry("440x230")
        win.configure(bg="#0f1722")
        win.transient(self.root)
        win.grab_set()

        tk.Label(win, text="اختر اسماً للبرنامج يظهر للمستخدمين", bg="#0f1722", fg="#e2e8f0", font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x", padx=16, pady=(14, 4))
        name_var = tk.StringVar(value=cfg["app_name"])
        entry = tk.Entry(win, textvariable=name_var, bg="#1e2d40", fg="#ffffff", insertbackground="#ffffff", relief="flat", font=("Segoe UI", 11))
        entry.pack(fill="x", padx=16, ipady=6)

        tk.Label(win, text="وصف قصير أسفل الاسم (اختياري)", bg="#0f1722", fg="#94a3b8", font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=16, pady=(10, 4))
        tag_var = tk.StringVar(value=cfg["tagline"])
        tk.Entry(win, textvariable=tag_var, bg="#1e2d40", fg="#ffffff", insertbackground="#ffffff", relief="flat", font=("Segoe UI", 10)).pack(fill="x", padx=16, ipady=5)

        def _apply():
            saved = save_app_branding(name_var.get(), tag_var.get())
            self.root.title(saved["app_name"])
            for attr in ("brand_title_lbl", "app_name_lbl"):
                lbl = getattr(self, attr, None)
                if lbl and lbl.winfo_exists():
                    lbl.configure(text=saved["app_name"])
            for attr in ("brand_tag_lbl", "tagline_lbl"):
                lbl = getattr(self, attr, None)
                if lbl and lbl.winfo_exists():
                    lbl.configure(text=saved["tagline"])
            messagebox.showinfo("تم الحفظ", f"اسم البرنامج الآن: {saved['app_name']}", parent=win)
            win.destroy()

        btns = tk.Frame(win, bg="#0f1722")
        btns.pack(fill="x", side="bottom", padx=16, pady=14)
        tk.Button(btns, text="إلغاء", bg="#1e2d40", fg="#cbd5e1", relief="flat", padx=14, pady=7, command=win.destroy).pack(side="right", padx=(8, 0))
        tk.Button(btns, text="حفظ الاسم", bg="#16a34a", fg="#ffffff", relief="flat", padx=16, pady=7, font=("Segoe UI", 10, "bold"), command=_apply).pack(side="right")
'''

    if "def _open_rename_app_dialog(" not in src:
        src = src.replace("def main(", dialog_method + "\n\ndef main(", 1)

    # ضبط عنوان النافذة عند التشغيل ليقرأ من hub_branding.json
    src = re.sub(
        r'root\.title\([^\n]+\)',
        'root.title(load_app_branding()["app_name"])',
        src,
        count=1,
    )

    LAUNCHER.write_text(src, encoding="utf-8")

def main():
    ensure_branding_file()
    patch_launcher()
    print("APP_BRANDING_READY")

if __name__ == "__main__":
    main()