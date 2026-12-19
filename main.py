"""
Hapoo Bot - Entry point.
"""

import logging
import random
import asyncio

# ── Fix APScheduler timezone bug on Python 3.13+ ──────────────
import apscheduler.util
_original_astimezone = apscheduler.util.astimezone
def _safe_astimezone(obj):
    try:
        return _original_astimezone(obj)
    except TypeError:
        from pytz import utc
        return utc
apscheduler.util.astimezone = _safe_astimezone
# ──────────────────────────────────────────────────────────────

from telegram.ext import (
    ApplicationBuilder,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)

from config import BOT_TOKEN, NPC_ENABLED, NPC_NAMES, NPC_HOP_MIN_INTERVAL, NPC_HOP_MAX_INTERVAL
import database as db
from handlers import (
    cmd_start, handle_hop, handle_my_stats, handle_level_leaderboard,
    handle_boosters, handle_my_boosters, handle_games,
    handle_daily, handle_clan_create, handle_clan_join,
    handle_clan_info, handle_clan_leaderboard, handle_clan_leave,
    handle_shop, handle_buy, handle_equip, handle_my_accessories,
    handle_gift, handle_weekly_event, handle_records, handle_challenge,
    handle_quest, handle_pvp_start, handle_pvp_bet_callback,
    callback_handler,
)
from admin import (
    cmd_admin_panel, cmd_reset_points, cmd_add_points, cmd_remove_points,
    cmd_ban_user, cmd_unban_user, cmd_view_user, cmd_broadcast,
    cmd_maintenance, cmd_set_event, cmd_view_all_users,
)

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("hapoo")

HOP_TEXT = "هاپ هاپ"


# ── Text Command Router ───────────────────────────────────────

COMMAND_MAP = {
    "آمار من": handle_my_stats,
    "لیدربورد لول": handle_level_leaderboard,
    "جدول امتیازات": handle_level_leaderboard,
    "بوسترها": handle_boosters,
    "بوسترهای من": handle_my_boosters,
    "بازی‌ها": handle_games,
    "بازی تاس": lambda u, c: handle_pvp_start(u, c, "dice"),
    "بازی سنگ": lambda u, c: handle_pvp_start(u, c, "rps"),
    "بازی دارت": lambda u, c: handle_pvp_start(u, c, "darts"),
    "جایزه روزانه": handle_daily,
    "ساخت تیم": handle_clan_create,
    "پیوستن به": handle_clan_join,
    "تیم من": handle_clan_info,
    "امتیاز تیم": handle_clan_leaderboard,
    "جدول تیم‌ها": handle_clan_leaderboard,
    "ترک تیم": handle_clan_leave,
    "فروشگاه": handle_shop,
    "خرید": handle_buy,
    "انتخاب": handle_equip,
    "اکسسوری من": handle_my_accessories,
    "هدیه به": handle_gift,
    "رویداد هفته": handle_weekly_event,
    "رکوردها": handle_records,
    "چالش گروه": handle_challenge,
    "ماموریت امروز": handle_quest,
    "ماموریت": handle_quest,
    "/start": cmd_start,
}

ADMIN_COMMAND_MAP = {
    "پنل ادمین": cmd_admin_panel,
    "ریست امتیاز": cmd_reset_points,
    "اضافه امتیاز": cmd_add_points,
    "کم امتیاز": cmd_remove_points,
    "بن": cmd_ban_user,
    "آنبن": cmd_unban_user,
    "مشاهده کاربر": cmd_view_user,
    "مشاهده همه کاربران": cmd_view_all_users,
    "پیام همگانی": cmd_broadcast,
    "حالت تعطیل": cmd_maintenance,
    "تنظیم رویداد": cmd_set_event,
}


async def router(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    text = msg.text.strip()
    user = msg.from_user
    if not user:
        return
    if db.is_banned(user.id) and text != HOP_TEXT:
        return
    import config
    if getattr(config, "MAINTENANCE_MODE", False) and user.id not in (config.ADMIN_USER_IDS or []):
        await msg.reply_text("🔧 ربات در حالت تعمیرات است.")
        return
    if text == "هاپ هاپ":
        await handle_hop(update, ctx)
        return
    for cmd, handler in ADMIN_COMMAND_MAP.items():
        if text.startswith(cmd):
            await handler(update, ctx)
            return
    sorted_cmds = sorted(COMMAND_MAP.items(), key=lambda x: len(x[0]), reverse=True)
    for cmd, handler in sorted_cmds:
        if text.startswith(cmd):
            await handler(update, ctx)
            return


# ── NPC System ────────────────────────────────────────────────

async def npc_loop(app):
    if not NPC_ENABLED:
        return
    while True:
        await asyncio.sleep(random.randint(NPC_HOP_MIN_INTERVAL, NPC_HOP_MAX_INTERVAL))
        try:
            npc_id = random.randint(9000000001, 9000000099)
            npc_name = random.choice(NPC_NAMES)
            points = db.npc_hap(npc_id, npc_name[0])
            for chat_id in list(_active_chats):
                try:
                    await app.bot.send_message(chat_id, f"{npc_name[1]} {npc_name[0]} گفت: *هاپ هاپ!* +{points} ⭐", parse_mode="Markdown")
                except Exception:
                    pass
        except Exception as e:
            logger.error(f"NPC error: {e}")


_active_chats = set()


async def track_chat(update, ctx):
    if update.effective_chat:
        _active_chats.add(update.effective_chat.id)


_npc_task: asyncio.Task | None = None


async def _post_init(app):
    """Start background tasks on the application's own running event loop."""
    global _npc_task
    _npc_task = asyncio.create_task(npc_loop(app))


# ── Main ──────────────────────────────────────────────────────

def main():
    db.init_db()
    logger.info("Database initialized.")
    app = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .job_queue(None)
        .post_init(_post_init)
        .build()
    )

    # Callback queries (inline buttons)
    app.add_handler(CallbackQueryHandler(callback_handler, pattern=r"^(booster_|activate_|back_|refresh_|level_|pvp_|dice_|rps_|darts_|newgame_)"))

    # PvP bet callback (separate pattern; must not overlap with callback_handler)
    app.add_handler(CallbackQueryHandler(handle_pvp_bet_callback, pattern=r"^bet_\d+$"))

    # Text messages
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, router))
    app.add_handler(MessageHandler(filters.TEXT & filters.COMMAND, router))

    # Track chats
    app.add_handler(MessageHandler(filters.ALL, track_chat), group=1)

    logger.info("Hapoo bot is starting...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
