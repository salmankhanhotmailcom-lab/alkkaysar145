import json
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




def add_item_to_library(item: dict, order_id: str, status: str = "owned") -> None:
    if not DATA_FILE.exists():
        return
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        return
    games = data.setdefault("games", [])
    name = str(item.get("name") or "").strip()
    if not name:
        return
    store = str(item.get("store") or "Store").strip()
    for g in games:
        if str(g.get("name", "")).strip().lower() == name.lower() and str(g.get("store", "")).strip().lower() == store.lower():
            g["status"] = status
            g["order_id"] = order_id
            if item.get("cover") and not g.get("cover"):
                g["cover"] = item["cover"]
            break
    else:
        games.append({
            "name": name,
            "store": store,
            "appid": str(item.get("appid") or ""),
            "path": str(item.get("path") or ""),
            "cover": str(item.get("cover") or ""),
            "status": status,
            "order_id": order_id,
            "play_count": 0,
        })
    tmp = DATA_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, DATA_FILE)


def claim_free_item(item: dict) -> dict:
    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
    order_id = f"FREE-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    order = {
        "order_id": order_id,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "name": item.get("name", ""),
        "store": item.get("store", "Store"),
        "price_display": "Free (0.00 USD)",
        "amount_usd": 0.0,
        "wallet_remaining_usd": get_balance_usd(),
        "buyer": "DesktopHub User",
        "note": "لعبة مجانية — تم إضافتها للطلبات بدون رصيد",
        "status": "free_claimed",
    }
    data = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else {}
    for k in ("games", "files", "windows_tools", "store_catalog", "cart", "wishlist", "orders"):
        data.setdefault(k, [])
    data["orders"].append(order)
    add_item_to_library(item, order_id, "owned")
    data["cart"] = [c for c in data["cart"] if c.get("name") != order["name"]]
    TMP_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(TMP_FILE, DATA_FILE)
    (RECEIPTS_DIR / f"{order_id}.txt").write_text("\n".join(f"{k}: {v}" for k, v in order.items()), encoding="utf-8")
    return order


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
        tk.Label(
            top,
            text=f"رصيد المحفظة الحالي: ${bal:.2f} USD  •  المطلوب: ${self.effective_usd:.2f} USD",
            bg="#162232",
            fg="#38bdf8",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            top,
            text=self.item.get("name", ""),
            bg="#162232",
            fg="#ffffff",
            font=("Segoe UI", 15, "bold"),
            anchor="w",
            wraplength=520,
        ).pack(fill="x", pady=(4, 2))
        tk.Label(
            top,
            text=f"المتجر: {self.item.get('store', 'Store')}  •  السعر المعروض: {self.price_label}",
            bg="#162232",
            fg="#cbd5e1",
            font=("Segoe UI", 10),
            anchor="w",
        ).pack(fill="x")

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
        lines = [f"{k}: {v}" for k, v in order.items()]
        receipt.write_text("\n".join(lines), encoding="utf-8")

        messagebox.showinfo("تم الشراء", f"رقم الفاتورة: {order_id}\nالرصيد المتبقي: ${rem_bal:.2f} USD", parent=self)
        if callable(self.on_complete):
            self.on_complete(order)
        self.destroy()