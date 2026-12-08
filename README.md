# Kiko — World Anime Telegram Bot

## ZIP tarkibi
- `bot.py` — botning to'liq kodi; backup ichiga joylangan va yangi bazaga birinchi ishga tushishda avtomatik yuklanadi.
- `requirements.txt` — kerakli Python kutubxonalari.
- `.env.example` — kerakli muhit o'zgaruvchilari namunasi.
- `render.yaml` — Render Web Service sozlamalari.

## Backupdan ko'chirilgan ma'lumotlar
- 10 ta anime
- 147 ta anime qismi
- 1 ta majburiy kanal/guruh
- 1 ta post kanali
- 2 ta qo'shilish so'rovi yozuvi
- 8 ta rejalashtirilgan post

Yangi bot `bot.db` fayli mavjud bo'lmasa, ichiga joylangan SQLite backup avtomatik yuklanadi. Oldindan mavjud `bot.db` fayli ustidan yozilmaydi.

## Tasodifiy post
Admin panel → `🎲 Kunlik tasodifiy post` bo'limidan quyidagilardan birini tanlang:
- Kuniga 4 ta anime
- Kuniga 8 ta anime
- Kuniga 12 ta anime
- Kuniga 16 ta anime
- Kuniga 20 ta anime

Har bir post uchun alohida tasodifiy vaqt tanlanadi (Toshkent vaqti bilan 09:00–22:59 oralig'ida). Bir kun ichida post vaqtlari takrorlanmaydi. Backupda 10 ta anime borligi sababli 12, 16 yoki 20 ta post tanlanganda ayrim animelar bir kunda takror tanlanishi mumkin, lekin ketma-ket bir xil anime tanlanmasligi uchun aralashtirish qo'llanadi.

## Render orqali ishga tushirish
1. ZIP ichidagi barcha fayllarni yangi GitHub repository'ga yuklang.
2. Render'da **Web Service** yarating va repository'ni ulang.
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `python bot.py`
5. Environment Variables:
   - `BOT_TOKEN` — BotFather bergan token
   - `ADMIN_IDS` — bot egasining Telegram ID raqami (bir nechta bo'lsa vergul bilan)
   - `DB_PATH` — `bot.db`
   - `TIMEZONE` — `Asia/Tashkent`

## Muhim
- Botni majburiy kanal/guruh va post kanaliga kerakli huquqlar bilan administrator qiling.
- Maxfiy guruhga qo'shilish so'rovini obuna deb hisoblash uchun bot guruh administratori bo'lishi va `Invite Users via Link` huquqiga ega bo'lishi kerak.
- Render Free xizmati uxlab qolishi mumkin; shu sabab rejalashtirilgan postlar aynan belgilangan daqiqada chiqishi kafolatlanmaydi.
- Render Free diskidagi SQLite ma'lumotlari deploy/restart paytida saqlanib qolmasligi mumkin. Admin paneldan vaqti-vaqti bilan backup olib, o'zingizda saqlang.
