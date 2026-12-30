from pathlib import Path

p = Path(r"C:\Users\salma\OneDrive\سطح المكتب\DesktopHub\launcher.py")
src = p.read_text(encoding="utf-8")

# 1) استيراد CheckoutDialog
imp = "from store_checkout import CheckoutDialog"
if imp not in src:
    anchor = 'TMP_FILE = BASE_DIR / "launcher_items.json.tmp"'
    if anchor in src:
        src = src.replace(anchor, anchor + "\n" + imp, 1)
    else:
        src = imp + "\n" + src

# 2) إضافة قسم الطلبات إلى SECTIONS
src = src.replace(
    '("الكل", "ألعاب", "ملفات", "أدوات ويندوز", "المتجر (Steam / Epic)", "السلة والرغبات")',
    '("الكل", "ألعاب", "ملفات", "أدوات ويندوز", "المتجر (Steam / Epic)", "السلة والرغبات", "الطلبات")',
)

# 3) إضافة orders إلى _flatten_items و load_data
src = src.replace(
    '("cart", "السلة والرغبات", "CART"),',
    '("cart", "السلة والرغبات", "CART"),\n            ("orders", "الطلبات", "ORDER"),',
    1,
)
src = src.replace(
    '("games", "files", "windows_tools", "store_catalog", "cart", "wishlist")',
    '("games", "files", "windows_tools", "store_catalog", "cart", "wishlist", "orders")',
)

# 4) استبدال فرع فتح المتصفح داخل _action_selected بـ CheckoutDialog
marker = 'if item.get("_bucket") in {"store_catalog", "cart"}:'
start = src.find(marker)
if start != -1:
    ret_idx = src.find("return", start)
    if ret_idx != -1:
        end = ret_idx + len("return")
        replacement = """if item.get("_bucket") in {"store_catalog", "cart"}:
            CheckoutDialog(
                self.root,
                item=item,
                price_label=self._format_price(item),
                currency=self.currency,
                on_complete=lambda o: (
                    self._reload_library(),
                    self._set_status(f"تم تسجيل الطلب {o['order_id']} داخل البرنامج."),
                ),
            )
            return"""
        src = src[:start] + replacement + src[end:]

p.write_text(src, encoding="utf-8")
print("PATCHED OK")