# Discord Guild Key Tool

بوت Discord عربي يخزن مفتاحًا مشفرًا مستقلًا لكل سيرفر.

## إعداد البوت

1. افتح بوابة مطوري Discord وأنشئ Application وBot.
2. فعّل تطبيق الأوامر وأضف البوت إلى سيرفراتك بصلاحية `applications.commands`.
3. انسخ `.env.example` إلى `.env`.
4. ضع Bot Token في `DISCORD_BOT_TOKEN`.
5. أنشئ مفتاح تخزين مشفرًا:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

ضع النتيجة في `DISCORD_VAULT_KEY`.

## التشغيل

شغّل `run_discord_tool.bat`.

## النشر على Render

ملف `render.yaml` في جذر المشروع ينشئ Background Worker في Frankfurt مع قرص دائم
لتخزين المفاتيح المشفرة. الخطة تبدأ من نحو 7 دولارات شهريًا، والقرص 1GB نحو
0.25 دولار شهريًا؛ قد تتغير الأسعار حسب Render.

1. من Render اختر **New → Blueprint** واربط مستودع GitHub نفسه.
2. عند إنشاء Blueprint أدخل `DISCORD_BOT_TOKEN` من Discord Developer Portal.
3. أنشئ مفتاح Fernet محليًا بالأمر أعلاه، ثم أدخله كـ `DISCORD_VAULT_KEY`.
4. لا تضع الأسرار في GitHub أو المحادثة. سيُحفظ مخزن المفاتيح على قرص Render الدائم.

أقرب منطقة متاحة لتركيا هي Frankfurt؛ Render لا يوفر منطقة داخل تركيا حاليًا.

## الأوامر

- `/ping`
- `/guild-key set`
- `/guild-key status`
- `/guild-key clear`

أوامر إدارة المفاتيح متاحة للأدمن فقط، ولا تظهر قيمة المفتاح في الردود.
