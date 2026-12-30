import json
import os
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "launcher_items.json"
TMP_FILE = BASE_DIR / "launcher_items.json.tmp"
SYNC_FILE = BASE_DIR / "wallet_sync.json"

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
    w = data.setdefault("wallet", {
        "balance_usd": 0.0,
        "steam_linked_usd": 0.0,
        "epic_linked_usd": 0.0,
        "currencies": {"hub": "USD", "steam": "USD", "epic": "USD"},
        "transactions": [],
    })
    w.setdefault("balance_usd", 0.0)
    w.setdefault("steam_linked_usd", 0.0)
    w.setdefault("epic_linked_usd", 0.0)
    w.setdefault("currencies", {"hub": "USD", "steam": "USD", "epic": "USD"})
    w.setdefault("transactions", [])
    return data


def save_data(data: dict) -> None:
    TMP_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(TMP_FILE, DATA_FILE)


def sync_from_local_file(file_path: Path = SYNC_FILE) -> dict:
    if not file_path.exists():
        return get_wallet_breakdown()
    payload = json.loads(file_path.read_text(encoding="utf-8"))
    data = load_data()
    w = data["wallet"]
    cur_map = w.setdefault("currencies", {"hub": "USD", "steam": "USD", "epic": "USD"})

    for key, field, ckey in (
        ("hub_usd", "balance_usd", "hub"),
        ("steam_usd", "steam_linked_usd", "steam"),
        ("epic_usd", "epic_linked_usd", "epic"),
    ):
        if key in payload:
            w[field] = round(max(0.0, float(payload[key])), 2)
    for ckey, pkey in (("hub", "hub_currency"), ("steam", "steam_currency"), ("epic", "epic_currency")):
        if payload.get(pkey):
            cur_map[ckey] = str(payload[pkey]).upper()

    save_data(data)
    return get_wallet_breakdown()


def get_wallet_breakdown() -> dict:
    w = load_data()["wallet"]
    hub_usd = round(float(w.get("balance_usd") or 0.0), 2)
    steam_usd = round(float(w.get("steam_linked_usd") or 0.0), 2)
    epic_usd = round(float(w.get("epic_linked_usd") or 0.0), 2)
    total_usd = round(hub_usd + steam_usd + epic_usd, 2)
    curs = w.get("currencies") or {}
    return {
        "hub": hub_usd,
        "steam": steam_usd,
        "epic": epic_usd,
        "total": total_usd,
        "currencies": {
            "hub": curs.get("hub", "USD"),
            "steam": curs.get("steam", "USD"),
            "epic": curs.get("epic", "USD"),
        },
    }


def get_balance_usd() -> float:
    return get_wallet_breakdown()["total"]


def add_funds(amount: float, currency: str, channel: str = "hub", note: str = "إيداع محفظة") -> dict:
    cur = (currency or "USD").upper()
    rate = FX_TO_USD.get(cur, 1.0)
    usd_added = round(float(amount) / rate, 4)
    if usd_added <= 0:
        raise ValueError("أدخل مبلغاً أكبر من صفر.")
    data = load_data()
    w = data["wallet"]
    field = {"hub": "balance_usd", "steam": "steam_linked_usd", "epic": "epic_linked_usd"}.get(channel, "balance_usd")
    w[field] = round(float(w.get(field) or 0.0) + usd_added, 2)
    w.setdefault("currencies", {"hub": "USD", "steam": "USD", "epic": "USD"})[channel] = cur

    total_after = round(
        float(w.get("balance_usd") or 0.0)
        + float(w.get("steam_linked_usd") or 0.0)
        + float(w.get("epic_linked_usd") or 0.0),
        2,
    )
    tx = {
        "id": f"DEP-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "type": "deposit",
        "channel": channel,
        "input_amount": round(float(amount), 2),
        "input_currency": cur,
        "amount_usd": round(usd_added, 2),
        "balance_after_usd": total_after,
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
    hub_bal = round(float(w.get("balance_usd") or 0.0), 2)
    steam_bal = round(float(w.get("steam_linked_usd") or 0.0), 2)
    epic_bal = round(float(w.get("epic_linked_usd") or 0.0), 2)
    total = round(hub_bal + steam_bal + epic_bal, 2)
    if total < cost:
        return False, f"الرصيد الموحّد ${total:.2f} USD أقل من المطلوب ${cost:.2f} USD.", total

    rem = cost
    take_hub = min(hub_bal, rem)
    hub_bal = round(hub_bal - take_hub, 2)
    rem = round(rem - take_hub, 2)

    take_steam = min(steam_bal, rem)
    steam_bal = round(steam_bal - take_steam, 2)
    rem = round(rem - take_steam, 2)

    take_epic = min(epic_bal, rem)
    epic_bal = round(epic_bal - take_epic, 2)

    w["balance_usd"] = hub_bal
    w["steam_linked_usd"] = steam_bal
    w["epic_linked_usd"] = epic_bal
    new_total = round(hub_bal + steam_bal + epic_bal, 2)

    tx = {
        "id": order_id,
        "type": "purchase",
        "input_amount": cost,
        "input_currency": "USD",
        "amount_usd": -cost,
        "balance_after_usd": new_total,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "note": f"شراء: {item_name} (Hub:-{take_hub:.2f}, Steam:-{take_steam:.2f}, Epic:-{take_epic:.2f})",
    }
    w["transactions"].insert(0, tx)
    save_data(data)
    return True, "تم الخصم من المحفظة الموحّدة.", new_total


class WalletDialog(tk.Toplevel):
    def __init__(self, parent, on_updated=None):
        super().__init__(parent)
        self.on_updated = on_updated
        self.title("المحفظة الموحّدة — Hub / Steam / Epic")
        self.geometry("560x490")
        self.configure(bg="#0b1220")
        self.transient(parent)
        self.grab_set()
        try:
            sync_from_local_file()
        except Exception:
            pass
        self._build_ui()

    def _build_ui(self):
        top = tk.Frame(self, bg="#111d33", padx=20, pady=16)
        top.pack(fill="x")
        tk.Label(top, text="UNIFIED WALLET • إجمالي الرصيد الموحّد (USD)", bg="#111d33", fg="#7dd3fc", font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
        self.total_lbl = tk.Label(top, text="$0.00 USD", bg="#111d33", fg="#f8fafc", font=("Segoe UI", 24, "bold"), anchor="w")
        self.total_lbl.pack(fill="x", pady=(2, 4))
        self.sub_lbl = tk.Label(top, text="", bg="#111d33", fg="#cbd5e1", font=("Segoe UI", 9), anchor="w")
        self.sub_lbl.pack(fill="x")

        body = tk.Frame(self, bg="#0b1220", padx=20, pady=16)
        body.pack(fill="both", expand=True)

        tk.Label(body, text="اختر القناة والعملة", bg="#0b1220", fg="#e2e8f0", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
        self.chan_var = tk.StringVar(value="hub")
        ch_row = tk.Frame(body, bg="#0b1220")
        ch_row.pack(fill="x", pady=(6, 12))
        for val, lbl in (("hub", "Hub"), ("steam", "Steam (ملف/يدوي)"), ("epic", "Epic (ملف/يدوي)")):
            tk.Radiobutton(ch_row, text=lbl, variable=self.chan_var, value=val, bg="#0b1220", fg="#e2e8f0", selectcolor="#1e293b", activebackground="#0b1220", activeforeground="#ffffff").pack(side="left", padx=(0, 14))

        row = tk.Frame(body, bg="#0b1220")
        row.pack(fill="x", pady=(4, 6))
        self.amount_var = tk.StringVar(value="50")
        tk.Entry(row, textvariable=self.amount_var, bg="#162238", fg="#ffffff", insertbackground="#ffffff", relief="flat", font=("Segoe UI", 12), width=16).pack(side="left", ipady=7)
        self.curr_var = tk.StringVar(value="USD")
        om = tk.OptionMenu(row, self.curr_var, *sorted(FX_TO_USD.keys()), command=lambda *_: self._preview())
        om.config(bg="#162238", fg="#ffffff", relief="flat", highlightthickness=0)
        om.pack(side="left", padx=(8, 0))

        self.prev_lbl = tk.Label(body, text="", bg="#0b1220", fg="#fbbf24", font=("Segoe UI", 10, "bold"), anchor="w")
        self.prev_lbl.pack(fill="x", pady=(6, 14))
        self.amount_var.trace_add("write", lambda *_: self._preview())
        self._preview()

        act_row = tk.Frame(body, bg="#0b1220")
        act_row.pack(fill="x")
        tk.Button(act_row, text="مزامنة wallet_sync.json", bg="#162238", fg="#38bdf8", relief="flat", padx=12, pady=8, command=self._sync_default).pack(side="left")
        tk.Button(act_row, text="استيراد ملف JSON آخر", bg="#162238", fg="#cbd5e1", relief="flat", padx=12, pady=8, command=self._import_json).pack(side="left", padx=(8, 0))

        foot = tk.Frame(self, bg="#0b1220", padx=20, pady=14)
        foot.pack(fill="x", side="bottom")
        tk.Button(foot, text="إغلاق", bg="#162238", fg="#cbd5e1", relief="flat", padx=14, pady=8, command=self.destroy).pack(side="right", padx=(8, 0))
        tk.Button(foot, text="إضافة للقناة", bg="#16a34a", fg="#ffffff", relief="flat", padx=18, pady=8, font=("Segoe UI", 10, "bold"), command=self._deposit).pack(side="right")
        self._refresh_totals()

    def _refresh_totals(self):
        b = get_wallet_breakdown()
        c = b["currencies"]
        self.total_lbl.configure(text=f"${b['total']:.2f} USD")
        self.sub_lbl.configure(text=f"Hub ({c['hub']}): ${b['hub']:.2f}  •  Steam ({c['steam']}): ${b['steam']:.2f}  •  Epic ({c['epic']}): ${b['epic']:.2f}")

    def _preview(self):
        cur = self.curr_var.get()
        rate = FX_TO_USD.get(cur, 1.0)
        try:
            amt = float((self.amount_var.get() or "0").strip())
            self.prev_lbl.configure(text=f"المعادل بالدولار: ${amt / rate:.2f} USD")
        except ValueError:
            self.prev_lbl.configure(text="أدخل رقماً صحيحاً.")

    def _deposit(self):
        try:
            amt = float((self.amount_var.get() or "0").strip())
            ch = self.chan_var.get()
            tx = add_funds(amt, self.curr_var.get(), channel=ch, note=f"إيداع {ch}")
        except Exception as exc:
            messagebox.showerror("خطأ", str(exc), parent=self)
            return
        self._refresh_totals()
        messagebox.showinfo("تم التحديث", f"أُضيف ${tx['amount_usd']:.2f} USD\nالمجموع: ${tx['balance_after_usd']:.2f} USD", parent=self)
        if callable(self.on_updated):
            self.on_updated()

    def _sync_default(self):
        if not SYNC_FILE.exists():
            messagebox.showwarning("غير موجود", "أنشئ wallet_sync.json أولاً في مجلد البرنامج.", parent=self)
            return
        b = sync_from_local_file(SYNC_FILE)
        self._refresh_totals()
        messagebox.showinfo("تمت المزامنة", f"المجموع الموحّد: ${b['total']:.2f} USD", parent=self)
        if callable(self.on_updated):
            self.on_updated()

    def _import_json(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            b = sync_from_local_file(Path(path))
            self._refresh_totals()
            messagebox.showinfo("تم الاستيراد", f"المجموع الموحّد: ${b['total']:.2f} USD", parent=self)
            if callable(self.on_updated):
                self.on_updated()
        except Exception as exc:
            messagebox.showerror("خطأ", str(exc), parent=self)