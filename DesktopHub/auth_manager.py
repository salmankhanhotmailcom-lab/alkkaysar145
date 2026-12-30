import hashlib
import json
import os
import secrets
import tkinter as tk
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

BASE_DIR = Path(__file__).resolve().parent
USERS_FILE = BASE_DIR / "users_local.json"
SESSION_FILE = BASE_DIR / "session_local.json"

STEAM_BG = "#171a21"
STEAM_PANEL = "#1b2838"
STEAM_CARD = "#1e2936"
STEAM_ACCENT = "#1a9fff"
STEAM_TEXT = "#c7d5e0"
STEAM_MUTED = "#8f98a0"


def _hash_password(password: str, salt_hex: str | None = None) -> dict:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return {"salt": salt.hex(), "hash": digest.hex()}


def load_users() -> dict:
    if not USERS_FILE.exists():
        return {"users": []}
    try:
        return json.loads(USERS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"users": []}


def save_users(data: dict) -> None:
    tmp = USERS_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, USERS_FILE)


def save_session(email: str, provider: str = "email") -> dict:
    payload = {
        "email": email.strip().lower(),
        "provider": provider,
        "signed_in_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "note": "Local session (requires backend OAuth for real Google/Discord/Facebook tokens)",
    }
    SESSION_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def get_active_session() -> dict | None:
    if not SESSION_FILE.exists():
        return None
    try:
        data = json.loads(SESSION_FILE.read_text(encoding="utf-8"))
        return data if data.get("email") else None
    except Exception:
        return None


class SteamAuthDialog(tk.Toplevel):
    def __init__(self, parent, on_auth=None):
        super().__init__(parent)
        self.on_auth = on_auth
        self.title("Sign In • Steam-Style Hub Account")
        self.geometry("460x500")
        self.configure(bg=STEAM_BG)
        self.transient(parent)
        self.grab_set()
        self._build_ui()

    def _build_ui(self):
        hdr = tk.Frame(self, bg=STEAM_PANEL, padx=20, pady=16)
        hdr.pack(fill="x")
        tk.Label(hdr, text="SIGN IN", bg=STEAM_PANEL, fg="#ffffff", font=("Segoe UI", 16, "bold"), anchor="w").pack(fill="x")
        tk.Label(hdr, text="بريد إلكتروني وكلمة سر + ربط حسابات خارجية (يتطلب OAuth خلفي للإنتاج)", bg=STEAM_PANEL, fg=STEAM_MUTED, font=("Segoe UI", 9), anchor="w").pack(fill="x", pady=(2, 0))

        body = tk.Frame(self, bg=STEAM_BG, padx=20, pady=16)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="البريد الإلكتروني", bg=STEAM_BG, fg=STEAM_TEXT, font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
        self.email_var = tk.StringVar()
        tk.Entry(body, textvariable=self.email_var, bg=STEAM_CARD, fg="#ffffff", insertbackground="#ffffff", relief="flat", font=("Segoe UI", 11)).pack(fill="x", ipady=7, pady=(4, 12))

        tk.Label(body, text="كلمة السر", bg=STEAM_BG, fg=STEAM_TEXT, font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
        self.pass_var = tk.StringVar()
        tk.Entry(body, textvariable=self.pass_var, show="*", bg=STEAM_CARD, fg="#ffffff", insertbackground="#ffffff", relief="flat", font=("Segoe UI", 11)).pack(fill="x", ipady=7, pady=(4, 14))

        row = tk.Frame(body, bg=STEAM_BG)
        row.pack(fill="x")
        tk.Button(row, text="تسجيل الدخول", bg=STEAM_ACCENT, fg="#ffffff", relief="flat", padx=16, pady=9, font=("Segoe UI", 10, "bold"), command=self._login).pack(side="left", expand=True, fill="x", padx=(0, 6))
        tk.Button(row, text="إنشاء حساب محلي", bg="#2a475e", fg="#ffffff", relief="flat", padx=14, pady=9, font=("Segoe UI", 10), command=self._register).pack(side="left", expand=True, fill="x", padx=(6, 0))

        tk.Label(body, text="أو ربط / متابعة عبر المنصات", bg=STEAM_BG, fg=STEAM_MUTED, font=("Segoe UI", 9), anchor="w").pack(fill="x", pady=(18, 8))

        for label, provider, url in (
            ("Google (فتح صفحة OAuth / معاينة محلية)", "google", "https://accounts.google.com/"),
            ("Discord (فتح صفحة OAuth / معاينة محلية)", "discord", "https://discord.com/oauth2/authorize"),
            ("Facebook (فتح صفحة OAuth / معاينة محلية)", "facebook", "https://www.facebook.com/login/"),
        ):
            tk.Button(
                body,
                text=label,
                bg=STEAM_PANEL,
                fg=STEAM_TEXT,
                relief="flat",
                anchor="w",
                padx=12,
                pady=8,
                command=lambda p=provider, u=url: self._oauth_stub(p, u),
            ).pack(fill="x", pady=(0, 6))

    def _login(self):
        email = self.email_var.get().strip().lower()
        pwd = self.pass_var.get()
        if "@" not in email or len(pwd) < 4:
            messagebox.showwarning("تنبيه", "أدخل بريداً إلكترونياً صحيحاً وكلمة سر.", parent=self)
            return
        db = load_users()
        for u in db["users"]:
            if u.get("email") == email:
                chk = _hash_password(pwd, u.get("salt"))
                if chk["hash"] == u.get("hash"):
                    sess = save_session(email, "email")
                    if callable(self.on_auth):
                        self.on_auth(sess)
                    self.destroy()
                    return
                messagebox.showerror("خطأ", "كلمة السر غير صحيحة.", parent=self)
                return
        messagebox.showinfo("غير موجود", "الحساب غير مسجل محلياً؛ اضغط «إنشاء حساب محلي» أولاً.", parent=self)

    def _register(self):
        email = self.email_var.get().strip().lower()
        pwd = self.pass_var.get()
        if "@" not in email or len(pwd) < 6:
            messagebox.showwarning("تنبيه", "استخدم بريداً صحيحاً وكلمة سر من 6 أحرف على الأقل.", parent=self)
            return
        db = load_users()
        if any(u.get("email") == email for u in db["users"]):
            messagebox.showwarning("موجود", "هذا البريد مسجل مسبقاً.", parent=self)
            return
        cred = _hash_password(pwd)
        db["users"].append({"email": email, "salt": cred["salt"], "hash": cred["hash"], "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
        save_users(db)
        sess = save_session(email, "email")
        messagebox.showinfo("تم الإنشاء", f"تم إنشاء الحساب المحلي: {email}", parent=self)
        if callable(self.on_auth):
            self.on_auth(sess)
        self.destroy()

    def _oauth_stub(self, provider: str, url: str):
        email = self.email_var.get().strip().lower() or f"{provider}_user@local.hub"
        sess = save_session(email, provider)
        try:
            webbrowser.open(url)
        except Exception:
            pass
        messagebox.showinfo(
            "ربط المنصة",
            f"تم فتح صفحة {provider} في المتصفح وتسجيل جلسة معاينة محلية ({email}).\nالربط الفعلي بالتوكن يتطلب خادم OAuth خلفي.",
            parent=self,
        )
        if callable(self.on_auth):
            self.on_auth(sess)
        self.destroy()