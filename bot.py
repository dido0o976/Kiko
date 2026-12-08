import asyncio
import base64
import html
import logging
import io
import sqlite3
import os
import random
import time
import zlib
from datetime import datetime
from zoneinfo import ZoneInfo

import aiosqlite
from aiohttp import web
from aiogram import BaseMiddleware, Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import BaseFilter, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
                           Message, BufferedInputFile, ChatJoinRequest)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN", "")
OWNERS = {int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x}
DB_PATH = os.getenv("DB_PATH", "bot.db")
TZ = ZoneInfo(os.getenv("TIMEZONE", "Asia/Tashkent"))

bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
db: aiosqlite.Connection = None  # type: ignore
_me = None

EMBEDDED_BACKUP_B64 = (
    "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"
    "ykRJmRHQAWeJjed0bdVaD3jQEY0X8fx1f/Xjr30xz+8e2unypOe5DgrHxPZUvz4FsK3LiiHJrtNOzXupHkn1bV/xgsGpVQyNpjMK"
    "mpwxWrkeVhgT+BrZ+KpV8zFiplea+e6L+HoeHL7nxXx91cGF73EvyiBwOuiCoNIZfflGLnthfZEaTaaBl+WpYKZTaCWrVLrTWEuZ"
    "5sf0Kte2a7S58bLWNksDtV0wE5tcSGy8/J3/1br44It5+fj+he91oGw4XlJuETbBeCJxK8MuGWDPxPX3H7r2pB3PMhljyhrWMuqs"
    "0mSLqsSLGNXtFICnxsZTNa7i1WWZaErVm/H8nV/85Y/zL+IpGAL/zafW+v/3fQehX/KFPhj638BAQUFBQUFBQUFBQUFBQUH981/N"
    "Hxw8trf5Oyqhs72DO3vOn1o4B2+euYfsHzy67/0hCN+7j8Cug9BH7Xduh/4m9DG3CQUFBQUFBQUFBQUFBQUF9SmuB6/sOwEPvBm8"
    "3P+0fWPg3ReKD6z9/yz0h6EPh3479JuhXwn959DPhH4i9KOhD4TeF/qu0LeEvjb0ZaG3hRYhIySG2FA7RIVKoTeFMqFI6InQZejh"
    "0K3QacgX/MvgR4O/H3w++FvBXwn+fPCngv8++G+DPxB8b/Dbgt8Q/Mrg24Pr4DQ4CvaDvWA9WAmiwdcGY8HPDr4y+LLg/cHz4H7g"
    "rwN/EviDwIcCzwX+W+C/BH4m8B8CPxL414HvCfyLwLsDXxV4R+AtATOgBPjA5waYAB7IBV4XiAeeDLw68BmBBwP+wKH/4/4/83/E"
    "/3v+D/p/3f+L/mf9/9H/o/4f8n+f/zv83+T/av+X+r/IP/fr/qH/8/0tP+kv+t/gT/mf8T/uf8z/kD/gP7z4m4s/ufifF89f/MbF"
    "L108e/ETFz9y8f6L915868XXXnzpxVsvLBAmKCgoKCgoKCgoqE9Wp4d7e/vnd3zvdhsP+b7Bbdz2fb3beND3dW7jAd/Xuo37fV/j"
    "Nu7zfbXbuOV7l9sI+b7KbQR9X+k2Ar6vcBt+35e7jQvfl7mNc9+Xuo0z3zvdxqnvS9zGie8dbuPY93a3ceS7chuHvi8+AY2984O3"
    "uXb/i44P9872zt/qbJ5dfKFrz9/i2rO1a09Xrj1ZuvZ44dqjuWsPZ649sFy7bzrYs6mzeeqfuPZi7Npzw7VnumtPNdeeqK49Vlx7"
    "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"
    "qzqxZVsLMbYkOtWolUzk1roVXUw1cM0ImhOvqVi82h1b8Vie23Yz4drZkxvYso0dD2tjstVJ55ITvZmXJpGY1WeKJni/DF5yYLxc"
    "MsRkMB/qLSHWIzfYgYe9kbhlzcEyazqZLFGdOb9cFMrawmoPs/adP2KDpUuL1rqjiO3adi7Ke9gbeVu2r9iYT0Ra5Xax1FeIUV7J"
    "dsU4RzTs32UwGywy6emR3Cxf0bclrO9hb+Rt2b5i4wFL6vM0EZ0lM8ta1chUDFIUi+CKIfaAntQWS2Y9oCd9qkxx8+3jS+66O5zc"
    "SNuSEwQ+3CKjPb447iFIgdWro4TZVLgSOLbN2XfZmVWkaazJep9esoJa8+YfrS/wuAf/qNwm64XhRuKWnOgKOF2lGlNiWdcGatKg"
    "JIUaxgEQ79hdeLXMLZk5zdCTAaunV5uxt/H514l7IxVKTnAFTpuP9WnOyg6r/cwoF+2Ga+uI/YwJTJ5zyWRSZBQ81U0latHSnN1c"
    "s8/zHl08tDutQW3siG+S0UKsgicz864l1Cd4UsWZif0baxwcP0uGF000LoicTiQWnU0ht9f/5/6v8YXeF6KCfxH8zmAx8EeBbw68"
    "wf9hsBMKCgoKCgoKCgoKCuqfTM2rB7ynA3d2F0+a+9BBV7BSZbKqttQJT6YTdJXoCWDZRyytGpIzRyWDKUVm1kyIjAbl7bOMq/s9"
    "7o3Vk+Y+04lHylFEnIQbQowdlSSOtZoWaT87tJ/paB1LbFbanWa5NlbmmcqWe5/Hvb3LVd1nOvNGXhRKrWJfJNY5ZdmN05l41P4V"
    "TQX42+g1xWbVaKKsEM31SqUt95bHvfG7ZdV9poNoo2gnOk+sC1qO6w+qExTD7acklH0rP04RKMNWy5gQrQzKsfiWG/K4N364rLrx"
    "HTBtfsExvMWULbCSjMWXiLUCcXCWvL2VtWBSvZkcbhiFdma7OL0Ketz7b3Cd+MYleTJv8tXSQk1kwv3ZIL9c58L2+1PAVQpIl8ka"
    "iVRCHhJjubq5o3AVuF76n9+3y1Virr9zjY4hSGms4eXlfKjP172BmQUxMHCwph7nlUhhkk+u6ZYg0MvS5g7bld9z+NbuhVPcAJtW"
    "px0NRwtdXWEH2Xi+EkbqXbCcZuw7gt2yLDZHvc6QrhDJfLawDcSFxw3dcNgJcGyVWw9ikWFOHIyXlMgtIrlIfI0gOG4HmMJaNcZo"
    "zHJiYVFC+O2jnatzLxDBG1w3wFonPFYrbKxkEAl0EMer/FRagvfz9sOSddFAkOYkk+jqQq4sEnkvEP8Hz0Vwzw=="
)


# ───────────────────────── Tugmalar ─────────────────────────
B_CODE, B_ALL, B_SEARCH, B_FAV, B_ADMIN = ("🔢 Kod orqali topish", "📚 Barcha animelar",
                                           "🔎 Qidiruv", "⭐ Sevimlilar", "🛠 Admin panel")
A_ADD, A_EP, A_DEL = "➕ Anime qo'shish", "🎞 Qism qo'shish", "🗑 Anime o'chirish"
A_FORCE, A_POSTCH = "📢 Majburiy kanallar", "📣 Post kanallar"
A_POST, A_SCH = "📤 Post yuborish", "📅 Rejalashtirilgan postlar"
A_STICK, A_CAST, A_ADMINS = "🎭 Stikerlar", "📨 Xabar yuborish", "👮 Adminlar"
A_STATS, A_BACK = "📊 Statistika", "⬅️ Asosiy menyu"
A_EDIT, A_BACKUP, A_RESTORE, A_RANDOM = "✏️ Anime tahrirlash", "📦 Backup yaratish", "♻️ Backup tiklash", "🎲 Kunlik tasodifiy post"
CANCEL, DONE = "❌ Bekor qilish", "✅ Tugatish"
USER_BTNS = [B_CODE, B_ALL, B_SEARCH, B_FAV]
ADMIN_BTNS = [A_ADD, A_EP, A_EDIT, A_DEL, A_FORCE, A_POSTCH, A_POST, A_SCH, A_RANDOM, A_STICK,
              A_CAST, A_ADMINS, A_STATS, A_BACKUP, A_RESTORE, A_BACK, B_ADMIN]


def e(t):
    return html.escape(str(t or ""))


def main_kb(admin=False):
    b = ReplyKeyboardBuilder()
    for t in USER_BTNS:
        b.button(text=t)
    if admin:
        b.button(text=B_ADMIN)
    b.adjust(2)
    return b.as_markup(resize_keyboard=True)


def admin_kb():
    b = ReplyKeyboardBuilder()
    for t in ADMIN_BTNS[:-2] + [A_BACK]:
        b.button(text=t)
    b.adjust(2)
    return b.as_markup(resize_keyboard=True)


def cancel_kb(done=False):
    b = ReplyKeyboardBuilder()
    b.button(text=DONE if done else CANCEL)
    return b.as_markup(resize_keyboard=True)


# ───────────────────────── Baza ─────────────────────────
async def init_db():
    global db
    if DB_PATH != ":memory:" and (not os.path.exists(DB_PATH) or os.path.getsize(DB_PATH) == 0):
        folder = os.path.dirname(os.path.abspath(DB_PATH))
        os.makedirs(folder, exist_ok=True)
        backup_bytes = zlib.decompress(base64.b64decode(EMBEDDED_BACKUP_B64))
        with open(DB_PATH, "wb") as backup_file:
            backup_file.write(backup_bytes)
        logging.info("Embedded anime backup loaded into %s", DB_PATH)
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, username TEXT,
        joined REAL, last_seen REAL);
    CREATE TABLE IF NOT EXISTS admins(id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS anime(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT,
        description TEXT, genre TEXT, poster TEXT, views INTEGER DEFAULT 0, created REAL, year TEXT DEFAULT '', language TEXT DEFAULT '');
    CREATE TABLE IF NOT EXISTS episodes(id INTEGER PRIMARY KEY AUTOINCREMENT, anime_id INTEGER,
        number INTEGER, file_id TEXT, ftype TEXT, UNIQUE(anime_id, number));
    CREATE TABLE IF NOT EXISTS favorites(user_id INTEGER, anime_id INTEGER,
        PRIMARY KEY(user_id, anime_id));
    CREATE TABLE IF NOT EXISTS channels(chat_id INTEGER, kind TEXT, title TEXT, link TEXT,
        PRIMARY KEY(chat_id, kind));
    CREATE TABLE IF NOT EXISTS stickers(id INTEGER PRIMARY KEY AUTOINCREMENT, file_id TEXT UNIQUE);
    CREATE TABLE IF NOT EXISTS schedules(id INTEGER PRIMARY KEY AUTOINCREMENT, anime_id INTEGER,
        next_run REAL, interval_min INTEGER, source TEXT DEFAULT 'manual');
    CREATE TABLE IF NOT EXISTS random_config(id INTEGER PRIMARY KEY CHECK(id=1), count INTEGER, last_date TEXT);
    CREATE TABLE IF NOT EXISTS join_requests(user_id INTEGER, chat_id INTEGER, requested REAL,
        PRIMARY KEY(user_id, chat_id));
    """)
    # Eski bazalar uchun yangi ustunlarni xavfsiz qo'shish
    cols = {r[1] for r in await (await db.execute("PRAGMA table_info(anime)")).fetchall()}
    if "year" not in cols:
        await db.execute("ALTER TABLE anime ADD COLUMN year TEXT DEFAULT ''")
    if "language" not in cols:
        await db.execute("ALTER TABLE anime ADD COLUMN language TEXT DEFAULT ''")
    schedule_cols = {r[1] for r in await (await db.execute("PRAGMA table_info(schedules)")).fetchall()}
    if "source" not in schedule_cols:
        await db.execute("ALTER TABLE schedules ADD COLUMN source TEXT DEFAULT 'manual'")
    await db.commit()


async def fetch(sql, args=()):
    cur = await db.execute(sql, args)
    return await cur.fetchall()


async def one(sql, args=()):
    cur = await db.execute(sql, args)
    return await cur.fetchone()


async def run(sql, args=()):
    cur = await db.execute(sql, args)
    await db.commit()
    return cur.lastrowid


async def scalar(sql, args=()):
    r = await one(sql, args)
    return r[0] if r and r[0] is not None else 0


async def is_admin(uid):
    return uid in OWNERS or bool(await one("SELECT 1 FROM admins WHERE id=?", (uid,)))


class IsAdmin(BaseFilter):
    async def __call__(self, event) -> bool:
        return bool(event.from_user) and await is_admin(event.from_user.id)


# ───────────────────────── Yordamchilar ─────────────────────────
async def bot_username():
    global _me
    if not _me:
        _me = await bot.me()
    return _me.username


async def rand_sticker(chat_id):
    rows = await fetch("SELECT file_id FROM stickers")
    if rows:
        try:
            await bot.send_sticker(chat_id, random.choice(rows)["file_id"])
        except Exception:
            pass


def caption(a, eps):
    desc = (a["description"] or "")[:550]
    return (f"🎬 <b>{e(a['title'])}</b>\n\n🆔 Kod: <code>{a['id']}</code>\n"
            f"🎭 Janr: {e(a['genre'])}\n📅 Yil: {e(a['year'])}\n🌐 Til: {e(a['language'])}\n🎞 Qismlar: {eps}\n👁 Ko'rishlar: {a['views']}\n\n{e(desc)}")


async def anime_kb(aid, uid, page=0):
    per = 20
    eps = await fetch("SELECT number FROM episodes WHERE anime_id=? ORDER BY number", (aid,))
    chunk = eps[page * per:(page + 1) * per]
    b = InlineKeyboardBuilder()
    for r in chunk:
        b.button(text=str(r["number"]), callback_data=f"ep:{aid}:{r['number']}")
    b.adjust(5)
    pages = max(1, (len(eps) + per - 1) // per)
    if pages > 1:
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"epp:{aid}:{page-1}"))
        nav.append(InlineKeyboardButton(text=f"{page+1}/{pages}", callback_data="noop"))
        if page + 1 < pages:
            nav.append(InlineKeyboardButton(text="➡️", callback_data=f"epp:{aid}:{page+1}"))
        b.row(*nav)
    fav = await one("SELECT 1 FROM favorites WHERE user_id=? AND anime_id=?", (uid, aid))
    b.row(InlineKeyboardButton(
        text="💔 Sevimlilardan olib tashlash" if fav else "⭐ Sevimlilarga qo'shish",
        callback_data=f"fav:{aid}:{page}"))
    return b.as_markup()


async def send_anime(chat_id, aid, uid):
    a = await one("SELECT * FROM anime WHERE id=?", (aid,))
    if not a:
        await bot.send_message(chat_id, "❌ Bunday kodli anime topilmadi.")
        return
    await run("UPDATE anime SET views=views+1 WHERE id=?", (aid,))
    n = await scalar("SELECT COUNT(*) FROM episodes WHERE anime_id=?", (aid,))
    kb = await anime_kb(aid, uid)
    await rand_sticker(chat_id)
    if a["poster"]:
        await bot.send_photo(chat_id, a["poster"], caption=caption(a, n), reply_markup=kb)
    else:
        await bot.send_message(chat_id, caption(a, n), reply_markup=kb)


async def list_view(kind, page, uid):
    per = 8
    if kind == "fav":
        total = await scalar("SELECT COUNT(*) FROM favorites WHERE user_id=?", (uid,))
        rows = await fetch("SELECT a.* FROM anime a JOIN favorites f ON f.anime_id=a.id "
                           "WHERE f.user_id=? ORDER BY f.rowid DESC LIMIT ? OFFSET ?",
                           (uid, per, page * per))
        head = "⭐ <b>Sevimli animelaringiz:</b>"
        empty = "⭐ Sevimlilar ro'yxati bo'sh."
    else:
        total = await scalar("SELECT COUNT(*) FROM anime")
        rows = await fetch("SELECT * FROM anime ORDER BY id DESC LIMIT ? OFFSET ?", (per, page * per))
        head = "📚 <b>Barcha animelar:</b>"
        empty = "📚 Hozircha animelar yo'q."
    if not rows:
        return empty, None
    b = InlineKeyboardBuilder()
    for r in rows:
        b.button(text=f"🎬 {r['title'][:38]} • {r['id']}", callback_data=f"an:{r['id']}")
    b.adjust(1)
    pages = (total + per - 1) // per
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"lst:{kind}:{page-1}"))
    nav.append(InlineKeyboardButton(text=f"{page+1}/{pages}", callback_data="noop"))
    if page + 1 < pages:
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"lst:{kind}:{page+1}"))
    b.row(*nav)
    return head, b.as_markup()


async def not_joined(uid):
    out = []
    for c in await fetch("SELECT * FROM channels WHERE kind='force'"):
        try:
            m = await bot.get_chat_member(c["chat_id"], uid)
            if m.status in ("left", "kicked"):
                # Maxfiy guruhga qo'shilish so'rovi yuborilgan bo'lsa,
                # admin hali tasdiqlamagan bo'lsa ham obuna bajarilgan hisoblanadi.
                requested = await one(
                    "SELECT 1 FROM join_requests WHERE user_id=? AND chat_id=?",
                    (uid, c["chat_id"]))
                if not requested:
                    out.append(c)
        except Exception:
            continue
    return out


def sub_kb(missing):
    b = InlineKeyboardBuilder()
    for c in missing:
        if c["link"]:
            b.row(InlineKeyboardButton(text=f"📢 {c['title']}", url=c["link"]))
    b.row(InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_sub"))
    return b.as_markup()


async def post_to_channels(aid):
    a = await one("SELECT * FROM anime WHERE id=?", (aid,))
    chans = await fetch("SELECT * FROM channels WHERE kind='post'")
    if not a:
        return 0, 0
    n = await scalar("SELECT COUNT(*) FROM episodes WHERE anime_id=?", (aid,))
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="▶️ Tomosha qilish", url=f"https://t.me/{await bot_username()}?start=anime_{aid}")]])
    ok = fail = 0
    for c in chans:
        try:
            if a["poster"]:
                await bot.send_photo(c["chat_id"], a["poster"], caption=caption(a, n), reply_markup=kb)
            else:
                await bot.send_message(c["chat_id"], caption(a, n), reply_markup=kb)
            ok += 1
        except Exception as ex:
            logging.warning("post fail %s: %s", c["chat_id"], ex)
            fail += 1
    return ok, fail


def interval_label(m):
    return {0: "Bir marta", 60: "Har soat", 360: "Har 6 soat",
            1440: "Har kuni", 10080: "Har hafta"}.get(m, f"Har {m} daqiqa")


def fmt_ts(ts):
    return datetime.fromtimestamp(ts, TZ).strftime("%Y-%m-%d %H:%M")


async def scheduler():
    while True:
        try:
            now = time.time()
            await generate_daily_random()
            for s in await fetch("SELECT * FROM schedules WHERE next_run<=?", (now,)):
                await post_to_channels(s["anime_id"])
                if s["interval_min"] > 0:
                    nxt = s["next_run"]
                    while nxt <= now:
                        nxt += s["interval_min"] * 60
                    await run("UPDATE schedules SET next_run=? WHERE id=?", (nxt, s["id"]))
                else:
                    await run("DELETE FROM schedules WHERE id=?", (s["id"],))
        except Exception as ex:
            logging.exception("scheduler: %s", ex)
        await asyncio.sleep(20)


# ───────────────────────── Middleware (majburiy obuna) ─────────────────────────
class SubMW(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        chat = getattr(event, "chat", None) or getattr(getattr(event, "message", None), "chat", None)
        if user is None or (chat and chat.type != "private"):
            return await handler(event, data)
        now = time.time()
        await db.execute(
            "INSERT INTO users(id,name,username,joined,last_seen) VALUES(?,?,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET name=excluded.name, username=excluded.username, "
            "last_seen=excluded.last_seen",
            (user.id, user.full_name, user.username, now, now))
        await db.commit()
        if await is_admin(user.id):
            return await handler(event, data)
        if isinstance(event, CallbackQuery) and event.data == "check_sub":
            return await handler(event, data)
        missing = await not_joined(user.id)
        if missing:
            text = "❗️ Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling:"
            if isinstance(event, CallbackQuery):
                await event.answer("Avval obuna bo'ling!", show_alert=True)
            else:
                await event.answer(text, reply_markup=sub_kb(missing))
            return
        return await handler(event, data)


dp.message.outer_middleware(SubMW())
dp.callback_query.outer_middleware(SubMW())


# ───────────────────────── Holatlar ─────────────────────────
class AddAnime(StatesGroup):
    title = State(); desc = State(); genre = State(); year = State(); language = State(); poster = State()
class AddEp(StatesGroup):
    anime = State(); files = State()
class DelAnime(StatesGroup):
    id = State()
class EditAnime(StatesGroup):
    id = State(); field = State(); value = State()
class ChanAdd(StatesGroup):
    wait = State(); link = State()
class Stick(StatesGroup):
    wait = State()
class PostNow(StatesGroup):
    anime = State()
class Sch(StatesGroup):
    anime = State(); time = State(); interval = State()
class Cast(StatesGroup):
    msg = State()
class AdmAdd(StatesGroup):
    wait = State()
class Restore(StatesGroup):
    wait = State()
class Search(StatesGroup):
    q = State()
class Code(StatesGroup):
    c = State()


r_menu, r_admin, r_user = Router(), Router(), Router()
r_admin.message.filter(IsAdmin())
r_admin.callback_query.filter(IsAdmin())


@r_admin.message(Restore.wait, F.document)
async def restore_db(m:Message,state:FSMContext):
    if m.from_user.id not in OWNERS:
        return await m.answer("Backupni tiklash faqat bot egasiga ruxsat etilgan.")
    doc=m.document
    if not (doc.file_name or "").lower().endswith(".db"):
        return await m.answer("Faqat .db backup faylini yuboring.")
    file=await bot.get_file(doc.file_id)
    buf=io.BytesIO(); await bot.download_file(file.file_path,buf)
    raw=buf.getvalue()
    try:
        test=sqlite3.connect(":memory:"); test.deserialize(raw)
        ok=test.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        test.close()
        if not ok: raise ValueError("integrity")
        await db.close()
        with open(DB_PATH,"wb") as f: f.write(raw)
        await init_db()
        await state.clear()
        await m.answer("✅ Backup tiklandi. Bot ma'lumotlari qayta yuklandi.",reply_markup=admin_kb())
    except Exception:
        await m.answer("❌ Backup fayli yaroqsiz yoki tiklab bo'lmadi. Joriy bazani tiklashga urinish tugadi.")




# ───────────────────────── Menyu tugmalari (holatni bekor qiladi) ─────────────────────────
@r_menu.message(F.text.in_({CANCEL, DONE, A_BACK}))
async def cancel(m: Message, state: FSMContext):
    if m.text == DONE:
        await flush_eps(m.from_user.id, m.chat.id)
    else:
        EP_BUF.pop(m.from_user.id, None)
    await state.clear()
    adm = await is_admin(m.from_user.id)
    if m.text == A_BACK or not adm:
        await m.answer("🏠 Asosiy menyu", reply_markup=main_kb(adm))
    else:
        await m.answer("✅ Bajarildi." if m.text == DONE else "❌ Bekor qilindi.",
                       reply_markup=admin_kb())


@r_menu.message(F.text == B_CODE)
async def b_code(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Code.c)
    await m.answer("🔢 Anime kodini yuboring:")


@r_menu.message(F.text == B_SEARCH)
async def b_search(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Search.q)
    await m.answer("🔎 Anime nomini yozing:")


@r_menu.message(F.text == B_ALL)
async def b_all(m: Message, state: FSMContext):
    await state.clear()
    t, kb = await list_view("all", 0, m.from_user.id)
    await m.answer(t, reply_markup=kb)


@r_menu.message(F.text == B_FAV)
async def b_fav(m: Message, state: FSMContext):
    await state.clear()
    t, kb = await list_view("fav", 0, m.from_user.id)
    await m.answer(t, reply_markup=kb)


@r_menu.message(F.text.in_({B_ADMIN}), IsAdmin())
async def b_admin(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("🛠 Admin panel", reply_markup=admin_kb())


@r_menu.message(F.text == A_ADD, IsAdmin())
async def a_add(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(AddAnime.title)
    await m.answer("🎬 Anime nomini yuboring:", reply_markup=cancel_kb())


@r_menu.message(F.text == A_EP, IsAdmin())
async def a_ep(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(AddEp.anime)
    await m.answer("🆔 Qism qo'shiladigan anime kodini yuboring:", reply_markup=cancel_kb())


@r_menu.message(F.text == A_EDIT, IsAdmin())
async def a_edit(m: Message, state: FSMContext):
    await state.clear(); await state.set_state(EditAnime.id)
    await m.answer("✏️ Tahrirlanadigan anime kodini yuboring:", reply_markup=cancel_kb())


@r_admin.message(EditAnime.id, F.text)
async def edit_id(m: Message, state: FSMContext):
    if not m.text.isdigit() or not await one("SELECT 1 FROM anime WHERE id=?", (int(m.text),)):
        return await m.answer("Anime kodi topilmadi. Qayta yuboring:")
    await state.update_data(aid=int(m.text)); await state.set_state(EditAnime.field)
    b=InlineKeyboardBuilder()
    for key,label in [("title","Nomi"),("description","Tavsif"),("genre","Janr"),("year","Yil"),("language","Til")]:
        b.button(text=label,callback_data=f"editfield:{key}")
    b.adjust(2)
    await m.answer("Qaysi ma'lumotni o'zgartiramiz?",reply_markup=b.as_markup())


@r_admin.callback_query(EditAnime.field, F.data.startswith("editfield:"))
async def edit_field(c: CallbackQuery,state:FSMContext):
    await state.update_data(field=c.data.split(":",1)[1]); await state.set_state(EditAnime.value)
    await c.answer(); await c.message.answer("Yangi qiymatni yuboring:",reply_markup=cancel_kb())


@r_admin.message(EditAnime.value, F.text)
async def edit_value(m:Message,state:FSMContext):
    d=await state.get_data(); field=d["field"]
    if field not in {"title","description","genre","year","language"}:
        return await state.clear()
    await run(f"UPDATE anime SET {field}=? WHERE id=?",(m.text.strip(),d["aid"]))
    await state.clear(); await m.answer("✅ Anime ma'lumoti yangilandi.",reply_markup=admin_kb())


@r_menu.message(F.text == A_DEL, IsAdmin())
async def a_del(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(DelAnime.id)
    await m.answer("🗑 O'chiriladigan anime kodini yuboring:", reply_markup=cancel_kb())


async def channels_view(kind):
    rows = await fetch("SELECT * FROM channels WHERE kind=?", (kind,))
    title = "📢 Majburiy kanallar" if kind == "force" else "📣 Post kanallar"
    b = InlineKeyboardBuilder()
    for c in rows:
        b.row(InlineKeyboardButton(text=f"❌ {c['title']}", callback_data=f"chdel:{kind}:{c['chat_id']}"))
    b.row(InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data=f"chadd:{kind}"))
    txt = f"<b>{title}</b>\n\n" + ("\n".join(f"• {e(c['title'])}" for c in rows) or "Hozircha yo'q.")
    return txt, b.as_markup()


@r_menu.message(F.text.in_({A_FORCE, A_POSTCH}), IsAdmin())
async def a_channels(m: Message, state: FSMContext):
    await state.clear()
    t, kb = await channels_view("force" if m.text == A_FORCE else "post")
    await m.answer(t, reply_markup=kb)


@r_menu.message(F.text == A_POST, IsAdmin())
async def a_post(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(PostNow.anime)
    await m.answer("📤 Post kanallarga yuboriladigan anime kodini yuboring:", reply_markup=cancel_kb())


async def sch_view():
    rows = await fetch("SELECT s.*, a.title FROM schedules s LEFT JOIN anime a ON a.id=s.anime_id "
                       "ORDER BY next_run")
    b = InlineKeyboardBuilder()
    lines = []
    for s in rows:
        lines.append(f"#{s['id']} • {e(s['title'])}\n   🕒 {fmt_ts(s['next_run'])} • {interval_label(s['interval_min'])}")
        b.row(InlineKeyboardButton(text=f"❌ #{s['id']} o'chirish", callback_data=f"schdel:{s['id']}"))
    b.row(InlineKeyboardButton(text="➕ Yangi reja", callback_data="schadd"))
    return "📅 <b>Rejalashtirilgan postlar</b>\n\n" + ("\n\n".join(lines) or "Hozircha yo'q."), b.as_markup()


@r_menu.message(F.text == A_SCH, IsAdmin())
async def a_sch(m: Message, state: FSMContext):
    await state.clear()
    t, kb = await sch_view()
    await m.answer(t, reply_markup=kb)


@r_menu.message(F.text == A_RANDOM, IsAdmin())
async def random_menu(m: Message, state: FSMContext):
    await state.clear()
    b = InlineKeyboardBuilder()
    for count in (4, 8, 12, 16, 20):
        b.button(text=f"Kuniga {count} ta anime", callback_data=f"randomset:{count}")
    b.button(text="O'chirish", callback_data="randomset:0")
    b.adjust(2, 2, 1)
    cfg = await one("SELECT count FROM random_config WHERE id=1")
    current = cfg["count"] if cfg else 0
    await m.answer(
        f"🎲 <b>Kunlik tasodifiy post</b>\nHozirgi sozlama: <b>{current} ta/kun</b>.\n"
        "Har bir post uchun vaqt alohida va tasodifiy tanlanadi.",
        reply_markup=b.as_markup())


@r_admin.callback_query(F.data.startswith("randomset:"))
async def random_set(c: CallbackQuery):
    count = int(c.data.split(":")[1])
    if count not in (0, 4, 8, 12, 16, 20):
        return await c.answer("Noto'g'ri tanlov", show_alert=True)
    # Faqat avtomatik tasodifiy rejalarni yangilaymiz; admin qo'shgan oddiy rejalar saqlanadi.
    await run("DELETE FROM schedules WHERE source='random'", ())
    if count == 0:
        await run("DELETE FROM random_config WHERE id=1")
        await c.answer("Kunlik avtomatik post o'chirildi", show_alert=True)
    else:
        await run(
            "INSERT INTO random_config(id,count,last_date) VALUES(1,?,'') "
            "ON CONFLICT(id) DO UPDATE SET count=excluded.count,last_date=''",
            (count,))
        await c.answer(f"Kuniga {count} ta post yoqildi. Vaqtlar tasodifiy belgilanadi.", show_alert=True)


async def generate_daily_random():
    cfg = await one("SELECT * FROM random_config WHERE id=1")
    if not cfg:
        return
    now_dt = datetime.now(TZ)
    today = now_dt.strftime("%Y-%m-%d")
    if cfg["last_date"] == today:
        return
    ids = [r[0] for r in await fetch("SELECT id FROM anime ORDER BY id")]
    if not ids:
        return

    count = int(cfg["count"])
    # Agar tanlangan son animelar sonidan ko'p bo'lsa, ro'yxat yangi aralashtirilgan
    # sikllar bilan to'ldiriladi; imkon qadar ketma-ket bir xil anime tushmaydi.
    if count <= len(ids):
        chosen = random.sample(ids, count)
    else:
        chosen = []
        while len(chosen) < count:
            pool = ids[:]
            random.shuffle(pool)
            if len(pool) > 1 and chosen and pool[0] == chosen[-1]:
                pool[0], pool[1] = pool[1], pool[0]
            chosen.extend(pool[:count - len(chosen)])

    day_start = now_dt.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    # 09:00 dan 22:59 gacha. Hozirgi vaqtdan kamida 2 daqiqa keyin boshlanadi.
    start_minute = max(9 * 60, int((time.time() - day_start) // 60) + 2)
    end_minute = 23 * 60
    available = list(range(start_minute, end_minute))
    # Bugun qolgan vaqt tanlangan postlar soniga yetmasa, ertangi siklni kutamiz.
    if len(available) < count:
        return
    minutes = sorted(random.sample(available, count))
    for aid, minute in zip(chosen, minutes):
        ts = day_start + minute * 60
        await run(
            "INSERT INTO schedules(anime_id,next_run,interval_min,source) VALUES(?,?,0,'random')",
            (aid, ts))
    await run("UPDATE random_config SET last_date=? WHERE id=1", (today,))


@r_menu.message(F.text == A_STICK, IsAdmin())
async def a_stick(m: Message, state: FSMContext):
    await state.clear()
    n = await scalar("SELECT COUNT(*) FROM stickers")
    b = InlineKeyboardBuilder()
    b.button(text="➕ Stiker qo'shish", callback_data="stadd")
    b.button(text="🧹 Hammasini tozalash", callback_data="stclear")
    b.adjust(1)
    await m.answer(f"🎭 Stikerlar soni: <b>{n}</b>\nBot start va anime ochilganda tasodifiy stiker yuboradi.",
                   reply_markup=b.as_markup())


@r_menu.message(F.text == A_CAST, IsAdmin())
async def a_cast(m: Message, state: FSMContext):
    await state.clear()
    await state.set_state(Cast.msg)
    await m.answer("📨 Barcha foydalanuvchilarga yuboriladigan xabarni yuboring (matn/rasm/video):",
                   reply_markup=cancel_kb())


async def admins_view():
    rows = await fetch("SELECT id FROM admins")
    b = InlineKeyboardBuilder()
    for r in rows:
        b.row(InlineKeyboardButton(text=f"❌ {r['id']}", callback_data=f"admdel:{r['id']}"))
    b.row(InlineKeyboardButton(text="➕ Admin tayinlash", callback_data="admadd"))
    txt = ("👮 <b>Adminlar</b>\n\n👑 Egalar: " + ", ".join(f"<code>{o}</code>" for o in OWNERS) +
           "\n\n" + ("\n".join(f"• <code>{r['id']}</code>" for r in rows) or "Qo'shimcha adminlar yo'q."))
    return txt, b.as_markup()


@r_menu.message(F.text == A_ADMINS, IsAdmin())
async def a_admins(m: Message, state: FSMContext):
    await state.clear()
    t, kb = await admins_view()
    await m.answer(t, reply_markup=kb)


@r_menu.message(F.text == A_BACKUP, IsAdmin())
async def make_backup(m:Message):
    await db.commit()
    # SQLite backup API produces a consistent snapshot, even while bot is running.
    target = sqlite3.connect(":memory:")
    await db.backup(target)
    raw = target.serialize(); target.close()
    await m.answer_document(BufferedInputFile(raw, filename=f"anime_backup_{datetime.now(TZ).strftime('%Y%m%d_%H%M%S')}.db"),
                            caption="📦 Ma'lumotlar bazasi backup nusxasi")


@r_menu.message(F.text == A_RESTORE, IsAdmin())
async def ask_restore(m:Message,state:FSMContext):
    await state.clear(); await state.set_state(Restore.wait)
    await m.answer("♻️ Backup .db faylini yuboring. Hozirgi baza uning bilan almashtiriladi!",reply_markup=cancel_kb())


@r_menu.message(F.text == A_STATS, IsAdmin())
async def a_stats(m: Message, state: FSMContext):
    await state.clear()
    now = time.time()
    midnight = datetime.now(TZ).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    top = await fetch("SELECT id,title,views FROM anime ORDER BY views DESC LIMIT 5")
    txt = (
        "📊 <b>Statistika</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{await scalar('SELECT COUNT(*) FROM users')}</b>\n"
        f"🆕 Bugun qo'shilgan: <b>{await scalar('SELECT COUNT(*) FROM users WHERE joined>=?', (midnight,))}</b>\n"
        f"🟢 24 soatda faol: <b>{await scalar('SELECT COUNT(*) FROM users WHERE last_seen>=?', (now-86400,))}</b>\n\n"
        f"🎬 Animelar: <b>{await scalar('SELECT COUNT(*) FROM anime')}</b>\n"
        f"🎞 Qismlar: <b>{await scalar('SELECT COUNT(*) FROM episodes')}</b>\n"
        f"👁 Jami ko'rishlar: <b>{await scalar('SELECT SUM(views) FROM anime')}</b>\n"
        f"⭐ Sevimlilar: <b>{await scalar('SELECT COUNT(*) FROM favorites')}</b>\n\n"
        f"📢 Majburiy kanallar: <b>{await scalar('SELECT COUNT(*) FROM channels WHERE kind=?', ('force',))}</b>\n"
        f"📣 Post kanallar: <b>{await scalar('SELECT COUNT(*) FROM channels WHERE kind=?', ('post',))}</b>\n"
        f"📅 Rejalar: <b>{await scalar('SELECT COUNT(*) FROM schedules')}</b>\n"
        f"👮 Adminlar: <b>{len(OWNERS) + await scalar('SELECT COUNT(*) FROM admins')}</b>\n"
    )
    if top:
        txt += "\n🔥 <b>Top animelar:</b>\n" + "\n".join(
            f"{i}. {e(t['title'])} — {t['views']} 👁" for i, t in enumerate(top, 1))
    await m.answer(txt)


# ───────────────────────── Admin: anime qo'shish ─────────────────────────
@r_admin.message(AddAnime.title, F.text)
async def aa_title(m: Message, state: FSMContext):
    await state.update_data(title=m.text)
    await state.set_state(AddAnime.desc)
    await m.answer("📝 Tavsifini yuboring (o'tkazish uchun «-»):")


@r_admin.message(AddAnime.desc, F.text)
async def aa_desc(m: Message, state: FSMContext):
    await state.update_data(desc="" if m.text == "-" else m.text)
    await state.set_state(AddAnime.genre)
    await m.answer("🎭 Janrni yuboring (masalan: Action, Drama) yoki «-»:")


@r_admin.message(AddAnime.genre, F.text)
async def aa_genre(m: Message, state: FSMContext):
    await state.update_data(genre="" if m.text == "-" else m.text)
    await state.set_state(AddAnime.year)
    await m.answer("📅 Chiqqan yilini yuboring yoki «-»:")


async def _save_anime(m: Message, state: FSMContext, poster):
    d = await state.get_data()
    aid = await run("INSERT INTO anime(title,description,genre,poster,created,year,language) VALUES(?,?,?,?,?,?,?)",
                    (d["title"], d["desc"], d["genre"], poster, time.time(), d.get("year", ""), d.get("language", "")))
    await state.clear()
    b = InlineKeyboardBuilder()
    b.button(text="🎞 Qism qo'shish", callback_data=f"epstart:{aid}")
    b.button(text="📤 Kanalga yuborish", callback_data=f"postnow:{aid}")
    b.adjust(1)
    await m.answer(f"✅ Anime qo'shildi!\n🆔 Kod: <code>{aid}</code>", reply_markup=admin_kb())
    await m.answer("Keyingi amal:", reply_markup=b.as_markup())


@r_admin.message(AddAnime.year, F.text)
async def aa_year(m: Message, state: FSMContext):
    await state.update_data(year="" if m.text.strip() == "-" else m.text.strip())
    await state.set_state(AddAnime.language)
    await m.answer("🌐 Anime tilini yuboring (Uzbek/Rus/Japon) yoki «-»:")


@r_admin.message(AddAnime.language, F.text)
async def aa_language(m: Message, state: FSMContext):
    await state.update_data(language="" if m.text.strip() == "-" else m.text.strip())
    await state.set_state(AddAnime.poster)
    await m.answer("🖼 Poster (rasm) yuboring yoki «-»:")


@r_admin.message(AddAnime.poster, F.photo)
async def aa_poster(m: Message, state: FSMContext):
    await _save_anime(m, state, m.photo[-1].file_id)


@r_admin.message(AddAnime.poster, F.text == "-")
async def aa_noposter(m: Message, state: FSMContext):
    await _save_anime(m, state, None)


# ───────────────────────── Admin: qism qo'shish ─────────────────────────
async def _start_eps(msg: Message, state: FSMContext, aid):
    a = await one("SELECT title FROM anime WHERE id=?", (aid,))
    if not a:
        await msg.answer("❌ Bunday kodli anime yo'q. Qayta yuboring:")
        return
    await state.set_state(AddEp.files)
    await state.update_data(aid=aid)
    await msg.answer(f"🎞 <b>{e(a['title'])}</b>\nQism videolarini ketma-ket yuboring.\n"
                     "Raqam avtomatik beriladi (yoki video izohiga qism raqamini yozing).\n"
                     "Tugagach «✅ Tugatish» ni bosing.", reply_markup=cancel_kb(done=True))


@r_admin.message(AddEp.anime, F.text)
async def ae_anime(m: Message, state: FSMContext):
    if not m.text.isdigit():
        return await m.answer("Faqat raqam yuboring:")
    await _start_eps(m, state, int(m.text))


EP_BUF = {}  # uid -> {"aid", "items", "last", "task"}


async def flush_eps(uid, chat_id):
    buf = EP_BUF.pop(uid, None)
    if not buf or not buf["items"]:
        return
    items = sorted(buf["items"], key=lambda x: x[0])  # Telegram message_id bo'yicha = yuborilgan tartib
    aid = buf["aid"]
    nxt = await scalar("SELECT MAX(number) FROM episodes WHERE anime_id=?", (aid,)) + 1
    nums = []
    for _, fid, ft, cap in items:
        num = int(cap.strip()) if cap and cap.strip().isdigit() else nxt
        nxt = num + 1
        await run("INSERT OR REPLACE INTO episodes(anime_id,number,file_id,ftype) VALUES(?,?,?,?)",
                  (aid, num, fid, ft))
        nums.append(num)
    if len(nums) == 1:
        await bot.send_message(chat_id, f"✅ {nums[0]}-qism qo'shildi.")
    else:
        await bot.send_message(chat_id, f"✅ {len(nums)} ta qism qo'shildi: {nums[0]}–{nums[-1]}")


async def _delayed_flush(uid, chat_id):
    while True:
        buf = EP_BUF.get(uid)
        if not buf or time.time() - buf["last"] >= 1.5:
            break
        await asyncio.sleep(0.5)
    await flush_eps(uid, chat_id)


@r_admin.message(AddEp.files, F.video | F.document)
async def ae_file(m: Message, state: FSMContext):
    aid = (await state.get_data())["aid"]
    fid, ft = (m.video.file_id, "video") if m.video else (m.document.file_id, "document")
    buf = EP_BUF.get(m.from_user.id)
    if not buf or buf["aid"] != aid:
        buf = EP_BUF[m.from_user.id] = {"aid": aid, "items": [], "last": 0, "task": None}
    buf["items"].append((m.message_id, fid, ft, m.caption))
    buf["last"] = time.time()
    if not buf["task"]:
        buf["task"] = asyncio.create_task(_delayed_flush(m.from_user.id, m.chat.id))


@r_admin.callback_query(F.data.startswith("epstart:"))
async def cb_epstart(c: CallbackQuery, state: FSMContext):
    await c.answer()
    await state.clear()
    await _start_eps(c.message, state, int(c.data.split(":")[1]))


# ───────────────────────── Admin: o'chirish / post ─────────────────────────
@r_admin.message(DelAnime.id, F.text)
async def del_anime(m: Message, state: FSMContext):
    if not m.text.isdigit():
        return await m.answer("Faqat raqam yuboring:")
    aid = int(m.text)
    if not await one("SELECT 1 FROM anime WHERE id=?", (aid,)):
        return await m.answer("❌ Topilmadi.")
    for t in ("episodes", "favorites", "schedules"):
        await run(f"DELETE FROM {t} WHERE anime_id=?", (aid,))
    await run("DELETE FROM anime WHERE id=?", (aid,))
    await state.clear()
    await m.answer("🗑 O'chirildi.", reply_markup=admin_kb())


@r_admin.message(PostNow.anime, F.text)
async def post_now(m: Message, state: FSMContext):
    if not m.text.isdigit():
        return await m.answer("Faqat raqam yuboring:")
    if not await one("SELECT 1 FROM anime WHERE id=?", (int(m.text),)):
        return await m.answer("❌ Topilmadi.")
    ok, fail = await post_to_channels(int(m.text))
    await state.clear()
    await m.answer(f"📤 Yuborildi: {ok}, xato: {fail}", reply_markup=admin_kb())


@r_admin.callback_query(F.data.startswith("postnow:"))
async def cb_postnow(c: CallbackQuery):
    ok, fail = await post_to_channels(int(c.data.split(":")[1]))
    await c.answer(f"Yuborildi: {ok}, xato: {fail}", show_alert=True)


# ───────────────────────── Admin: kanallar ─────────────────────────
@r_admin.callback_query(F.data.startswith("chadd:"))
async def cb_chadd(c: CallbackQuery, state: FSMContext):
    await c.answer()
    await state.set_state(ChanAdd.wait)
    await state.update_data(kind=c.data.split(":")[1])
    await c.message.answer("Kanal @username yoki ID (-100...) yuboring,\nyoki kanaldan biror postni shu yerga FORWARD qiling.\n"
                           "⚠️ Bot kanalda ADMIN bo'lishi shart.", reply_markup=cancel_kb())


async def _save_channel(m: Message, state: FSMContext, chat_id, title, link):
    kind = (await state.get_data())["kind"]
    await run("INSERT OR REPLACE INTO channels VALUES(?,?,?,?)", (chat_id, kind, title, link))
    await state.clear()
    await m.answer(f"✅ Qo'shildi: {e(title)}", reply_markup=admin_kb())
    t, kb = await channels_view(kind)
    await m.answer(t, reply_markup=kb)


@r_admin.message(ChanAdd.wait)
async def chan_add(m: Message, state: FSMContext):
    fo = m.forward_origin
    if fo is not None and getattr(fo, "chat", None):
        ref = fo.chat.id
    elif m.text:
        key = m.text.strip()
        ref = int(key) if key.lstrip("-").isdigit() else key
    else:
        return await m.answer("Kanal @username, ID yuboring yoki kanaldan biror postni forward qiling.")
    try:
        chat = await bot.get_chat(ref)
        me = await bot.get_chat_member(chat.id, bot.id)
        if me.status not in ("administrator", "creator"):
            return await m.answer("❌ Bot bu kanalda admin emas. Admin qiling va qayta yuboring.")
    except Exception as ex:
        return await m.answer(f"❌ Kanal topilmadi: {e(ex)}")
    if chat.username:
        return await _save_channel(m, state, chat.id, chat.title, f"https://t.me/{chat.username}")
    await state.update_data(chat_id=chat.id, title=chat.title)
    await state.set_state(ChanAdd.link)
    await m.answer("🔗 Bu maxfiy kanal. Taklif havolasini yuboring (https://t.me/+...)\n"
                   "yoki «-» yuboring (bot o'zi havola yaratadi).")


@r_admin.message(ChanAdd.link, F.text)
async def chan_link(m: Message, state: FSMContext):
    d = await state.get_data()
    link = m.text.strip()
    if link == "-":
        try:
            link = await bot.export_chat_invite_link(d["chat_id"])
        except Exception:
            link = None
    elif not link.startswith("https://t.me/"):
        return await m.answer("❌ Havola https://t.me/ bilan boshlanishi kerak.")
    await _save_channel(m, state, d["chat_id"], d["title"], link)


@r_admin.callback_query(F.data.startswith("chdel:"))
async def cb_chdel(c: CallbackQuery):
    _, kind, cid = c.data.split(":")
    await run("DELETE FROM channels WHERE chat_id=? AND kind=?", (int(cid), kind))
    await c.answer("O'chirildi")
    t, kb = await channels_view(kind)
    await c.message.edit_text(t, reply_markup=kb)


# ───────────────────────── Admin: stikerlar ─────────────────────────
@r_admin.callback_query(F.data == "stadd")
async def cb_stadd(c: CallbackQuery, state: FSMContext):
    await c.answer()
    await state.set_state(Stick.wait)
    await c.message.answer("🎭 Stikerlarni yuboring (bir nechta mumkin). Tugagach «✅ Tugatish».",
                           reply_markup=cancel_kb(done=True))


@r_admin.message(Stick.wait, F.sticker)
async def st_save(m: Message):
    await run("INSERT OR IGNORE INTO stickers(file_id) VALUES(?)", (m.sticker.file_id,))
    await m.answer("✅ Saqlandi.")


@r_admin.callback_query(F.data == "stclear")
async def cb_stclear(c: CallbackQuery):
    await run("DELETE FROM stickers")
    await c.answer("Tozalandi", show_alert=True)


# ───────────────────────── Admin: rejalashtirish ─────────────────────────
@r_admin.callback_query(F.data == "schadd")
async def cb_schadd(c: CallbackQuery, state: FSMContext):
    await c.answer()
    await state.set_state(Sch.anime)
    await c.message.answer("📅 Qaysi anime (kod)?", reply_markup=cancel_kb())


@r_admin.message(Sch.anime, F.text)
async def sch_anime(m: Message, state: FSMContext):
    if not m.text.isdigit() or not await one("SELECT 1 FROM anime WHERE id=?", (int(m.text),)):
        return await m.answer("❌ Anime topilmadi. Kodni qayta yuboring:")
    await state.update_data(aid=int(m.text))
    await state.set_state(Sch.time)
    await m.answer(f"🕒 Vaqtni yuboring ({TZ.key}):\n<code>2026-12-31 18:30</code>\nyoki «hozir»")


@r_admin.message(Sch.time, F.text)
async def sch_time(m: Message, state: FSMContext):
    txt = m.text.strip().lower()
    if txt == "hozir":
        ts = time.time() + 5
    else:
        ts = None
        for f in ("%Y-%m-%d %H:%M", "%d.%m.%Y %H:%M"):
            try:
                ts = datetime.strptime(txt, f).replace(tzinfo=TZ).timestamp()
                break
            except ValueError:
                pass
        if ts is None:
            return await m.answer("❌ Format noto'g'ri. Masalan: <code>2026-12-31 18:30</code>")
    await state.update_data(ts=ts)
    await state.set_state(Sch.interval)
    b = InlineKeyboardBuilder()
    for mins in (0, 60, 360, 1440, 10080):
        b.button(text=interval_label(mins), callback_data=f"schint:{mins}")
    b.adjust(2)
    await m.answer("🔁 Takrorlash turi:", reply_markup=b.as_markup())


@r_admin.callback_query(Sch.interval, F.data.startswith("schint:"))
async def sch_int(c: CallbackQuery, state: FSMContext):
    d = await state.get_data()
    mins = int(c.data.split(":")[1])
    await run("INSERT INTO schedules(anime_id,next_run,interval_min) VALUES(?,?,?)",
              (d["aid"], d["ts"], mins))
    await state.clear()
    await c.answer()
    await c.message.answer(f"✅ Reja qo'shildi: {fmt_ts(d['ts'])} • {interval_label(mins)}",
                           reply_markup=admin_kb())


@r_admin.callback_query(F.data.startswith("schdel:"))
async def cb_schdel(c: CallbackQuery):
    await run("DELETE FROM schedules WHERE id=?", (int(c.data.split(":")[1]),))
    await c.answer("O'chirildi")
    t, kb = await sch_view()
    await c.message.edit_text(t, reply_markup=kb)


# ───────────────────────── Admin: xabar yuborish ─────────────────────────
@r_admin.message(Cast.msg)
async def cast_send(m: Message, state: FSMContext):
    await state.clear()
    users = await fetch("SELECT id FROM users")
    await m.answer(f"⏳ Yuborilmoqda: {len(users)} ta...", reply_markup=admin_kb())
    ok = fail = 0
    for u in users:
        try:
            await m.copy_to(u["id"])
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.05)
    await m.answer(f"📨 Tugadi. ✅ {ok} • ❌ {fail}")


# ───────────────────────── Admin: adminlar ─────────────────────────
@r_admin.callback_query(F.data == "admadd")
async def cb_admadd(c: CallbackQuery, state: FSMContext):
    if c.from_user.id not in OWNERS:
        return await c.answer("Faqat bot egasi admin tayinlay oladi", show_alert=True)
    await c.answer()
    await state.set_state(AdmAdd.wait)
    await c.message.answer("Yangi admin Telegram ID raqamini yuboring:", reply_markup=cancel_kb())


@r_admin.message(AdmAdd.wait, F.text)
async def adm_add(m: Message, state: FSMContext):
    if not m.text.strip().isdigit():
        return await m.answer("Faqat raqam yuboring:")
    await run("INSERT OR IGNORE INTO admins VALUES(?)", (int(m.text),))
    await state.clear()
    await m.answer("✅ Admin tayinlandi.", reply_markup=admin_kb())
    t, kb = await admins_view()
    await m.answer(t, reply_markup=kb)


@r_admin.callback_query(F.data.startswith("admdel:"))
async def cb_admdel(c: CallbackQuery):
    if c.from_user.id not in OWNERS:
        return await c.answer("Faqat bot egasi", show_alert=True)
    await run("DELETE FROM admins WHERE id=?", (int(c.data.split(":")[1]),))
    await c.answer("O'chirildi")
    t, kb = await admins_view()
    await c.message.edit_text(t, reply_markup=kb)


# ───────────────────────── Maxfiy guruh join request ─────────────────────────
@r_user.chat_join_request()
async def save_join_request(event: ChatJoinRequest):
    """Saqlangan majburiy kanal/guruhga yuborilgan so'rovni obuna deb hisoblash."""
    channel = await one(
        "SELECT 1 FROM channels WHERE chat_id=? AND kind='force'",
        (event.chat.id,))
    if not channel:
        return
    await run(
        "INSERT OR REPLACE INTO join_requests(user_id, chat_id, requested) VALUES(?,?,?)",
        (event.from_user.id, event.chat.id, time.time()))
    logging.info("Join request saved: user=%s chat=%s", event.from_user.id, event.chat.id)


# ───────────────────────── Foydalanuvchi ─────────────────────────
@r_user.message(CommandStart())
async def start(m: Message, state: FSMContext):
    await state.clear()
    adm = await is_admin(m.from_user.id)
    await rand_sticker(m.chat.id)
    await m.answer(f"👋 Salom, <b>{e(m.from_user.first_name)}</b>!\n"
                   "🎌 Anime botiga xush kelibsiz. Quyidagi menyudan tanlang:",
                   reply_markup=main_kb(adm))
    parts = m.text.split(maxsplit=1)
    if len(parts) > 1 and parts[1].startswith("anime_") and parts[1][6:].isdigit():
        await send_anime(m.chat.id, int(parts[1][6:]), m.from_user.id)


@r_user.callback_query(F.data == "check_sub")
async def check_sub(c: CallbackQuery):
    missing = await not_joined(c.from_user.id)
    if missing:
        return await c.answer("❌ Hali hamma kanalga obuna bo'lmadingiz!", show_alert=True)
    await c.answer("✅ Rahmat!")
    try:
        await c.message.delete()
    except Exception:
        pass
    await c.message.answer("✅ Obuna tasdiqlandi!", reply_markup=main_kb(await is_admin(c.from_user.id)))


@r_user.callback_query(F.data == "noop")
async def noop(c: CallbackQuery):
    await c.answer()


@r_user.callback_query(F.data.startswith("an:"))
async def cb_anime(c: CallbackQuery):
    await c.answer()
    await send_anime(c.message.chat.id, int(c.data.split(":")[1]), c.from_user.id)


@r_user.callback_query(F.data.startswith("lst:"))
async def cb_list(c: CallbackQuery):
    _, kind, page = c.data.split(":")
    t, kb = await list_view(kind, int(page), c.from_user.id)
    await c.answer()
    await c.message.edit_text(t, reply_markup=kb)


@r_user.callback_query(F.data.startswith("epp:"))
async def cb_epp(c: CallbackQuery):
    _, aid, page = c.data.split(":")
    await c.message.edit_reply_markup(reply_markup=await anime_kb(int(aid), c.from_user.id, int(page)))
    await c.answer()


@r_user.callback_query(F.data.startswith("fav:"))
async def cb_fav(c: CallbackQuery):
    _, aid, page = c.data.split(":")
    aid = int(aid)
    if await one("SELECT 1 FROM favorites WHERE user_id=? AND anime_id=?", (c.from_user.id, aid)):
        await run("DELETE FROM favorites WHERE user_id=? AND anime_id=?", (c.from_user.id, aid))
        await c.answer("💔 Sevimlilardan olib tashlandi")
    else:
        await run("INSERT INTO favorites VALUES(?,?)", (c.from_user.id, aid))
        await c.answer("⭐ Sevimlilarga qo'shildi")
    await c.message.edit_reply_markup(reply_markup=await anime_kb(aid, c.from_user.id, int(page)))


@r_user.callback_query(F.data.startswith("ep:"))
async def cb_ep(c: CallbackQuery):
    _, aid, num = c.data.split(":")
    aid, num = int(aid), int(num)
    ep = await one("SELECT * FROM episodes WHERE anime_id=? AND number=?", (aid, num))
    a = await one("SELECT title FROM anime WHERE id=?", (aid,))
    if not ep or not a:
        return await c.answer("Topilmadi", show_alert=True)
    await c.answer()
    b = InlineKeyboardBuilder()
    nav = []
    if await one("SELECT 1 FROM episodes WHERE anime_id=? AND number=?", (aid, num - 1)):
        nav.append(InlineKeyboardButton(text="⏮ Oldingi", callback_data=f"ep:{aid}:{num-1}"))
    if await one("SELECT 1 FROM episodes WHERE anime_id=? AND number=?", (aid, num + 1)):
        nav.append(InlineKeyboardButton(text="Keyingi ⏭", callback_data=f"ep:{aid}:{num+1}"))
    if nav:
        b.row(*nav)
    cap = f"🎬 <b>{e(a['title'])}</b>\n🎞 {num}-qism"
    send = bot.send_video if ep["ftype"] == "video" else bot.send_document
    await send(c.message.chat.id, ep["file_id"], caption=cap, reply_markup=b.as_markup(),
               protect_content=False)


async def _by_code(m: Message, code: str):
    await send_anime(m.chat.id, int(code), m.from_user.id)


async def _search(m: Message, q: str):
    rows = await fetch("SELECT id,title FROM anime WHERE title LIKE ? ORDER BY title LIMIT 30",
                       (f"%{q}%",))
    if not rows:
        return await m.answer("😕 Hech narsa topilmadi.")
    b = InlineKeyboardBuilder()
    for r in rows:
        b.button(text=f"🎬 {r['title'][:38]} • {r['id']}", callback_data=f"an:{r['id']}")
    b.adjust(1)
    await m.answer(f"🔎 Natijalar: {len(rows)} ta", reply_markup=b.as_markup())


@r_user.message(Code.c, F.text)
async def st_code(m: Message, state: FSMContext):
    if not m.text.strip().isdigit():
        return await m.answer("🔢 Faqat raqam (kod) yuboring:")
    await state.clear()
    await _by_code(m, m.text.strip())


@r_user.message(Search.q, F.text)
async def st_search(m: Message, state: FSMContext):
    await state.clear()
    await _search(m, m.text.strip())


@r_user.message(StateFilter(None), F.text, ~F.text.startswith("/"))
async def fallback(m: Message):
    t = m.text.strip()
    if t.isdigit():
        await _by_code(m, t)
    else:
        await _search(m, t)


# ───────────────────────── Ishga tushirish (Render) ─────────────────────────
async def start_web():
    app = web.Application()
    app.router.add_get("/", lambda r: web.Response(text="Anime bot ishlayapti ✅"))
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "10000"))).start()


async def main():
    if not TOKEN:
        raise SystemExit("BOT_TOKEN o'rnatilmagan!")
    await init_db()
    dp.include_routers(r_menu, r_admin, r_user)
    await start_web()
    asyncio.create_task(scheduler())
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
