from pathlib import Path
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
