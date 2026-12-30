from pathlib import Path

p = Path(r"C:\Users\salma\OneDrive\سطح المكتب\DesktopHub\store_checkout.py")
src = p.read_text(encoding="utf-8")
src = src.replace(
    'messagebox.showwarning("رصيد غير كافٍ", f"{msg}\nافتح المحفظة وأودع مبلغاً أولاً.", parent=self)',
    'messagebox.showwarning("رصيد غير كافٍ", f"{msg}\\nافتح المحفظة وأودع مبلغاً أولاً.", parent=self)',
)
p.write_text(src, encoding="utf-8")
print("STORE_CHECKOUT_FIXED")