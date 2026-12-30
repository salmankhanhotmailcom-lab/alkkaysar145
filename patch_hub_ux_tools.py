import json
import os
import re
import uuid
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "launcher_items.json"
TMP = BASE / "launcher_items.json.tmp"
RECEIPTS = BASE / "assets" / "receipts"
LAUNCHER = BASE / "launcher.py"
CHECKOUT = BASE / "store_checkout.py"

DEFAULT_TOOLS = [
    {"name": "Task Manager (مدير المهام)", "store": "Windows", "path": "taskmgr.exe", "category": "System", "notes": "مراقبة المعالج والذاكرة والعمليات"},
    {"name": "Device Manager (إدارة الأجهزة)", "store": "Windows", "path": "devmgmt.msc", "category": "Hardware", "notes": "فحص التعريفات والبطاقات"},
    {"name": "System Info (معلومات النظام)", "store": "Windows", "path": "msinfo32.exe", "category": "System", "notes": "تفاصيل BIOS واللوحة الأم والنظام"},
    {"name": "DirectX Diagnostic (فحص DirectX)", "store": "Windows", "path": "dxdiag.exe", "category": "Gaming", "notes": "فحص كرت الشاشة والصوت"},
    {"name": "Disk Cleanup (تنظيف القرص)", "store": "Windows", "path": "cleanmgr.exe", "category": "Storage", "notes": "حذف الملفات المؤقتة"},
    {"name": "Resource Monitor (مراقب الموارد)", "store": "Windows", "path": "resmon.exe", "category": "Performance", "notes": "تتبع القرص والشبكة والذاكرة"},
    {"name": "Power Options (خيارات الطاقة)", "store": "Windows", "path": "powercfg.cpl", "category": "Gaming", "notes": "تبديل خطط الطاقة والأداء"},
    {"name": "Network Connections (اتصالات الشبكة)", "store": "Windows", "path": "ncpa.cpl", "category": "Network", "notes": "إدارة كروت الشبكة والـ DNS"},
    {"name": "Registry Editor (محرر السجل)", "store": "Windows", "path": "regedit.exe", "category": "Admin", "notes": "تعديل سجل النظام بحذر"},
    {"name": "Windows Terminal / CMD", "store": "Windows", "path": "cmd.exe", "category": "CLI", "notes": "موجه الأوامر السريع"},
]

def seed_tools_and_schema():
    data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {}
    for k in ("games", "files", "windows_tools", "store_catalog", "cart", "wishlist", "orders"):
        data.setdefault(k, [])
    data.setdefault("wallet", {"balance_usd": 0.0, "steam_linked_usd": 0.0, "epic_linked_usd": 0.0, "transactions": []})

    existing = {str(x.get("path", "")).lower() for x in data["windows_tools"]}
    for t in DEFAULT_TOOLS:
        if t["path"].lower() not in existing:
            data["windows_tools"].append(t)

    TMP.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(TMP, DATA)

def claim_free_order(item: dict) -> dict:
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    order_id = f"FREE-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    order = {
        "order_id": order_id,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "name": item.get("name", ""),
        "store": item.get("store", "Store"),
        "price_display": "Free (0.00 USD)",
        "amount_usd": 0.0,
        "wallet_remaining_usd": None,
        "buyer": "DesktopHub User",
        "note": "حصول مجاني مباشر بدون خصم من المحفظة",
        "status": "free_claimed",
    }
    data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {}
    for k in ("games", "files", "windows_tools", "store_catalog", "cart", "wishlist", "orders"):
        data.setdefault(k, [])
    data["orders"].append(order)
    data["cart"] = [c for c in data["cart"] if c.get("name") != order["name"]]
    TMP.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(TMP, DATA)
    (RECEIPTS / f"{order_id}.txt").write_text("\n".join(f"{k}: {v}" for k, v in order.items()), encoding="utf-8")
    return order

def patch_checkout():
    if not CHECKOUT.exists():
        return
    src = CHECKOUT.read_text(encoding="utf-8")
    helper = '''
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
    data["cart"] = [c for c in data["cart"] if c.get("name") != order["name"]]
    TMP_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(TMP_FILE, DATA_FILE)
    (RECEIPTS_DIR / f"{order_id}.txt").write_text("\\n".join(f"{k}: {v}" for k, v in order.items()), encoding="utf-8")
    return order
'''
    if "def claim_free_item(" not in src:
        src = src.replace("class CheckoutDialog(", helper + "\n\nclass CheckoutDialog(", 1)
    CHECKOUT.write_text(src, encoding="utf-8")

def patch_launcher():
    if not LAUNCHER.exists():
        return
    src = LAUNCHER.read_text(encoding="utf-8")

    # 1) تمرير شامل بالماوس لأي Canvas مسجل
    scroll_helper = '''
    def _bind_global_wheel(self, canvas: tk.Canvas):
        def _on_wheel(event):
            if not canvas.winfo_exists():
                return
            delta = 0
            if getattr(event, "delta", 0):
                delta = int(-1 * (event.delta / 120) * 4)
            elif getattr(event, "num", None) == 4:
                delta = -4
            elif getattr(event, "num", None) == 5:
                delta = 4
            if delta:
                canvas.yview_scroll(delta, "units")
            return "break"

        def _attach(_e=None):
            self.root.bind_all("<MouseWheel>", _on_wheel)
            self.root.bind_all("<Button-4>", _on_wheel)
            self.root.bind_all("<Button-5>", _on_wheel)

        def _detach(_e=None):
            try:
                self.root.unbind_all("<MouseWheel>")
                self.root.unbind_all("<Button-4>")
                self.root.unbind_all("<Button-5>")
            except Exception:
                pass

        canvas.bind("<Enter>", _attach, add="+")
        canvas.bind("<Leave>", _detach, add="+")
        canvas.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")), add="+")
'''
    if "def _bind_global_wheel(" not in src:
        src = src.replace("def _build_brand_banner(", scroll_helper + "\n    def _build_brand_banner(", 1)

    # ربط أي Canvas يُنشأ داخل launcher.py تلقائياً
    if "_bind_global_wheel(" in src and "self._bind_global_wheel(" not in src:
        src = re.sub(
            r'(\n\s+)([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*tk\.Canvas\(([^\n]+)\)',
            r'\1\2 = tk.Canvas(\3)\n\1self._bind_global_wheel(\2)',
            src,
        )

    # 2) استيراد claim_free_item ودعم الشراء المجاني المباشر
    if "claim_free_item" not in src:
        src = src.replace(
            "from store_checkout import CheckoutDialog",
            "from store_checkout import CheckoutDialog, claim_free_item",
        )

    # 3) دوال مساعدة لحذف الرغبات وتشغيل أدوات ويندوز
    extra_methods = '''
    def _remove_from_wishlist(self, name: str):
        wl = self.data.setdefault("wishlist", [])
        self.data["wishlist"] = [x for x in wl if x.get("name") != name]
        self._save_data()
        self._render_current_tab()

    def _clear_wishlist(self):
        self.data["wishlist"] = []
        self._save_data()
        self._render_current_tab()

    def _buy_or_claim_item(self, item: dict, price_label: str, currency: str, effective_usd: float):
        if float(effective_usd) <= 0.0:
            order = claim_free_item(item)
            self.data = self._load_data()
            self._refresh_header_wallet()
            messagebox.showinfo("تمت الإضافة للطلبات", f"لعبة مجانية: {order['name']}\\nرقم الطلب: {order['order_id']}")
            self._render_current_tab()
            return
        CheckoutDialog(
            self.root,
            item=item,
            price_label=price_label,
            currency=currency,
            effective_usd=effective_usd,
            on_complete=lambda _o: (self.__setattr__("data", self._load_data()), self._refresh_header_wallet(), self._render_current_tab()),
        )
'''
    if "def _remove_from_wishlist(" not in src:
        src = src.replace("def main(", extra_methods + "\n\ndef main(", 1)

    LAUNCHER.write_text(src, encoding="utf-8")

def main():
    seed_tools_and_schema()
    patch_checkout()
    patch_launcher()
    print("PATCH_COMPLETE")

if __name__ == "__main__":
    main()