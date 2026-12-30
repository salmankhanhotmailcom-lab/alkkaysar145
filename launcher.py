from auth_manager import SteamAuthDialog, get_active_session
import json
import os
import subprocess
import tkinter as tk
import urllib.request
from datetime import datetime
from pathlib import Path

from store_checkout import CheckoutDialog, claim_free_item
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
    "fg": "#c7d5e0",
    "fg_muted": "#94a3b8",
    "accent": "#1a9fff",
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


class DesktopHubPro:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(load_app_branding()["app_name"])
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
        if cov:
            p = Path(cov) if Path(cov).is_absolute() else BASE_DIR / cov
            if p.exists() and p.stat().st_size > 1024:
                return p

        urls = []
        cover_url = str(item.get("cover_url") or "").strip()
        if cover_url:
            urls.append(cover_url)

        target = str(item.get("target") or "")
        appid = None
        import re
        match = re.search(r"steam://rungameid/(\d+)", target, re.I)
        if match:
            appid = match.group(1)
        elif cover_url:
            match = re.search(r"/apps/(\d+)/", cover_url)
            if match:
                appid = match.group(1)

        if appid:
            urls.extend([
                f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg",
                f"https://cdn.akamai.steamstatic.com/steam/apps/{appid}/header.jpg",
                f"https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/header.jpg",
            ])

        seen = set()
        for url in urls:
            if not url or url in seen:
                continue
            seen.add(url)
            try:
                req = urllib.request.Request(url, headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                })
                with urllib.request.urlopen(req, timeout=8) as response:
                    if response.status != 200:
                        continue
                    data = response.read()
                if len(data) <= 1024:
                    continue

                COVERS_DIR = BASE_DIR / "assets" / "covers"
                COVERS_DIR.mkdir(parents=True, exist_ok=True)
                fname = f"steam_{appid}.jpg" if appid else f"cover_{abs(hash(url)) % 100000000}.jpg"
                p = COVERS_DIR / fname
                p.write_bytes(data)
                item["cover"] = str(p.relative_to(BASE_DIR))
                item["cover_url"] = url
                try:
                    bucket = item.get("_bucket")
                    if bucket in self.data:
                        target = str(item.get("target") or "")
                        name = str(item.get("name") or "")
                        for original in self.data[bucket]:
                            if (target and str(original.get("target") or "") == target) or (
                                name and str(original.get("name") or "") == name
                            ):
                                original["cover"] = item["cover"]
                                original["cover_url"] = item["cover_url"]
                                break
                        save_data(self.data)
                except Exception:
                    pass
                return p
            except Exception:
                continue
        return None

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

    def _build_brand_banner(self):
        holder = tk.Frame(self.root, bg=PALETTE["bg_root"], padx=10, pady=8)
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
