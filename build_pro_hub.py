from pathlib import Path

BASE = Path(r"C:\Users\salma\OneDrive\سطح المكتب\DesktopHub")
(BASE / "assets" / "brand").mkdir(parents=True, exist_ok=True)
(BASE / "assets" / "covers").mkdir(parents=True, exist_ok=True)
(BASE / "assets" / "receipts").mkdir(parents=True, exist_ok=True)

brand_script = '''from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "assets" / "brand" / "desktop_hub_banner.png"

def build_banner():
    w, h = 1280, 260
    img = Image.new("RGB", (w, h), "#0b111a")
    draw = ImageDraw.Draw(img)

    # تدرج أفقي ناعم
    for x in range(w):
        r = int(11 + (18 * x / w))
        g = int(17 + (36 * x / w))
        b = int(26 + (58 * x / w))
        draw.line([(x, 0), (x, h)], fill=(r, g, b))

    # دوائر هندسية لإعطاء طابع متجر احترافي
    draw.ellipse([960, -90, 1340, 290], fill="#1d4ed8", outline="")
    draw.ellipse([1060, 40, 1390, 370], fill="#0ea5e9", outline="")
    draw.rectangle([0, h - 6, w, h], fill="#38bdf8")

    try:
        font_big = ImageFont.truetype("segoeui.ttf", 54)
        font_sub = ImageFont.truetype("segoeui.ttf", 22)
        font_badge = ImageFont.truetype("segoeui.ttf", 16)
    except Exception:
        font_big = ImageFont.load_default()
        font_sub = ImageFont.load_default()
        font_badge = ImageFont.load_default()

    # شارة علوية
    draw.rounded_rectangle([48, 36, 265, 72], radius=16, fill="#17253b", outline="#38bdf8", width=1)
    draw.text((66, 44), "IN-APP STORE & WALLET", fill="#7dd3fc", font=font_badge)

    # العنوان والوصف
    draw.text((48, 92), "DESKTOP HUB PRO", fill="#ffffff", font=font_big)
    draw.text((48, 168), "Local Library  •  Multi-Currency USD Wallet  •  In-App Checkout", fill="#cbd5e1", font=font_sub)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, format="PNG")
    print(f"BANNER_SAVED: {OUT}")

if __name__ == "__main__":
    build_banner()
'''

wallet_script = '''import json
import os
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "launcher_items.json"
TMP_FILE = BASE_DIR / "launcher_items.json.tmp"

FX_TO_USD = {
    "USD": 1.0, "EUR": 0.92, "GBP": 0.79, "TRY": 35.0, "SAR": 3.75, "AED": 3.67,
    "EGP": 50.5, "QAR": 3.64, "KWD": 0.31, "JOD": 0.71, "JPY": 156.0, "CNY": 7.25,
    "CAD": 1.42, "AUD": 1.58, "CHF": 0.89, "BRL": 6.0, "MXN": 20.1, "INR": 85.0,
}

def load_data() -> dict:
    if not DATA_FILE.exists():
        data = {"games": [], "files": [], "windows_tools": [], "store_catalog": [], "cart": [], "wishlist": [], "orders": []}
    else:
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    for k in ("games", "files", "windows_tools", "store_catalog", "cart", "wishlist", "orders"):
        data.setdefault(k, [])
    w = data.setdefault("wallet", {"balance_usd": 0.0, "transactions": []})
    w.setdefault("balance_usd", 0.0)
    w.setdefault("transactions", [])
    return data

def save_data(data: dict) -> None:
    TMP_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(TMP_FILE, DATA_FILE)

def get_balance_usd() -> float:
    return round(float(load_data()["wallet"].get("balance_usd") or 0.0), 2)

def add_funds(amount: float, currency: str, note: str = "إيداع محفظة") -> dict:
    cur = (currency or "USD").upper()
    rate = FX_TO_USD.get(cur, 1.0)
    usd_added = round(float(amount) / rate, 4)
    if usd_added <= 0:
        raise ValueError("أدخل مبلغاً أكبر من صفر.")
    data = load_data()
    w = data["wallet"]
    w["balance_usd"] = round(float(w.get("balance_usd") or 0.0) + usd_added, 2)
    tx = {
        "id": f"DEP-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "type": "deposit",
        "input_amount": round(float(amount), 2),
        "input_currency": cur,
        "amount_usd": round(usd_added, 2),
        "balance_after_usd": w["balance_usd"],
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "note": note,
    }
    w["transactions"].insert(0, tx)
    save_data(data)
    return tx

def charge_wallet_usd(amount_usd: float, item_name: str, order_id: str) -> tuple[bool, str, float]:
    cost = round(max(0.0, float(amount_usd)), 2)
    data = load_data()
    w = data["wallet"]
    bal = round(float(w.get("balance_usd") or 0.0), 2)
    if bal < cost:
        return False, f"الرصيد الحالي ${bal:.2f} USD أقل من المطلوب ${cost:.2f} USD.", bal
    w["balance_usd"] = round(bal - cost, 2)
    tx = {
        "id": order_id,
        "type": "purchase",
        "input_amount": cost,
        "input_currency": "USD",
        "amount_usd": -cost,
        "balance_after_usd": w["balance_usd"],
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "note": f"شراء: {item_name}",
    }
    w["transactions"].insert(0, tx)
    save_data(data)
    return True, "تم الخصم من المحفظة.", w["balance_usd"]

class WalletDialog(tk.Toplevel):
    def __init__(self, parent, on_updated=None):
        super().__init__(parent)
        self.on_updated = on_updated
        self.title("محفظة Desktop Hub — إيداع وعرض بالدولار")
        self.geometry("480x390")
        self.configure(bg="#0f1722")
        self.transient(parent)
        self.grab_set()
        self._build_ui()

    def _build_ui(self):
        bal = get_balance_usd()
        top = tk.Frame(self, bg="#162232", padx=18, pady=16)
        top.pack(fill="x")
        tk.Label(top, text="WALLET BALANCE (DISPLAYED IN USD)", bg="#162232", fg="#94a3b8", font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
        self.bal_lbl = tk.Label(top, text=f"${bal:.2f} USD", bg="#162232", fg="#38bdf8", font=("Segoe UI", 24, "bold"), anchor="w")
        self.bal_lbl.pack(fill="x", pady=(4, 0))

        body = tk.Frame(self, bg="#0f1722", padx=18, pady=16)
        body.pack(fill="both", expand=True)
        tk.Label(body, text="إيداع مبلغ بأي عملة (يُحوّل تلقائياً إلى USD)", bg="#0f1722", fg="#e2e8f0", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")

        row = tk.Frame(body, bg="#0f1722")
        row.pack(fill="x", pady=(8, 6))
        self.amount_var = tk.StringVar(value="350")
        tk.Entry(row, textvariable=self.amount_var, bg="#1e2d40", fg="#ffffff", insertbackground="#ffffff", relief="flat", font=("Segoe UI", 12), width=16).pack(side="left", ipady=7)
        self.curr_var = tk.StringVar(value="TRY")
        om = tk.OptionMenu(row, self.curr_var, *sorted(FX_TO_USD.keys()), command=lambda *_: self._preview())
        om.config(bg="#1e2d40", fg="#ffffff", relief="flat", highlightthickness=0, font=("Segoe UI", 10, "bold"))
        om.pack(side="left", padx=(8, 0))

        self.prev_lbl = tk.Label(body, text="", bg="#0f1722", fg="#fbbf24", font=("Segoe UI", 10, "bold"), anchor="w")
        self.prev_lbl.pack(fill="x", pady=(4, 14))
        self.amount_var.trace_add("write", lambda *_: self._preview())
        self._preview()

        presets = tk.Frame(body, bg="#0f1722")
        presets.pack(fill="x")
        for v in (10, 25, 50, 100):
            tk.Button(presets, text=f"+${v} USD", bg="#1e2d40", fg="#ffffff", relief="flat", padx=10, pady=6, command=lambda x=v: self._quick(x)).pack(side="left", padx=(0, 6))

        foot = tk.Frame(self, bg="#0f1722", padx=18, pady=14)
        foot.pack(fill="x", side="bottom")
        tk.Button(foot, text="إغلاق", bg="#1e2d40", fg="#cbd5e1", relief="flat", padx=16, pady=9, command=self.destroy).pack(side="right", padx=(8, 0))
        tk.Button(foot, text="تأكيد الإيداع", bg="#16a34a", fg="#ffffff", relief="flat", padx=18, pady=9, font=("Segoe UI", 10, "bold"), command=self._deposit).pack(side="right")

    def _preview(self):
        cur = self.curr_var.get()
        rate = FX_TO_USD.get(cur, 1.0)
        try:
            amt = float((self.amount_var.get() or "0").strip())
            self.prev_lbl.configure(text=f"سيُضاف إلى رصيدك: ${amt / rate:.2f} USD  (معدل تقريبي: 1 USD ≈ {rate} {cur})")
        except ValueError:
            self.prev_lbl.configure(text="أدخل رقماً صحيحاً.")

    def _quick(self, usd_amt: float):
        tx = add_funds(usd_amt, "USD", note="إيداع سريع")
        self.bal_lbl.configure(text=f"${tx['balance_after_usd']:.2f} USD")
        if callable(self.on_updated):
            self.on_updated()

    def _deposit(self):
        try:
            amt = float((self.amount_var.get() or "0").strip())
            tx = add_funds(amt, self.curr_var.get(), note="إيداع متعدد العملات")
        except Exception as exc:
            messagebox.showerror("خطأ", str(exc), parent=self)
            return
        self.bal_lbl.configure(text=f"${tx['balance_after_usd']:.2f} USD")
        messagebox.showinfo("تم الإيداع", f"أُضيف ${tx['amount_usd']:.2f} USD\nالرصيد الحالي: ${tx['balance_after_usd']:.2f} USD", parent=self)
        if callable(self.on_updated):
            self.on_updated()
'''

checkout_script = '''import json
import os
import tkinter as tk
import uuid
from datetime import datetime
from pathlib import Path
from tkinter import messagebox
from wallet_manager import charge_wallet_usd, get_balance_usd

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except Exception:
    HAS_PIL = False

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "launcher_items.json"
TMP_FILE = BASE_DIR / "launcher_items.json.tmp"
RECEIPTS_DIR = BASE_DIR / "assets" / "receipts"

class CheckoutDialog(tk.Toplevel):
    def __init__(self, parent, item: dict, price_label: str, currency: str, effective_usd: float, on_complete=None):
        super().__init__(parent)
        self.item = item
        self.price_label = price_label
        self.currency = currency
        self.effective_usd = round(max(0.0, float(effective_usd)), 2)
        self.on_complete = on_complete
        self._cover_img = None

        self.title(f"إتمام الشراء — {item.get('name', 'لعبة')}")
        self.geometry("560x600")
        self.configure(bg="#0f1722")
        self.transient(parent)
        self.grab_set()
        self._build_ui()

    def _build_ui(self):
        bal = get_balance_usd()
        top = tk.Frame(self, bg="#162232", padx=18, pady=14)
        top.pack(fill="x")
        tk.Label(top, text=f"رصيد المحفظة الحالي: ${bal:.2f} USD  •  المطلوب: ${self.effective_usd:.2f} USD", bg="#162232", fg="#38bdf8", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
        tk.Label(top, text=self.item.get("name", ""), bg="#162232", fg="#ffffff", font=("Segoe UI", 15, "bold"), anchor="w", wraplength=520).pack(fill="x", pady=(4, 2))
        tk.Label(top, text=f"المتجر: {self.item.get('store', 'Store')}  •  السعر المعروض: {self.price_label}", bg="#162232", fg="#cbd5e1", font=("Segoe UI", 10), anchor="w").pack(fill="x")

        cov = (self.item.get("cover") or "").strip()
        if cov and HAS_PIL:
            p = Path(cov) if Path(cov).is_absolute() else BASE_DIR / cov
            if p.exists() and p.stat().st_size > 1024:
                try:
                    img = Image.open(p).convert("RGB").resize((524, 175), Image.Resampling.LANCZOS)
                    self._cover_img = ImageTk.PhotoImage(img)
                    tk.Label(self, image=self._cover_img, bg="#0b111a").pack(fill="x", padx=18, pady=(12, 0))
                except Exception:
                    pass

        form = tk.Frame(self, bg="#0f1722", padx=18, pady=14)
        form.pack(fill="both", expand=True)
        tk.Label(form, text="اسم المشتري / الحساب المحلي", bg="#0f1722", fg="#94a3b8", font=("Segoe UI", 9), anchor="w").pack(fill="x")
        self.buyer_entry = tk.Entry(form, bg="#1e2d40", fg="#ffffff", insertbackground="#ffffff", relief="flat", font=("Segoe UI", 10))
        self.buyer_entry.insert(0, "DesktopHub User")
        self.buyer_entry.pack(fill="x", ipady=6, pady=(4, 12))

        tk.Label(form, text="ملاحظة الفاتورة", bg="#0f1722", fg="#94a3b8", font=("Segoe UI", 9), anchor="w").pack(fill="x")
        self.note_entry = tk.Entry(form, bg="#1e2d40", fg="#ffffff", insertbackground="#ffffff", relief="flat", font=("Segoe UI", 10))
        self.note_entry.insert(0, "شراء مباشر من محفظة Desktop Hub")
        self.note_entry.pack(fill="x", ipady=6, pady=(4, 0))

        foot = tk.Frame(self, bg="#0f1722", padx=18, pady=14)
        foot.pack(fill="x", side="bottom")
        tk.Button(foot, text="إلغاء", bg="#1e2d40", fg="#cbd5e1", relief="flat", padx=16, pady=9, command=self.destroy).pack(side="right", padx=(8, 0))
        tk.Button(foot, text="دفع من المحفظة وإصدار الفاتورة", bg="#16a34a", fg="#ffffff", relief="flat", padx=18, pady=9, font=("Segoe UI", 10, "bold"), command=self._pay).pack(side="right")

    def _pay(self):
        order_id = f"INV-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
        ok, msg, rem_bal = charge_wallet_usd(self.effective_usd, self.item.get("name", ""), order_id)
        if not ok:
            messagebox.showwarning("رصيد غير كافٍ", f"{msg}\nافتح المحفظة وأودع مبلغاً أولاً.", parent=self)
            return

        RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
        order = {
            "order_id": order_id,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "name": self.item.get("name", ""),
            "store": self.item.get("store", "Store"),
            "price_display": self.price_label,
            "amount_usd": self.effective_usd,
            "wallet_remaining_usd": rem_bal,
            "buyer": self.buyer_entry.get().strip() or "DesktopHub User",
            "note": self.note_entry.get().strip(),
            "status": "paid_from_wallet",
        }

        data = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else {}
        for k in ("games", "files", "windows_tools", "store_catalog", "cart", "wishlist", "orders"):
            data.setdefault(k, [])
        data["orders"].append(order)
        data["cart"] = [c for c in data["cart"] if c.get("name") != order["name"]]
        TMP_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(TMP_FILE, DATA_FILE)

        receipt = RECEIPTS_DIR / f"{order_id}.txt"
        receipt.write_text("\\n".join(f"{k}: {v}" for k, v in order.items()), encoding="utf-8")

        messagebox.showinfo("تم الشراء", f"رقم الفاتورة: {order_id}\\nالرصيد المتبقي: ${rem_bal:.2f} USD", parent=self)
        if callable(self.on_complete):
            self.on_complete(order)
        self.destroy()
'''

launcher_script = '''import json
import os
import subprocess
import tkinter as tk
from datetime import datetime
from pathlib import Path

from store_checkout import CheckoutDialog
from wallet_manager import FX_TO_USD, WalletDialog, get_balance_usd, load_data, save_data

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except Exception:
    HAS_PIL = False

BASE_DIR = Path(__file__).resolve().parent
BANNER_FILE = BASE_DIR / "assets" / "brand" / "desktop_hub_banner.png"

PALETTE = {
    "bg_root": "#0b111a",
    "bg_header": "#101824",
    "bg_sidebar": "#121c2a",
    "bg_content": "#152132",
    "bg_card": "#1b2a3f",
    "bg_select": "#254b6e",
    "bg_input": "#1f3046",
    "border": "#2a415e",
    "fg": "#e2e8f0",
    "fg_muted": "#94a3b8",
    "accent": "#38bdf8",
    "play": "#16a34a",
    "buy": "#2563eb",
    "deal": "#d97706",
}

SECTIONS = ("الكل", "ألعاب", "ملفات", "أدوات ويندوز", "المتجر (Steam / Epic)", "السلة والرغبات", "الطلبات")

def parse_usd_price(item: dict) -> float:
    if isinstance(item.get("price_usd"), (int, float)):
        return float(item["price_usd"])
    txt = str(item.get("price") or "").lower()
    if "free" in txt or "مجاني" in txt:
        return 0.0
    for tok in txt.replace(",", "").split():
        try:
            return float(tok)
        except ValueError:
            continue
    return 29.99

class DesktopHubPro:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Desktop Hub Pro")
        self.root.geometry("1340x800")
        self.root.configure(bg=PALETTE["bg_root"])

        self.active_section = "الكل"
        self.currency = "USD"
        self.selected_item = None
        self._banner_img = None
        self._hero_img = None
        self._card_imgs = []

        self.data = load_data()
        self.items = self._flatten_items()

        self._build_top_bar()
        self._build_brand_banner()
        self._build_main_layout()
        self._build_footer()
        self._refresh_wallet()
        self._render_cards()
        if self.items:
            self._select_item(self.items[0])

    def _flatten_items(self) -> list[dict]:
        out = []
        mapping = [
            ("games", "ألعاب", "GAME"),
            ("files", "ملفات", "FILE"),
            ("windows_tools", "أدوات ويندوز", "SYSTEM"),
            ("store_catalog", "المتجر (Steam / Epic)", "STORE"),
            ("cart", "السلة والرغبات", "CART"),
            ("orders", "الطلبات", "ORDER"),
        ]
        for key, sec, tag in mapping:
            for e in self.data.get(key, []):
                it = dict(e)
                it["_bucket"] = key
                it["section"] = sec
                it["tag"] = str(e.get("store") or tag).upper()
                it.setdefault("plays", 0)
                it.setdefault("discount_pct", 0)
                out.append(it)
        return out

    def _effective_usd(self, item: dict) -> float:
        usd = parse_usd_price(item)
        disc = int(item.get("discount_pct") or 0)
        return round(usd * (1.0 - disc / 100.0), 2) if disc > 0 else round(usd, 2)

    def _format_price(self, item: dict) -> str:
        if item.get("_bucket") == "orders":
            return str(item.get("price_display") or "-")
        eff_usd = self._effective_usd(item)
        val = eff_usd * FX_TO_USD.get(self.currency, 1.0)
        disc = int(item.get("discount_pct") or 0)
        if eff_usd <= 0.01:
            return "مجاني"
        return f"{val:.2f} {self.currency}" + (f" (-{disc}%)" if disc > 0 else "")

    def _resolve_cover(self, item: dict) -> Path | None:
        cov = (item.get("cover") or "").strip()
        if not cov:
            return None
        p = Path(cov) if Path(cov).is_absolute() else BASE_DIR / cov
        return p if p.exists() and p.stat().st_size > 1024 else None

    def _load_photo(self, path: Path, size: tuple[int, int]):
        if not HAS_PIL:
            return None
        img = Image.open(path).convert("RGB").resize(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(img)

    def _build_top_bar(self):
        bar = tk.Frame(self.root, bg=PALETTE["bg_header"], padx=14, pady=10)
        bar.pack(fill="x")
        tk.Label(bar, text="DESKTOP HUB PRO", bg=PALETTE["bg_header"], fg="#ffffff", font=("Segoe UI", 14, "bold")).pack(side="left")

        self.wallet_btn = tk.Button(bar, text="المحفظة: $0.00 USD", bg=PALETTE["play"], fg="#ffffff", relief="flat", padx=12, pady=6, font=("Segoe UI", 10, "bold"), command=self._open_wallet)
        self.wallet_btn.pack(side="right", padx=(6, 0))

        tk.Button(bar, text="تحديث", bg=PALETTE["bg_input"], fg="#ffffff", relief="flat", padx=10, pady=6, command=self._reload).pack(side="right", padx=(6, 0))

        self.curr_var = tk.StringVar(value=self.currency)
        om = tk.OptionMenu(bar, self.curr_var, *sorted(FX_TO_USD.keys()), command=self._on_currency)
        om.config(bg=PALETTE["bg_input"], fg="#ffffff", relief="flat", highlightthickness=0)
        om.pack(side="right", padx=(6, 0))

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._render_cards())
        tk.Entry(bar, textvariable=self.search_var, bg=PALETTE["bg_input"], fg="#ffffff", insertbackground="#ffffff", relief="flat", width=24).pack(side="right", ipady=5, padx=(0, 8))

    def _build_brand_banner(self):
        holder = tk.Frame(self.root, bg=PALETTE["bg_root"], padx=10, pady=(8, 0))
        holder.pack(fill="x")
        self.banner_canvas = tk.Canvas(holder, height=118, bg=PALETTE["bg_header"], highlightthickness=1, highlightbackground=PALETTE["border"])
        self.banner_canvas.pack(fill="x")
        if BANNER_FILE.exists() and HAS_PIL:
            try:
                self._banner_img = self._load_photo(BANNER_FILE, (1320, 118))
                if self._banner_img:
                    self.banner_canvas.create_image(0, 0, image=self._banner_img, anchor="nw")
                    return
            except Exception:
                pass
        self.banner_canvas.create_text(24, 58, text="DESKTOP HUB PRO — STORE & WALLET", fill="#ffffff", anchor="w", font=("Segoe UI", 20, "bold"))

    def _build_main_layout(self):
        paned = tk.PanedWindow(self.root, orient="horizontal", sashwidth=5, bg=PALETTE["bg_root"], bd=0)
        paned.pack(fill="both", expand=True, padx=10, pady=10)

        side = tk.Frame(paned, bg=PALETTE["bg_sidebar"], width=220, padx=10, pady=12)
        self.nav_btns = {}
        for s in SECTIONS:
            b = tk.Button(side, text=s, anchor="w", relief="flat", bg=PALETTE["bg_select"] if s == self.active_section else PALETTE["bg_sidebar"], fg="#ffffff", font=("Segoe UI", 10), padx=10, pady=8, command=lambda sec=s: self._set_section(sec))
            b.pack(fill="x", pady=2)
            self.nav_btns[s] = b
        paned.add(side, minsize=185)

        center = tk.Frame(paned, bg=PALETTE["bg_content"], padx=12, pady=12)
        self.count_lbl = tk.Label(center, text="", bg=PALETTE["bg_content"], fg=PALETTE["fg_muted"], anchor="w")
        self.count_lbl.pack(fill="x", pady=(0, 8))
        canvas_wrap = tk.Frame(center, bg=PALETTE["bg_content"])
        canvas_wrap.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(canvas_wrap, bg=PALETTE["bg_content"], highlightthickness=0)
        sb = tk.Scrollbar(canvas_wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.grid_holder = tk.Frame(self.canvas, bg=PALETTE["bg_content"])
        win = self.canvas.create_window((0, 0), window=self.grid_holder, anchor="nw")
        self.grid_holder.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(win, width=e.width))
        paned.add(center, minsize=540)

        right = tk.Frame(paned, bg=PALETTE["bg_sidebar"], width=360, padx=14, pady=14)
        self.hero = tk.Canvas(right, height=160, bg=PALETTE["bg_card"], highlightthickness=1, highlightbackground=PALETTE["border"])
        self.hero.pack(fill="x", pady=(0, 10))
        self.insp_title = tk.Label(right, text="", bg=PALETTE["bg_sidebar"], fg="#ffffff", font=("Segoe UI", 13, "bold"), anchor="w", wraplength=320)
        self.insp_title.pack(fill="x")
        self.insp_price = tk.Label(right, text="", bg=PALETTE["bg_sidebar"], fg=PALETTE["accent"], font=("Segoe UI", 11, "bold"), anchor="w")
        self.insp_price.pack(fill="x", pady=(2, 10))
        self.action_btn = tk.Button(right, text="تشغيل", bg=PALETTE["play"], fg="#ffffff", relief="flat", font=("Segoe UI", 11, "bold"), pady=10, command=self._action)
        self.action_btn.pack(fill="x", pady=(0, 6))
        self.cart_btn = tk.Button(right, text="إضافة للسلة", bg=PALETTE["bg_input"], fg="#ffffff", relief="flat", font=("Segoe UI", 10), pady=8, command=self._add_cart)
        self.cart_btn.pack(fill="x")
        paned.add(right, minsize=310)

    def _build_footer(self):
        self.footer = tk.Label(self.root, text="جاهز • إيداع بالعملات وعرض بالدولار • شراء داخلي بالكامل", bg=PALETTE["bg_header"], fg=PALETTE["fg_muted"], anchor="w", padx=14, pady=6)
        self.footer.pack(fill="x")

    def _refresh_wallet(self):
        self.wallet_btn.configure(text=f"المحفظة: ${get_balance_usd():.2f} USD")

    def _open_wallet(self):
        WalletDialog(self.root, on_updated=self._refresh_wallet)

    def _on_currency(self, val: str):
        self.currency = val
        self._render_cards()
        if self.selected_item:
            self._select_item(self.selected_item)

    def _set_section(self, sec: str):
        self.active_section = sec
        for k, b in self.nav_btns.items():
            b.configure(bg=PALETTE["bg_select"] if k == sec else PALETTE["bg_sidebar"])
        self._render_cards()

    def _reload(self):
        self.data = load_data()
        self.items = self._flatten_items()
        self._refresh_wallet()
        self._render_cards()

    def _filtered(self) -> list[dict]:
        q = (self.search_var.get() or "").strip().lower()
        res = []
        for it in self.items:
            if self.active_section == "الكل" and it.get("_bucket") in {"store_catalog", "cart", "orders"}:
                continue
            if self.active_section != "الكل" and it["section"] != self.active_section:
                continue
            if q and q not in f"{it.get('name','')} {it.get('order_id','')}".lower():
                continue
            res.append(it)
        return res

    def _render_cards(self):
        for w in self.grid_holder.winfo_children():
            w.destroy()
        self._card_imgs.clear()
        items = self._filtered()
        self.count_lbl.configure(text=f"العناصر: {len(items)} • العملة: {self.currency}")

        cols = 3
        for idx, it in enumerate(items):
            r, c = divmod(idx, cols)
            sel = self.selected_item is it
            card = tk.Frame(self.grid_holder, bg=PALETTE["bg_select"] if sel else PALETTE["bg_card"], highlightthickness=1, highlightbackground=PALETTE["accent"] if sel else PALETTE["border"], padx=10, pady=10, cursor="hand2")
            card.grid(row=r, column=c, sticky="nsew", padx=6, pady=6)
            self.grid_holder.columnconfigure(c, weight=1)

            cov = self._resolve_cover(it)
            thumb = None
            if cov and HAS_PIL:
                try:
                    ph = self._load_photo(cov, (240, 92))
                    if ph:
                        self._card_imgs.append(ph)
                        thumb = tk.Label(card, image=ph, bg=card["bg"])
                        thumb.pack(fill="x", pady=(0, 6))
                except Exception:
                    thumb = None

            l1 = tk.Label(card, text=it["tag"], bg=card["bg"], fg=PALETTE["accent"], font=("Segoe UI", 8, "bold"), anchor="w")
            l1.pack(fill="x")
            title = it.get("name") or it.get("order_id") or ""
            l2 = tk.Label(card, text=title, bg=card["bg"], fg="#ffffff", font=("Segoe UI", 10, "bold"), anchor="w", wraplength=220)
            l2.pack(fill="x", pady=(2, 3))
            l3 = tk.Label(card, text=self._format_price(it) if it.get("_bucket") in {"store_catalog", "cart", "orders"} else f"{it['section']} • {it.get('plays',0)} تشغيل", bg=card["bg"], fg=PALETTE["fg_muted"], font=("Segoe UI", 8), anchor="w")
            l3.pack(fill="x")

            for w in [card, l1, l2, l3] + ([thumb] if thumb else []):
                w.bind("<Button-1>", lambda e, x=it: self._select_item(x))
                w.bind("<Double-Button-1>", lambda e, x=it: (self._select_item(x), self._action()))

    def _select_item(self, it: dict):
        self.selected_item = it
        b = it.get("_bucket")
        title = it.get("name") or it.get("order_id") or ""
        self.insp_title.configure(text=title)
        self.insp_price.configure(text=self._format_price(it))

        if b in {"store_catalog", "cart"}:
            self.action_btn.configure(text="شراء من المحفظة (داخل البرنامج)", bg=PALETTE["buy"])
        elif b == "orders":
            self.action_btn.configure(text="مراجعة الفاتورة", bg=PALETTE["bg_select"])
        else:
            self.action_btn.configure(text="▶ تشغيل", bg=PALETTE["play"])

        self.hero.delete("all")
        cov = self._resolve_cover(it)
        if cov and HAS_PIL:
            try:
                ph = self._load_photo(cov, (330, 160))
                if ph:
                    self._hero_img = ph
                    self.hero.create_image(0, 0, image=ph, anchor="nw")
                    self._render_cards()
                    return
            except Exception:
                pass
        self.hero.create_text(16, 80, text=title[:30], fill="#ffffff", anchor="w", font=("Segoe UI", 14, "bold"))
        self._render_cards()

    def _add_cart(self):
        it = self.selected_item
        if not it or it.get("_bucket") == "orders":
            return
        cart = self.data.setdefault("cart", [])
        if not any(x.get("name") == it.get("name") for x in cart):
            cart.append({k: v for k, v in it.items() if not k.startswith("_")})
            save_data(self.data)
            self.items = self._flatten_items()
            self.footer.configure(text=f"أُضيف إلى السلة: {it.get('name')}")

    def _action(self):
        it = self.selected_item
        if not it:
            return
        b = it.get("_bucket")
        if b in {"store_catalog", "cart"}:
            CheckoutDialog(
                self.root,
                item=it,
                price_label=self._format_price(it),
                currency=self.currency,
                effective_usd=self._effective_usd(it),
                on_complete=lambda o: (self._reload(), self._refresh_wallet(), self.footer.configure(text=f"تم الشراء: {o['order_id']}")),
            )
            return
        if b == "orders":
            self.footer.configure(text=f"فاتورة {it.get('order_id')} • {it.get('price_display')} • المتبقي ${it.get('wallet_remaining_usd', 0)}")
            return
        target = (it.get("target") or "").strip()
        try:
            p = Path(target)
            if p.exists():
                subprocess.Popen([str(p)], cwd=str(p.parent)) if p.suffix.lower() == ".exe" else os.startfile(str(p))
            it["plays"] = int(it.get("plays", 0)) + 1
            save_data(self.data)
            self.footer.configure(text=f"تم التشغيل: {it.get('name')}")
        except Exception as exc:
            self.footer.configure(text=f"تعذّر التشغيل: {exc}")

if __name__ == "__main__":
    root = tk.Tk()
    DesktopHubPro(root)
    root.mainloop()
'''

(BASE / "make_banner.py").write_text(brand_script, encoding="utf-8")
(BASE / "wallet_manager.py").write_text(wallet_script, encoding="utf-8")
(BASE / "store_checkout.py").write_text(checkout_script, encoding="utf-8")
(BASE / "launcher.py").write_text(launcher_script, encoding="utf-8")
print("ALL_FILES_WRITTEN")